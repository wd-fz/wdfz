"""Fit a continuous plane through a turned neck between the jaw and shirt."""

import numpy as np
from scipy import ndimage as ndi


def centerline(v, t, axis, eye, weight):
    from boy.raster import zbuffer

    # Measure the two lateral profiles at the same depths. Near the chin
    # a sagittal cut touches a single triangle. Normalize the smoothing
    # across that boundary, excluding empty space and the back of the head.
    x, y, z = v.T
    chart = np.c_[z + 145.0, eye + 26.0 - y]
    L = zbuffer(chart, x - axis, t, (223, 265))[0]
    R = zbuffer(chart, axis - x, t, L.shape)[0]
    ok = np.isfinite(L + R)
    gap = np.zeros_like(L)
    gap[ok] = np.clip((L[ok] - R[ok]) * 0.5, -18.0, 18.0)
    sigma = (7.5, 10.0)
    den = ndi.gaussian_filter(ok.astype(float), sigma)
    field = ndi.gaussian_filter(gap.astype(float), sigma) / np.maximum(den, 0.12)
    dx = ndi.map_coordinates(field, (chart - 0.5).T[::-1], order=1, mode="nearest")
    v[:, 0] -= dx * weight
