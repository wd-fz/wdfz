"""Keep the colour of a collar, piping and its shadow on their own surfaces."""

from finish_mesh import bell, ease

CAST = ("lin", "shen", "qiao", "xu", "class_boy", "class_girl", "teacher")


def cloth(role, xyz, n, base, delta, stage):
    x, y, z = xyz.T
    collar = ease((y - 1178.0) / 122.0)
    length = ease((200.0 - abs(x)) / 57.0)
    neck = length * ease((y - 1292.0) / 104.0)
    # Above the chest the reference shirt and the fitted shirt have
    # different folds. Do not reproduce one shirt's edge on the other.
    strength = {
        "lin": 0.52,
        "shen": 0.46,
        "qiao": 0.68,
        "xu": 0.78,
        "class_boy": 0.55,
        "class_girl": 0.53,
        "teacher": 0.82,
    }[role]
    limit = 1.0 - collar * (1.0 - strength)
    limit *= 1.0 - neck * (0.28 + 0.43 * stage / (stage + 1))
    neutral = base.mean(1)
    shift = delta.mean(1)
    # The turn-down and piping should not make a second cast shadow.
    pale = ease((neutral - 76.0) / 38.0)
    dark = ease((61.0 - neutral) / 27.0)
    crossing = pale * ease((-shift - 5.0) / 17.0) + dark * ease((shift - 9.0) / 20.0)
    limit *= 1.0 - 0.74 * collar * crossing
    if role.startswith("class_"):
        lapel = (
            bell(y, 1333.0, 118.0)
            * ease((214.0 - abs(x)) / 81.0)
            * ease((-z + 54.0) / 90.0)
        )
        limit *= 1.0 - 0.76 * lapel
    if role == "shen":
        strap = (
            ease((x - 43.0) / 43.0)
            * ease((-z + 21.0) / 39.0)
            * ease((y - 1103.0) / 99.0)
        )
        limit *= 1.0 - 0.75 * strap
    if role == "qiao":
        sleeve = ease((abs(x) - 120.0) / 76.0) * ease((y - 1222.0) / 112.0)
        limit *= 1.0 - 0.61 * sleeve
    return delta * limit[:, None]
