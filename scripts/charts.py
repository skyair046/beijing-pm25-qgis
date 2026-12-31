"""Draw the two-year comparison and the standalone scatter panel for QGIS."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import NullLocator
import numpy as np

INK, DIM, GRID = "#132e42", "#425f73", "#d4e1e9"
TEAL, AMBER, NEUTRAL = "#007773", "#bc491c", "#5c829b"
HIGHLIGHTS = {"Fangshan": AMBER, "Daxing": AMBER, "Xicheng": TEAL, "Dongcheng": TEAL}


def tidy(ax, axis):
    ax.set_axisbelow(True)
    ax.grid(axis=axis, color=GRID, linewidth=.8)
    ax.spines[:].set_visible(False)
    ax.tick_params(colors=DIM, length=0, labelsize=10.5, pad=6)


def scatter(ax, rows):
    ax.set_xscale("log")
    ax.set(xlim=(105, 41500), ylim=(58, 102))
    ax.set_xticks([150, 500, 1500, 5000, 15000, 30000], ["150", "500", "1.5k", "5k", "15k", "30k"])
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_xlabel("Residents per km²  ·  log scale", color=DIM, size=11.5, labelpad=10)
    ax.set_ylabel("Annual PM₂.₅  (µg/m³)", color=DIM, size=11.5, labelpad=7)
    tidy(ax, "y")
    offsets = {"Yanqing": (9, -2), "Fangshan": (-8, 11), "Daxing": (0, 11),
               "Tongzhou": (10, -5), "Xicheng": (0, -20), "Dongcheng": (-16, 11)}
    for row in rows:
        name = row["district"]
        color = HIGHLIGHTS.get(name, NEUTRAL)
        point = row["density15"], row["pm15"]
        ax.scatter(*point, s=94 if name in HIGHLIGHTS else 58, color=color, ec="white", lw=1.1, zorder=3)
        if name in offsets:
            dx, dy = offsets[name]
            ax.annotate(name, point, xytext=(dx, dy), textcoords="offset points",
                        ha="left" if dx > 0 else "center", fontsize=10.5,
                        color=color if name in HIGHLIGHTS else DIM,
                        weight="bold" if name in HIGHLIGHTS else "normal")


def figures(data, out):
    rows = sorted(data, key=lambda d: d["pm15"], reverse=True)
    fig = plt.figure(figsize=(12.4, 6.5), facecolor="#f4f8fa")
    fig.text(.03, .922, "Beijing   /   District air quality", size=19, weight="bold", color=INK)
    fig.text(.967, .925, "16 districts   ·   2014–2015", ha="right", size=13, color=DIM)
    fig.text(.03, .819, "Annual PM₂.₅  (µg/m³)", size=14, weight="bold", color=INK)
    fig.text(.563, .819, "Density and PM₂.₅  /  2015", size=14, weight="bold", color=INK)
    left = fig.add_axes([.137, .148, .316, .623], facecolor="none")
    left.set(xlim=(58, 109), ylim=(-.65, 15.65), xticks=[60, 70, 80, 90, 100])
    left.set_yticks(range(len(rows)), [r["district"] for r in rows])
    left.invert_yaxis()
    tidy(left, "x")
    for i, (d, label) in enumerate(zip(rows, left.get_yticklabels())):
        tone = HIGHLIGHTS.get(d["district"], NEUTRAL)
        if tone != NEUTRAL:
            label.set_color(tone)
            label.set_weight("bold")
        left.plot([d["pm15"], d["pm14"]], [i, i], lw=2.4, c=tone, alpha=.7)
        left.plot(d["pm14"], i, "o", ms=6, mec=tone, mfc="white", mew=1.35)
        left.plot(d["pm15"], i, "o", ms=6.6, color=tone)
    markers = [Line2D([], [], color=INK, marker="o", ls="none", ms=7, mfc=c, label=year)
               for c, year in [("white", "2014"), (INK, "2015")]]
    fig.legend(handles=markers, loc="center right", bbox_to_anchor=(.475, .835),
               frameon=False, fontsize=11, handletextpad=.15, columnspacing=.8, ncol=2)
    scatter(fig.add_axes([.568, .179, .397, .588], facecolor="none"), rows)
    fig.text(.03, .031, "Source: Beijing Regional Statistical Yearbooks, 2015 and 2016", fontsize=10.5, color=DIM)
    fig.savefig(out / "overview.png", dpi=155)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.5, 5.4), layout="constrained")
    scatter(ax, rows)
    fig.savefig(out / "scatter.png", dpi=180)
    plt.close(fig)
