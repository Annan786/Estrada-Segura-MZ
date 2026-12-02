# Estrada Segura MZ (Safe Road MZ)

**Data-driven crash-hotspot alerts for Mozambique's National Road 1 (EN1).**
Submission to the 2027 WFEO Hackathon on Sustainable Transport Engineering, Challenge 3: *Smart, Digital and Data-Driven Transport*.

> 🇵🇹 *Sistema de baixo custo que identifica os pontos negros de acidentes na EN1 e avisa motoristas e autoridades, mesmo sem internet.*

## Live demo

- **Dashboard for authorities:** https://estrada-segura-mz.streamlit.app
- **Offline alert app for travellers** (open on a phone, then "Add to Home screen"; tap *Simulate trip* for a demo): https://annan786.github.io/Estrada-Segura-MZ/app_offline/

## The problem

The EN1 is Mozambique's main road, about 2,500 km from Maputo to Pemba. No official statistic of crashes by road or by kilometre is published, and no crash in our catalogue has coordinates. Without a location, authorities cannot tell where to place cameras, speed control or low-cost engineering fixes.

We rebuilt the missing evidence from public sources: **40 documented crashes on the EN1 between 2020 and 2026, with 302 deaths**. This is a verifiable lower bound, not the true toll.

## What we built

| Component | Folder | What it does |
|---|---|---|
| Crash database | [`dados/`](dados) | Catalogue of EN1 crashes and national road-safety statistics, each value with its source |
| Geo-referencing pipeline | [`codigo/`](codigo) | Downloads the EN1 alignment from OpenStreetMap, places each crash on it (km and coordinates) and computes a risk index for every 10 km segment |
| Processed data | [`processado/`](processado) | Geo-referenced crashes, 10 km segment ranking, EN1 alignment (GeoJSON) |
| Dashboard for authorities | [`app/`](app) | Streamlit web app: risk map, segment ranking, time patterns, adjustable index weights, SMS and community-radio alert texts (PT/EN), and a live-hazards view of driver reports with priority, recommended action and responsible institution (simulated reports in this prototype) |
| Offline alert app for travellers | [`app_offline/`](app_offline) | Progressive web app: GPS-based voice and vibration alerts 5 km before and inside each hotspot. Works with no network; location never leaves the phone |
| Live road hazards (same app) | [`app_offline/`](app_offline) | One-tap driver reports (pothole, broken-down vehicle, animal, flooding, crash) and automatic pothole detection from the phone's accelerometer. Alerts 3 km ahead; sensor detections need 2 vehicles to confirm; reports expire (1 h to 30 days by type). Sharing between phones is simulated in this prototype |

### Why not real-time satellite imagery?

We considered AI on satellite images to spot potholes and obstacles. Free imagery (Sentinel-2) revisits every 5 days at 10 m per pixel, while a pothole is under 1 m and a broken-down truck stays only hours; clouds block optical images in the rainy season. Vehicles already on the road are faster and more precise sensors. Satellite radar (Sentinel-1, sees through clouds) is planned as a later layer for **flooded or cut road sections**, updated every few days rather than in real time.

## Key findings

- **The two most dangerous 10 km segments of the whole EN1 are in Manhiça district**, less than 100 km from Maputo: km 90–100 (10 crashes, 83 deaths) and km 50–60 (3 crashes, 56 deaths).
- **Head-on collisions** caused 205 of the 302 deaths (68%). Most of the EN1 is a two-lane road without a central barrier.
- **82% of deaths** in crashes with an exact date happened **between Friday and Monday**; Saturday alone accounts for 98 deaths.
- 9 of the 10 crashes that killed 10 or more people involved a public passenger vehicle.

## Run it

```bash
pip install -r requirements.txt
streamlit run app/app.py                         # dashboard  → http://localhost:8501
python -m http.server 8502 --directory app_offline   # offline app → http://localhost:8502
```

To rebuild the processed data, see [`codigo/LEIA_ME.txt`](codigo/LEIA_ME.txt).

## Limitations

- The catalogue relies on press reports and official statements; rural crashes are likely under-reported.
- 27 of the 40 crashes could only be located at the district seat, so their position within the district is approximate.
- Risk-index weights (deaths + 0.1 × injuries + 2 × crashes) are provisional and can be adjusted in the dashboard.
- The system recommends; intervention decisions belong to the authorities (INATRO, PRM, ANE).

## Data sources

Crash catalogue compiled by the team from public sources listed in the `Fontes` sheets of each Excel file (INE, PRM, INATRO, ANE, Ministry of Transport, WHO, AIM, Rádio Moçambique, O País, Lusa and others). Road alignment and place names © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors (ODbL).
