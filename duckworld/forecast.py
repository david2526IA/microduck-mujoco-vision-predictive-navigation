"""One-shot, action-conditioned dynamics. All networks see the same training groups."""

import csv
import json

import numpy as np
import torch
from torch import nn

from .experiment import ACTIONS, STEPS, falls
from .scene import ROOT


def network(width):
    # A shared trunk predicts 40 xyz offsets (decimetres) and one fall logit.
    return nn.Sequential(
        nn.Linear(width, 64),
        nn.SiLU(),
        nn.Linear(64, 64),
        nn.SiLU(),
        nn.Linear(64, STEPS * 3 + 1),
    )


def train(x, y, f, seed):
    torch.manual_seed(seed)
    model = network(x.shape[-1])
    opt = torch.optim.AdamW(model.parameters(), lr=0.004)

    def loss(part):
        pred = model(x[part])
        return nn.functional.mse_loss(
            pred[..., :-1], y[part]
        ) + nn.functional.binary_cross_entropy_with_logits(pred[..., -1], f[part])

    best = float("inf")
    for epoch in range(300):
        opt.zero_grad()
        loss(slice(0, 160)).backward()
        opt.step()
        with torch.no_grad():
            score = loss(slice(160, 200)).item()
            if score < best:
                best = score
                state = {k: v.clone() for k, v in model.state_dict().items()}
    model.load_state_dict(state)
    return model.eval()


def main():
    torch.set_num_threads(1)
    data = np.load(ROOT / "data/trials.npz")
    assert np.array_equal(data["seeds"], np.arange(1000, 1240))
    q = data["q"]
    raw = torch.tensor(data["x"], dtype=torch.float32)
    mean = raw[:160].mean((0, 1))
    std = raw[:160].std((0, 1)).clamp_min(0.001)
    x = (raw - mean) / std
    delta = q[:, :, 1:, :3] - q[:, :, :1, :3]
    target = torch.tensor(delta.reshape(240, 3, -1) * 10, dtype=torch.float32)
    f = torch.tensor(falls(q), dtype=torch.float32)
    models = [train(x, target, f, i) for i in range(5)]
    torch.save(
        dict(
            mean=mean,
            std=std,
            actions=ACTIONS,
            weights=[m.state_dict() for m in models],
        ),
        ROOT / "models/forecast.pt",
    )
    with torch.no_grad():
        predictions = torch.stack([m(x[200:]) for m in models])
        risk = predictions[..., -1].sigmoid().mean(0).numpy()
        offset = predictions[..., :-1].mean(0).numpy().reshape(40, 3, STEPS, 3) / 10
    labels = f.numpy()
    test = labels[200:]
    fixed = int(labels[160:200].mean(0).argmin())
    chosen = risk.argmin(1)
    actual = test[np.arange(len(test)), chosen]
    ref = test[:, fixed]
    # Resample whole matched scenarios, never individual branches.
    diff = ref - actual
    ci = np.quantile(
        np.random.default_rng(42).choice(diff, (10000, len(test))).mean(1),
        [0.025, 0.975],
    )

    def ade(arr):
        return float(np.linalg.norm(arr - delta[200:], axis=-1).mean())

    velocity = data["x"][200:, :, 5:8]
    metrics = dict(
        test_groups=40,
        fall_count=int(test.sum()),
        branches=120,
        ade_m=ade(offset),
        constant_velocity_m=ade(
            velocity[:, :, None, :] * np.arange(1, 41)[None, None, :, None] * 0.02
        ),
        brier=float(np.mean((risk - test) ** 2)),
        constant_brier=float(np.mean((labels[:160].mean() - test) ** 2)),
        falls_neutral=int(test[:, 1].sum()),
        fixed_vy=ACTIONS[fixed],
        falls_fixed=int(ref.sum()),
        falls_selected=int(actual.sum()),
        falls_oracle=int(test.min(1).sum()),
        improved=int((diff > 0).sum()),
        worsened=int((diff < 0).sum()),
        paired_reduction_ci95=ci.tolist(),
    )
    np.savez_compressed(
        ROOT / "evidence/predictions.npz",
        risk=risk,
        offset=offset,
        chosen=chosen,
        labels=test,
    )
    # Keep one row per branch, including actions the selector rejected.
    with (ROOT / "evidence/branches.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            ["seed", "force_N", "vy_m_s", "risk", "fall", "selected", "ade_m"]
        )
        forces = data["force"][200:]
        errors = np.linalg.norm(offset - delta[200:], axis=-1).mean(-1)
        for i, seed in enumerate(data["seeds"][200:]):
            for j, vy in enumerate(ACTIONS):
                writer.writerow(
                    [
                        seed,
                        forces[i, j],
                        vy,
                        risk[i, j],
                        int(test[i, j]),
                        int(chosen[i] == j),
                        errors[i, j],
                    ]
                )
    report = json.dumps(metrics, indent=2)
    (ROOT / "evidence/metrics.json").write_text(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
