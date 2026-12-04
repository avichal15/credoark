import asyncio
from urllib.parse import quote_plus
from scrapling.fetchers import AsyncStealthySession


async def test():
    qs = [
        "Oak Creek Dental Care Columbus OH",
        "Maxtown Family Dental Westerville OH",
        "German Village Dental Group Columbus OH",
        "Greater Columbus Periodontics Columbus OH",
        "Central Ohio Endodontics Worthington OH",
    ]
    async with AsyncStealthySession(
        headless=True, disable_resources=True, max_pages=2
    ) as s:
        for q in qs:
            r = await s.fetch(
                f"https://duckduckgo.com/?q={quote_plus(q)}&ia=web",
                network_idle=True,
                timeout=15000,
            )
            links = [
                a.attrib.get("href", "")
                for a in r.css("article h2 a, a[data-testid='result-title-a']")
                if a.attrib.get("href", "").startswith("http")
            ]
            print(q, "->", links[:3], flush=True)
            await asyncio.sleep(0.5)


asyncio.run(test())
