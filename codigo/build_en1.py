import json, sys, math, networkx as nx
from shapely.geometry import LineString
d = json.load(open(sys.argv[1])); out = sys.argv[2]
def hav(a, b):
    R=6371.0; la1,lo1,la2,lo2=map(math.radians,(a[1],a[0],b[1],b[0]))
    h=math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 2*R*math.asin(math.sqrt(h))
G = nx.Graph()
for w in d["elements"]:
    if w["tags"].get("highway") not in ("trunk","trunk_link"): continue
    pts = [(round(p["lon"],7), round(p["lat"],7)) for p in w["geometry"]]
    for a,b in zip(pts, pts[1:]): G.add_edge(a,b,w=hav(a,b))
comps = sorted(nx.connected_components(G), key=len, reverse=True)
print("nodes", G.number_of_nodes(), "components", len(comps), "sizes", [len(c) for c in comps[:8]])
# bridge gaps: connect components by nearest endpoints if < 2 km (iterate)
deg1 = lambda c: list(c)
bridged = 0
while True:
    comps = sorted(nx.connected_components(G), key=len, reverse=True)
    if len(comps)==1: break
    main = comps[0]; best=None
    me = deg1(main)
    for c in comps[1:]:
        for a in deg1(c):
            for b in me:
                dd = hav(a,b)
                if best is None or dd<best[0]: best=(dd,a,b,c)
    if best[0] > 80: print("stop; nearest gap km", round(best[0],2)); break
    G.add_edge(best[1],best[2],w=best[0]); bridged+=1; print("  bridge km", round(best[0],2), best[1], best[2]) if best[0]>1 else None
print("bridged gaps", bridged)
main = max(nx.connected_components(G), key=len); H = G.subgraph(main)
south = min(H.nodes, key=lambda n: n[1]); north = max(H.nodes, key=lambda n: n[1])
path = nx.shortest_path(H, south, north, weight="w")
L = sum(hav(a,b) for a,b in zip(path,path[1:]))
print("south", south, "north", north, "route km", round(L,1), "points", len(path))
lost = [c for c in nx.connected_components(G) if c is not main]
print("components left out:", len(lost), "nodes", sum(len(c) for c in lost))
json.dump({"coords": path, "length_km": L}, open(out,"w"))
