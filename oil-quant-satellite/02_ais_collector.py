"""Module 2 · AIS tanker collector (asynchronous, runs 24/7).

  * Norway: the Norwegian Coastal Administration's open raw AIS stream over TCP (socket + pyais). Host 153.44.253.27;
    ports tried in order from AIS_NO_PORTS (default 4712, then 5631, the one Kystverket documents).
  * Finland: Fintraffic Digitraffic marine MQTT (paho-mqtt over websockets, meri.digitraffic.fi:443, topics
    vessels-v2/+/location and vessels-v2/+/metadata). Override the host with AIS_FI_HOST.

Only tankers (AIS ship type 80-89). Every change of draught is saved with the previous draught, position, speed and the
nearest oil terminal within TERMINAL_KM; tanker positions near a terminal are saved at most every 30 minutes per ship.
A rising draught at a loading terminal = a cargo leaving. 04_train_model.py turns this into north_sea_draught_delta.

Run alone: python 02_ais_collector.py [seconds]. Not investment advice."""
import asyncio
from datetime import timedelta
import json
import math
import os
import sys
import time

from oq_common import DATA, connect, journal, log, now_utc, update_state

L = log("02_ais_collector")
NO_HOST = os.environ.get("AIS_NO_HOST", "153.44.253.27")
NO_PORTS = [int(p) for p in os.environ.get("AIS_NO_PORTS", "4712,5631").split(",") if p.strip()]
FI_HOST = os.environ.get("AIS_FI_HOST", "meri.digitraffic.fi")
TERMINAL_KM = 10.0
TERMINALS = {  # crude and product terminals in reach of the two feeds (lat, lon)
    "Mongstad": (60.81, 5.03), "Sture": (60.62, 4.85), "Kollsnes": (60.55, 4.84), "Karsto": (59.27, 5.52),
    "Slagentangen": (59.33, 10.53), "Rafnes": (59.09, 9.60), "Melkoya": (70.69, 23.60), "Statfjord-Gullfaks": (61.20, 2.20),
    "Porvoo-Skoldvik": (60.30, 25.55), "Naantali": (60.45, 22.03), "Hamina-Kotka": (60.50, 27.05),
    "Primorsk": (60.35, 28.65), "Ust-Luga": (59.68, 28.40),
}


def is_tanker(t):
    return t is not None and 80 <= int(t) <= 89


def km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def nearest_terminal(lat, lon):
    if lat is None or lon is None or abs(lat) > 90 or abs(lon) > 180:
        return None
    name, d = min(((n, km((lat, lon), p)) for n, p in TERMINALS.items()), key=lambda x: x[1])
    return name if d <= TERMINAL_KM else None


class Fleet:
    """Last known state per ship, and the rows waiting to be written."""

    def __init__(self):
        self.ships, self.rows, self.count = {}, [], {"no": 0, "fi": 0, "events": 0}
        self.last_pos_row = {}
        self.notes = []

    def static(self, src, mmsi, ship_type=None, draught=None, name=None, dest=None):
        s = self.ships.setdefault(mmsi, {})
        s["src"] = src
        if name:
            s["name"] = str(name).strip()[:24]
        if dest:
            s["dest"] = str(dest).strip()[:20]
        if ship_type is not None:
            s["type"] = int(ship_type)
        if draught is None or not is_tanker(s.get("type")) or draught <= 0:
            return
        prev = s.get("draught")
        s["draught"] = float(draught)
        if prev is not None and abs(prev - draught) >= 0.1:
            self.count["events"] += 1
            self.rows.append((src, now_utc().replace(tzinfo=None), mmsi, s["type"], s.get("lat"), s.get("lon"), s.get("sog"),
                              float(draught), float(prev), nearest_terminal(s.get("lat"), s.get("lon"))))
            term = self.rows[-1][-1]
            if term:
                d = draught - prev
                self.notes.append(f"Tanker {mmsi} at {term}: draught {prev:.1f} → {draught:.1f} m ({'loading, cargo leaving' if d > 0 else 'unloading'}).")

    def position(self, src, mmsi, lat, lon, sog, cog=None, hdg=None):
        s = self.ships.setdefault(mmsi, {})
        crs = hdg if isinstance(hdg, (int, float)) and 0 <= hdg < 360 else cog if isinstance(cog, (int, float)) and 0 <= cog < 360 else None
        s.update(lat=lat, lon=lon, sog=sog, seen=time.time(), src=src, crs=crs)
        if not is_tanker(s.get("type")):
            return
        term = nearest_terminal(lat, lon)
        if term and time.time() - self.last_pos_row.get(mmsi, 0) > 1800:
            self.last_pos_row[mmsi] = time.time()
            self.rows.append((src, now_utc().replace(tzinfo=None), mmsi, s["type"], lat, lon, sog, s.get("draught"), None, term))


