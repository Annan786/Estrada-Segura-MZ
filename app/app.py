"""Estrada Segura MZ - painel de pontos negros da EN1 (prototipo, WFEO Hackathon 2027, Desafio 3).

Executar a partir da pasta do projecto:
    streamlit run app/app.py
"""
import json
from pathlib import Path

import folium
import pandas as pd
import plotly.express as px
import streamlit as st
from streamlit_folium import st_folium

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "processado"
SEG_KM = 10

# ---------------------------------------------------------------- textos PT / EN
T = {
    "pt": {
        "title": "Estrada Segura MZ",
        "subtitle": "Pontos negros da EN1 (Moçambique), a partir de {n} acidentes documentados entre {a0} e {a1}",
        "lang": "Idioma",
        "filters": "Filtros",
        "years": "Anos",
        "provinces": "Províncias",
        "festive": "Apenas época festiva (dez–jan)",
        "precision": "Incluir localização de baixa precisão (sede do distrito)",
        "weights": "Pesos do índice de risco",
        "w_deaths": "Peso por óbito",
        "w_inj": "Peso por ferido",
        "w_events": "Peso por acidente",
        "k_events": "Acidentes",
        "k_deaths": "Óbitos",
        "k_inj": "Feridos",
        "k_top": "Troço mais crítico",
        "map": "Mapa de risco",
        "map_help": "Vermelho: os 10 troços de 10 km mais críticos. Círculos: acidentes (tamanho = óbitos).",
        "rank": "Ranking dos troços de 10 km",
        "charts": "Quando acontecem",
        "by_month": "Óbitos por mês",
        "by_wd": "Óbitos por dia da semana (datas exatas)",
        "alerts": "Alertas para quem viaja",
        "pick": "Escolha um troço",
        "sms": "SMS para motoristas (máx. 160 caracteres)",
        "radio": "Boletim para rádio comunitária",
        "geofence": "Zonas de alerta para a app offline",
        "geofence_help": "Ficheiro com os troços críticos. A app offline guarda-o no telemóvel e avisa por GPS sem precisar de rede.",
        "download": "Descarregar zonas de alerta (JSON)",
        "data": "Dados e limitações",
        "limits": (
            "- Fonte: catálogo de acidentes na EN1 compilado pela equipa a partir de imprensa e balanços oficiais (limite inferior, não a sinistralidade real).\n"
            "- Traçado da EN1: OpenStreetMap. Localização dos acidentes: nome do lugar projetado sobre a EN1 (aproximada).\n"
            "- {low} dos {n} acidentes filtrados têm localização de baixa precisão.\n"
            "- O sistema recomenda; as decisões de intervenção cabem às autoridades (INATRO, PRM, ANE)."
        ),
        "seg_cols": {"ranking": "#", "troco": "Troço", "distritos": "Distrito(s)", "eventos": "Acidentes", "obitos": "Óbitos",
                     "feridos": "Feridos", "eventos_epoca_festiva": "Em época festiva", "indice": "Índice (0–100)"},
        "months": ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"],
        "wd": ["Segunda-feira", "Terca-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira", "Sabado", "Domingo"],
        "wd_short": ["Seg", "Ter", "Qua", "Qui", "Sex", "Sab", "Dom"],
        "sms_tpl": "ALERTA EN1 km {a}-{b} ({d}): {e} acidentes, {o} mortos registados. Reduza a velocidade, não ultrapasse, evite conduzir de noite. Estrada Segura MZ",
        "radio_tpl": (
            "Atenção, viajantes da Estrada Nacional número 1. O troço entre o quilómetro {a} e o quilómetro {b}, no distrito de {d}, "
            "é um dos mais perigosos do país: registamos {e} acidentes e {o} mortos desde {y}. "
            "Motoristas de autocarros e semicolectivos: respeitem os limites de velocidade, não façam ultrapassagens nesta zona e façam pausas de descanso. "
            "Passageiros: se o motorista conduzir de forma perigosa, peça para abrandar. Chegar tarde é melhor do que não chegar."
        ),
        "none": "Sem acidentes para os filtros escolhidos.",
        "popup": "{id} | {date} | {dist} | {o} óbitos | km {km} | precisão: {p}",
        "seg_tip": "#{r} {t}: {e} acidentes, {o} óbitos (índice {i})",
        "haz": "Perigos reportados pelos motoristas (tempo real)",
        "haz_sim": "Dados SIMULADOS: no protótipo ainda não há servidor. No piloto, estes relatos chegam da app dos motoristas "
                   "(botões de alerta e deteção de buracos pelo acelerómetro). Situação a {ref}.",
        "haz_period": "Período dos relatos",
        "periods": ["Últimas 24 horas", "Últimos 7 dias", "Últimos 30 dias"],
        "haz_expired": "Mostrar perigos expirados",
        "k_active": "Perigos ativos", "k_conf": "Confirmados (2+ relatos)", "k_reports": "Relatos recebidos", "k_high": "Prioridade alta",
        "haz_map_help": "Laranja: confirmado · amarelo: 1 relato de motorista · cinzento: por confirmar ou expirado. Faixas vermelhas: os 10 pontos negros históricos.",
        "haz_cols": {"prio": "Prioridade", "perigo": "Perigo", "km": "km", "estado": "Estado", "n": "Relatos",
                     "ultimo": "Último relato", "hot": "Dentro de ponto negro", "acao": "Ação recomendada", "resp": "Responsável"},
        "estado": {"confirmado": "Confirmado", "1_relato": "1 relato", "por_confirmar": "Por confirmar (sensor)", "expirado": "Expirado"},
        "prio": {"alta": "Alta", "media": "Média", "baixa": "Baixa", "nenhuma": "—"},
        "ago": lambda m: f"há {m} min" if m < 60 else (f"há {round(m / 60)} h" if m < 1440 else f"há {round(m / 1440)} dias"),
        "haz_none": "Sem relatos neste período.",
        "haz_how": "Como ler: os relatos do mesmo tipo a menos de 300 m contam como o mesmo perigo; um buraco detetado só pelo sensor "
                   "precisa de 2 veículos para ser confirmado; cada tipo expira após um tempo (animal 1 h, acidente 3 h, veículo avariado 6 h, "
                   "estrada alagada 48 h, buraco 30 dias). Prioridade alta = confirmado dentro de um ponto negro, ou acidente/estrada alagada ativos.",
    },
    "en": {
        "title": "Estrada Segura MZ (Safe Road MZ)",
        "subtitle": "Road-crash hotspots on Mozambique's EN1, from {n} documented crashes between {a0} and {a1}",
        "lang": "Language",
        "filters": "Filters",
        "years": "Years",
        "provinces": "Provinces",
        "festive": "Festive season only (Dec-Jan)",
        "precision": "Include low-precision locations (district seat)",
        "weights": "Risk index weights",
        "w_deaths": "Weight per death",
        "w_inj": "Weight per injury",
        "w_events": "Weight per crash",
        "k_events": "Crashes",
        "k_deaths": "Deaths",
        "k_inj": "Injuries",
        "k_top": "Most critical segment",
        "map": "Risk map",
        "map_help": "Red: the 10 most critical 10 km segments. Circles: crashes (size = deaths).",
        "rank": "Ranking of 10 km segments",
        "charts": "When crashes happen",
        "by_month": "Deaths by month",
        "by_wd": "Deaths by day of week (exact dates)",
        "alerts": "Alerts for travellers",
        "pick": "Choose a segment",
        "sms": "SMS for drivers (max. 160 characters)",
        "radio": "Community radio bulletin",
        "geofence": "Alert zones for the offline app",
        "geofence_help": "File with the critical segments. The offline app stores it on the phone and warns by GPS without network coverage.",
        "download": "Download alert zones (JSON)",
        "data": "Data and limitations",
        "limits": (
            "- Source: EN1 crash catalogue compiled by the team from press reports and official statements (a lower bound, not the true toll).\n"
            "- EN1 alignment: OpenStreetMap. Crash locations: place name snapped to the EN1 (approximate).\n"
            "- {low} of the {n} filtered crashes have a low-precision location.\n"
            "- The system recommends; intervention decisions belong to the authorities (INATRO, PRM, ANE)."
        ),
        "seg_cols": {"ranking": "#", "troco": "Segment", "distritos": "District(s)", "eventos": "Crashes", "obitos": "Deaths",
                     "feridos": "Injuries", "eventos_epoca_festiva": "In festive season", "indice": "Index (0-100)"},
        "months": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        "wd": ["Segunda-feira", "Terca-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira", "Sabado", "Domingo"],
        "wd_short": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        "sms_tpl": "EN1 ALERT km {a}-{b} ({d}): {e} crashes, {o} deaths recorded. Slow down, do not overtake, avoid night driving. Estrada Segura MZ",
        "radio_tpl": (
            "Attention, travellers on National Road 1. The stretch between kilometre {a} and kilometre {b}, in {d} district, "
            "is one of the most dangerous in the country: we have recorded {e} crashes and {o} deaths since {y}. "
            "Bus and minibus drivers: respect speed limits, do not overtake in this zone and take rest breaks. "
            "Passengers: if the driver is driving dangerously, ask them to slow down. Arriving late is better than not arriving."
        ),
        "none": "No crashes for the selected filters.",
        "popup": "{id} | {date} | {dist} | {o} deaths | km {km} | precision: {p}",
        "seg_tip": "#{r} {t}: {e} crashes, {o} deaths (index {i})",
        "haz": "Hazards reported by drivers (live)",
        "haz_sim": "SIMULATED data: the prototype has no server yet. In the pilot, these reports come from the drivers' app "
                   "(alert buttons and accelerometer pothole detection). Situation at {ref}.",
        "haz_period": "Report period",
        "periods": ["Last 24 hours", "Last 7 days", "Last 30 days"],
        "haz_expired": "Show expired hazards",
        "k_active": "Active hazards", "k_conf": "Confirmed (2+ reports)", "k_reports": "Reports received", "k_high": "High priority",
        "haz_map_help": "Orange: confirmed · yellow: 1 driver report · grey: unconfirmed or expired. Red bands: the 10 historical hotspots.",
        "haz_cols": {"prio": "Priority", "perigo": "Hazard", "km": "km", "estado": "Status", "n": "Reports",
                     "ultimo": "Last report", "hot": "Inside hotspot", "acao": "Recommended action", "resp": "Responsible"},
        "estado": {"confirmado": "Confirmed", "1_relato": "1 report", "por_confirmar": "Unconfirmed (sensor)", "expirado": "Expired"},
        "prio": {"alta": "High", "media": "Medium", "baixa": "Low", "nenhuma": "—"},
        "ago": lambda m: f"{m} min ago" if m < 60 else (f"{round(m / 60)} h ago" if m < 1440 else f"{round(m / 1440)} days ago"),
        "haz_none": "No reports in this period.",
        "haz_how": "How to read: reports of the same type within 300 m count as one hazard; a pothole detected only by the sensor "
                   "needs 2 vehicles to be confirmed; each type expires after a set time (animal 1 h, crash 3 h, broken-down vehicle 6 h, "
                   "flooding 48 h, pothole 30 days). High priority = confirmed inside a hotspot, or an active crash or flooding.",
    },
}

