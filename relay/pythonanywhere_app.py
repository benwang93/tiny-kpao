"""Tiny KPAO relay for PythonAnywhere (Flask).

Fetches aircraft around KPAO from free ADS-B feeds at most once every few
seconds, however many people have the page open, and serves the result with a
CORS header so the GitHub Pages site can read it. If the feeds hiccup, it keeps
serving the last good data for up to a minute.
"""
import json
import threading
import time
import urllib.request

from flask import Flask, Response

UPSTREAMS = [
    "https://api.adsb.lol/v2/point/37.4611/-122.1150/15",
    "https://opendata.adsb.fi/api/v2/lat/37.4611/lon/-122.1150/dist/15",
    "https://api.airplanes.live/v2/point/37.4611/-122.1150/15",
]
FRESH_SECONDS = 2.5   # reuse a response this young for every viewer
STALE_SECONDS = 60    # on upstream failure, keep serving data up to this old
HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, OPTIONS",
    "Cache-Control": "public, max-age=2",
}

app = Flask(__name__)
_lock = threading.Lock()
_cache = {"body": None, "at": 0.0, "source": ""}


def _fetch():
    errors = []
    for url in UPSTREAMS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "tiny-kpao-relay"})
            with urllib.request.urlopen(req, timeout=5) as r:
                body = r.read()
            json.loads(body)  # make sure it's valid JSON
            return body, url.split("/")[2], None
        except Exception as e:  # try the next feed
            errors.append(f"{url.split('/')[2]}: {e}")
    return None, "", "; ".join(errors)


@app.route("/", methods=["GET", "OPTIONS"])
def aircraft():
    if _lock.acquire(timeout=8):
        try:
            age = time.time() - _cache["at"]
            if _cache["body"] is None or age > FRESH_SECONDS:
                body, source, err = _fetch()
                if body is not None:
                    _cache.update(body=body, at=time.time(), source=source)
                elif _cache["body"] is None or age > STALE_SECONDS:
                    return Response(json.dumps({"error": err}), status=502,
                                    mimetype="application/json", headers=HEADERS)
        finally:
            _lock.release()
    if _cache["body"] is None:
        return Response('{"error":"busy"}', status=503, mimetype="application/json", headers=HEADERS)
    h = dict(HEADERS, **{"X-Source": _cache["source"], "X-Age": f"{time.time() - _cache['at']:.1f}"})
    return Response(_cache["body"], mimetype="application/json", headers=h)