# ------------------------------------------------------------------ Norway: BarentsWatch live API (needs Pau's own free API client)
BW_ID, BW_SECRET = os.environ.get("BW_CLIENT_ID", ""), os.environ.get("BW_CLIENT_SECRET", "")
BW_TOKEN_URL = "https://id.barentswatch.no/connect/token"
BW_LATEST = "https://live.ais.barentswatch.no/v1/latest/combined"


def _bw_token():
    import requests
    r = requests.post(BW_TOKEN_URL, data={"client_id": BW_ID, "client_secret": BW_SECRET, "scope": "ais", "grant_type": "client_credentials"},
                      timeout=30)
    if r.status_code >= 400:   # e.g. {"error":"invalid_scope"} or invalid_client: say which
        raise RuntimeError(f"token HTTP {r.status_code} {r.text[:120]}")
    j = r.json()
    return j["access_token"], time.time() + int(j.get("expires_in", 3600)) - 120


def _bw_latest(token, since):
    import requests
    r = requests.get(BW_LATEST, params={"modelType": "Full", "modelFormat": "Json", "since": since},
                     headers={"Authorization": f"Bearer {token}"}, timeout=90)
    if r.status_code == 401:
        raise PermissionError("token refused")
    r.raise_for_status()
    return r.json()


def _bw_apply(fleet, rows):
    n = 0
    for v in rows or []:
        mmsi = v.get("mmsi")
        if not mmsi:
            continue
        n += 1
        d = v.get("draught")
        if d is not None and d > 30:   # decimetres in some records
            d = d / 10
        fleet.static("no", int(mmsi), v.get("shipType"), d, v.get("name"), v.get("destination"))
        if v.get("latitude") is not None and v.get("longitude") is not None:
            fleet.position("no", int(mmsi), float(v["latitude"]), float(v["longitude"]), v.get("speedOverGround"),
                           v.get("courseOverGround"), v.get("trueHeading"))
    fleet.count["no"] += n
    return n


async def barentswatch(fleet, stop, every=60):
    """Latest position + static data (Full model, with draught) for every ship in Norwegian waters, every minute (the terminal map asks for it every 15 s)."""
    token, exp, since = None, 0, (now_utc() - timedelta(hours=6)).strftime("%Y-%m-%dT%H:%M:%SZ")
    while not stop.is_set():
        try:
            if not token or time.time() > exp:
                token, exp = await asyncio.to_thread(_bw_token)
            t0 = now_utc()
            n = _bw_apply(fleet, await asyncio.to_thread(_bw_latest, token, since))
            since = (t0 - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
            update_state(ais={"no_connected": True, "no_via": "BarentsWatch API", "no_error": None, "no_last": n})
        except PermissionError:
            token = None
        except Exception as e:
            msg = str(e).replace(BW_SECRET, "***") if BW_SECRET else str(e)
            update_state(ais={"no_connected": False, "no_via": "BarentsWatch API", "no_error": f"BarentsWatch: {type(e).__name__} {msg}"[:160],
                              "no_tried": now_utc().isoformat(timespec="seconds")})
        try:
            await asyncio.wait_for(stop.wait(), timeout=every)
        except asyncio.TimeoutError:
            pass


# ------------------------------------------------------------------ Norway: TCP + pyais
def _decode_no(fleet, parts):
    from pyais import decode
    try:
        m = decode(*parts).asdict()
    except Exception:
        return
    mmsi, t = m.get("mmsi"), m.get("msg_type")
    if not mmsi:
        return
    if t == 5:
        fleet.static("no", mmsi, m.get("ship_type"), m.get("draught"), m.get("shipname"), m.get("destination"))
    elif t == 24 and m.get("ship_type") is not None:
        fleet.static("no", mmsi, m.get("ship_type"))
    elif t in (1, 2, 3, 18, 19):
        fleet.position("no", mmsi, m.get("lat"), m.get("lon"), m.get("speed"), m.get("course"), m.get("heading"))


async def norway(fleet, stop):
    frag = {}
    while not stop.is_set():
        for port in NO_PORTS:
            try:
                reader, writer = await asyncio.wait_for(asyncio.open_connection(NO_HOST, port), 15)
            except Exception as e:
                L.info("Norway %s:%s: %s", NO_HOST, port, e)
                update_state(ais={"no_error": f"{port}: {type(e).__name__} {e}"[:120], "no_tried": now_utc().isoformat(timespec="seconds")})
                continue
            L.info("Norway stream connected on port %s", port)
            update_state(ais={"no_port": port, "no_connected": True, "no_error": None})
            try:
                while not stop.is_set():
                    line = await asyncio.wait_for(reader.readline(), 120)
                    if not line:
                        break
                    s = line.decode("ascii", "ignore").strip()
                    i = s.find("!")                      # drop the tag block (\s:...,c:...*hh\) if present
                    if i < 0:
                        continue
                    s = s[i:]
                    f = s.split(",")
                    if len(f) < 7 or not f[0].endswith("VDM"):
                        continue
                    fleet.count["no"] += 1
                    n, k, seq = int(f[1] or 1), int(f[2] or 1), f[3]
                    if n == 1:
                        _decode_no(fleet, [s.encode()])
                    else:
                        frag.setdefault(seq, {})[k] = s.encode()
                        if len(frag[seq]) == n:
                            _decode_no(fleet, [frag.pop(seq)[j] for j in range(1, n + 1)])
                        if len(frag) > 500:
                            frag.clear()
            except Exception as e:
                L.info("Norway stream dropped: %s", e)
            finally:
                writer.close()
                update_state(ais={"no_connected": False})
        await asyncio.sleep(30)


# ------------------------------------------------------------------ Finland: Digitraffic MQTT
def finland(fleet, loop, stop):
    import paho.mqtt.client as mqtt
    try:
        cli = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"oil-quant-{os.getpid()}", transport="websockets")
    except AttributeError:  # paho-mqtt 1.x
        cli = mqtt.Client(client_id=f"oil-quant-{os.getpid()}", transport="websockets")
    cli.ws_set_options(path="/mqtt")
    cli.tls_set()

    def on_connect(c, u, flags, rc, props=None):
        L.info("Finland MQTT connected (%s)", rc)
        update_state(ais={"fi_connected": True})
        c.subscribe([("vessels-v2/+/location", 0), ("vessels-v2/+/metadata", 0)])

    def on_disconnect(c, u, *a):
        update_state(ais={"fi_connected": False})

    def on_message(c, u, msg):
        try:
            mmsi = int(msg.topic.split("/")[1])
            d = json.loads(msg.payload)
        except Exception:
            return
        fleet.count["fi"] += 1
        if msg.topic.endswith("/metadata"):
            dr = d.get("draught")
            loop.call_soon_threadsafe(fleet.static, "fi", mmsi, d.get("type"), dr / 10 if dr else None, d.get("name"), d.get("destination"))  # decimetres
        else:
            loop.call_soon_threadsafe(fleet.position, "fi", mmsi, d.get("lat"), d.get("lon"), d.get("sog"), d.get("cog"), d.get("heading"))

    cli.on_connect, cli.on_message, cli.on_disconnect = on_connect, on_message, on_disconnect
    cli.reconnect_delay_set(5, 300)
    try:
        cli.connect_async(FI_HOST, 443, keepalive=60)
        cli.loop_start()
    except Exception as e:
        L.warning("Finland MQTT: %s", e)
    return cli


