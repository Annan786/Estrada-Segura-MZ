"""Gera os dados da app offline de alertas (app_offline/dados/en1_alertas.json) e os icones.

Uso (na pasta do projecto):
    python codigo/gerar_dados_app_offline.py [numero_de_zonas]

Le processado/en1_tracado.geojson e processado/trocos_en1_10km.csv (gerados pelos outros scripts).
"""
import json
import math
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
N_ZONAS = int(sys.argv[1]) if len(sys.argv) > 1 else 10

gj = json.loads((ROOT / "processado" / "en1_tracado.geojson").read_text(encoding="utf-8"))
length = gj["features"][0]["properties"]["comprimento_km"]
coords = gj["features"][0]["geometry"]["coordinates"]  # [lon, lat]


def hav(a, b):
    la1, la2 = math.radians(a[1]), math.radians(b[1])
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(math.radians(b[0] - a[0]) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


cum = [0.0]
for a, b in zip(coords, coords[1:]):
    cum.append(cum[-1] + hav(a, b))
scale = length / cum[-1]  # alinhar com o km usado na analise
route = [[round(lat, 5), round(lon, 5), round(k * scale, 2)] for (lon, lat), k in zip(coords, cum)]

# A base de dados guarda alguns nomes sem acentos; a app fala-os em voz alta, por isso usamos a grafia correcta.
NOMES = {"Manhica": "Manhiça", "Zambezia": "Zambézia"}


def grafia(texto):
    return ", ".join(NOMES.get(p.strip(), p.strip()) for p in str(texto).replace(";", ",").split(","))


tr = pd.read_csv(ROOT / "processado" / "trocos_en1_10km.csv", encoding="utf-8-sig")
top = tr[tr.eventos > 0].sort_values("ranking").head(N_ZONAS)
zonas = [{
    "ranking": int(r.ranking), "km_inicio": float(r.km_inicio), "km_fim": float(r.km_fim), "troco": r.troco,
    "distritos": grafia(r.distritos), "acidentes": int(r.eventos), "obitos": int(r.obitos), "indice": float(r.indice_risco_0_100),
} for r in top.itertuples()]

out = ROOT / "app_offline" / "dados"
out.mkdir(parents=True, exist_ok=True)
(out / "en1_alertas.json").write_text(json.dumps({
    "versao": 1, "estrada": "EN1", "comprimento_km": length,
    "fonte": "Catalogo de acidentes EN1 2020-2026 (equipa Estrada Segura MZ); tracado OpenStreetMap",
    "zonas": zonas, "tracado_lat_lon_km": route,
}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(f"{len(zonas)} zonas, {len(route)} pontos do tracado, {length} km")

# icones simples (PNG) para instalar a app no telemovel
try:
    from PIL import Image, ImageDraw
    for size in (192, 512):
        im = Image.new("RGB", (size, size), "#b91c1c")
        d = ImageDraw.Draw(im)
        s = size / 100
        d.polygon([(50 * s, 14 * s), (88 * s, 82 * s), (12 * s, 82 * s)], fill="#fde047")
        d.rectangle([46 * s, 36 * s, 54 * s, 62 * s], fill="#111")
        d.rectangle([46 * s, 67 * s, 54 * s, 75 * s], fill="#111")
        im.save(ROOT / "app_offline" / f"icone-{size}.png")
    print("icones criados")
except ImportError:
    print("Pillow nao instalado: icones nao criados")
