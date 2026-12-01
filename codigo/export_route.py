import sys, json
from shapely.geometry import LineString, mapping
r = json.load(open(sys.argv[1]))
ls = LineString(r["coords"]).simplify(0.0003)
json.dump({"type":"FeatureCollection","features":[{"type":"Feature","properties":{"nome":"EN1","fonte":"OpenStreetMap (ref N1)","comprimento_km":round(r["length_km"],1)},"geometry":mapping(ls)}]}, open(sys.argv[2],"w"))
print("points", len(ls.coords))
