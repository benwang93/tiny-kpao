// Tiny KPAO relay: a Cloudflare Worker that fetches aircraft near KPAO from
// adsb.lol and returns them with a CORS header so the GitHub Pages site can read them.
// It only serves this one fixed area, so it can't be used as a general proxy.
const UPSTREAMS = [
  'https://api.adsb.lol/v2/point/37.4611/-122.1150/15',
  'https://opendata.adsb.fi/api/v2/lat/37.4611/lon/-122.1150/dist/15',
  'https://api.airplanes.live/v2/point/37.4611/-122.1150/15',
];
const CORS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'GET, OPTIONS',
  'Content-Type': 'application/json',
  'Cache-Control': 'public, max-age=2',
};

export default {
  async fetch(request, env, ctx) {
    if (request.method === 'OPTIONS') return new Response(null, { headers: CORS });
    const cache = caches.default;
    const key = new Request(new URL('/aircraft', request.url).toString());
    const hit = await cache.match(key);
    if (hit) return hit;
    for (const url of UPSTREAMS) {
      try {
        const r = await fetch(url, { headers: { 'User-Agent': 'tiny-kpao-relay' }, cf: { cacheTtl: 2 } });
        if (!r.ok) continue;
        const body = await r.text();
        const res = new Response(body, { headers: { ...CORS, 'X-Source': new URL(url).host } });
        ctx.waitUntil(cache.put(key, res.clone()));
        return res;
      } catch (e) { /* try the next feed */ }
    }
    return new Response(JSON.stringify({ error: 'all feeds failed' }), { status: 502, headers: CORS });
  },
};
