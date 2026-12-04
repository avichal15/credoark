import base64
import urllib.parse
from scrapling.fetchers import Fetcher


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


for name, url in [
    ("Bing-exact", "https://www.bing.com/search?q=1151+S+High+St+Dentists+Group+Columbus+OH"),
    ("Bing-dentist", "https://www.bing.com/search?q=dental+group+Dublin+Ohio"),
    ("Yahoo", "https://search.yahoo.com/search?p=cosmetic+dentist+Dublin+OH"),
    ("MapQuest", "https://www.mapquest.com/search/dentist-columbus-oh"),
    ("DoctorWebMD", "https://doctor.webmd.com/providers/specialty/dentistry/ohio/columbus"),
]:
    try:
        r = Fetcher.get(url, timeout=12, retries=1, stealthy_headers=False)
        title = r.css("title::text").get("")
        print(f"=== {name} ({r.status}, len={len(r.body)}, title={title[:50]!r}) ===")
        for li in r.css("li.b_algo")[:4]:
            h2a = li.css("h2 a")
            if h2a:
                t = "".join(h2a[0].css("::text").getall())
                print("  Bing:", t[:50], "->", decode_bing_url(h2a[0].attrib.get("href", "")))
        for a in r.css("div.algo h3 a")[:4]:
            t = "".join(a.css("::text").getall())
            print("  Yahoo:", t[:50], "->", a.attrib.get("href", ""))
    except Exception as e:
        print(f"=== {name} ERR: {e} ===")
