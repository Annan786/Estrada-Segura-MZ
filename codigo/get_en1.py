import json, sys, requests
out = sys.argv[1]
q = """[out:json][timeout:180];
area["ISO3166-1"="MZ"][admin_level=2]->.mz;
way(area.mz)["highway"]["ref"~"^(EN ?1|N ?1)(;|$)"];
out tags geom;"""
H = {"User-Agent": "wfeo-hackathon-student-project/1.0"}
for url in ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]:
    try:
        r = requests.post(url, data={"data": q}, headers=H, timeout=200); r.raise_for_status()
        d = r.json(); break
    except Exception as e:
        print("fail", url, e)
json.dump(d, open(out, "w"))
ws = d["elements"]; print("ways", len(ws))
from collections import Counter
print(Counter(w["tags"].get("ref") for w in ws).most_common(10))
print(Counter(w["tags"].get("highway") for w in ws).most_common(10))
