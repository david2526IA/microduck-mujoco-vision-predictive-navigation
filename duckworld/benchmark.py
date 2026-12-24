"""Paired closed-loop runs. Calibration excludes the benchmark obstacles."""

import json

import numpy as np

from .course import layout
from .scene import ROOT
from .walk import run


def main():
    rows = []
    for seed in range(12):
        posts = layout(seed)
        for straight in [False, True]:
            result = run(posts=posts, straight=straight)
            history = np.array(result.pop("history"))
            result.pop("poses")
            decisions = result.pop("decisions")
            # Only compare the first 200 ms, before a new command is issued.
            errors = [
                np.linalg.norm(history[r["step"] + 10] - r["paths"][r["selected"]][1])
                for r in decisions
                if r["step"] + 10 < len(history)
            ]
            result.update(
                seed=seed,
                posts=posts.tolist(),
                policy="straight" if straight else "predictive",
                mean_error_200ms_m=float(np.mean(errors)),
            )
            rows.append(result)
            print(seed, result["policy"], result["status"], flush=True)
    (ROOT / "evidence/navigation.json").write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    main()
