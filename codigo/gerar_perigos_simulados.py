"""Gera relatos de perigo SIMULADOS para demonstrar a seccao "Perigos reportados" do painel.

No piloto, estes relatos viriam do servidor que recebe os alertas da app offline
(botoes do motorista e deteccao de buracos pelo acelerometro). No prototipo nao ha servidor,
por isso os relatos sao gerados aqui e marcados como simulados.

Uso (na pasta do projecto):
    python codigo/gerar_perigos_simulados.py
"""
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REF = datetime(2026, 12, 2, 18, 0)   # momento de referencia da simulacao
random.seed(7)

# (km, tipo, [(fonte, horas_antes_da_referencia), ...])
LOCAIS = [
    (52.6, "buraco", [("motorista", 400), ("sensor", 300)]),
    (63.4, "buraco", [("motorista", 50), ("sensor", 30), ("sensor", 6), ("motorista", 2)]),
    (94.8, "buraco", [("sensor", 20), ("sensor", 3)]),
    (97.2, "veiculo", [("motorista", 1.5), ("motorista", 0.8)]),
    (121.5, "animal", [("motorista", 0.4)]),
    (146.0, "buraco", [("sensor", 10)]),
    (205.3, "cheia", [("motorista", 30), ("motorista", 26), ("motorista", 20)]),
    (228.1, "buraco", [("motorista", 200), ("sensor", 150), ("sensor", 90)]),
    (344.6, "veiculo", [("motorista", 12)]),
    (347.0, "buraco", [("sensor", 40), ("sensor", 18), ("motorista", 5)]),
    (412.7, "acidente", [("motorista", 1.2), ("motorista", 1.0), ("motorista", 0.9)]),
    (468.9, "buraco", [("sensor", 60)]),
    (495.2, "animal", [("motorista", 30)]),
]

out = ROOT / "processado" / "perigos_reportados_simulados.csv"
with out.open("w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["id_relato", "tipo", "km_EN1", "fonte", "data_hora", "simulado"])
    n = 0
    for km, tipo, relatos in LOCAIS:
        for fonte, horas in relatos:
            n += 1
            km_r = round(km + random.uniform(-0.1, 0.1), 2)   # cada telemovel regista um ponto ligeiramente diferente
            t = REF - timedelta(hours=horas)
            w.writerow([f"R{n:03d}", tipo, km_r, fonte, t.strftime("%Y-%m-%d %H:%M"), "sim"])
print(f"{n} relatos simulados em {len(LOCAIS)} locais -> {out}")
