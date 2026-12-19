#!/usr/bin/env python3
"""Smooth a low-poly head (OBJ) for the enrollment guide of Gaze's page (ci/gaze/FaceGuide3D.qml).

    tools/dev/head_mesh.py in.obj out.obj [levels]

Catmull-Clark subdivision (open borders kept as creases), centred on the head, scaled to 100 units high, with
smooth normals; then `balsam out.obj` (qt6-qtquick3d-devel) makes the .mesh that Qt Quick 3D loads.
Source used: "2 Human Head Basemeshes" by pistachio, OpenGameArt, CC0 (human_head_basemesh_male.obj).
Standard library only.
"""
import math
import sys
from collections import defaultdict


def read_obj(path):
    verts, faces = [], []
    for line in open(path):
        p = line.split()
        if not p:
            continue
        if p[0] == "v":
            verts.append(tuple(float(x) for x in p[1:4]))
        elif p[0] == "f":
            faces.append([int(t.split("/")[0]) - 1 for t in p[1:]])
    return verts, faces


def weld(verts, faces):
    """One vertex per position: the source repeats some along seams, which subdivision then opens into creases."""
    index, out, remap = {}, [], []
    for v in verts:
        key = tuple(round(x, 5) for x in v)
        if key not in index:
            index[key] = len(out)
            out.append(v)
        remap.append(index[key])
    faces = [[remap[i] for i in f] for f in faces]
    return out, [f for f in faces if len(set(f)) == len(f)]


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def mul(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def avg(points):
    s = (0.0, 0.0, 0.0)
    for q in points:
        s = add(s, q)
    return mul(s, 1.0 / len(points))


def catmull_clark(verts, faces):
    face_pt = [avg([verts[i] for i in f]) for f in faces]
    edge_faces = defaultdict(list)
    for fi, f in enumerate(faces):
        for k in range(len(f)):
            a, b = f[k], f[(k + 1) % len(f)]
            edge_faces[(min(a, b), max(a, b))].append(fi)
    edge_pt = {}
    for (a, b), fs in edge_faces.items():
        mid = avg([verts[a], verts[b]])
        edge_pt[(a, b)] = avg([verts[a], verts[b]] + [face_pt[fi] for fi in fs]) if len(fs) == 2 else mid
    v_faces = defaultdict(list)
    v_edges = defaultdict(list)
    for fi, f in enumerate(faces):
        for i in f:
            v_faces[i].append(fi)
    for e in edge_faces:
        v_edges[e[0]].append(e)
        v_edges[e[1]].append(e)
    new_v = []
    for i, v in enumerate(verts):
        border = [e for e in v_edges[i] if len(edge_faces[e]) != 2]
        if border:  # crease rule: the open edge of the bust stays put
            ends = [verts[e[0] if e[1] == i else e[1]] for e in border]
            new_v.append(add(mul(v, 0.75), mul(avg(ends), 0.25)) if len(ends) == 2 else v)
            continue
        n = len(v_faces[i])
        f_avg = avg([face_pt[fi] for fi in v_faces[i]])
        r_avg = avg([avg([verts[e[0]], verts[e[1]]]) for e in v_edges[i]])
        new_v.append(add(add(mul(f_avg, 1.0 / n), mul(r_avg, 2.0 / n)), mul(v, (n - 3.0) / n)))
    out_v = list(new_v)
    fp_index = []
    for p in face_pt:
        fp_index.append(len(out_v))
        out_v.append(p)
    ep_index = {}
    for e, p in edge_pt.items():
        ep_index[e] = len(out_v)
        out_v.append(p)
    out_f = []
    for fi, f in enumerate(faces):
        n = len(f)
        for k in range(n):
            a, b, prev = f[k], f[(k + 1) % n], f[k - 1]
            out_f.append([a, ep_index[(min(a, b), max(a, b))], fp_index[fi], ep_index[(min(prev, a), max(prev, a))]])
    return out_v, out_f


def normals(verts, tris):
    acc = [(0.0, 0.0, 0.0)] * len(verts)
    for a, b, c in tris:
        u = [verts[b][k] - verts[a][k] for k in range(3)]
        w = [verts[c][k] - verts[a][k] for k in range(3)]
        n = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])  # area-weighted
        for i in (a, b, c):
            acc[i] = add(acc[i], n)
    out = []
    for n in acc:
        length = math.sqrt(sum(x * x for x in n)) or 1.0
        out.append(mul(n, 1.0 / length))
    return out


def main(argv):
    src, dst = argv[0], argv[1]
    levels = int(argv[2]) if len(argv) > 2 else 2
    verts, faces = weld(*read_obj(src))
    for _ in range(levels):
        verts, faces = catmull_clark(verts, faces)
    lo = [min(v[k] for v in verts) for k in range(3)]
    hi = [max(v[k] for v in verts) for k in range(3)]
    centre = [(lo[k] + hi[k]) / 2 for k in range(3)]
    scale = 100.0 / (hi[1] - lo[1])
    verts = [tuple((v[k] - centre[k]) * scale for k in range(3)) for v in verts]
    tris = [t for f in faces for t in ([f[0], f[1], f[2]], [f[0], f[2], f[3]])]
    norms = normals(verts, tris)
    with open(dst, "w") as out:
        out.write("# smoothed by tools/dev/head_mesh.py from a CC0 head (see the script)\n")
        for v in verts:
            out.write("v %.4f %.4f %.4f\n" % v)
        for n in norms:
            out.write("vn %.4f %.4f %.4f\n" % n)
        for a, b, c in tris:
            out.write("f %d//%d %d//%d %d//%d\n" % (a + 1, a + 1, b + 1, b + 1, c + 1, c + 1))
    print("%d vertices, %d triangles" % (len(verts), len(tris)))


if __name__ == "__main__":
    main(sys.argv[1:])
