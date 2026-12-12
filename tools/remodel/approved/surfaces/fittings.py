"""Section sweeps for folded paper, dashboard trim and stitched hems, in metres."""
from math import cos, sin, tau

import numpy as np

from reference_props import Object
from reference_prop_details import revolve


def rounded(width, depth, r, steps=6):
    points = []
    for i, (x, y) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for angle in np.linspace(i * tau / 4, (i + 1) * tau / 4, steps):
            points.append((x * (width / 2 - r) + r * cos(angle),
                           y * (depth / 2 - r) + r * sin(angle)))
    return points + points[:1]


def cabin_trim(dash):
    # The slats in the four vents sit within a moulded surround, above a
    # deep slot. The small tab rides along the middle louvre.
    for x in (-.34, .17, .29, .62):
        for inset, z, radius, tint in ((0., -.652, .002, '959892'),
                                       (.003, -.6506, .0011, '505650')):
            edge = rounded(.114 - inset * 2, .053 - inset * 2, .006 - inset, 5)
            dash.path('N02', [(x + u, -.225 + v, z) for u, v in edge], radius, tint, 6)
        dash.box('N02', (x + .007, -.226, -.647), (.018, .0064, .004), '9fa5a3')
        for i in (-1, 0, 1):
            dash.box('N02', (x + .007 + .0037*i, -.226, -.6448), (.0011, .0048, .0007), '777b79')
    # A continuous raised edge around the grooves prevents their ends from
    # appearing to float over the mat. A shallow inner bead follows the roll.
    for width, depth, corner, y, radius, colour in (
            (.369, .517, .035, -.796, .0052, 'b7b1a5'),
            (.353, .502, .027, -.796, .0022, '8d8f88')):
        pts = [(x, y, z-.51) for x, z in rounded(width, depth, corner, 9)]
        dash.path('N05', pts, radius, colour, 8)


def wrap_leather(part, uv):
    # Unwrap the steering rim cylindrically, with four longitudinal grain
    # repeats and a hidden return. Leave the horn pad and stitched thread on
    # their own planar charts. Keep both sides of a face across the UV cut.
    vertices = np.asarray(part.vertices)
    for first, n in part.polygons:
        if n != 4:
            continue
        x, y, z = vertices[first:first+n].T
        dr = np.hypot(x, y) - .163
        if not np.allclose(np.hypot(dr, z), .0145, atol=1e-6):
            continue
        uv[first:first+n, 0] = np.unwrap(np.arctan2(x, y)) * 4 / tau
        uv[first:first+n, 1] = .5 + np.unwrap(np.arctan2(dr, z)) / tau * .38


def banner():
    # Keep the print in [0,1] across the entire cloth. The narrow folded
    # returns coincide with the top and bottom six pixels of DayBanner.
    cloth = Object()
    columns = np.linspace(0., 1., 87)
    rows = np.array([0., .005, .014, .049, .057, .0625, .071, .20, .40,
                     .60, .80, .929, .9375, .943, .951, .986, .995, 1.])
    seams = {0.: -.0018, .005: .0023, .014: .0036, .049: .0021,
             .057: .0028, .0625: -.0016, .071: -.0003}
    def point(u, v):
        fall = sin(tau * .5 * u)
        height = (.5 - v) * 1.1 - (.095 + .015 * v) * fall
        ripple = .032 * sin(u*tau*5 + .14*v) + .028 * v * sin(u*tau*9 + v)
        # Puckering follows both sewn hems and fades into the belly.
        ripple += .0034*sin(u*tau*24+v*1.5)*np.exp(-9*min(v,1.-v))
        depth = ripple * fall + seams.get(round(min(v, 1.-v), 5), 0.)
        return ((u-.5)*13, height, depth)

    coordinates = np.array([[point(u,v) for u in columns] for v in rows])
    # Keep the original free edge and peak envelope of the suspended banner.
    z = coordinates[..., 2]
    for sign, limit in ((1., .05348), (-1., .04590)):
        z[z*sign > 0] *= limit / np.max(z*sign)
    normal = np.cross(np.gradient(coordinates, axis=0), np.gradient(coordinates, axis=1))
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    for j, v in enumerate(rows[:-1]):
        line = min(v, 1. - rows[j+1])
        tint = 'b8a999' if .056 < line < .063 else ('d5c9bd' if line < .07 else 'ffffff')
        for i in range(len(columns)-1):
            corners = [(j,i), (j+1,i), (j+1,i+1), (j,i+1)]
            cloth.part('J09').face([coordinates[k] for k in corners], tint,
                                    normals=[normal[k] for k in corners],
                                    uv=[(columns[x], rows[y]) for y,x in corners])
    return cloth


def documents(models):
    # A rounded clear pressure seal on the card's top, wholly inside the
    # original die cut. The return lip is visible at grazing angles.
    card = models['card']
    for w, d, r, t, colour in ((.0918, .0618, .0053, .00049, 'd0ccc3'),
                               (.0898, .0598, .0043, .00029, '959388')):
        edge = [(x, .00408, z) for x,z in rounded(w, d, r)]
        card.path('J07', edge, t, colour, 7)
    # Wrapped kraft hinge, folded sides and adhesive strip. Seal the flap
    # against the letter pocket instead of leaving a gap along the spine.
    packet = models['envelope']
    packet.loft('J03', [[(x,.0097,-.0604), (x,.0097,-.062),
                          (x,.01195,-.06215), (x,.012,-.06165)]
                         for x in (-.1056, .1056)], 'a68f72')
    tape = [(z,y) for z,y in [(-.019,.01555),(-.008,.0165),(.012,.01813),
                               (.0137,.0176),(.0154,.0138),(.0182,.01016),(.046,.01012)]]
    packet.loft('J03', [[(x + .025*z, y+h, z) for x,h in
                         ((-.010,0),(.010,0),(.010,.00016),(-.010,.00016))]
                        for z,y in tape], 'd6c2a0')


def meniscus(vial):
    # The liquid occupies a cylindrical vial in portal_device.gd. Project
    # the liquid line just below the free surface. The old uniform step per
    # profile ring stretched a few millimetres of the image over the full
    # depth of the vial and collapsed the centre into a pinwheel.
    part = vial.part('O06')
    for first, count in part.polygons:
        p = np.asarray(part.vertices[first:first+count])
        if p[:, 1].min() >= .053 or p[:, 1].max() <= -.055:
            uv = p[:, (0, 2)] / .056 + (.5, .5)
        else:
            uv = np.asarray(part.uv[first:first+count])
            uv[:, 1] = np.clip((.057 - p[:, 1]) / .112, 0, 1)
        part.uv[first:first+count] = uv.tolist()
    # Pinned air bubbles accumulate along the raised rim. The thin caps
    # share the liquid material and respond to the device's emission state.
    for theta, radius, distance in [(.18,.0016,.020), (.37,.00063,.0215),
                                    (1.08,.00048,.022), (2.74,.001,.019),
                                    (4.7,.00058,.0208), (5.26,.0022,.0195),
                                    (5.5,.00085,.0222), (5.63,.00064,.0216)]:
        cx, cz = distance*cos(theta), -distance*sin(theta)
        profile = [(radius*cos(a), radius*sin(a)) for a in np.linspace(-.46, 1.48, 6)]
        revolve(vial, 'O06', profile, center=(cx,.0536,cz), n=12, close=False)
