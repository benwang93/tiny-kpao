# Tiny KPAO

A small 3D diorama of Palo Alto Airport (KPAO) and the bay shore, with live aircraft from the [adsb.lol](https://adsb.lol) feed. Everything is in `index.html`: three.js loads from jsDelivr, and the terrain is built into the page.

If the live feed can't be reached, the page switches to clearly labelled demo traffic.

Data: aircraft from adsb.lol (ODbL). Terrain from AWS Terrain Tiles (USGS 3DEP and other sources). The airport layout and the city buildings are a stylized sketch, not survey data.

## Live data relay

adsb.lol, adsb.fi and airplanes.live don't let other websites read their data from a browser (no CORS header), so the page needs a small relay. `relay/worker.js` is a Cloudflare Worker that fetches the aircraft around KPAO and adds that header. It only serves this one area.

1. In the Cloudflare dashboard, go to Workers & Pages → Create → Worker. Name it (for example `tiny-kpao`) and deploy.
2. Edit the code, replace it with `relay/worker.js`, and deploy again.
3. Copy the Worker's URL (like `https://tiny-kpao.<you>.workers.dev`) into `const RELAY=''` in `index.html`.
