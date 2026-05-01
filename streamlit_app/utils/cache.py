"""Caching utilities for expensive computations."""
import hashlib
import numpy as np
import streamlit as st
from typing import Any, Optional, Tuple


@st.cache_data(ttl=3600)  # Cache for 1 hour
def cached_suitability_computation(
    irradiance_bytes: bytes,
    cloud_bytes: bytes,
    shape: Tuple[int, int],
    irr_weight: float,
    high_thresh: float,
    med_thresh: float,
) -> np.ndarray:
    """Cached suitability score computation."""
    irradiance = np.frombuffer(irradiance_bytes, dtype=np.float64).reshape(shape)
    cloud_freq = np.frombuffer(cloud_bytes, dtype=np.float64).reshape(shape)
    irr_norm = np.clip((irradiance - 200.0) / 300.0, 0.0, 1.0)
    cloud_inv = 1.0 - np.clip(cloud_freq, 0.0, 1.0)
    return irr_weight * irr_norm + (1.0 - irr_weight) * cloud_inv


@st.cache_data(ttl=3600)
def cached_statistics(data_bytes: bytes, shape: Tuple[int, int]) -> dict:
    """Cached statistics computation for a data array."""
    data = np.frombuffer(data_bytes, dtype=np.float64).reshape(shape)
    valid = data[np.isfinite(data)]
    if len(valid) == 0:
        return {}
    return {
        'min': float(np.min(valid)),
        'max': float(np.max(valid)),
        'mean': float(np.mean(valid)),
        'median': float(np.median(valid)),
        'std': float(np.std(valid)),
        'p25': float(np.percentile(valid, 25)),
        'p75': float(np.percentile(valid, 75)),
    }


@st.cache_data(ttl=1800)
def cached_building_mock(n: int, bounds_key: str, seed: int = 42) -> bytes:
    """
    Cache key for mock building generation.
    Returns a pickle-serializable bytes representation.
    The actual GeoDataFrame is stored in session state.
    """
    # This is just a cache marker - actual generation happens in building_explorer.py
    return f"buildings_{n}_{bounds_key}_{seed}".encode()


def array_to_cache_key(arr: np.ndarray) -> bytes:
    """Convert numpy array to bytes for use as cache key."""
    return arr.astype(np.float64).tobytes()


def get_array_hash(arr: np.ndarray) -> str:
    """Get a short hash of a numpy array for cache invalidation."""
    return hashlib.md5(arr.tobytes()).hexdigest()[:8]
