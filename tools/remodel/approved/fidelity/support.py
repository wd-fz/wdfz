"""Observation support on the moving cast.

Registration of the garments varies across poses on the approved sheets.
Reject ambiguous samples at the hands and hanging accessories. The actual
actor always includes those surfaces, even where evidence is discarded here.
"""

import cv2
import numpy as np

from finish_mesh import ease


def confidence(role, shot, frame, reference):
    name = shot["name"]
    h, w = frame.shape[:2]
    unit = shot["size"] * 1000.0 / h
    cx, cy = np.array(shot["centre"]) * 1000.0
    y = cy + (h * 0.5 - np.arange(h)[:, None] - 0.5) * unit
    x = cx + (np.arange(w)[None, :] + 0.5 - w * 0.5) * unit * (
        1 if name in ("back", "side") else -1
    )
    out = np.ones((h, w), np.float32)

    def exclude(a, b, c, d):
        out[(x > a) & (x < b) & (y > c) & (y < d)] = 0.0

    def skin(a):
        r, g, b = a.astype(float).transpose(2, 0, 1)
        return (r - g > 6.0) & (r - b > 11.0) & (r > 54.0) & (r - g < 68.0)

    # Avoid staining the sleeve with the hand or vice versa. The arm
    # swing differs from the one on the sheet by several centimetres.
    palm = skin(frame) ^ skin(reference)
    out[palm & (y > 525) & (y < 990)] = 0.0
    if role in ("lin", "shen", "xu", "teacher"):
        out[palm & (y > 1380) & (y < 1500)] = 0.0
    if role in ("class_boy", "class_girl"):
        # Different collar folds and braid silhouettes at the shoulder.
        light = (frame.mean(axis=2) > 84.0) ^ (reference.mean(axis=2) > 84.0)
        out[light & (y > 1175.0) & (y < 1499.0)] = 0.0
        if name == "close":
            edge = 51.0 + 0.32 * (y - (1514.0 if role == "class_boy" else 1498.0))
            out[(np.abs(x) > np.maximum(27.0, edge)) & (y < 1584.0) & (y > 1442.0)] = (
                0.0
            )
        if name == "side":
            exclude(-115, 72, 1406.0, 1511.0)
        if role == "class_girl":
            if name == "front":
                exclude(-138.0, -74.0, 1200.0, 1440.0)
            if name == "back":
                exclude(-42.0, 46.0, 1180.0, 1465.0)
    if role == "xu":
        # The angled neckline hands off to a cream sleeve. Require
        # matching cloth value at the shoulder and under the headband.
        pale = (frame.mean(axis=2) > 106.0) ^ (reference.mean(axis=2) > 106.0)
        out[pale & (y > 1220.0) & (y < 1452.0)] = 0.0
        if name in ("front", "close"):
            exclude(-103, 98, 1340, 1450)
        if name == "side":
            exclude(-148, 69, 1360, 1450)
    if role == "lin":
        if name in ("front", "close"):
            exclude(-102.0, 53.0, 1072.0, 1258.0)
            rail = 20.0 + 0.031 * (1336.0 - y)
            out[
                (np.abs(np.abs(x + rail) - 56.0) < 19.0) & (y > 1200.0) & (y < 1407.0)
            ] = 0.0
        elif name == "side":
            exclude(-260.0, -108.0, 1072.0, 1279.0)
        if name == "back":
            exclude(-250, 250, 680, 936)
    if role == "shen":
        if name == "side":
            exclude(-51, 300, 737, 1116)
            # Thin silhouette of the strap is separated from the jacket.
            exclude(57, 241, 1010, 1270)
            exclude(-180, -59, 975, 1200)
        else:
            if name == "back":
                guide = 0.54 * (y - 1194.0)
            else:
                guide = 0.536 * (y - 1298.0) - 3.0
            out[(abs(x - guide) < 38.0) & (y > 946.0) & (y < 1450.0)] = 0.0
            exclude(-269, -72, 705, 1100)
    # Ease into the unaffected cloth on each side of the excluded
    # area. The float weight is used before combining observations.
    distance = cv2.distanceTransform((out > 0).astype(np.uint8), cv2.DIST_L2, 5)
    yscale = np.where((y > 1360) | (y < 590), 8.0, 32.0)
    trust = ease(distance * unit / yscale)
    return trust**2