# tipos de perigo: validade (horas), nome, acção recomendada e instituição responsável
TIPOS_H = {
    "buraco":   {"horas": 720, "ic": "🕳️", "pt": "Buraco", "en": "Pothole", "resp": "ANE",
                 "acao_pt": "Enviar equipa de manutenção para reparar", "acao_en": "Send a maintenance crew to repair"},
    "veiculo":  {"horas": 6, "ic": "🚛", "pt": "Veículo avariado", "en": "Broken-down vehicle", "resp": "PRM",
                 "acao_pt": "Sinalizar e remover o veículo da via", "acao_en": "Signal and remove the vehicle"},
    "animal":   {"horas": 1, "ic": "🐄", "pt": "Animal na via", "en": "Animal on road", "resp": "PRM / município",
                 "acao_pt": "Avisar a comunidade e o dono do gado", "acao_en": "Alert the community and livestock owner"},
    "cheia":    {"horas": 48, "ic": "🌊", "pt": "Estrada alagada", "en": "Flooded road", "resp": "ANE + PRM",
                 "acao_pt": "Verificar transitabilidade e sinalizar desvio", "acao_en": "Check passability and signal a detour"},
    "acidente": {"horas": 3, "ic": "💥", "pt": "Acidente", "en": "Crash", "resp": "PRM + SEMMO",
                 "acao_pt": "Enviar socorro e sinalizar o local", "acao_en": "Send emergency services and secure the site"},
}


