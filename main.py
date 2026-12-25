"""Usage: python main.py [domain ...]"""
import asyncio
import json
import sys

from dotenv import load_dotenv
from groq import AsyncGroq
from playwright.async_api import async_playwright

from agent.cleaner import build_context, find_emails, find_linkedin
from agent.crawler import crawl
from agent.extractor import extract

DEFAULT_DOMAINS = ["postman.com", "supabase.com", "vapi.ai"]


async def enrich(browser, client, domain: str) -> dict:
    """Process one company. Never raises, so one bad site can't stop the run."""
    result = {"domain": domain, "status": "failed", "errors": []}
    context = None
    try:
        context = await browser.new_context(locale="en-US")
        pages, result["errors"] = await crawl(context, domain)
        result["pages_crawled"] = [p.url for p in pages]
        text = build_context(pages)
        if not text:
            result["errors"].append("no readable content")
            return result
        lead, usage = await extract(client, domain, text,
                                    find_emails(pages), find_linkedin(pages))

        # Keep only leaders named on an about/company/team page.
        words = ("about", "company", "team", "leadership")
        about_pages = [p for p in pages
                       if any(w in p.url.split(domain, 1)[-1] for w in words)]
        about_text = build_context(about_pages, 20_000, 60_000).lower()
        lead.leadership = [x for x in lead.leadership
                           if x.name.lower() in about_text]

        result.update(status="ok", data=lead.model_dump(), usage=usage)
    except Exception as exc:  # Top-level safety net per domain.
        result["errors"].append(f"{type(exc).__name__}: {exc}")
    finally:
        if context:
            await context.close()
    return result


async def main(domains: list[str]) -> None:
    load_dotenv()
    client = AsyncGroq(max_retries=5)  # Retries rate limits with backoff.
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        results = []
        # One at a time, to stay within free-tier rate limits.
        for domain in domains:
            print(f"Processing {domain}...")
            results.append(await enrich(browser, client, domain))
            print(f"  {results[-1]['status']}")
            with open("output.json", "w", encoding="utf-8") as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:] or DEFAULT_DOMAINS))
