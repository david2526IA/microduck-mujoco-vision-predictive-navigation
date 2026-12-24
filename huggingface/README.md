---
language: en
license: apache-2.0
tags:
- robotics
- mujoco
- microduck
- pytorch
- time-series-forecasting
---
# MicroDuck · Action-conditioned torso trajectory and fall-risk ensemble

Five PyTorch networks forecast the next 0.8 seconds of simulated biped motion after a lateral push. This model consumes proprioceptive state. The RGB navigation demo in the companion project uses a different, calibrated path planner.

## Run locally

Keep the files in this folder together. The example uses a held-out state from seed 1200.

```bash
python -m pip install torch safetensors
python inference.py
```

Call `risk, offsets = inference.predict(state)` with a flat 25-value vector in MuJoCo order. Concatenate root height and quaternion (wxyz), six free-joint velocities, then fourteen joint positions. The commands are −0.14, 0 and +0.14 m/s of lateral velocity, in that order. The three scores are mean sigmoid outputs. The offsets have shape (3, 40, 3) and give relative world-frame XYZ positions in metres at 20 ms intervals.

## Data and results

The training set uses 160 simulated starting states, with 40 for validation and 40 for testing. Each state has three matched branches. A lateral force of 11–21 N acts for 60 ms before the command. All five members use the same training groups with different initializations. Two 64-unit SiLU layers feed 120 trajectory values and one fall logit.

On 120 held-out branches the ensemble achieved 10.84 mm mean trajectory error and a Brier score of 0.0311. Command selection resulted in 14 falls over 40 states versus 16 with a fixed validation-selected command. The paired 95% bootstrap interval for the reduction is −5 to +15 percentage points. Control improvement remains uncertain.

The Safetensors export matched the source predictor exactly on all 40 held-out inputs. The rollout horizon is short and the simulated gait distribution is narrow. Do not treat risk as a hardware safety guarantee. The package excludes the robot geometry and external walking policies.

## Source and license

[Personal GitHub](https://github.com/david2526IA/microduck-mujoco-vision-predictive-navigation) · [Bravo Robots](https://github.com/Bravo-Robots/microduck-mujoco-vision-predictive-navigation)

The original model export and inference example are released under Apache 2.0. Simulator assets and third-party gait policies are excluded.