# ---------------------------------------------------------------- dados
@st.cache_data
def load():
    ev = pd.read_csv(DATA / "eventos_en1_georreferenciados.csv", encoding="utf-8-sig")
    ev["data"] = pd.to_datetime(ev["data"])
    ev["mes_num"] = ev["data"].dt.month
    ev["feridos_num"] = pd.to_numeric(ev["feridos_total"], errors="coerce").fillna(0)
    # a base de dados guarda alguns nomes sem acentos: mostrar a grafia correcta
    nomes = {"Manhica": "Manhiça", "Zambezia": "Zambézia"}
    ev["distrito"] = ev["distrito"].replace(nomes)
    ev["provincia"] = ev["provincia"].replace(nomes)
    gj = json.loads((DATA / "en1_tracado.geojson").read_text(encoding="utf-8"))
    length = gj["features"][0]["properties"]["comprimento_km"]
    coords = gj["features"][0]["geometry"]["coordinates"]
    return ev, coords, length


def km_along(coords):
    """Distancia acumulada (km) de cada ponto do tracado, para cortar trocos no mapa."""
    import math
    out, acc = [0.0], 0.0
    for (x1, y1), (x2, y2) in zip(coords, coords[1:]):
        la1, la2 = math.radians(y1), math.radians(y2)
        h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(math.radians(x2 - x1) / 2) ** 2
        acc += 2 * 6371 * math.asin(math.sqrt(h))
        out.append(acc)
    return out


