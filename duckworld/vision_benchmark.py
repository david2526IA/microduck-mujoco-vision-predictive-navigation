"""Paired lighting trials. Score the final visual memory only after each walk."""

import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from .course import layout
from .scene import ROOT
from .walk import run


def trial(case):
    seed, light = case
    truth = layout(seed)
    result = run(posts=truth, vision=True, lighting=light)
    decisions = result["decisions"]
    landmarks = decisions[-1]["known"] if decisions else []
    # The 20 cm evaluation gates are disjoint for this course.
    errors = []
    remaining = set(range(len(truth)))
    for mark in landmarks:
        distances = np.linalg.norm(truth - mark["xy"], axis=1)
        j = int(distances.argmin())
        if j in remaining and distances[j] < 0.2:
            errors.append(round(float(distances[j]) * 100, 2))
            remaining.remove(j)
    return dict(
        seed=seed,
        lighting=light,
        status=result["status"],
        seconds=result["seconds"],
        contact_samples=result["contact_samples"],
        plans=len(decisions),
        errors_cm=errors,
        missed=len(remaining),
        extra=len(landmarks) - len(errors),
    )


if __name__ == "__main__":
    with ProcessPoolExecutor(2) as pool:
        rows = list(
            pool.map(
                trial,
                [
                    (seed, light)
                    for seed in [0, 20, 21, 22, 23, 24]
                    for light in ["day", "late"]
                ],
            )
        )
    (ROOT / "evidence/vision-benchmark.json").write_text(
        json.dumps(rows, indent=2) + "\n"
    )
