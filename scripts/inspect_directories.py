import json
from scrapling.fetchers import Fetcher


def inspect_dr(slug: str):
    r = Fetcher.get(
        f"https://www.dentistsranked.com/dentists/{slug}", timeout=15, retries=1
    )
    print(f"=== DentistsRanked {slug} ({r.status}) ===")
    for sc in r.css("script[type='application/ld+json']::text").getall():
        try:
            d = json.loads(sc)
            g = d.get("@graph", [])
            for item in g:
                if item.get("@type") in ("ItemList", "Dentist"):
                    print("  LD type:", item.get("@type"), "count:", len(item.get("itemListElement", [])))
                    if item.get("itemListElement"):
                        print("  First LD item:", json.dumps(item["itemListElement"][0], indent=2)[:500])
                        break
        except Exception as e:
            print("  JSON err:", e)
    arts = r.css("article")
    print("  articles:", len(arts))
    if arts:
        print("  First article text:", " | ".join([t.strip() for t in arts[0].css("::text").getall() if t.strip()])[:300])
        print("  First article links:", [a.attrib.get("href") for a in arts[0].css("a")])


def inspect_trd(slug: str):
    r = Fetcher.get(
        f"https://www.toprateddentist.com/dentists/{slug}", timeout=15, retries=1
    )
    print(f"\n=== TopRatedDentist {slug} ({r.status}) ===")
    for sc in r.css("script[type='application/ld+json']::text").getall():
        print("  TRD LD:", sc[:350].replace("\n", " "))
    # Check next/nuxt or cards
    for sc in r.css("script::text").getall():
        if "Grandview" in sc or "rating" in sc.lower():
            print("  TRD data script len:", len(sc), sc[:200].replace("\n", " "))
            break


if __name__ == "__main__":
    inspect_dr("columbus-oh")
    inspect_trd("columbus-oh")
