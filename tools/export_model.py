"""Verify the standalone export on all 40 held-out starting states."""

import json
from pathlib import Path

import numpy as np
import torch
from safetensors.torch import save_file

from duckworld.infer import Predictor
from huggingface.inference import predict

out = Path("huggingface")
source = Predictor()
weights = torch.nn.ModuleList(source.members).state_dict()
save_file(
    dict(
        weights, mean=source.mean, std=source.std, actions=torch.tensor(source.actions)
    ),
    out / "model.safetensors",
)
x = np.load("data/trials.npz")["x"][200:, 0, :-1]
for state in x:
    for found, expected in zip(predict(state), source.predict(state), strict=True):
        torch.testing.assert_close(found, torch.from_numpy(expected), rtol=0, atol=0)
(out / "example.json").write_text(json.dumps(x[0].tolist()) + "\n")
print("Verified held-out states", len(x))
