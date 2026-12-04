import json
import re
from urllib.parse import quote_plus
from scrapling.fetchers import Fetcher, StealthySession


def test_directories():
    for name, url in [
        ("DentistsRanked", "https://www.dentistsranked.com/dentists/columbus-oh"),
        ("TopRatedDentist", "https://www.toprateddentist.com/dentists/columbus-oh"),
    ]:
        try:
            r = Fetcher.get(url, timeout=12, retries=1)
            print(f"[{name}] status={r.status}, len={len(r.body)}, title={r.css('title::text').get('')!r}")
            links = [a.attrib.get("href", "") for a in r.css("a") if "http" in a.attrib.get("href", "")]
            ext = [u for u in links if "dentistsranked" not in u and "toprateddentist" not in u]
            print(f"  sample external links ({len(ext)}):", ext[:5])
        except Exception as e:
            print(f"[{name}] ERR: {e}")


def test_bing_resolve():
    with open("c:/credoark/scripts/tmp_npi_columbus.json", encoding="utf-8") as f:
        orgs = json.load(f)

    with StealthySession(headless=True, disable_resources=True) as s:
        for org in orgs:
            name = org["basic"]["organization_name"]
            addr = org["addresses"][0]
            city = addr.get("city", "")
            state = addr.get("state", "")
            q = f'"{name}" {city} {state} dentist'
            r = s.fetch(
                f"https://www.bing.com/search?q={quote_plus(q)}",
                timeout=15000,
            )
            urls = []
            for li in r.css("li.b_algo")[:5]:
                a = li.css("h2 a")
                if a:
                    href = a[0].attrib.get("href", "")
                    title = "".join(a[0].css("::text").getall())
                    urls.append((title[:40], href))
            print(f"\nORG: {name} ({city}, {state})")
            for t, u in urls:
                print(f"  -> {t} | {u}")


if __name__ == "__main__":
    test_directories()
    test_bing_resolve()
