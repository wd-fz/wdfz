"""Source windows in 1536x1024 PNG pixels. X07's two figures and the X09
line-ups are inspected as separate assets, without mirroring the framebuffer.
"""
ROLES = ("patroller", "roam", "corridor", "teacher", "person", "perimeter")
EDGES = (
    (0, 343, 600, 950, 1536),
    (0, 359, 627, 974, 1536),
    (0, 344, 605, 916, 1536),
    (0, 361, 605, 936, 1536),
    (0, 314, 739, 1037, 1536),
    (0, 309, 671, 988, 1536),
)


def cells():
    """Yield sheet, asset, shot and half-open original pixel rectangle."""
    for i, (role, edges) in enumerate(zip(ROLES, EDGES, strict=True), 1):
        for j, angle in enumerate(("front", "side", "back", "angled")):
            model = "sit" if (i, j) == (5, 1) else role
            if (i, j) == (6, 1):
                angle = "wall"
            yield f"X{i:02}", model, angle, (edges[j], 0, edges[j+1], 1024)
    yield "X07", "x07", "palm", (0, 0, 594, 1024)
    yield "X07", "x07", "side", (594, 0, 965, 1024)
    yield "X07", "x07", "front", (965, 0, 1250, 1024)
    yield "X07", "x07b", "front", (1250, 0, 1536, 1024)
    for i, pose in enumerate(("mouthless", "wide", "offset")):
        yield "X08", pose, "close", (512*i, 0, 512*(i+1), 512)
    for i, pose in enumerate(("top", "curl", "grip")):
        yield "X08", "hand", pose, (512*i, 512, 512*(i+1), 1024)
    for i, role in enumerate(ROLES[:2]):
        for x, model, angle in ((400, "class_boy", "base"), (762, role, "base"), (1105, role, "scaled")):
            yield "X09", model, angle, (x-170, 512*i, x+170, 512*(i+1))


def native_shots(role, views):
    by_name = {view["name"]: view for view in views}
    selected = {}
    for _, model, pose, (x0, y0, x1, y1) in cells():
        if model != role:
            continue
        v = by_name[pose].copy()
        v.update(w=x1-x0, h=y1-y0)
        if role == "x07" and pose == "palm":
            v.update(y=.84, size=1.79, yaw=0)
        if role == "sit":
            v.update(y=.79, z=-.207, size=1.87)
        if role in ("x07", "x07b") and pose == "front":
            v.update(y=1.39, size=.87)
        if pose == "angled":
            v["size"] = .39
        selected[pose] = v
    if role == "class_boy":
        # X09 is a scale comparison. Retain the common scale for the main
        # audit and also shoot each row at its own measured crown and sole.
        # Both extra shots use the same mesh and lens orientation.
        for key, crown, sole in (("upper", 88, 498), ("lower", 80, 496)):
            metres_per_pixel = 1.7236325/(sole-crown)
            selected[key] = dict(selected["base"], name=key, size=512*metres_per_pixel,
                                 y=(sole-256)*metres_per_pixel)
    # Shots that set an arm pose must follow neutral views in the shared rig.
    return sorted(selected.values(), key=lambda view: view["name"] in ("palm", "wall"))
