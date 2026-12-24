"""Matched counterfactual trials. One seed fixes the initial gait and impulse."""

import argparse
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from .control import command, robot, tick
from .scene import ROOT, SCENE

ACTIONS = (-0.14, 0.0, 0.14)
STEPS = 40


def trial(seed, vy):
    """Apply a 60 ms push to the trunk, then hold a lateral command for 800 ms."""
    rng = np.random.default_rng(seed)
    m, d, b, p = robot(SCENE)
    command(p, vx=0.10)
    for _ in range(int(rng.integers(50, 76))):
        tick(m, d, b, p)
    force = float(rng.choice([-1, 1]) * rng.uniform(11, 21))
    d.xfrc_applied[1, 1] = force
    for _ in range(3):
        tick(m, d, b, p)
    d.xfrc_applied[:] = 0
    # Observe before choosing the command. Neither force nor seed enters the model.
    x = np.r_[d.qpos[2:7], d.qvel[:6], d.qpos[7:], vy]
    command(p, vx=0.10, vy=vy)
    poses = [d.qpos.copy()]
    for _ in range(STEPS):
        tick(m, d, b, p)
        poses.append(d.qpos.copy())
    poses = np.stack(poses)
    if not np.isfinite(poses).all():
        raise ValueError(seed)
    return x, poses, force


def group(seed):
    trials = [trial(seed, a) for a in ACTIONS]
    x, q, f = map(np.stack, zip(*trials))
    if not np.allclose(x[:, :-1], x[0, :-1], atol=1e-8, rtol=0):
        raise RuntimeError(f"Unmatched initial states for seed {seed}")
    return x, q, f


def falls(q):
    """A low trunk or tilt over ~70 degrees at any measured time counts as failure."""
    return (
        (q[..., 2] < 0.055) | (1 - 2 * (q[..., 4] ** 2 + q[..., 5] ** 2) < 0.35)
    ).any(axis=-1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    with ProcessPoolExecutor(args.workers) as pool:
        groups = []
        for i, g in enumerate(pool.map(group, range(1000, 1240))):
            groups.append(g)
            if i % 20 == 19:
                print(i + 1, flush=True)
    x, q, f = map(np.stack, zip(*groups))
    print(
        "falls",
        falls(q).mean(0),
        "action-sensitive",
        np.sum(np.ptp(falls(q).astype(int), axis=1) > 0),
    )
    np.savez_compressed(
        ROOT / "data/trials.npz", x=x, q=q, force=f, seeds=np.arange(1000, 1240)
    )
