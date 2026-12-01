"""Benchmark vectorised georeferencing throughput on host CPU."""

from __future__ import annotations

import time

import numpy as np

from app.core.georeference import georeference_batch


def run_benchmark(num_frames: int = 1000, dets_per_frame: int = 25) -> None:
    """Measure frames/s and detections/s for georeference_batch."""
    n = num_frames * dets_per_frame
    rng = np.random.default_rng(42)

    u = rng.uniform(100.0, 1820.0, size=n)
    v = rng.uniform(100.0, 980.0, size=n)
    lat = np.full(n, 12.98)
    lon = np.full(n, 80.22)
    h = np.full(n, 85.0)
    heading = rng.uniform(0.0, 360.0, size=n)
    pitch = rng.uniform(65.0, 90.0, size=n)

    # Warmup
    georeference_batch(
        u[:100],
        v[:100],
        lat[:100],
        lon[:100],
        h[:100],
        heading[:100],
        pitch[:100],
        1400.0,
        1400.0,
        960.0,
        540.0,
    )

    t0 = time.perf_counter()
    georeference_batch(u, v, lat, lon, h, heading, pitch, 1400.0, 1400.0, 960.0, 540.0)
    elapsed = time.perf_counter() - t0

    fps = num_frames / elapsed
    dps = n / elapsed
    print(f"Frames: {num_frames} ({dets_per_frame} dets/frame, total {n} detections)")
    print(f"Elapsed: {elapsed * 1000:.2f} ms")
    print(f"Throughput: {fps:,.0f} frames/s | {dps:,.0f} detections/s")


if __name__ == "__main__":
    run_benchmark()
