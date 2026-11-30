"""Turn the raw Overpass extracts in data/ into a compact JSON the page embeds.
Coordinates are local metres around KPAO: x = east, z = -north."""
import json, math, base64, sys, struct
D = sys.argv[1]
LAT0, LON0 = 37.4611, -122.1150
MLAT = 111320.0; MLON = 111320.0 * math.cos(math.radians(LAT0))
def xz(g): return (( g['lon'] - LON0) * MLON, -(g['lat'] - LAT0) * MLAT)
def load(n):
    try: return json.load(open(f'{D}/{n}.json'))['elements']
    except FileNotFoundError: return []
def ring(e):
    pts = [xz(g) for g in e.get('geometry', [])]
    if len(pts) > 1 and pts[0] == pts[-1]: pts = pts[:-1]
    return pts
def dp(pts, eps):
    if len(pts) < 3: return pts
    (x0, z0), (x1, z1) = pts[0], pts[-1]
    L = math.hypot(x1 - x0, z1 - z0) or 1e-9
    best, bi = 0, 0
    for i in range(1, len(pts) - 1):
        x, z = pts[i]
        d = abs((x1 - x0) * (z0 - z) - (x0 - x) * (z1 - z0)) / L
        if d > best: best, bi = d, i
    if best <= eps: return [pts[0], pts[-1]]
    return dp(pts[:bi + 1], eps)[:-1] + dp(pts[bi:], eps)
def area(p): return abs(sum(p[i][0]*p[(i+1)%len(p)][1]-p[(i+1)%len(p)][0]*p[i][1] for i in range(len(p))))/2
def num(v):
    try: return float(str(v).split()[0].replace(',', '.'))
    except Exception: return None
def r1(p): return [round(c, 1) for pt in p for c in pt]

ap = {'taxi': [], 'apron': [], 'hangar': [], 'aerodrome': [], 'runway': None}
for e in load('aeroway'):
    t = e['tags']; k = t.get('aeroway'); p = ring(e)
    if k == 'runway': ap['runway'] = {'p': r1([p[0], p[-1]]), 'w': num(t.get('width')) or 21, 'ref': t.get('ref', '')}
    elif k in ('taxiway', 'taxilane'): ap['taxi'].append({'w': num(t.get('width')) or (12 if k == 'taxiway' else 8), 'p': r1(p)})
    elif k == 'apron': ap['apron'].append(r1(p))
    elif k in ('hangar', 'terminal'): ap['hangar'].append({'p': r1(p), 'h': num(t.get('height')) or 8, 'n': t.get('name', '')})
    elif k == 'aerodrome': ap['aerodrome'].append(r1(p))
golf = [r1(ring(e)) for e in load('golf')]

# buildings: int16 coords at 0.5 m, counts as uint8, heights in 0.5 m units uint8
co, cnt, hts = bytearray(), bytearray(), bytearray()
for e in load('buildings'):
    t = e['tags']
    if t.get('aeroway') in ('hangar', 'terminal'): continue
    p = ring(e)
    if len(p) > 4:  # simplify a closed ring: split at the vertex farthest from the first
        far = max(range(len(p)), key=lambda i: math.hypot(p[i][0]-p[0][0], p[i][1]-p[0][1]))
        p = dp(p[:far + 1], 0.8)[:-1] + dp(p[far:] + [p[0]], 0.8)[:-1]
    if len(p) < 3 or len(p) > 255: continue
    a = area(p)
    if a < 15: continue
    h = num(t.get('height'))
    if h is None and num(t.get('building:levels')): h = num(t.get('building:levels')) * 3.2
    if h is None: h = 5 + (e['id'] % 3) if a < 400 else 7 + (e['id'] % 5)
    h = max(3, min(120, h))
    if any(abs(c) > 16000 for pt in p for c in pt): continue
    cnt.append(len(p)); hts.append(int(round(h * 2)) if h * 2 < 255 else 255)
    for x, z in p: co += struct.pack('<hh', int(round(x * 2)), int(round(z * 2)))

# roads: int16 coords at 1 m, simplified
rc, rn, rk = bytearray(), bytearray(), bytearray()
KIND = {'motorway': 0, 'trunk': 1, 'primary': 2}
for e in load('roads'):
    p = dp(ring(e) if e['geometry'][0] != e['geometry'][-1] else [xz(g) for g in e['geometry']], 4)
    p = [q for q in p if abs(q[0]) < 16000 and abs(q[1]) < 16000]
    if len(p) < 2: continue
    for s in range(0, len(p) - 1, 254):
        seg = p[s:s + 255]
        rn.append(len(seg)); rk.append(KIND.get(e['tags']['highway'], 2))
        for x, z in seg: rc += struct.pack('<hh', int(round(x)), int(round(z)))
b64 = lambda b: base64.b64encode(bytes(b)).decode()
out = {'ap': ap, 'golf': golf,
       'b': {'c': b64(co), 'n': b64(cnt), 'h': b64(hts)},
       'r': {'c': b64(rc), 'n': b64(rn), 'k': b64(rk)}}
print(json.dumps(out, separators=(',', ':')))
print(f'buildings {len(cnt)}, roads {len(rn)}', file=sys.stderr)
