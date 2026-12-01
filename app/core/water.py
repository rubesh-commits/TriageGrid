"""Shared RGB water/flood segmentation used by satellite and UAV analysis."""

from __future__ import annotations

import numpy as np


def water_mask(rgb: np.ndarray) -> np.ndarray:
    """Return a boolean water mask for an RGB uint8 array.

    The rule is deliberately simple and explainable: water is blue/green
    dominant, or dark muddy water with low colour spread.  It is tuned for the
    synthetic satellite tiles and ordinary RGB aerial flood imagery.
    """
    arr = rgb.astype(np.float32) / 255.0
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    blue_green = (b > r + 0.06) & (b > g + 0.01) & (b > 0.16) & (g >= r * 0.90)
    muddy = (
        (r < 0.32)
        & (g < 0.35)
        & (b < 0.40)
        & (np.abs(r - g) < 0.05)
        & (np.abs(g - b) < 0.06)
    )
    return blue_green | muddy


def mask_share(mask: np.ndarray) -> float:
    """Return the fraction of the mask that is True."""
    return float(np.mean(mask)) if mask.size else 0.0
