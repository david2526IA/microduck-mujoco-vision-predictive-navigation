"""Measure full-horizon prediction error on gait phases excluded from calibration."""

import json

import numpy as np

from .calibrate import RATES, SPEED, sample
from .scene import ROOT


def main():
    bank = np.load(ROOT / "models/gait.npz")
    predictions = bank["paths"].mean(1)
    times = np.arange(1, 21) * 0.1
    rows = []
    for j, w in enumerate(RATES):
        # Integrate the ideal unicycle for the same requested velocities.
        baseline = (
            SPEED * np.c_[np.sin(w * times) / w, (1 - np.cos(w * times)) / w]
            if w
            else np.c_[times * SPEED, np.zeros_like(times)]
        )
        for warm in [79, 87, 94, 101]:
            actual = sample(w, warm)
            errors = np.linalg.norm(actual - predictions[j], axis=1)
            ideal = np.linalg.norm(actual - baseline, axis=1)
            rows.append(
                dict(
                    yaw_rate=w,
                    warmup_steps=warm,
                    ade_m=float(errors.mean()),
                    endpoint_m=float(errors[-1]),
                    ideal_ade_m=float(ideal.mean()),
                )
            )
    (ROOT / "evidence/gait-validation.json").write_text(
        json.dumps(rows, indent=2) + "\n"
    )
    print(
        {
            k: np.mean([r[k] for r in rows])
            for k in ("ade_m", "endpoint_m", "ideal_ade_m")
        }
    )


if __name__ == "__main__":
    main()
