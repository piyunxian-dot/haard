"""CPU 渲染预览图 (不需要 OpenGL) output/preview.png: 合盖 / 爆炸图 / 盖子内侧。需要 numpy, pillow。"""
import os
import numpy as np
from PIL import Image
import enclosure as e
S = 2; W, H = 760 * S, 720 * S

def tris(wp):
    out = []
    for s in wp.solids().vals():
        v, t = s.tessellate(0.05, 0.2)
        out.append(np.array([p.toTuple() for p in v])[np.array(t)])
    return np.concatenate(out)

def view(items, cam):
    cam = np.array(cam, float); f = -cam / np.linalg.norm(cam)
    r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f)
    M = np.array([r, u, f]); P = [(t @ M.T, c) for t, c in items]
    a = np.concatenate([p.reshape(-1, 3) for p, _ in P]); lo, hi = a.min(0), a.max(0)
    k = 0.9 * min(W / (hi[0] - lo[0]), H / (hi[1] - lo[1])); mid = (lo + hi) / 2
    img = np.full((H, W, 3), 255.0); zb = np.full((H, W), np.inf); light = np.array([-.35, .6, -.72])
    for p, c in P:
        n = np.cross(p[:, 2] - p[:, 0], p[:, 1] - p[:, 0]); ln = np.linalg.norm(n, axis=1)
        q = p.copy(); q[..., 0] = (p[..., 0] - mid[0]) * k + W / 2; q[..., 1] = H / 2 - (p[..., 1] - mid[1]) * k
        for t, m, l in zip(q, n, ln):
            if l < 1e-9 or m[2] >= 0: continue
            x0, y0 = np.maximum(np.floor(t[:, :2].min(0)).astype(int), 0); x1, y1 = np.ceil(t[:, :2].max(0)).astype(int) + 1
            X, Y = np.meshgrid(np.arange(x0, min(x1, W)), np.arange(y0, min(y1, H)))
            A, B, C = t; d = (B[0]-A[0])*(C[1]-A[1]) - (C[0]-A[0])*(B[1]-A[1])
            if abs(d) < 1e-9 or X.size == 0: continue
            b = ((X-A[0])*(C[1]-A[1]) - (C[0]-A[0])*(Y-A[1])) / d; g = ((B[0]-A[0])*(Y-A[1]) - (X-A[0])*(B[1]-A[1])) / d
            z = A[2] + b*(B[2]-A[2]) + g*(C[2]-A[2]); zz = zb[Y, X]
            ok = (b >= -1e-6) & (g >= -1e-6) & (b + g <= 1 + 1e-6) & (z < zz)
            zb[Y[ok], X[ok]] = z[ok]; img[Y[ok], X[ok]] = 255 * np.array(c) * (.35 + .65 * max(0, float(m @ light) / l))
    return Image.fromarray(img.clip(0, 255).astype('uint8')).resize((W // S, H // S), Image.LANCZOS)

base, lid = e.make_base(), e.make_lid(); pcb, parts = e.make_mock()
B, D = (.82, .84, .88), (.45, .65, .95); up = lambda w, z: w.translate((0, 0, z))
ex = [(tris(base), B), (tris(up(lid, 34)), D), (tris(up(pcb, 14)), (.2, .65, .3))] + [(tris(up(p, 14)), (.35, .35, .35)) for p in parts.values()]
flip = lid.rotate((0, 0, 0), (1, 0, 0), 180)
views = [view([(tris(base), B), (tris(lid), D)], (-90, -110, 100)), view(ex, (-90, -110, 80)), view([(tris(flip), D)], (-90, -110, 130))]
sheet = Image.new("RGB", (sum(v.width for v in views), H // S), "white"); x = 0
for v in views: sheet.paste(v, (x, 0)); x += v.width
sheet.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "output", "preview.png"))
