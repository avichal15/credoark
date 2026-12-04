import json
from scrapling.fetchers import Fetcher, StealthySession

COLUMBUS_CITIES = [
    "Columbus", "Dublin", "Westerville", "Powell", "New Albany",
    "Grove City", "Hilliard", "Worthington", "Upper Arlington",
    "Gahanna", "Reynoldsburg", "Pickerington", "Delaware",
    "Canal Winchester", "Lewis Center", "Sunbury", "Pataskala",
]


def count_npi2():
    total_orgs = {}
    for city in COLUMBUS_CITIES:
        skip = 0
        while True:
            url = (
                "https://npiregistry.cms.hhs.gov/api/?version=2.1"
                f"&city={city}&state=OH&taxonomy_description=Dentist"
                f"&enumeration_type=NPI-2&limit=200&skip={skip}"
            )
            r = Fetcher.get(url, timeout=15)
            d = r.json()
            res = d.get("results", [])
            for item in res:
                npi = item.get("number")
                if npi and item.get("basic", {}).get("status") == "A":
                    total_orgs[npi] = item
            if len(res) < 200 or skip >= 1000:
                break
            skip += 200
    print(f"Total active NPI-2 dental orgs in Columbus metro: {len(total_orgs)}")
    return total_orgs


def test_bing_local():
    with StealthySession(headless=True, disable_resources=True) as s:
        r = s.fetch(
            "https://www.bing.com/search?q=dentists+in+Columbus+OH",
            network_idle=True,
            timeout=20000,
        )
        print("Bing local status:", r.status)
        # Check local pack cards / entity lists
        cards = r.css(".b_scard, .b_lCard, .lc_content, .ent_cnt, .b_entityTP, .dyna_card")
        print("Local card selectors matched:", len(cards))
        algos = r.css("li.b_algo")
        print("b_algo count:", len(algos))
        for li in algos[:5]:
            a = li.css("h2 a")
            if a:
                print("  algo:", "".join(a[0].css("::text").getall())[:50], "->", a[0].attrib.get("href"))
        # Check any telephone or website links in local pack
        tels = r.css("a[href^='tel:']")
        print("tel links on page:", len(tels))
        # Check JSON embedded data if any
        for sc in r.css("script::text").getall():
            if "dent" in sc.lower() and ("website" in sc.lower() or "phone" in sc.lower()):
                print("  Found script with website/phone snippet len=", len(sc))
                break


if __name__ == "__main__":
    orgs = count_npi2()
    with open("c:/credoark/scripts/tmp_npi_columbus.json", "w", encoding="utf-8") as f:
        json.dump(list(orgs.values())[:5], f, indent=2)
    test_bing_local()
