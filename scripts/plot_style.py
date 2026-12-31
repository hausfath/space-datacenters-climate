"""Shared chart style: figure layout, colours and fonts (PT Sans if installed, otherwise matplotlib's default)."""
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CHARTS = ROOT / "charts"
DATA = ROOT / "data"
FIGURES = ROOT / "docs" / "figures"

DARK_BLUE, RED, LIGHT_BLUE, YELLOW, ORANGE, GREY, LILAC = (
    "#0b4572", "#C7432B", "#2f8fce", "#EFC530", "#DF9239", "#999999", "#A14A7B")
INK, MUTED, GRID = "#333333", "#666666", "#e6e6e6"

for f in ("/System/Library/Fonts/Supplemental/PTSans.ttc",):
    try:
        font_manager.fontManager.addfont(f)
    except Exception:
        pass

plt.rcParams.update({
    "font.family": ["PT Sans", "DejaVu Sans"], "font.size": 13, "axes.edgecolor": GRID,
    "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 1,
    "axes.axisbelow": True, "xtick.major.size": 4, "ytick.major.size": 0,
    "legend.frameon": False, "figure.facecolor": "white", "axes.facecolor": "white",
    "savefig.facecolor": "white",
})


def new_fig(w=10.4, h=6.8, left=0.08, top=0.80):
    """Figure with room above the axes for title/subtitle and below for footer.
    Lower `top` (eg 0.80) when the subtitle wraps to two lines."""
    fig = plt.figure(figsize=(w, h), dpi=150)
    ax = fig.add_axes([left, 0.15, 0.98 - left, top - 0.15])
    return fig, ax


def finish(fig, slug, title, subtitle, sources, top=0.965):
    """Title block (with clear gap to subtitle), sources footer; save PNG."""
    fig.text(0.015, top, title, fontsize=19, color=INK, fontweight="bold", va="top")
    width = int(fig.get_figwidth() * 11.6)          # ~chars per line at 12.5pt PT Sans
    fig.text(0.015, top - 0.065, textwrap.fill(subtitle, width), fontsize=12.5, color=MUTED,
             va="top", linespacing=1.3)
    src_w = int(fig.get_figwidth() * 10.5)        
    fig.text(0.015, 0.02, textwrap.fill("Sources: " + sources, src_w), fontsize=10.5,
             color=MUTED, va="bottom", linespacing=1.2)
    FIGURES.mkdir(parents=True, exist_ok=True)
    out = FIGURES / f"{slug}.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def write_meta(*args, **kwargs):
    """Replaced in charts.py, which collects titles and captions in charts/meta.json."""
