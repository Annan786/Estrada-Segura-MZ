import sys, json, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
route = json.load(open(sys.argv[1]))['coords']; ev = pd.read_csv(sys.argv[2]); tr = pd.read_csv(sys.argv[3])
fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 8), gridspec_kw={'width_ratios':[1,1.3]})
x, y = zip(*route); a1.plot(x, y, color='#888', lw=1.5)
c = ev.geo_nivel.map({'local':'#1f77b4','distrito':'#ff7f0e','provincia':'#7f7f7f'})
a1.scatter(ev.longitude, ev.latitude, s=10+ev.obitos*6, c=c, alpha=.6, edgecolor='k', lw=.4)
a1.set_aspect('equal'); a1.set_title('EN1 (OSM) e 40 acidentes georreferenciados'); a1.grid(alpha=.3)
t = tr[tr.eventos>0].sort_values('km_inicio')
a2.bar(t.km_inicio, t.obitos, width=9, color='#d62728', alpha=.8); a2.set_xlabel('km da EN1 (0 = Maputo)'); a2.set_ylabel('Obitos documentados no troco de 10 km')
for _, r in t[t.obitos>=15].iterrows(): a2.annotate(f"{r.distritos}\n{r.troco}", (r.km_inicio, r.obitos), fontsize=8, ha='center', va='bottom')
a2.set_title('Obitos por troco de 10 km'); a2.grid(alpha=.3, axis='y')
plt.tight_layout(); plt.savefig(sys.argv[4], dpi=90)
