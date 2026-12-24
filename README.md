# MicroDuck in MuJoCo · RGB obstacle detection and predictive navigation for a walking biped

[Hugging Face](https://huggingface.co/BravoRobots/microduck-mujoco-vision-predictive-navigation) · [Español](README.es.md) · [Full run](evidence/seed20.mp4) · [Navigation benchmark](evidence/vision-benchmark.json) · [Forecast model card](huggingface/README.md)

MicroDuck starts with an empty obstacle map. Every 200 ms it updates the map from a head-mounted RGB camera, projects seven possible paths over the next two seconds and chooses a turn that leaves room for its body.

[![MicroDuck moves between foam posts while the dashboard compares seven turns, camera detections and estimated clearance.](docs/media/demo.gif)](evidence/seed20.mp4)

**Circuit 20 · late lighting.** The robot reached the goal in 20.54 simulated seconds, traveled 3.97 m and recorded zero post-contact samples. [Inspect the telemetry](evidence/seed20.json) or [watch a daylight run](evidence/vision.mp4).

## Navigation benchmark

**11 of 12 runs reached the goal.** Six layouts were tested under two lighting conditions. The remaining run stopped at the end line on layout 0 under late lighting. No post contacts were sampled in any run.

| Lighting | Goals | Matched posts | Median position error | Post-contact samples |
|---|---:|---:|---:|---:|
| Day | 6/6 | 29/30 | 1.48 cm | 0 |
| Late | 5/6 | 29/30 | 1.02 cm | 0 |
| **Combined** | **11/12** | **58/60** | **1.21 cm** | **0** |

The benchmark matches final map estimates to post centers within 20 cm. Errors describe matched posts only. The robot knows the goal, lane boundaries, post colors and dimensions, and simulated camera and body poses. The test covers static posts in simulation. It does not establish general object recognition or real-world collision avoidance.

## Run the gym

Use Linux, Python 3.12, Git, uv and OpenGL. Headless rendering requires EGL. Install DejaVu fonts for the dashboard. No Isaac installation is required.

```bash
unset PYTHONPATH
uv sync --frozen
./gym.sh --wide --lighting late --seed 20
```

**Space** pauses or resumes. **N** advances one decision, **C** changes the camera and **Esc** exits. Use the default build task in VS Code to open the same scene.

### Record a new run and check the code

```bash
./gym.sh --headless --wide --lighting late --seed 20 \\
  --video build/demo.mp4 --output build/demo.json
.venv/bin/python -m unittest discover -s tests -q
```

To regenerate all 12 results, run `MUJOCO_GL=egl .venv/bin/python -m duckworld.vision_benchmark`. This replaces the tracked benchmark JSON. Use a clean checkout for comparisons.

## From pixels to a turn command

1. **Detect.** The [vision module](duckworld/vision.py) uses a 320 × 240 RGB image and the known height of the post color boundary to estimate range. Two sightings confirm a landmark.
2. **Predict.** The [planner](duckworld/navigation.py) rotates seven measured motion paths into the current body heading. It reserves a 12 cm body envelope plus the obstacle radius.
3. **Choose.** Paths with under 3.5 cm of predicted clearance are rejected. The remaining paths are ranked by progress, clearance, turning effort, command changes and route alignment.

Use `--known-map` for the ground-truth baseline or `--local-only` to disable route guidance. [Camera notes in Spanish](docs/VISION.md) · [Known-map results](evidence/navigation.json)

## Separate experiment · Predicting falls after a push

The [forecast ensemble](duckworld/forecast.py) predicts torso motion and fall risk for three lateral commands after an impulse. The navigation demo uses a calibrated gait bank, not this ensemble. Run the predictor without opening the gym.

```bash
.venv/bin/python -m duckworld.infer --seed 1200
```

| Held-out metric | Ensemble | Baseline |
|---|---:|---:|
| Mean trajectory error | 10.84 mm | 180.12 mm, constant velocity |
| Brier score | 0.0311 | 0.2497, constant frequency |
| Falls across 40 decisions | 14 | 16, best fixed validation command |

The 120 test branches share 40 starting states. The paired 95% bootstrap interval for fall reduction spans −5 to +15 percentage points. The experiment does not establish a reliable control advantage.

[Branch comparison video](evidence/branches.mp4) · [Metrics](evidence/metrics.json) · [Predictions](evidence/branches.csv) · [Data generation](duckworld/experiment.py)

## Project mirrors

[Personal GitHub](https://github.com/david2526IA/microduck-mujoco-vision-predictive-navigation) · [Bravo Robots](https://github.com/Bravo-Robots/microduck-mujoco-vision-predictive-navigation)

## Reuse and attribution

Project code uses the [Apache 2.0 license](LICENSE). Robot meshes use CC BY-NC-SA 4.0. The locomotion policies retain their original terms. See [third-party sources and licenses](THIRD_PARTY.md). The simulator uses its own gait policy. Transfer of an Isaac Lab recovery controller has not been validated here.

## Model export and contributions

Run `.venv/bin/python huggingface/inference.py` for a standalone CPU example. The [release guide](CONTRIBUTING.md) explains how to verify the Safetensors export, rebuild the GIF and package the model for Hugging Face.

**Autor** [David (@david2526IA)](https://github.com/david2526IA)
