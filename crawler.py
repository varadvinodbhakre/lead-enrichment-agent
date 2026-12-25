"""Headless-browser crawling: homepage plus a few relevant subpages."""
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlparse

from playwright.async_api import BrowserContext, Error as PlaywrightError

# Ordered by how useful the page is for our fields.
KEYWORDS = ("about", "team", "company", "leadership", "contact", "pricing")
GUESSES = ("/about", "/company", "/team", "/contact", "/pricing")
BLOCK_MARKERS = ("just a moment", "verify you are human", "access denied", "captcha")


@dataclass
class Page:
    url: str
    html: str
    links: list[str] = field(default_factory=list)


async def fetch(context: BrowserContext, url: str, errors: list[str]) -> Page | None:
    """Load one URL. Returns None on failure and records why."""
    page = await context.new_page()
    try:
        response = await page.goto(url, wait_until="domcontentloaded", timeout=30_000)
        try:
            await page.wait_for_load_state("networkidle", timeout=5_000)
        except PlaywrightError:
            pass  # Some sites never go idle; use what has rendered.
        if response and response.status >= 400:
            errors.append(f"{url}: HTTP {response.status}")
            return None
        title = (await page.title()).lower()
        if any(marker in title for marker in BLOCK_MARKERS):
            errors.append(f"{url}: blocked by bot protection")
            return None
        links = await page.eval_on_selector_all("a[href]", "els => els.map(e => e.href)")
        return Page(page.url, await page.content(), links)
    except PlaywrightError as exc:
        errors.append(f"{url}: {str(exc).splitlines()[0]}")
        return None
    finally:
        await page.close()


def pick_subpages(domain: str, links: list[str], limit: int) -> list[str]:
    """Choose one same-site link per keyword, preferring the shortest path."""
    same_site = []
    for link in links:
        parsed = urlparse(link)
        host = parsed.netloc.lower().removeprefix("www.")
        if parsed.scheme.startswith("http") and host == domain:
            same_site.append(link.split("#")[0].split("?")[0].rstrip("/"))

    chosen: list[str] = []
    for word in KEYWORDS:
        matches = [
            u for u in same_site
            if any(part == word or part.startswith(word + "-")
                   for part in urlparse(u).path.lower().split("/"))
        ]
        if matches:
            best = min(matches, key=lambda u: len(urlparse(u).path))
            if best not in chosen:
                chosen.append(best)
    return chosen[:limit]


async def crawl(context: BrowserContext, domain: str, max_subpages: int = 5):
    errors: list[str] = []
    home = await fetch(context, f"https://{domain}", errors)
    links = home.links if home else []
    urls = pick_subpages(domain, links, max_subpages)
    if not urls:  # No links found (or homepage failed): try common paths.
        urls = [urljoin(f"https://{domain}", p) for p in GUESSES][:max_subpages]

    pages = [home] if home else []
    seen = {p.url.rstrip("/") for p in pages}
    for url in urls:
        page = await fetch(context, url, errors)
        if page and page.url.rstrip("/") not in seen:
            seen.add(page.url.rstrip("/"))
            pages.append(page)
    return pages, errors