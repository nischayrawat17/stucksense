"""Render recorded states to GIF (Pillow) or MP4 (ffmpeg).

Robots are colored by id, goals are small crosses in the robot's color, and delayed
robots get a thick black outline.
"""

from pathlib import Path

import numpy as np
from matplotlib import animation, colormaps
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from stucksense.env.grid import Grid
from stucksense.env.sim import State


def _xy(grid: Grid, cells: np.ndarray) -> np.ndarray:
    r, c = np.divmod(cells, grid.width)
    return np.column_stack([c, r])


def render(grid: Grid, frames: list[State], out: str | Path, fps: int = 10, dpi: int = 80):
    """Write an animation of ``frames`` to ``out`` (``.gif`` or ``.mp4``)."""
    n = len(frames[0].pos)
    colors = colormaps["hsv"](np.linspace(0, 1, n, endpoint=False))
    scale = 10 / max(grid.width, grid.height)
    fig = Figure(figsize=(grid.width * scale + 0.4, grid.height * scale + 0.6))
    FigureCanvasAgg(fig)
    ax = fig.add_axes((0.02, 0.02, 0.96, 0.9))
    # vmax > 1 draws blocked cells mid-grey instead of black
    ax.imshow(~grid.free, cmap="Greys", vmin=0, vmax=1.5, interpolation="nearest")
    ax.set_xticks([])
    ax.set_yticks([])
    size = (2 * 72 * scale) ** 2  # marker area in pt^2: about 2 cells wide, for visibility
    goals = ax.scatter(*_xy(grid, frames[0].goal).T, s=size / 3, c=colors, marker="x")
    robots = ax.scatter(*_xy(grid, frames[0].pos).T, s=size, c=colors, edgecolors="black")
    title = ax.set_title("")

    def update(k: int):
        s = frames[k]
        robots.set_offsets(_xy(grid, s.pos))
        goals.set_offsets(_xy(grid, s.goal))
        robots.set_linewidth(np.where(s.delay_remaining > 0, 2.0, 0.0).tolist())
        title.set_text(f"tick {s.tick}   tasks done {int(s.tasks_done.sum())}")
        return robots, goals, title

    anim = animation.FuncAnimation(fig, update, frames=len(frames), blit=False)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    writer = (
        animation.PillowWriter(fps=fps) if out.suffix == ".gif" else animation.FFMpegWriter(fps)
    )
    anim.save(out, writer=writer, dpi=dpi)
