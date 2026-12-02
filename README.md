# be-commute

Batch commute times from many origins to a few destinations — public transport, bike and car — for comparing places to live in Belgium.

```
python3 commute.py example_places.csv --dest "Grand-Place=50.8467,4.3525" --date 2026-12-08 --time 08:00 > out.csv
```

- `places.csv`: `name,region[,lat,lon]` — empty lat/lon are geocoded.
- Public transport: best and median door-to-door minutes over itineraries leaving within one hour of `--time`, plus the lines used.
- Bike: direct cycling time. Car: free-flow (no traffic) — expect more at rush hour.
- Requests are spaced 2 s apart. Keep runs small (Transitous asks for < 720 route requests per day).

## Data and attribution
- Routing: [Transitous](https://transitous.org) — data sources: <https://transitous.org/sources/>. Please consider [donating](https://transitous.org/donate/).
- Car routing: [OSRM](https://project-osrm.org) demo server.
- Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL.

Times are estimates from published timetables; check important trips in the operators' own planners.

## Licence
MIT — see `LICENSE`.
