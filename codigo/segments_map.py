import sys, json, warnings, pandas as pd, folium
from shapely.geometry import LineString
from pyproj import Transformer
warnings.filterwarnings('ignore')
xlsx, route_f, geo_csv, outdir = sys.argv[1:5]
ev = pd.read_excel(xlsx, sheet_name='01_EVENTOS_EN1')
geo = pd.read_csv(geo_csv)
df = ev.merge(geo[['id_evento','geo_nivel','geo_consulta','geo_resultado','dist_a_EN1_km','km_EN1','latitude','longitude']], on='id_evento', suffixes=('_orig',''))
df = df.drop(columns=[c for c in df.columns if c.endswith('_orig')] + ['km'], errors='ignore')
df['precisao_localizacao'] = df.geo_nivel.map({'local':'aproximada (localidade)','distrito':'baixa (sede do distrito)','provincia':'muito baixa (provincia)'})
df.loc[df.dist_a_EN1_km > 15, 'precisao_localizacao'] = 'muito baixa (local a mais de 15 km da EN1)'
df['mes_num'] = pd.to_datetime(df.data).dt.month
df['epoca_festiva'] = df.mes_num.isin([12,1]).map({True:'sim', False:'nao'})
df['feridos_total_num'] = pd.to_numeric(df.feridos_total, errors='coerce').fillna(0)
L = json.load(open(route_f))['length_km']
seg = 10
df['troco_inicio_km'] = (df.km_EN1 // seg * seg).astype(int)
rows = []
for k in range(0, int(L)+1, seg):
    s = df[df.troco_inicio_km == k]
    rows.append({'troco': f'km {k}-{k+seg}', 'km_inicio': k, 'km_fim': min(k+seg, round(L,1)), 'eventos': len(s), 'obitos': int(s.obitos.sum()),
                 'feridos': int(s.feridos_total_num.sum()), 'eventos_epoca_festiva': int((s.epoca_festiva=='sim').sum()),
                 'distritos': '; '.join(sorted(set(s.distrito.dropna()))), 'ids_eventos': '; '.join(s.id_evento),
                 'eventos_com_precisao_baixa': int((s.geo_nivel != 'local').sum())})
tr = pd.DataFrame(rows)
# Indice de risco: obitos + 0.1*feridos + 2*eventos (pondera gravidade e recorrencia); normalizado 0-100
tr['indice_risco_bruto'] = tr.obitos + 0.1*tr.feridos + 2*tr.eventos
mx = tr.indice_risco_bruto.max()
tr['indice_risco_0_100'] = (100*tr.indice_risco_bruto/mx).round(1)
tr['ranking'] = tr.indice_risco_bruto.rank(ascending=False, method='min').astype(int)
tr.loc[tr.eventos == 0, 'ranking'] = None
top = tr[tr.eventos > 0].sort_values('ranking')
print('route km', round(L,1), '| segments', len(tr), '| with events', (tr.eventos>0).sum())
print(top[['ranking','troco','eventos','obitos','feridos','eventos_epoca_festiva','indice_risco_0_100','distritos','eventos_com_precisao_baixa']].head(12).to_string(index=False))
df_out = df.drop(columns=['mes_num','feridos_total_num'])
df_out.to_csv(f'{outdir}/eventos_en1_georreferenciados.csv', index=False, encoding='utf-8-sig')
tr.to_csv(f'{outdir}/trocos_en1_10km.csv', index=False, encoding='utf-8-sig')
with pd.ExcelWriter(f'{outdir}/EN1_georreferenciada_e_trocos.xlsx') as w:
    pd.DataFrame({'nota':[
        'Gerado a partir de Base_Dados_Sinistralidade_EN1_Mocambique_2020_2026.xlsx (folha 01_EVENTOS_EN1).',
        f'Tracado da EN1: OpenStreetMap (ref N1), {round(L,1)} km de Maputo (km 0) a Pemba. Um troco de cerca de 77 km entre Nampula e Namialo foi ligado em linha recta por falta de dados no OSM.',
        'Localizacao: nome do local pesquisado no OpenStreetMap (Nominatim) e projectado sobre a EN1. Quando o local nao foi encontrado, usou-se a sede do distrito.',
        'ATENCAO: 27 dos 40 eventos tem precisao baixa (sede do distrito ou provincia). Os eventos sem local na Manhica ficam todos no km da vila da Manhica.',
        'Indice de risco bruto = obitos + 0,1 x feridos + 2 x eventos. Normalizado de 0 a 100 (100 = troco mais critico). Pesos provisorios, a justificar no relatorio tecnico.',
        'Coordenadas sao APROXIMADAS e nao substituem o registo oficial (PRM/ANE).']}).to_excel(w, sheet_name='LEIA_ME', index=False)
    top.to_excel(w, sheet_name='Ranking_trocos', index=False)
    df_out.to_excel(w, sheet_name='Eventos_georreferenciados', index=False)
    tr.to_excel(w, sheet_name='Todos_trocos_10km', index=False)
# map
route = json.load(open(route_f))['coords']
ls = LineString(route).simplify(0.0005)
m = folium.Map(location=[-20.5, 35.0], zoom_start=6, tiles='OpenStreetMap')
folium.PolyLine([(y, x) for x, y in ls.coords], color='#555', weight=3, tooltip='EN1').add_to(m)
tf = Transformer.from_crs(4326, 32736, always_xy=True); inv = Transformer.from_crs(32736, 4326, always_xy=True)
line_m = LineString([tf.transform(*p) for p in route])
for _, t in top.head(10).iterrows():
    a = line_m.interpolate(t.km_inicio*1000); b = line_m.interpolate(min(t.km_fim, L)*1000)
    from shapely.ops import substring
    sub = substring(line_m, t.km_inicio*1000, min(t.km_fim, L)*1000)
    folium.PolyLine([(inv.transform(x, y)[1], inv.transform(x, y)[0]) for x, y in sub.coords], color='#d62728', weight=9, opacity=0.7,
                    tooltip=f"#{int(t.ranking)} {t.troco}: {t.eventos} eventos, {t.obitos} obitos (indice {t.indice_risco_0_100})").add_to(m)
col = {'local':'#1f77b4','distrito':'#ff7f0e','provincia':'#7f7f7f'}
for _, r in df.iterrows():
    folium.CircleMarker([r.latitude, r.longitude], radius=4 + r.obitos**0.5*1.5, color=col[r.geo_nivel], fill=True, fill_opacity=0.6,
        tooltip=f"{r.id_evento} | {r.data} | {r.distrito} | {r.obitos} obitos | km {r.km_EN1} | precisao: {r.geo_nivel}").add_to(m)
legend = '''<div style="position:fixed;bottom:20px;left:20px;z-index:9999;background:white;padding:8px 10px;border:1px solid #999;font:12px sans-serif">
<b>Estrada Segura MZ - verificacao</b><br>
<span style="color:#d62728">&#9644;</span> 10 trocos de 10 km mais criticos<br>
<span style="color:#1f77b4">&#9679;</span> acidente localizado pela localidade<br>
<span style="color:#ff7f0e">&#9679;</span> acidente na sede do distrito (aprox.)<br>
<span style="color:#7f7f7f">&#9679;</span> so provincia (muito aprox.)<br>Tamanho = numero de obitos</div>'''
m.get_root().html.add_child(folium.Element(legend))
m.save(f'{outdir}/mapa_verificacao_EN1.html')
print('saved')
