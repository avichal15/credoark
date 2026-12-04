import urllib.parse
from scrapling.fetchers import Fetcher

# 1. Check NPPES NPI-2 count for Columbus OH
r = Fetcher.get(
    "https://npiregistry.cms.hhs.gov/api/?version=2.1"
    "&city=Columbus&state=OH&taxonomy_description=Dentist"
    "&enumeration_type=NPI-2&limit=200",
    timeout=15,
)
data = r.json()
print("NPI-2 Columbus count (limit 200):", data.get("result_count"))
if data.get("results"):
    sample = data["results"][0]
    print("Sample NPI-2 keys:", list(sample.keys()))
    print("  basic:", sample.get("basic"))
    print("  addresses:", sample.get("addresses"))
    print("  taxonomies:", sample.get("taxonomies"))

# 2. Check Bing search organic & local results
q = "614 Dental Group Columbus OH"
b = Fetcher.get(
    f"https://www.bing.com/search?q={urllib.parse.quote_plus(q)}",
    timeout=15,
    stealthy_headers=True,
)
print("\nBing b_algo count:", len(b.css("li.b_algo")))
for li in b.css("li.b_algo")[:5]:
    h2a = li.css("h2 a")
    href = h2a[0].attrib.get("href") if h2a else ""
    title = h2a[0].css("::text").get("") if h2a else ""
    print("  algo:", title, "->", href)

# 3. Check Bing search for dentist listings in Columbus
q2 = "best cosmetic dentist dental group Dublin OH"
b2 = Fetcher.get(
    f"https://www.bing.com/search?q={urllib.parse.quote_plus(q2)}&count=30",
    timeout=15,
    stealthy_headers=True,
)
print("\nBing broad query b_algo count:", len(b2.css("li.b_algo")))
for li in b2.css("li.b_algo")[:10]:
    h2a = li.css("h2 a")
    href = h2a[0].attrib.get("href") if h2a else ""
    title = "".join(h2a[0].css("::text").getall()) if h2a else ""
    print("  algo:", title[:50], "->", href)
