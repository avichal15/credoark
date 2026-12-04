from scrapling.fetchers import Fetcher

# Check exact DentistsRanked clinic detail page structure
url = "https://www.dentistsranked.com/dental-clinic/columbus-oh/camelot-dental-group"
r = Fetcher.get(url, timeout=15, retries=1)
print("Title:", r.css("title::text").get(""))
for h in r.css("h1, h2"):
    print("Heading:", h.tag, "->", "".join(h.css("::text").getall()).strip())

# Print clean text blocks to see rating, reviews, address, hours, services, website
texts = [t.strip() for t in r.css("main ::text").getall() if t.strip()]
print("Main text snippet:", " | ".join(texts[:60]))

# Check St Paul slug & other suburbs
for slug in [
    "st-paul-mn", "bloomington-mn", "eden-prairie-mn", "maple-grove-mn",
    "fishers-in", "noblesville-in", "greenwood-in",
    "west-chester-oh", "blue-ash-oh", "loveland-oh",
    "leawood-ks", "olathe-ks", "lenexa-ks", "lees-summit-mo",
    "kentwood-mi", "wyoming-mi", "ada-mi", "grandville-mi",
    "folsom-ca", "elk-grove-ca", "rocklin-ca", "citrus-heights-ca",
]:
    res = Fetcher.get(
        f"https://www.dentistsranked.com/dentists/{slug}", timeout=10, retries=1
    )
    print(f"{slug:22s}: {res.status}")
