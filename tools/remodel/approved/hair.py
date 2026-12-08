"""Hair as a shell of its own over the scalp (items with hair='shell' in items.py).

Pushing the scalp itself out to the hair silhouette (R01) also pushes whatever lies next to the hair: under
thick side hair (R02) the cheeks and temples bulged out and creased in front of the ears, and the side view
painted the cheek onto that crease as a second face. Here the head keeps its fitted shape. The head's
triangles that lie under the hair in every panel that sees them are copied to a shell, and the shell alone
is fitted to the silhouettes; its edge rests on the head and may stand off it where the hair is thick."""
import copy
import numpy as np
import trimesh
from scipy import ndimage
import scipy.sparse.csgraph as cg
from raster import zbuffer
from meshutil import vertex_normals, adjacency
from regions import hair_mask

DIRS = {'front': np.array([0, 0, -1.]), 'back': np.array([0, 0, 1.]), 'side': np.array([-1., 0, 0]),
        'right': np.array([1., 0, 0])}


def with_right(views):
    """The panels plus the side panel mirrored for the person's other side (+X): one side photo serves both."""
    out = dict(views)
    r = copy.copy(views['side']); r.name = 'right'
    out['right'] = r
    return out


def label(V, T, views, facing_min=0.25, sub=2):
    """Head vertices under the hair: inside the hair mask of every panel that sees them (facing it and not
    hidden by the head itself), and seen by at least one; the crown, which no panel faces, counts as hair."""
    N = vertex_normals(V, T)
    seen = np.zeros(len(V), int); bad = np.zeros(len(V), bool)
    for name, view in with_right(views).items():
        uv, d = view.project(V)
        zb, _, _ = zbuffer(uv * sub, d, T, (view.h * sub, view.w * sub))
        ix = np.clip((uv[:, 0] * sub).astype(int), 0, view.w * sub - 1)
        iy = np.clip((uv[:, 1] * sub).astype(int), 0, view.h * sub - 1)
        vis = d <= zb[iy, ix] + 0.003
        facing = N @ DIRS[name]
        look = vis & (facing > facing_min)
        hm = ndimage.binary_erosion(hair_mask(view), iterations=1)
        jx = np.clip(uv[:, 0].astype(int), 0, view.w - 1); jy = np.clip(uv[:, 1].astype(int), 0, view.h - 1)
        inside = hm[jy, jx]
        seen += look
        bad |= look & ~inside
    crown = (seen == 0) & (N[:, 1] > 0.5) & (V[:, 1] > V[:, 1].max() - 0.08)
    hair = ((seen > 0) & ~bad) | crown
    return hair


def tidy(hair, T, n_iter=2, hole=40):
    """Majority smoothing over the one-ring, the largest hair region only, small islands of skin filled."""
    A = adjacency(T, len(hair)).astype(float)
    deg = np.asarray(A.sum(1)).ravel(); deg[deg == 0] = 1
    h = hair.astype(float)
    for _ in range(n_iter):
        h = ((A @ h) / deg + h) / 2 > 0.5
        h = h.astype(float)
    h = h > 0.5
    # largest connected region of hair vertices
    sel = np.where(h)[0]
    sub = A[sel][:, sel]
    n, lab = cg.connected_components(sub, directed=False)
    keep = np.zeros(len(h), bool)
    keep[sel[lab == np.argmax(np.bincount(lab))]] = True
    # skin islands inside the hair (a dark pixel missing from the mask) become hair
    sel = np.where(~keep)[0]
    n, lab = cg.connected_components(A[sel][:, sel], directed=False)
    sizes = np.bincount(lab)
    keep[sel[sizes[lab] < hole]] = True
    return keep


