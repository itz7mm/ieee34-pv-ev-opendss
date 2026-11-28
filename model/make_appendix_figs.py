"""Appendix figures: feeder map with PV/EV locations, code excerpt image, console output image."""
import os, subprocess, sys, csv
import numpy as np
import opendssdirect as dss
from PIL import Image, ImageDraw, ImageFont
import sim
from plotstyle import plt

HERE = sim.HERE
FIG = os.path.join(HERE, "..", "figures")

# ---------- 1) feeder map ----------
XY = {}
for row in csv.reader(open(os.path.join(HERE, "IEEE34_BusXY.csv"))):
    XY[row[0].lower()] = (float(row[1]), float(row[2]))
XY["814r"] = XY["814"]; XY["852r"] = XY["852"]
sim.compile_model()
fig, ax = plt.subplots(figsize=(7.2, 3.6))
ax.grid(False)
for name in dss.Lines.AllNames():
    dss.Lines.Name(name)
    a, b = dss.Lines.Bus1().split(".")[0], dss.Lines.Bus2().split(".")[0]
    ax.plot([XY[a][0], XY[b][0]], [XY[a][1], XY[b][1]], color="#8a8984", lw=1.4, zorder=1)
ax.plot([XY["832"][0], XY["888"][0]], [XY["832"][1], XY["888"][1]], color="#8a8984", lw=1.4, ls=":", zorder=1)
TCOL = {101: "#2a78d6", 102: "#eb6834", 103: "#1baf7a", 104: "#eda100", 105: "#e87ba4", 106: "#6250d6"}
for t, c in TCOL.items():
    ns = [n for n in sim.NODES if sim.TRACT[n] == t]
    ax.scatter([XY[n][0] for n in ns], [XY[n][1] for n in ns], s=28, color=c, zorder=3, label=f"Tract {t}",
               edgecolors="white", linewidths=0.8)
for n in sim.NODES:
    ax.annotate(n, XY[n], xytext=(-9, 7), textcoords="offset points", ha="center", fontsize=5.5, color="#52514e")
ax.scatter([XY[n][0] for n in sim.PV_NODES], [XY[n][1] for n in sim.PV_NODES], s=120, marker="o",
           facecolors="none", edgecolors="#e34948", linewidths=1.3, zorder=4, label="PV node")
ax.scatter([XY[n][0] for n in sim.EV_NODES], [XY[n][1] for n in sim.EV_NODES], s=150, marker="s",
           facecolors="none", edgecolors="#0b0b0b", linewidths=1.1, zorder=4, label="EV node")
mid = lambda a, b: ((XY[a][0] + XY[b][0]) / 2, (XY[a][1] + XY[b][1]) / 2)
ax.annotate("Reg-1", mid("814", "850"), xytext=(0, -11), textcoords="offset points", ha="center", fontsize=6.5, fontweight="bold")
ax.annotate("Reg-2", mid("852", "832"), xytext=(-6, 0), textcoords="offset points", ha="right", va="center", fontsize=6.5, fontweight="bold")
ax.annotate("XFM-1", mid("832", "888"), xytext=(0, -10), textcoords="offset points", ha="center", fontsize=6.5, fontweight="bold")
ax.set_xticks([]); ax.set_yticks([])
for s in ax.spines.values():
    s.set_visible(False)
ax.legend(ncol=4, fontsize=6.5, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.02))
fig.savefig(os.path.join(FIG, "figA_feeder_map.png")); plt.close(fig)

# ---------- 2) code excerpt ----------
from pygments import highlight
from pygments.lexers import PythonLexer
from pygments.formatters import ImageFormatter
src = open(os.path.join(HERE, "sim.py")).read().splitlines()
start = next(i for i, l in enumerate(src) if l.startswith("def add_pv"))
end = next(i for i, l in enumerate(src) if l.startswith("def phases_at"))
code = "\n".join(src[start:end]).rstrip()
png = highlight(code, PythonLexer(), ImageFormatter(font_name="DejaVu Sans Mono", font_size=15, line_numbers=True,
                                                    line_number_start=start + 1, style="friendly", image_pad=14,
                                                    line_number_bg="#f2f2f0", line_number_fg="#8a8984"))
open(os.path.join(FIG, "figA_code.png"), "wb").write(png)

# ---------- 3) console output of run_part2.py ----------
out = subprocess.run([sys.executable, "run_part2.py"], cwd=HERE, capture_output=True, text=True).stdout
lines = ["$ python run_part2.py"] + out.rstrip().splitlines()
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 15)
w = int(max(font.getlength(l) for l in lines)) + 40
lh = 21
img = Image.new("RGB", (w, lh * len(lines) + 56), "#1e1e1e")
d = ImageDraw.Draw(img)
for i, c in enumerate(("#ff5f56", "#ffbd2e", "#27c93f")):
    d.ellipse((14 + i * 20, 10, 26 + i * 20, 22), fill=c)
for i, l in enumerate(lines):
    col = "#7fd88f" if l.startswith("$") else ("#ffb86c" if l.startswith("II-6 ") else "#e6e6e6")
    d.text((20, 36 + i * lh), l, font=font, fill=col)
img.save(os.path.join(FIG, "figA_console.png"))
print("ok")
