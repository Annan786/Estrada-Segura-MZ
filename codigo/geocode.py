import sys, json, re, time, os, math, warnings, requests, pandas as pd
from shapely.geometry import LineString, Point
from pyproj import Transformer
warnings.filterwarnings('ignore')
xlsx, route_f, cache_f, out_csv = sys.argv[1:5]
route = json.load(open(route_f))["coords"]
tr = Transformer.from_crs(4326, 32736, always_xy=True)  # UTM 36S, metres
inv = Transformer.from_crs(32736, 4326, always_xy=True)
line = LineString([tr.transform(*p) for p in route])
cache = json.load(open(cache_f)) if os.path.exists(cache_f) else {}
H = {"User-Agent": "wfeo-hackathon-student-project/1.0"}
def geocode(q):
    if q in cache: return cache[q]
    time.sleep(1.1)
    r = requests.get("https://nominatim.openstreetmap.org/search", params={"q": q, "format": "jsonv2", "countrycodes": "mz", "limit": 5}, headers=H, timeout=30)
    r.raise_for_status(); res = [{"lat": float(x["lat"]), "lon": float(x["lon"]), "name": x.get("display_name","")[:120], "type": x.get("type")} for x in r.json()]
    cache[q] = res; json.dump(cache, open(cache_f, "w"), ensure_ascii=False, indent=0); return res
PREF = r"^(posto administrativo de|posto administrativo|povoado de|zona de|zona da|regiao de|localidade das|localidade de|bairro|cidade da|vila da|vila municipal da)\s+"
def clean_local(s):
    if not isinstance(s, str): return None
    s = s.split(",")[0].strip()
    if s.lower().startswith("sentido"): return None
    s = re.sub(PREF, "", s, flags=re.I).strip()
    s = s.split("/")[0].strip()
    return s or None
SEAT = {"Manhica":"Manhiça","Marracuene":"Marracuene","Zavala":"Quissico","Morrumbene":"Morrumbene","Vilankulo":"Pambara","Massinga":"Massinga","Maxixe":"Maxixe","Bilene":"Macia","Chongoene":"Chongoene","Limpopo":"Chicumbane","Nicoadala":"Nicoadala","Namacurra":"Namacurra","Mopeia":"Mopeia","Gorongosa":"Gorongosa","Monapo":"Monapo","Rapale":"Rapale","Ancuabe":"Metoro","Cidade de Maputo":"Maputo"}
df = pd.read_excel(xlsx, sheet_name="01_EVENTOS_EN1")
rows = []
for _, r in df.iterrows():
    loc = clean_local(r["local"]); dist = r["distrito"] if isinstance(r["distrito"], str) else None; prov = r["provincia"]
    tries = []
    if loc: tries += [("local", f"{loc}, {dist or ''}, {prov}"), ("local", f"{loc}, {prov}"), ("local", loc)]
    if isinstance(r["local"], str):
        for part in r["local"].split(",")[1:]:
            p2 = clean_local(part.strip())
            if p2 and p2.lower() not in (str(dist).lower(), "manhica", "manhiça"): tries += [("local", f"{p2}, {dist or ''}, {prov}")]
    if dist: tries += [("distrito", f"{SEAT.get(dist, dist)}, {prov}"), ("distrito", f"{dist}, {prov}")]
    else: tries += [("provincia", f"{prov}")]
    def seat_km(dist, prov):
        if not dist: return None
        for g in geocode(f"{SEAT.get(dist, dist)}, {prov}")[:5]:
            p = Point(tr.transform(g["lon"], g["lat"]))
            if line.distance(p)/1000 <= 30: return line.project(p)/1000
        return None
    sk = seat_km(dist, prov)
    best = None
    for tier, q in tries:
        cands = []
        for g in geocode(q)[:5]:
            p = Point(tr.transform(g["lon"], g["lat"])); d = line.distance(p)/1000; k = line.project(p)/1000
            ok_d = d <= 15
            ok_dist = (tier != "local") or sk is None or abs(k - sk) <= 50
            cands.append((not (ok_d and ok_dist), d, {"tier": tier, "q": q, "g": g, "d": d, "p": p}))
        if not cands: continue
        cands.sort(key=lambda c: (c[0], c[1]))
        bad, _, c = cands[0]
        if not bad: best = c; break
        if best is None and tier != "local": best = c
    if best is None: best = c
    s = line.project(best["p"]); snap = line.interpolate(s); lon, lat = inv.transform(snap.x, snap.y)
    rows.append({"id_evento": r["id_evento"], "provincia": prov, "distrito": dist, "local": r["local"],
                 "geo_consulta": best["q"], "geo_nivel": best["tier"], "geo_resultado": best["g"]["name"],
                 "dist_a_EN1_km": round(best["d"], 2), "km_EN1": round(s/1000, 1), "latitude": round(lat, 6), "longitude": round(lon, 6)})
    print(f'{r["id_evento"]:14} {best["tier"]:9} d={best["d"]:6.2f} km={s/1000:7.1f} {best["q"][:55]}')
pd.DataFrame(rows).to_csv(out_csv, index=False, encoding="utf-8-sig")
