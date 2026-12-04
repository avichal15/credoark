import base64
from scrapling.fetchers import Fetcher, StealthyFetcher


def decode_bing_url(href: str) -> str:
    if not href:
        return ""
    if "bing.com/ck/a" in href and "&u=a1" in href:
        part = href.split("&u=a1", 1)[1].split("&", 1)[0]
        pad = "=" * ((4 - len(part) % 4) % 4)
        try:
            return base64.urlsafe_b64decode(part + pad).decode("utf-8", "ignore")
        except Exception:
            return href
    return href


# 1. Check DoctorWebMD & Opencare structure via Fetcher
r_webmd = Fetcher.get(
    "https://doctor.webmd.com/providers/specialty/dentistry/ohio/columbus",
    timeout=15,
    retries=1,
)
print("WebMD h2/links sample:", len(r_webmd.css("script[type='application/ld+json']")))
for s in r_webmd.css("script[type='application/ld+json']::text").getall()[:2]:
    print("  LD+JSON:", s[:200])

r_oc = Fetcher.get(
    "https://www.opencare.com/dentists/columbus-oh/",
    timeout=15,
    retries=1,
)
print("Opencare ld+json:", len(r_oc.css("script[type='application/ld+json']")))
for s in r_oc.css("script[type='application/ld+json']::text").getall()[:2]:
    print("  OC LD+JSON:", s[:200])

# 2. Check StealthyFetcher on Bing & Google
for name, url in [
    ("Bing-S", "https://www.bing.com/search?q=dental+group+Dublin+Ohio"),
    ("Google-S", "https://www.google.com/search?q=dental+group+Dublin+Ohio"),
]:
    r = StealthyFetcher.fetch(
        url, headless=True, disable_resources=True, network_idle=True, timeout=20000
    )
    print(f"\n[{name}] status={r.status}, title={r.css('title::text').get('')!r}")
    for li in r.css("li.b_algo")[:4]:
        h2a = li.css("h2 a")
        if h2a:
            print(
                "  Bing:",
                "".join(h2a[0].css("::text").getall())[:45],
                "->",
                decode_bing_url(h2a[0].attrib.get("href", "")),
            )
    for h3 in r.css("a h3")[:4]:
        parent = h3.parent
        print("  Google:", h3.css("::text").get(""), "->", parent.attrib.get("href", ""))
