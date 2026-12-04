from scrapling.fetchers import Fetcher, StealthySession


def inspect_dentists_ranked():
    r = Fetcher.get(
        "https://www.dentistsranked.com/dentists/columbus-oh",
        timeout=15,
        retries=1,
    )
    print("DentistsRanked status:", r.status)
    for sc in r.css("script::text").getall():
        if "columbus" in sc.lower() and len(sc) > 500:
            print("  DR script len:", len(sc), "sample:", sc[:250].replace("\n", " "))
            break
    cards = r.css("a[href*='/dentist/'], div.dentist, article, h2, h3")
    print("  DR elements:", len(cards))
    for c in cards[:5]:
        print("   ", c.tag, "".join(c.css("::text").getall())[:60], c.attrib.get("href"))


def test_engines():
    queries = [
        ("Brave", "https://search.brave.com/search?q=dental+group+Dublin+OH"),
        ("DDG-JS", "https://duckduckgo.com/?q=614+Dental+Group+Columbus+OH"),
        ("Bing-noq", "https://www.bing.com/search?q=614+Dental+Group+Columbus+Ohio"),
        ("Bing-phone", "https://www.bing.com/search?q=614-725-5688+Columbus+OH"),
    ]
    with StealthySession(headless=True, disable_resources=True) as s:
        for name, url in queries:
            r = s.fetch(url, network_idle=True, timeout=20000)
            title = r.css("title::text").get("")
            print(f"\n[{name}] {r.status} len={len(r.body)} title={title[:50]!r}")
            for a in r.css("a[href^='http']")[:15]:
                href = a.attrib.get("href", "")
                if any(
                    bad in href
                    for bad in ["bing.com", "microsoft", "brave.com", "duckduckgo", "w3.org"]
                ):
                    continue
                txt = "".join(a.css("::text").getall()).strip()
                if txt and len(txt) > 3:
                    print(f"  -> {txt[:45]} | {href[:80]}")


if __name__ == "__main__":
    inspect_dentists_ranked()
    test_engines()
