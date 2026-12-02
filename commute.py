#!/usr/bin/env python3
"""Commute times from many origins to a few destinations, for Belgium (or anywhere Transitous covers).

Public transport + bike: Transitous (https://transitous.org, data: https://transitous.org/sources/).
Car: OSRM demo server (OpenStreetMap, free-flow — no traffic).
Map data © OpenStreetMap contributors.

Usage:
  python3 commute.py places.csv --dest "Name=lat,lon" [--dest ...] --date 2026-12-08 --time 08:00 > out.csv
places.csv columns: name,region[,lat,lon] — without lat/lon the name is geocoded.
"""
import argparse, csv, json, statistics, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

UA = "be-commute/0.1 (+https://github.com/koecke55/be-commute)"
TRANSITOUS = "https://api.transitous.org/api/v1"
OSRM = "https://router.project-osrm.org/route/v1/driving"
PAUSE = 2.0  # seconds between requests — keep load light


def get(url, params=None):
    if params:
        url += "?" + urllib.parse.urlencode(params, doseq=True)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                time.sleep(PAUSE)
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            print(f"  retry {attempt + 1}: {e}", file=sys.stderr)
            time.sleep(10 * (attempt + 1))
    return None


def geocode(name):
    res = get(f"{TRANSITOUS}/geocode", {"text": f"{name}, Belgium", "language": "fr"}) or []
    best = next((x for x in res if x.get("type") == "PLACE"), res[0] if res else None)
    return (best["lat"], best["lon"]) if best else (None, None)


def transit(o, d, when_utc):
    """Best and median door-to-door minutes over itineraries departing within 1 h, plus bike."""
    r = get(f"{TRANSITOUS}/plan", {"fromPlace": f"{o[0]},{o[1]}", "toPlace": f"{d[0]},{d[1]}",
                                   "time": when_utc, "directModes": "BIKE", "maxDirectTime": 7200, "numItineraries": 5})
    if not r:
        return None, None, None, None
    end = (datetime.fromisoformat(when_utc.replace("Z", "+00:00")) + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    its = [i for i in r.get("itineraries", []) if i["startTime"][:19] + "Z" <= end]
    mins = sorted(i["duration"] / 60 for i in its) or [None]
    best = next((i for i in its if i["duration"] / 60 == mins[0]), None)
    route = " > ".join(l.get("routeShortName") or l["mode"] for l in best["legs"] if l["mode"] != "WALK") if best else ""
    bike = next((i["duration"] / 60 for i in r.get("direct", []) if i["legs"][0]["mode"] == "BIKE"), None)
    return mins[0], (statistics.median(mins) if mins[0] is not None else None), route, bike


def car(o, d):
    r = get(f"{OSRM}/{o[1]},{o[0]};{d[1]},{d[0]}", {"overview": "false"})
    return r["routes"][0]["duration"] / 60 if r and r.get("routes") else None


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("places")
    p.add_argument("--dest", action="append", required=True, help='"Name=lat,lon"')
    p.add_argument("--date", required=True, help="a normal weekday, YYYY-MM-DD")
    p.add_argument("--time", default="08:00", help="local departure time (Europe/Brussels)")
    a = p.parse_args()

    dests = [(n, tuple(map(float, c.split(",")))) for n, c in (x.split("=") for x in a.dest)]
    when = datetime.fromisoformat(f"{a.date}T{a.time}").replace(tzinfo=ZoneInfo("Europe/Brussels"))
    when_utc = when.astimezone(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%M:%SZ")

    w = csv.writer(sys.stdout)
    cols = ["name", "region", "lat", "lon"]
    for n, _ in dests:
        cols += [f"{n}_pt_best", f"{n}_pt_median", f"{n}_pt_route", f"{n}_bike", f"{n}_car_freeflow"]
    w.writerow(cols)
    for row in csv.DictReader(open(a.places, encoding="utf-8")):
        o = (float(row["lat"]), float(row["lon"])) if row.get("lat") else geocode(row["name"])
        print(f"{row['name']}: {o}", file=sys.stderr)
        out = [row["name"], row.get("region", ""), *o]
        for _, d in dests:
            if o[0] is None:
                out += [""] * 5
                continue
            best, med, route, bike = transit(o, d, when_utc)
            out += [best and round(best), med and round(med), route, bike and round(bike), (c := car(o, d)) and round(c)]
        w.writerow(out)
        sys.stdout.flush()


if __name__ == "__main__":
    main()
