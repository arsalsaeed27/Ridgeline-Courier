"""Generative model of the delivery situation, and the seeded 2,000-sample data for counting (semester Task 3).

Seed: the semester instance file has no master seed field, so the seed follows the parcels generator's hash
pattern: sha256 of the sorted CMS IDs joined by "|" plus the suffix "|bn", slice h[0:16]. The suffix keeps it
apart from the OEL seed (h[:16]), the project extension (h[16:32]), the daily parcels (h[32:48]), the stress
parcels (h[48:64]) and the scale-up (salt "|scaleup64").

Generative model (our assumption, stated here; the counted tables estimate it):
  weather          rain with probability 0.30
  rush_hour        rush hour with probability 0.40
  vehicle_condition  worn with probability 0.25   (extra cause from the instance file)
  driver_fatigue   fatigued with probability 0.20 (extra cause from the instance file)
  congestion       P = 0.10 + 0.30 * rain + 0.40 * rush_hour   (capped at 0.95)
  delay            P = 0.05 + 0.35 * congestion + 0.15 * worn + 0.15 * fatigued   (capped at 0.95)

The draws happen in a fixed order, so the same seed always gives the same 2,000 rows.
"""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd

CMS_IDS = ["505099", "506676", "534732", "534733"]
SEED_SUFFIX = "|bn"
N_SAMPLES = 2000

P_RAIN, P_RUSH, P_WORN, P_FATIGUE = 0.30, 0.40, 0.25, 0.20


def bn_seed(cms_ids=CMS_IDS):
    """Integer seed from h[0:16] of sha256(sorted CMS IDs + '|bn')."""
    key = "|".join(sorted(r.strip().upper() for r in cms_ids)) + SEED_SUFFIX
    return int(hashlib.sha256(key.encode()).hexdigest()[0:16], 16)


def sample(n=N_SAMPLES, seed=None):
    """Draw n seeded samples of the situation as a DataFrame of 0/1 columns.

    @param n: number of samples
    @param seed: integer seed; None uses bn_seed()
    @return pandas DataFrame with columns weather, rush_hour, vehicle_condition, driver_fatigue, congestion, delay
    """
    rng = np.random.default_rng(bn_seed() if seed is None else seed)
    weather = rng.random(n) < P_RAIN
    rush = rng.random(n) < P_RUSH
    worn = rng.random(n) < P_WORN
    fatigue = rng.random(n) < P_FATIGUE
    p_congestion = np.clip(0.10 + 0.30 * weather + 0.40 * rush, 0.0, 0.95)
    congestion = rng.random(n) < p_congestion
    p_delay = np.clip(0.05 + 0.35 * congestion + 0.15 * worn + 0.15 * fatigue, 0.0, 0.95)
    delay = rng.random(n) < p_delay
    return pd.DataFrame({
        "weather": weather.astype(int),
        "rush_hour": rush.astype(int),
        "vehicle_condition": worn.astype(int),
        "driver_fatigue": fatigue.astype(int),
        "congestion": congestion.astype(int),
        "delay": delay.astype(int),
    })
