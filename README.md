# Tiny KPAO

A small 3D diorama of Palo Alto Airport (KPAO) and the bay shore, with live aircraft from the [adsb.lol](https://adsb.lol) feed. Everything is in `index.html`: three.js loads from jsDelivr, and the terrain is built into the page.

If the live feed can't be reached, the page switches to clearly labelled demo traffic.

Data: aircraft from adsb.lol (ODbL). Terrain from AWS Terrain Tiles (USGS 3DEP and other sources). The airport layout and the city buildings are a stylized sketch, not survey data.

## Live data relay

adsb.lol, adsb.fi and airplanes.live don't let other websites read their data from a browser (no CORS header), so the page needs a small relay. `relay/worker.js` is a Cloudflare Worker that fetches the aircraft around KPAO and adds that header. It only serves this one area.

1. In the Cloudflare dashboard, go to Workers & Pages → Create → Worker. Name it (for example `tiny-kpao`) and deploy.
2. Edit the code, replace it with `relay/worker.js`, and deploy again.
3. Copy the Worker's URL (like `https://tiny-kpao.<you>.workers.dev`) into `const RELAY=''` in `index.html`.

### PythonAnywhere relay (alternative)

`relay/pythonanywhere_app.py` does the same job as a small Flask app. It fetches from the feeds at most every 2.5 seconds and shares that result with every viewer. If the feeds hiccup, it keeps serving the last good data for up to a minute.

1. On PythonAnywhere, open the Web tab → Add a new web app → Flask → the latest Python. Accept the default path, e.g. `/home/<you>/mysite/flask_app.py`.
2. Replace the contents of that `flask_app.py` with `relay/pythonanywhere_app.py`, then click Reload on the Web tab.
3. Check `https://<you>.pythonanywhere.com/` shows aircraft JSON, then put that URL in `const RELAY=''` in `index.html`.
