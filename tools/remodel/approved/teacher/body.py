"""Decompose the approved teacher template and fit the standing pose to all three outlines."""

import numpy as np
from glbio import Glb
from meshutil import weld, adjacency
from loop import loop_subdivide
import scipy.sparse.csgraph as cg
import paths


def assemble():
    g = Glb(paths.TEMPLATE)
    components = []
    materials = {p["material"]: p for p in g.primitives()}

    def collect(name, p, V, T, inv):
        J = p["JOINTS_0"].astype(int)
        W = np.zeros((len(J), len(g.doc["skins"][0]["joints"])))
        for j in range(4):
            np.add.at(W, (np.arange(len(J)), J[:, j]), p["WEIGHTS_0"][:, j])
        Wd = np.zeros((len(V), W.shape[1]))
        Wd[inv] = W / W.sum(1, keepdims=True)
        count, labels = cg.connected_components(adjacency(T, len(V)))
        for i in range(count):
            sel = labels == i
            ids = np.nonzero(sel)[0]
            faces = np.searchsorted(ids, T[sel[T[:, 0]]])
            verts, weights = V[ids], Wd[ids]
            if name == "cloth":
                key = "jacket" if verts[:, 1].mean() > 0.9 else "trousers"
                if key == "trousers":
                    verts, faces, (weights,) = loop_subdivide(verts, faces, (weights,))
            else:
                side = "L" if verts[:, 0].mean() > 0 else "R"
                if name == "skin":
                    key = "head" if len(ids) > 3000 else "hand" + side
                else:
                    key = ("shoe" if len(ids) > 300 else "sole") + side
            components.append((key, verts, faces, weights))

    s1 = np.load("step1_face.npz")
    collect("skin", materials["Skin"], s1["welded"], s1["T"], s1["inv"])
    for name, mat in [("cloth", "male_elegantsuit01"), ("shoes", "shoes03")]:
        p = materials[mat]
        collect(name, p, *weld(p["POSITION"].astype(float), p["indices"]))
    names = list(dict.fromkeys(k[0] for k in components))
    off = 0
    V = []
    T = []
    W = []
    comp = []
    for key, v, t, w in components:
        V.append(v)
        T.append(t + off)
        W.append(w)
        comp.extend([names.index(key)] * len(v))
        off += len(v)
    V = np.vstack(V)
    np.savez_compressed(
        "step2_body.npz", V=V, V0=V, T=np.vstack(T), W=np.vstack(W), comp=np.array(comp), names=names
    )


def fit():
    from fit_body import graph_laplacian
    from fit_total import fit_total
    from refviews import load_views, with_right
    from regions import ignore_mask
    from scipy.spatial.transform import Rotation

    assemble()
    d = np.load("step2_body.npz")
    V0, T, comp, names, W = (d[k] for k in ("V0", "T", "comp", "names", "W"))
    parts = {name: comp == i for i, name in enumerate(names)}
    # R06 stands straighter than the rig's A stance. Bring the trouser legs into
    # reach of the trouser outlines before the contour solver, leaving the waist.
    V = V0.copy()
    sel = parts["trousers"]
    x, y, z = V[sel].T
    V[sel, 0] = x - np.sign(x) * np.interp(
        y, [0, 0.16, 0.5, 0.7, 0.92], [0.047, 0.044, 0.028, 0.012, 0]
    ) * np.clip(np.abs(x) / 0.035, 0, 1)
    V[sel, 2] = z * 0.84 - 0.008
    fixed = parts["handL"] | parts["handR"]
    for side, sign in [("R", -1), ("L", 1)]:
        foot = parts["shoe" + side] | parts["sole" + side]
        fixed |= foot
        v = V0[foot] - [0.131 * sign, 0, -0.025]
        v = (v * [0.96, 1.0, 1.012]) @ Rotation.from_rotvec([0, -0.14 * sign, 0]).as_matrix().T
        V[foot] = v + [0.082 * sign, 0, -0.028]
    views = load_views()
    ignore = {k: ignore_mask(v)[0] for k, v in views.items()}
    ignore["right"] = ignore["side"]
    views = with_right(views)
    targets = {k: v.mask for k, v in views.items()}
    weights = {"front": 1.0, "back": 0.6, "side": 0.75, "right": 0.75}
    mu = np.where(fixed, 1e4, 1e-4)
    anchor = np.zeros(len(V))
    face = parts["head"] & (V[:, 2] < -0.063) & (V[:, 1] > 1.478) & (V[:, 1] < 1.66)
    anchor[face] = 0.08
    L = graph_laplacian(T, V, comp, radius=0.011, cross_w=0.10)
    V = fit_total(
        V,
        V,
        T,
        comp,
        views,
        targets,
        ignore,
        iterations=12,
        lam=(35.0, 5.0),
        mu=mu,
        anchor=anchor,
        view_w=weights,
        free=~fixed,
        L=L,
    )
    np.savez_compressed("step3a.npz", V=V, V0=V0, T=T, W=W, comp=comp, names=names)


if __name__ == "__main__":
    fit()