@st.cache_data
def load_reports():
    """Relatos de perigo (no prototipo: simulados; no piloto: vindos do servidor da app)."""
    rep = pd.read_csv(DATA / "perigos_reportados_simulados.csv", encoding="utf-8-sig")
    rep["data_hora"] = pd.to_datetime(rep["data_hora"])
    return rep


def group_hazards(rep, ref, hot):
    """Mesmas regras da app: mesmo tipo a menos de 300 m = um perigo; sensor sozinho precisa de 2 relatos; cada tipo expira."""
    groups = []
    for r in rep.sort_values(["tipo", "km_EN1"]).itertuples():
        g = next((g for g in groups if g["tipo"] == r.tipo and abs(g["km"] - r.km_EN1) <= 0.3), None)
        if g:
            g["rel"].append(r)
            g["km"] = sum(x.km_EN1 for x in g["rel"]) / len(g["rel"])
        else:
            groups.append({"tipo": r.tipo, "km": r.km_EN1, "rel": [r]})
    rows = []
    for g in groups:
        tp = TIPOS_H[g["tipo"]]
        n = len(g["rel"])
        last = max(x.data_hora for x in g["rel"])
        fontes = {x.fonte for x in g["rel"]}
        if last + pd.Timedelta(hours=tp["horas"]) < ref:
            estado = "expirado"
        elif fontes == {"sensor"} and n < 2:
            estado = "por_confirmar"
        elif n >= 2:
            estado = "confirmado"
        else:
            estado = "1_relato"
        inside = next((h["troco"] for _, h in hot.iterrows() if h["k0"] <= g["km"] <= h["km_fim"]), "")
        if estado == "expirado":
            prio = "nenhuma"
        elif estado == "por_confirmar":
            prio = "baixa"
        elif g["tipo"] in ("acidente", "cheia") or (estado == "confirmado" and inside):
            prio = "alta"
        else:
            prio = "media"
        rows.append({"tipo": g["tipo"], "km": round(g["km"], 1), "n": n, "ultimo": last, "estado": estado,
                     "hot": inside, "prio": prio, "fontes": ", ".join(sorted(fontes))})
    order = {"alta": 0, "media": 1, "baixa": 2, "nenhuma": 3}
    return pd.DataFrame(rows).assign(o=lambda d: d["prio"].map(order)).sort_values(["o", "km"]).drop(columns="o") if rows else pd.DataFrame()


