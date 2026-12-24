"""Decision-time sensitivity to uncertain motion. Feet, 25 Hz, HSABChsabc."""

import numpy as np
from rotate.screens.unthrown import distances


def bounded(v, cap):
    return v / np.maximum(1, distances(v)[..., None] / cap)


def arrival(delta, velocity, reaction=0.16, accel=18.0, cap=16.0, reach=1.5):
    """Optimistic arrival bound along the line to a fixed point, seconds."""
    if (
        not all(np.isfinite(a).all() for a in (reaction, accel, cap, reach))
        or min(np.min(accel), cap) <= 0
        or min(np.min(reaction), reach) < 0
    ):
        raise ValueError("Bad movement parameters")
    v = bounded(velocity, cap)
    vv = (v * v).sum(-1)
    dot = (delta * v).sum(-1)
    c = (delta * delta).sum(-1) - reach**2
    disc = dot**2 - vv * c
    crossing = (dot - np.sqrt(np.maximum(disc, 0))) / np.maximum(vv, 1e-12)
    early = (disc >= 0) & (dot > 0) & (crossing <= reaction)
    after = delta - v * np.asarray(reaction)[..., None]
    d = distances(after)
    u = (after * v).sum(-1) / np.maximum(1e-12, d)
    need = np.maximum(d - reach, 0)
    to_cap = (cap - u) / accel
    covered = (cap + u) * to_cap / 2
    dt = np.where(
        need <= covered,
        (np.sqrt(u * u + 2 * accel * need) - u) / accel,
        to_cap + (need - covered) / cap,
    )
    return np.where(c <= 0, 0, np.where(early, crossing, reaction + dt))


def motion(x, speed=53.0, reaction=0.16, accel=18.0, lead=True):
    """Last observed frame only. Never use the actual pass target."""
    if (
        x.shape[-2:] != (10, 2)
        or x.shape[-3] < 6
        or not np.isfinite(x).all()
        or not np.isfinite(speed).all()
        or np.min(speed) <= 14
    ):
        raise ValueError("Need valid prefixes and speed above receiver cap")
    now = x[..., -1, :, :]
    v = bounded((now - x[..., -6, :, :]) * 5, 14.0)
    h = now[..., :1, :]
    offset = now[..., 1:5, :] - h
    rv = v[..., 1:5, :] * lead
    b = (offset * rv).sum(-1)
    a = speed**2 - (rv * rv).sum(-1)
    flight = (b + np.sqrt(b * b + a * (offset * offset).sum(-1))) / a
    dest = now[..., 1:5, :] + flight[..., None] * rv
    inbound = (abs(dest) <= [46, 24.7]).all(-1) & (flight > 0)
    defenders = now[..., None, 5:, :]
    dv = v[..., None, 5:, :]
    m = np.full_like(flight, np.inf)
    for f in np.arange(1, 21) / 20:
        loc = h + f * (dest - h)
        intercept = arrival(loc[..., None, :] - defenders, dv, reaction, accel)
        m = np.minimum(m, intercept.min(-1) - flight * f)
    return dict(seconds=m, valid=inbound, catch=dest, flight=flight)


def scenarios(x, radial90, *, draws=100, seed=42):
    """One prefix, shared defence and speed per draw. Frequencies, not completion odds."""
    x, err = np.asarray(x, float), np.asarray(radial90, float)
    if (
        x.ndim != 3
        or x.shape[1:] != (10, 2)
        or len(x) < 6
        or err.shape != x.shape[:2]
        or not np.isfinite(x).all()
        or not np.isfinite(err).all()
        or (err < 0).any()
        or not isinstance(draws, int)
        or draws < 5
        or draws % 5
    ):
        raise ValueError("Need six or more aligned frames with radial errors and balanced draws")
    rng = np.random.default_rng(seed)
    # Only endpoints of the backward velocity estimate enter the calculation.
    z = rng.normal(size=(2, draws, 10, 2))
    rho = 0.98**5
    z[1] = rho * z[0] + np.sqrt(1 - rho**2) * z[1]
    samples = np.broadcast_to(x[-6:], (draws, 6, 10, 2)).copy()
    for j, t in enumerate([0, -1]):
        samples[:, t] += z[j] * err[-6 if t == 0 else -1, :, None] / np.sqrt(2 * np.log(10))
    release = rng.triangular(0.50, 0.80, 1.10, (draws, 4))
    reaction = rng.uniform(0.12, 0.20, (draws, 1, 1))
    accel = rng.uniform(14, 22, (draws, 1, 1))
    speed = np.repeat(np.linspace(42.4, 63.6, 5), draws // 5)[:, None]
    m = motion(samples, speed, reaction, accel)
    dv = bounded((samples[:, -1, 5:] - samples[:, 0, 5:]) * 5, 14)
    pressure = arrival(
        m["catch"][:, :, None, :] - samples[:, -1, None, 5:, :],
        dv[:, None],
        reaction,
        accel,
        reach=4,
    ).min(-1)
    lane = m["valid"] & (m["seconds"] > 0)
    ok = lane & (pressure > m["flight"] + release)
    return dict(
        lane=lane.mean(0),
        usable=ok.mean(0),
        any=float(ok.any(-1).mean()),
        flight=m["flight"].mean(0),
    )