def midpoint_subdivide(V, T, W):
    """Each triangle into four at its edge midpoints (Loop's smoothing would sink the shell into the head)."""
    n = len(V)
    E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
    key = E[:, 0].astype(np.int64) * n + E[:, 1]
    uk, inv = np.unique(key, return_inverse=True)
    ea = (uk // n).astype(int); eb = (uk % n).astype(int)
    m = len(T)
    e01, e12, e20 = n + inv[:m], n + inv[m:2 * m], n + inv[2 * m:]
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    NT = np.vstack([np.stack([a, e01, e20], 1), np.stack([e01, b, e12], 1),
                    np.stack([e20, e12, c], 1), np.stack([e01, e12, e20], 1)])
    return np.vstack([V, 0.5 * (V[ea] + V[eb])]), NT, np.vstack([W, 0.5 * (W[ea] + W[eb])])


def on_head(P, head, lift):
    """Closest points on the head, lifted along its face normals."""
    cp, _, tri = trimesh.proximity.closest_point(head, P)
    return cp + lift * head.face_normals[tri]


def shell(V, T, W, hair, offset=0.002):
    """Copy of the head triangles whose three corners are hair, lifted off the head along its normals and
    subdivided once. (Snapped to the nearest point of the head instead, the shell behind an ear jumped onto
    the back of the ear and stood out from the head like a wing.)"""
    tri = hair[T].all(1)
    idx = np.unique(T[tri])
    remap = -np.ones(len(V), int); remap[idx] = np.arange(len(idx))
    N = vertex_normals(V, T)
    return midpoint_subdivide(V[idx] + offset * N[idx], remap[T[tri]], W[idx])


def smooth_edge(Vs, Ts, V, T, offset=0.002, iters=40, rings=4, relax=15):
    """Even out the shell's edge before it is fitted. The shell is cut from whole head triangles, so its edge
    steps along their edges like a staircase; the fringe and the temples ended in torn-looking teeth, worst
    in the character-select close-up. Each edge vertex moves towards its two neighbours along the edge and
    is put back on the lifted head (T: the head without its ears, so the edge cannot jump onto an ear); the
    next few rings inside the edge are relaxed after it, so that no triangle folds over the moved edge."""
    import scipy.sparse as sp
    head = trimesh.Trimesh(V, T, process=False)
    n = len(Vs)
    E = np.sort(np.vstack([Ts[:, [0, 1]], Ts[:, [1, 2]], Ts[:, [2, 0]]]), 1)
    u, c = np.unique(E, axis=0, return_counts=True)
    b = u[c == 1]
    B = sp.coo_matrix((np.ones(len(b)), (b[:, 0], b[:, 1])), shape=(n, n)).tocsr()
    B = B + B.T
    bv = np.unique(b)
    bdeg = np.asarray(B.sum(1)).ravel()[bv][:, None]
    P = Vs.copy()
    for _ in range(iters):
        P[bv] = on_head(0.5 * P[bv] + 0.5 * (B @ P)[bv] / bdeg, head, offset)
    A = adjacency(Ts, n).astype(float)
    near = np.zeros(n, bool); near[bv] = True
    for _ in range(rings):
        near |= (A @ near.astype(float)) > 0
    fid = np.where(near)[0]
    fid = fid[~np.isin(fid, bv)]
    deg = np.asarray(A.sum(1)).ravel()[fid][:, None]
    for _ in range(relax):
        P[fid] = on_head((A @ P)[fid] / deg, head, offset)
    moved = np.linalg.norm(P - Vs, axis=1)
    print('hair edge: verts', len(bv), 'moved mean', moved[bv].mean().round(4), 'max', moved.max().round(4), flush=True)
    return P


def tuck(V, T, under, Vs, Ts, clearance=0.002, lam=4.0):
    """Move the head in where the fitted shell comes closer to it than `clearance`: where the panels draw the
    hair tighter than the head is wide (R02: one side of the back of the head), the shell follows the hair and
    the head would show through it. Only head vertices under the hair move, by a smooth field."""
    sm = trimesh.Trimesh(Vs, Ts, process=False)
    sel = np.where(under)[0]
    cp, _, tri = trimesh.proximity.closest_point(sm, V[sel])
    n = sm.face_normals[tri]
    sd = ((V[sel] - cp) * n).sum(1)                 # > 0: outside the shell
    need = sd > -clearance
    target = np.zeros((len(V), 3)); w = np.zeros(len(V))
    target[sel[need]] = -(sd[need] + clearance)[:, None] * n[need]
    w[sel[need]] = 1.0
    # least squares: meet the targets, keep the field smooth, nothing moves outside the hair
    import scipy.sparse as sp
    from scipy.sparse.linalg import splu
    from meshutil import laplacian
    L = laplacian(T, len(V))
    fixed = ~under
    A = (lam * (L.T @ L) + sp.diags(w + 1e3 * fixed + 1e-6)).tocsc()
    lu = splu(A)
    D = np.stack([lu.solve(w * target[:, k]) for k in range(3)], 1)
    print('hair tuck: head verts under the shell too close', int(need.sum()), 'moved max', np.linalg.norm(D, axis=1).max().round(4), flush=True)
    return V + D


def taper(Vs, Ts, V, T, width=0.010, lift=0.001, thin=0.006):
    """Bring the shell down onto the head along the parts of its edge that stand only a little off the head
    (the temples, the corners of the fringe): the hair thins out to nothing there instead of ending in a ledge.
    Where the edge stands further off (the nape, behind the ears) the skirt still closes it."""
    import scipy.sparse as sp
    from scipy.sparse.csgraph import dijkstra
    E = np.sort(np.vstack([Ts[:, [0, 1]], Ts[:, [1, 2]], Ts[:, [2, 0]]]), 1)
    u, cnt = np.unique(E, axis=0, return_counts=True)
    bv = np.unique(u[cnt == 1])
    on = on_head(Vs, trimesh.Trimesh(V, T, process=False), lift)
    gap = np.linalg.norm(Vs - on, axis=1)
    # how much of each edge vertex comes down: all of it where the edge is thin, none where it is thick
    a = np.clip((thin - gap[bv]) / (0.5 * thin), 0, 1)
    a = a * a * (3 - 2 * a)
    lengths = np.linalg.norm(Vs[u[:, 0]] - Vs[u[:, 1]], axis=1)
    G = sp.coo_matrix((lengths, (u[:, 0], u[:, 1])), shape=(len(Vs), len(Vs))).tocsr()
    D, _, src = dijkstra(G, directed=False, indices=bv, min_only=True, return_predecessors=True)
    amount = np.zeros(len(Vs))
    near = np.isfinite(D) & (src >= 0)
    look = -np.ones(len(Vs), int); look[bv] = np.arange(len(bv))
    w = np.clip(D[near] / width, 0, 1); w = w * w * (3 - 2 * w)
    amount[near] = a[look[src[near]]] * (1 - w)
    print('hair taper: edge verts', len(bv), 'thin', int((a > 0.5).sum()), 'moved max', (amount * gap).max().round(4), flush=True)
    return Vs - amount[:, None] * (Vs - on)


def skirt(Vs, Ts, Ws, V, T, lift=0.001):
    """Close the shell's edge onto the head: a band from every edge of the shell to the head beneath it.
    Wound like the shell, the band faces away from the hair; without it the edge was paper thin and the
    head showed through from below wherever the hair stands off it. T: the head without its ears, so that
    no band runs from the hair to the back of an ear."""
    E = np.vstack([Ts[:, [0, 1]], Ts[:, [1, 2]], Ts[:, [2, 0]]])
    _, inv, cnt = np.unique(np.sort(E, 1), axis=0, return_inverse=True, return_counts=True)
    BE = E[cnt[inv.ravel()] == 1]            # directed as in their triangles
    bv = np.unique(BE)
    inner = on_head(Vs[bv], trimesh.Trimesh(V, T, process=False), lift)
    nid = -np.ones(len(Vs), int); nid[bv] = len(Vs) + np.arange(len(bv))
    a, b = BE[:, 0], BE[:, 1]
    T2 = np.vstack([np.stack([b, a, nid[a]], 1), np.stack([b, nid[a], nid[b]], 1)])
    gap = np.linalg.norm(Vs[bv] - inner, axis=1)
    print('hair skirt: edge verts', len(bv), 'stand-off mean', gap.mean().round(4), 'max', gap.max().round(4), flush=True)
    return np.vstack([Vs, inner]), np.vstack([Ts, T2]), np.vstack([Ws, Ws[bv]])
