import json
from scrapling.fetchers import Fetcher

# 1. Inspect one DentistsRanked clinic detail page
r = Fetcher.get(
    "https://www.dentistsranked.com/dental-clinic/columbus-oh/camelot-dental-group",
    timeout=15,
    retries=1,
)
print("Clinic detail status:", r.status)
for sc in r.css("script[type='application/ld+json']::text").getall():
    print("LD:", sc[:600].replace("\n", " "))
ext_links = [
    a.attrib.get("href", "")
    for a in r.css("a[href^='http']")
    if "dentistsranked.com" not in a.attrib.get("href", "")
]
print("External links on detail page:", ext_links[:15])
print("Tel links:", [a.attrib.get("href") for a in r.css("a[href^='tel:']")])

# 2. Check DentistsRanked city coverage across all 7 target metros
cities = [
    "columbus-oh", "dublin-oh", "westerville-oh",
    "indianapolis-in", "carmel-in",
    "cincinnati-oh", "mason-oh",
    "minneapolis-mn", "saint-paul-mn", "edina-mn",
    "kansas-city-mo", "overland-park-ks",
    "grand-rapids-mi",
    "sacramento-ca", "roseville-ca",
]
for slug in cities:
    res = Fetcher.get(
        f"https://www.dentistsranked.com/dentists/{slug}", timeout=10, retries=1
    )
    cnt = 0
    for sc in res.css("script[type='application/ld+json']::text").getall():
        try:
            d = json.loads(sc)
            for item in d.get("@graph", []):
                if item.get("@type") == "ItemList":
                    cnt = len(item.get("itemListElement", []))
        except Exception:
            pass
    print(f"DR {slug:20s}: status={res.status}, items={cnt}")
