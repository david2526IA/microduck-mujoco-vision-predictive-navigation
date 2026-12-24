"""Replay held-out MuJoCo branches side by side, with the risk predicted before motion."""

import imageio.v2 as imageio
import mujoco as mj
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .experiment import ACTIONS
from .scene import ROOT, SCENE


def main():
    q = np.load(ROOT / "data/trials.npz")["q"]
    pred = np.load(ROOT / "evidence/predictions.npz")
    m = mj.MjModel.from_xml_path(str(SCENE))
    m.vis.global_.offwidth = 640
    m.vis.global_.offheight = 480
    d = mj.MjData(m)
    cam = mj.MjvCamera()
    cam.azimuth = 160
    cam.elevation = -18
    cam.distance = 0.67
    font = ImageFont.truetype("DejaVuSans.ttf", 17)
    title = ImageFont.truetype("DejaVuSans-Bold.ttf", 24)
    mixed = np.flatnonzero(np.ptp(pred["labels"], axis=1) > 0)
    # First four informative seeds, independent of prediction accuracy.
    ids = mixed[:4] if len(mixed) else np.arange(4)
    with (
        mj.Renderer(m, 360, 400) as renderer,
        imageio.get_writer(
            ROOT / "evidence/branches.mp4",
            fps=25,
            macro_block_size=1,
            codec="libx264",
            quality=8,
        ) as writer,
    ):
        for i in ids:
            for t in range(41):
                canvas = Image.new("RGB", (1200, 592), "#0b1720")
                draw = ImageDraw.Draw(canvas)
                draw.text(
                    (18, 10),
                    f"MICRODUCK   /   BALANCE LAB      •      Seed {1200 + i}      /      {t * 0.02:.2f} s",
                    font=title,
                    fill="white",
                )
                for j, a in enumerate(ACTIONS):
                    d.qpos[:] = q[200 + i, j, t]
                    mj.mj_forward(m, d)
                    cam.lookat[:] = [d.qpos[0], d.qpos[1], 0.11]
                    renderer.update_scene(d, camera=cam)
                    canvas.paste(Image.fromarray(renderer.render()), (400 * j, 88))
                    chosen = j == pred["chosen"][i]
                    color = "#62f5c2" if chosen else "#d1dce5"
                    draw.text(
                        (400 * j + 18, 56),
                        f"Vy {a:+.2f} m/s    |    Fall risk {pred['risk'][i, j]:.0%}",
                        font=font,
                        fill=color,
                    )
                    label = "SELECTED    " if chosen else ""
                    if t == 40:
                        label += "FALL" if pred["labels"][i, j] else "NO FALL"
                    draw.text((400 * j + 18, 458), label, font=title, fill=color)
                    if chosen:
                        draw.rectangle(
                            (400 * j + 1, 87, 400 * j + 398, 448),
                            outline=color,
                            width=3,
                        )
                    # Fixed scale across branches. Show only the measured prefix.
                    x0 = 400 * j + 18
                    heights = q[200 + i, j, :, 2]
                    estimate = np.r_[
                        heights[0], heights[0] + pred["offset"][i, j, :, 2]
                    ]

                    def graph(values):
                        return [
                            (x0 + 9 * k, 582 - 365 * float(np.clip(z, 0, 0.19)))
                            for k, z in enumerate(values)
                        ]

                    draw.text(
                        (x0, 491), "Trunk Z    predicted", fill="#5fc0ff", font=font
                    )
                    draw.text((x0 + 204, 491), "measured", fill="#ffd38d", font=font)
                    draw.line(graph(estimate), fill="#5fc0ff", width=3)
                    if t:
                        draw.line(graph(heights[: t + 1]), fill="#ffd38d", width=3)
                writer.append_data(np.asarray(canvas))
                if t == 40:
                    if i == ids[0]:
                        canvas.save(ROOT / "evidence/preview.jpg", quality=95)
                    for _ in range(20):
                        writer.append_data(np.asarray(canvas))


if __name__ == "__main__":
    main()