# ------------------------------------------------------------------ writer
async def flush_loop(fleet, con, stop, every=15):
    while not stop.is_set():
        await asyncio.sleep(every)
        rows, fleet.rows = fleet.rows, []
        notes, fleet.notes = fleet.notes, []
        for n in notes[:5]:
            journal("ais", n)
        if rows:
            cur = con.cursor()
            cur.executemany("insert into ais_tanker values (?,?,?,?,?,?,?,?,?,?)", rows)
            cur.close()
        tankers = sum(1 for s in fleet.ships.values() if is_tanker(s.get("type")))
        now = time.time()
        vs = sorted(((m, s) for m, s in fleet.ships.items() if is_tanker(s.get("type")) and s.get("lat") is not None
                     and now - s.get("seen", 0) < 6 * 3600), key=lambda x: -x[1].get("seen", 0))[:400]
        vessels = [[m, s.get("name"), round(s["lat"], 3), round(s["lon"], 3), s.get("sog"), s.get("draught"), s.get("dest"),
                    nearest_terminal(s["lat"], s["lon"]), s.get("src"), int(now - s.get("seen", now)),
                    None if s.get("crs") is None else round(s["crs"])] for m, s in vs]
        update_state(vessels=vessels)
        try:   # small file the engine serves live to the map ({cmd:'oilVes'}), without waiting for the full state
            tmp = DATA / "vessels.json.tmp"
            tmp.write_text(json.dumps({"at": now_utc().isoformat(timespec="seconds"), "v": vessels}), encoding="utf-8")
            os.replace(tmp, DATA / "vessels.json")
        except Exception as e:
            L.info("vessels.json: %s", e)
        update_state(ais={"msgs_no": fleet.count["no"], "msgs_fi": fleet.count["fi"], "draught_events": fleet.count["events"],
                          "tankers_known": tankers, "last_flush": now_utc().isoformat(timespec="seconds")})


async def main(con, stop=None, seconds=None):
    stop = stop or asyncio.Event()
    fleet = Fleet()
    loop = asyncio.get_running_loop()
    cli = finland(fleet, loop, stop)
    tasks = [asyncio.create_task(barentswatch(fleet, stop) if BW_ID and BW_SECRET else norway(fleet, stop)), asyncio.create_task(flush_loop(fleet, con, stop))]
    try:
        if seconds:
            await asyncio.sleep(seconds)
            stop.set()
        await asyncio.gather(*tasks, return_exceptions=True)
    finally:
        cli.loop_stop()


if __name__ == "__main__":
    secs = float(sys.argv[1]) if len(sys.argv) > 1 else None
    asyncio.run(main(connect(), seconds=secs))
