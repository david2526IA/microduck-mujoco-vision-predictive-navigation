"""Standalone CPU inference for three candidate lateral commands."""

from pathlib import Path

import torch
from safetensors.torch import load_file
from torch import nn


@torch.inference_mode()
def predict(state):
    data = load_file(Path(__file__).with_name("model.safetensors"))
    x = torch.as_tensor(state, dtype=torch.float32, device="cpu")
    if x.shape != (25,) or not torch.isfinite(x).all():
        raise ValueError("Expected 25 finite values")
    actions = data.pop("actions")
    features = (
        torch.cat((x.expand(len(actions), -1), actions[:, None]), dim=1)
        - data.pop("mean")
    ) / data.pop("std")
    nets = nn.ModuleList(
        nn.Sequential(
            nn.Linear(26, 64),
            nn.SiLU(),
            nn.Linear(64, 64),
            nn.SiLU(),
            nn.Linear(64, 121),
        )
        for _ in range(5)
    )
    nets.load_state_dict(data)
    out = torch.stack([net(features) for net in nets])
    return out[:, :, -1].sigmoid().mean(0), out[:, :, :-1].mean(0).reshape(
        3, 40, 3
    ) / 10


if __name__ == "__main__":
    import json

    risks, offsets = predict(
        json.loads(Path(__file__).with_name("example.json").read_text())
    )
    print("Fall risks", risks, "Final XYZ offsets (m)", offsets[:, -1])
