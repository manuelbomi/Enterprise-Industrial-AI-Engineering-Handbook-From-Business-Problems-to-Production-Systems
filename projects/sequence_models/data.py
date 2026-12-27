"""Synthetic fleet time series and strictly isolated decision-time windows."""
import numpy as np

WINDOW = 24  # daily samples
HORIZON = 5  # predict event in the following five days, not today
CHANNELS = ["temperature_deg_c", "pressure_bar", "vibration_mm_s", "load_fraction"]


def generate(seed=42, assets=120, days=180):
    """Artificial sensor dynamics; never use these as engineering limits.

    Each asset has unobserved wear and stochastic failure hazard. Repair resets
    wear. All inputs at day t precede outcomes t+1..t+HORIZON.
    """
    if assets != 120 or days < 180:
        raise ValueError("The fixed teaching split expects 120 assets and >=180 days")
    rng = np.random.default_rng(seed)
    values = np.empty((assets, days, len(CHANNELS)), dtype=np.float32)
    events = np.zeros((assets, days), dtype=bool)
    for asset in range(assets):
        wear = rng.uniform(.05, .8)
        offset = rng.normal(0, 1.5)
        for day in range(days):
            load = rng.uniform(.3, 1)
            wear = max(0., wear + rng.normal(.018*load, .025))
            values[asset, day] = [
                65+10*wear+8*load+offset+rng.normal(0, 3),
                220-10*wear+6*load+rng.normal(0, 4),
                .7+.8*wear+.4*load+rng.normal(0, .2), load,
            ]
            # This is a simulated hazard, not a calibrated failure model.
            events[asset, day] = rng.random() < min(.22, .003+.038*wear**2)
            if events[asset, day]:
                wear = rng.uniform(0, .2)
    return values, events


def windows(values, events):
    """Return (X[N,T,C], y[N], asset IDs, decision days) for four folds.

    Four groups AND time ranges are disjoint. Raw window start of each new
    fold follows the previous fold's last possible future label day.
    """
    partitions = [(range(60), 23, 51), (range(60,80), 80, 93),
                  (range(80,100), 122, 135), (range(100,120), 164,174)]
    folds = []
    for asset_ids, low, high in partitions:
        x, y, ids, end = [], [], [], []
        for a in asset_ids:
            for t in range(low, high+1):
                if events[a,t]:  # never predict an already-observed failure
                    continue
                x.append(values[a,t-WINDOW+1:t+1].copy())
                y.append(int(events[a,t+1:t+1+HORIZON].any()))
                ids.append(a)
                end.append(t)
        folds.append((np.stack(x), np.asarray(y), np.asarray(ids), np.asarray(end)))
    return folds


def normalize(folds):
    """Fit per-channel mean/SD on training windows only."""
    # Accumulate in float64 to avoid cancellation for pressure/temperature
    # offsets. Cast the normalized result to float32 for neural layers.
    mean = folds[0][0].mean(axis=(0,1), keepdims=True,dtype=np.float64)
    scale = folds[0][0].std(axis=(0,1), keepdims=True,dtype=np.float64)
    if not np.isfinite(mean).all() or np.any(scale <= 0):
        raise ValueError("Invalid training statistics")
    return [((x-mean)/scale).astype(np.float32) for x, *_ in folds], mean, scale


def tabular_summary(x):
    """Strong simple baseline: last, mean, std and end-to-start trend."""
    return np.concatenate([x[:,-1], x.mean(1), x.std(1), x[:,-1]-x[:,0]], axis=1)
