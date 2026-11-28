import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

C3 = ["#2a78d6", "#eb6834", "#1baf7a"]          # categorical slots 1-3
SEQ = ["#b8d4f2", "#6fa6e6", "#2a78d6", "#14457f"]  # one-hue sequential (light->dark)
GREY = "#52514e"

plt.rcParams.update({
    "font.family": "Liberation Serif", "font.size": 8, "axes.titlesize": 9,
    "axes.labelsize": 8, "legend.fontsize": 7, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#8a8984", "axes.grid": True, "grid.color": "#e6e5e1",
    "grid.linewidth": 0.6, "axes.axisbelow": True, "figure.dpi": 200, "savefig.dpi": 200,
    "savefig.bbox": "tight",
})


def limit_lines(ax, lo=0.95, hi=1.05):
    for y in (lo, hi):
        ax.axhline(y, color="#e34948", lw=1, ls="--", zorder=1)
