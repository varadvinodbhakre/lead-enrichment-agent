"""Turn raw HTML into a small text context, and collect verifiable facts."""
import re

import trafilatura

from .crawler import Page

EMAIL = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)*\.[a-zA-Z]{2,}")
ASSET_SUFFIXES = (".png", ".jpg", ".jpeg", ".svg", ".gif", ".webp")
PLACEHOLDER_DOMAINS = ("example.com", "domain.com", "email.com", "sentry.io")


def find_emails(pages: list[Page]) -> list[str]:
    found = set()
    for page in pages:
        mailtos = " ".join(x for x in page.links if x.startswith("mailto:"))
        for email in EMAIL.findall(f"{page.html} {mailtos}"):
            email = email.lower().removeprefix("u003e")
            if not email.endswith(ASSET_SUFFIXES + PLACEHOLDER_DOMAINS):
                found.add(email)
    return sorted(found)


def find_linkedin(pages: list[Page]) -> list[str]:
    return sorted({
        link.split("?")[0].rstrip("/")
        for page in pages for link in page.links
        if "linkedin.com/in/" in link or "linkedin.com/company/" in link
    })


def build_context(pages: list[Page], per_page: int = 3_500, total: int = 16_000) -> str:
    """Main text only, capped per page so one long page can't crowd out the rest."""
    parts = []
    for page in pages:
        text = trafilatura.extract(
            page.html, output_format="markdown", include_links=False,
            include_images=False, favor_recall=True,
        )
        if text:
            parts.append(f"## PAGE: {page.url}\n{text[:per_page]}")
    return "\n\n".join(parts)[:total]
