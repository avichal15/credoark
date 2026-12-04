import json
from pathlib import Path

for p in sorted(Path("c:/credoark/data/batches").glob("batch_*.json")):
    d = json.loads(p.read_text(encoding="utf-8"))
    for r in d["prospects"]:
        if r["priority"] == "Priority A":
            print(
                f"{r['lead_score']:3d} | {p.name[:10]} | "
                f"{r['business_name'][:34]:34s} | "
                f"{r['domain'][:28]:28s} | {r['public_email']}"
            )
