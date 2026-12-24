"""Convert measured joint poses to mesh transforms without simulating again."""

import json
import os
from pathlib import Path

import mujoco as mj
import numpy as np

from duckworld.course import layout
from duckworld.scene import ROOT, SCENE


def main():
    report = json.loads(
        (ROOT / os.getenv("REPLAY", "evidence/local-replay.json")).read_text()
    )
    m = mj.MjModel.from_xml_path(str(SCENE))
    d = mj.MjData(m)
    ids = np.flatnonzero(
        (m.geom_group == 2) & (m.geom_dataid >= 0) & (m.geom_bodyid != 0)
    )
    data = dict(
        posts=layout(report.get("seed", 0)),
        colors=m.mat_rgba[m.geom_matid[ids]],
        names=[m.mesh(m.geom_dataid[i]).name for i in ids],
    )
    for j, i in enumerate(ids):
        mesh = m.mesh(m.geom_dataid[i])
        for tag, array, start, count in [
            ("v", m.mesh_vert, mesh.vertadr, mesh.vertnum),
            ("f", m.mesh_face, mesh.faceadr, mesh.facenum),
        ]:
            data[f"{tag}{j}"] = array[start.item() : start.item() + count.item()]
    frames = []
    for q in report["poses"]:
        d.qpos[:] = q
        mj.mj_forward(m, d)
        frames.append(
            np.r_[q[:3], d.geom_xpos[ids].flatten(), d.geom_xmat[ids].flatten()]
        )
    Path("build").mkdir(exist_ok=True)
    np.savez(os.getenv("VISUAL", "build/visual.npz"), frames=frames, **data)


if __name__ == "__main__":
    main()