def point_at_km(km, coords, cum):
    for (x1, y1), (x2, y2), k1, k2 in zip(coords, coords[1:], cum, cum[1:]):
        if k1 <= km <= k2:
            f = (km - k1) / ((k2 - k1) or 1)
            return y1 + f * (y2 - y1), x1 + f * (x2 - x1)
    return coords[-1][1], coords[-1][0]


def segments(ev, length, wd, wi, we):
    ev = ev.assign(k0=(ev["km_EN1"] // SEG_KM * SEG_KM).astype(int))
    g = ev.groupby("k0").agg(
        eventos=("id_evento", "count"), obitos=("obitos", "sum"), feridos=("feridos_num", "sum"),
        eventos_epoca_festiva=("epoca_festiva", lambda s: int((s == "sim").sum())),
        distritos=("distrito", lambda s: ", ".join(sorted(set(s.dropna())))),
        ids=("id_evento", lambda s: "; ".join(s)),
    ).reset_index()
    g["feridos"] = g["feridos"].astype(int)
    g["bruto"] = wd * g["obitos"] + wi * g["feridos"] + we * g["eventos"]
    mx = g["bruto"].max() or 1
    g["indice"] = (100 * g["bruto"] / mx).round(1)
    g["ranking"] = g["bruto"].rank(ascending=False, method="min").astype(int)
    g["km_fim"] = (g["k0"] + SEG_KM).clip(upper=length)
    g["troco"] = "km " + g["k0"].astype(str) + "-" + (g["k0"] + SEG_KM).astype(str)
    return g.sort_values("ranking")


# ---------------------------------------------------------------- pagina
st.set_page_config(page_title="Estrada Segura MZ", page_icon="🛣️", layout="wide")
ev_all, coords, LEN = load()
cum = km_along(coords)
cum = [k * LEN / cum[-1] for k in cum]  # o tracado simplificado e um pouco mais curto: reescalar para o km oficial do calculo

lang = st.sidebar.radio("Idioma / Language", ["pt", "en"], format_func=lambda x: "Português" if x == "pt" else "English", horizontal=True)
t = T[lang]

st.sidebar.header(t["filters"])
y0, y1 = int(ev_all["ano"].min()), int(ev_all["ano"].max())
yrs = st.sidebar.slider(t["years"], y0, y1, (y0, y1))
provs = sorted(ev_all["provincia"].unique())
psel = st.sidebar.multiselect(t["provinces"], provs, default=provs)
fest = st.sidebar.checkbox(t["festive"], value=False)
lowp = st.sidebar.checkbox(t["precision"], value=True)
st.sidebar.header(t["weights"])
wd = st.sidebar.slider(t["w_deaths"], 0.0, 5.0, 1.0, 0.5)
wi = st.sidebar.slider(t["w_inj"], 0.0, 1.0, 0.1, 0.05)
we = st.sidebar.slider(t["w_events"], 0.0, 10.0, 2.0, 0.5)

ev = ev_all[ev_all["ano"].between(*yrs) & ev_all["provincia"].isin(psel)]
if fest:
    ev = ev[ev["epoca_festiva"] == "sim"]
if not lowp:
    ev = ev[ev["geo_nivel"] == "local"]

st.title(t["title"])
st.caption(t["subtitle"].format(n=len(ev_all), a0=y0, a1=y1))

if ev.empty:
    st.warning(t["none"])
    st.stop()

seg = segments(ev, LEN, wd, wi, we)
top = seg.iloc[0]

c1, c2, c3, c4 = st.columns(4)
c1.metric(t["k_events"], len(ev))
c2.metric(t["k_deaths"], int(ev["obitos"].sum()))
c3.metric(t["k_inj"], int(ev["feridos_num"].sum()))
c4.metric(f'{t["k_top"]} ({top["distritos"]})', top["troco"])

# ---- mapa
st.subheader(t["map"])
st.caption(t["map_help"])
m = folium.Map(location=[-21.0, 35.0], zoom_start=6, tiles="OpenStreetMap")
folium.PolyLine([(y, x) for x, y in coords], color="#555", weight=3, tooltip="EN1").add_to(m)
for _, s in seg.head(10).iterrows():
    pts = [(y, x) for (x, y), k in zip(coords, cum) if s["k0"] <= k <= s["km_fim"]]
    if len(pts) >= 2:
        folium.PolyLine(pts, color="#d62728", weight=10, opacity=0.75,
                        tooltip=t["seg_tip"].format(r=s["ranking"], t=s["troco"], e=s["eventos"], o=s["obitos"], i=s["indice"])).add_to(m)
colors = {"local": "#1f77b4", "distrito": "#ff7f0e", "provincia": "#7f7f7f"}
for _, r in ev.iterrows():
    folium.CircleMarker(
        [r["latitude"], r["longitude"]], radius=4 + r["obitos"] ** 0.5 * 1.5, color=colors.get(r["geo_nivel"], "#333"),
        fill=True, fill_opacity=0.6,
        tooltip=t["popup"].format(id=r["id_evento"], date=r["data"].date(), dist=r["distrito"], o=r["obitos"], km=r["km_EN1"], p=r["geo_nivel"]),
    ).add_to(m)
st_folium(m, height=520, use_container_width=True, returned_objects=[])

# ---- ranking
st.subheader(t["rank"])
cols = list(t["seg_cols"].keys())
st.dataframe(seg[cols].rename(columns=t["seg_cols"]).head(15), hide_index=True, use_container_width=True)

# ---- graficos
st.subheader(t["charts"])
g1, g2 = st.columns(2)
bm = ev.groupby("mes_num")["obitos"].sum().reindex(range(1, 13), fill_value=0)
dfm = pd.DataFrame({"m": t["months"], "o": bm.values, "f": ["festiva" if i in (12, 1) else "outro" for i in range(1, 13)]})
fig = px.bar(dfm, x="m", y="o", color="f", color_discrete_map={"festiva": "#d62728", "outro": "#9aa5b1"},
             labels={"m": "", "o": t["k_deaths"]}, title=t["by_month"], category_orders={"m": t["months"]})
fig.update_layout(showlegend=False, height=320, margin=dict(t=40, b=10))
g1.plotly_chart(fig, use_container_width=True)
exact = ev[ev["precisao_data"] == "exacta"]
bw = exact.groupby("dia_semana_calculado")["obitos"].sum().reindex(t["wd"], fill_value=0)
dfw = pd.DataFrame({"d": t["wd_short"], "o": bw.values})
fig2 = px.bar(dfw, x="d", y="o", labels={"d": "", "o": t["k_deaths"]}, title=t["by_wd"], color_discrete_sequence=["#1f77b4"])
fig2.update_layout(height=320, margin=dict(t=40, b=10))
g2.plotly_chart(fig2, use_container_width=True)

# ---- alertas
st.subheader(t["alerts"])
opts = seg.head(10)
pick = st.selectbox(t["pick"], opts.index, format_func=lambda i: f'#{opts.loc[i, "ranking"]} {opts.loc[i, "troco"]} ({opts.loc[i, "distritos"]})')
s = opts.loc[pick]
first_year = int(ev[ev["id_evento"].isin(s["ids"].split("; "))]["ano"].min())
kw = dict(a=int(s["k0"]), b=int(s["k0"] + SEG_KM), d=s["distritos"], e=int(s["eventos"]), o=int(s["obitos"]), y=first_year)
sms = t["sms_tpl"].format(**kw)
a1, a2 = st.columns(2)
a1.markdown(f'**{t["sms"]}**')
a1.code(sms, language=None)
a1.caption(f"{len(sms)} / 160")
a2.markdown(f'**{t["radio"]}**')
a2.info(t["radio_tpl"].format(**kw))

st.markdown(f'**{t["geofence"]}**')
st.caption(t["geofence_help"])
zones = []
for _, z in seg.head(10).iterrows():
    pts = [[round(y, 5), round(x, 5)] for (x, y), k in zip(coords, cum) if z["k0"] <= k <= z["km_fim"]][::5]
    zones.append({"ranking": int(z["ranking"]), "troco": z["troco"], "distritos": z["distritos"], "acidentes": int(z["eventos"]),
                  "obitos": int(z["obitos"]), "indice": float(z["indice"]), "raio_alerta_m": 1500, "pontos_lat_lon": pts})
st.download_button(t["download"], json.dumps({"versao": 1, "estrada": "EN1", "zonas": zones}, ensure_ascii=False, indent=1),
                   file_name="zonas_alerta_en1.json", mime="application/json")

# ---- perigos reportados pelos motoristas (camada dinâmica)
st.subheader(t["haz"])
rep_all = load_reports()
REF = rep_all["data_hora"].max().ceil("h")
st.warning(t["haz_sim"].format(ref=REF.strftime("%d/%m/%Y %H:%M")))
h1, h2 = st.columns([2, 1])
per = h1.radio(t["haz_period"], [0, 1, 2], index=2, format_func=lambda i: t["periods"][i], horizontal=True)
show_exp = h2.checkbox(t["haz_expired"], value=False)
rep = rep_all[rep_all["data_hora"] >= REF - pd.Timedelta(days=[1, 7, 30][per])]
hz = group_hazards(rep, REF, seg.head(10))
if hz.empty:
    st.info(t["haz_none"])
else:
    active = hz[hz["estado"] != "expirado"]
    m1, m2, m3, m4 = st.columns(4)
    m1.metric(t["k_active"], len(active))
    m2.metric(t["k_conf"], int((active["estado"] == "confirmado").sum()))
    m3.metric(t["k_reports"], len(rep))
    m4.metric(t["k_high"], int((active["prio"] == "alta").sum()))

    hm = folium.Map(location=[-24.6, 33.6], zoom_start=7, tiles="OpenStreetMap")
    folium.PolyLine([(y, x) for x, y in coords], color="#555", weight=3, tooltip="EN1").add_to(hm)
    for _, s in seg.head(10).iterrows():
        pts = [(y, x) for (x, y), k in zip(coords, cum) if s["k0"] <= k <= s["km_fim"]]
        if len(pts) >= 2:
            folium.PolyLine(pts, color="#d62728", weight=8, opacity=0.35, tooltip=s["troco"]).add_to(hm)
    cor = {"confirmado": "#ea580c", "1_relato": "#eab308", "por_confirmar": "#9ca3af", "expirado": "#9ca3af"}
    shown = hz if show_exp else active
    for _, h in shown.iterrows():
        lat, lon = point_at_km(h["km"], coords, cum)
        tp = TIPOS_H[h["tipo"]]
        folium.CircleMarker([lat, lon], radius=7 + 2 * min(h["n"], 4), color=cor[h["estado"]], fill=True, fill_opacity=0.85,
                            tooltip=f'{tp["ic"]} {tp[lang]} · km {h["km"]} · {t["estado"][h["estado"]]} · {h["n"]}× · '
                                    f'{t["prio"][h["prio"]]}').add_to(hm)
    st.caption(t["haz_map_help"])
    st_folium(hm, height=420, use_container_width=True, returned_objects=[], key="mapa_perigos")

    tab = shown.assign(
        prio=lambda d: d["prio"].map(t["prio"]),
        perigo=lambda d: d["tipo"].map(lambda k: f'{TIPOS_H[k]["ic"]} {TIPOS_H[k][lang]}'),
        estado=lambda d: d["estado"].map(t["estado"]),
        ultimo=lambda d: d["ultimo"].map(lambda x: t["ago"](int((REF - x).total_seconds() // 60))),
        acao=lambda d: d["tipo"].map(lambda k: TIPOS_H[k]["acao_" + lang]),
        resp=lambda d: d["tipo"].map(lambda k: TIPOS_H[k]["resp"]),
    )
    cols_h = list(t["haz_cols"].keys())
    st.dataframe(tab[cols_h].rename(columns=t["haz_cols"]), hide_index=True, use_container_width=True)
    st.caption(t["haz_how"])

# ---- dados
with st.expander(t["data"]):
    st.markdown(t["limits"].format(low=int((ev["geo_nivel"] != "local").sum()), n=len(ev)))
