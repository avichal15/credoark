from scrapling.fetchers import Fetcher, StealthyFetcher


def test_fetcher():
    urls = [
        ("Overpass-kumi", "https://overpass.kumi.systems/api/interpreter?data="
         "[out:json][timeout:8];node[amenity=dentist](39.9,-83.1,40.1,-82.9);out%205;"),
        ("Bing", "https://www.bing.com/search?q=614+Dental+Group+Columbus+OH"),
        ("YellowPages", "https://www.yellowpages.com/columbus-oh/dentists"),
        ("Opencare", "https://www.opencare.com/dentists/columbus-oh/"),
        ("ADA", "https://findadentist.ada.org/"),
        ("Healthgrades", "https://www.healthgrades.com/dentist/oh-columbus"),
    ]
    for name, url in urls:
        try:
            r = Fetcher.get(url, timeout=8, retries=1, stealthy_headers=True)
            title = r.css("title::text").get("")
            print(f"[F] {name}: {r.status}, len={len(r.body)}, title={title[:50]!r}", flush=True)
        except Exception as e:
            print(f"[F] {name}: ERR {e}", flush=True)


def test_stealthy():
    urls = [
        ("Bing-S", "https://www.bing.com/search?q=614+Dental+Group+Columbus+OH"),
        ("DDG-S", "https://html.duckduckgo.com/html/?q=614+Dental+Group+Columbus+OH"),
        ("YellowPages-S", "https://www.yellowpages.com/columbus-oh/dentists"),
    ]
    for name, url in urls:
        try:
            r = StealthyFetcher.fetch(
                url, headless=True, disable_resources=True, timeout=15000
            )
            title = r.css("title::text").get("")
            print(f"[S] {name}: {r.status}, len={len(r.body)}, title={title[:50]!r}", flush=True)
        except Exception as e:
            print(f"[S] {name}: ERR {e}", flush=True)


if __name__ == "__main__":
    test_fetcher()
    test_stealthy()
