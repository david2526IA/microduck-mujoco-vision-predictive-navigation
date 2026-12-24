"""Load published weights and score candidate commands from one pre-action state."""

import argparse

import numpy as np
import torch

from .forecast import network
from .scene import ROOT


class Predictor:
    def __init__(self):
        saved = torch.load(
            ROOT / "models/forecast.pt", map_location="cpu", weights_only=True
        )
        self.mean, self.std = saved["mean"], saved["std"]
        self.actions = saved["actions"]
        self.members = []
        for weights in saved["weights"]:
            model = network(len(self.mean))
            model.load_state_dict(weights)
            self.members.append(model.eval())

    @torch.inference_mode()
    def predict(self, state):
        """Return risk and 40 relative trunk positions per action, in world metres."""
        state = torch.as_tensor(state, dtype=torch.float32)
        if state.shape != (len(self.mean) - 1,) or not torch.isfinite(state).all():
            raise ValueError("Expected one finite pre-action state of length 25")
        values = torch.cat(
            (state.expand(len(self.actions), -1), torch.tensor(self.actions)[:, None]),
            dim=1,
        )
        features = (values - self.mean) / self.std
        output = torch.stack([member(features) for member in self.members])
        risk = output[:, :, -1].sigmoid().mean(0)
        offsets = output[:, :, :-1].mean(0).reshape(len(self.actions), -1, 3) / 10
        return risk.numpy(), offsets.numpy()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, choices=range(1200, 1240), default=1200)
    args = parser.parse_args()
    state = np.load(ROOT / "data/trials.npz")["x"][args.seed - 1000, 0, :-1]
    predictor = Predictor()
    risk, trajectory = predictor.predict(state)
    for a, r, xyz in zip(predictor.actions, risk, trajectory):
        print(
            f"vy={a:+.2f} m/s   risk={r:.1%}   endpoint offset (m)={xyz[-1].round(3)}"
        )
    print("Selected vy:", predictor.actions[risk.argmin()])
