"""Cross-validation: OpenDSS project model vs Simulink phasor model (A. Suresh, File Exchange 123225)
vs IEEE published results. Simulink values were produced in MATLAB R2023a (see ../simulink/)."""
import json, os
import numpy as np
from plotstyle import plt, C3, limit_lines

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
rows = [l.split() for l in open(os.path.join(ROOT, "simulink", "simulink_results.txt")) if not l.startswith("#")]
SIM = {r[0]: np.array(list(map(float, r[1:]))).reshape(3, 3) for r in rows}   # [case][phase], 0 = no phase
SIM["800"] = np.full((3, 3), 1.05)
P1 = json.load(open(os.path.join(ROOT, "results", "part1.json")))
PUB = P1["model_check"]["published"]
CASES = ["Base case", "Light load", "Heavy load"]
NODES = [n for n in P1["IA"]["Base case"]["V"]]


def sim_phases(n, ci):
    return [v for v in SIM[n][ci] if v > 0]


out = {"check": {}, "profiles": {}}
for n in PUB:
    out["check"][n] = {"IEEE": PUB[n], "OpenDSS": P1["IA"]["Base case"]["V"][n], "Simulink": sim_phases(n, 0)}
for ci, c in enumerate(CASES):
    sv = {n: sim_phases(n, ci) for n in NODES}
    dv = P1["IA"][c]["V"]
    diffs = [abs(a - b) for n in NODES if len(sv[n]) == len(dv[n]) for a, b in zip(sv[n], dv[n])]
    smin = min(sv, key=lambda n: min(sv[n]))
    sout = [n for n in NODES if min(sv[n]) < 0.95 - 1e-4 or max(sv[n]) > 1.05 + 1e-4]
    s = P1["IA"][c]["summary"]
    out["profiles"][c] = dict(sim_vmin=min(sv[smin]), sim_vmin_node=smin, sim_nout=len(sout), sim_out=sout,
                              dss_vmin=s["V_min"], dss_vmin_node=s["V_min_node"], dss_nout=s["n_out"],
                              max_diff=max(diffs), mean_diff=float(np.mean(diffs)))
json.dump(out, open(os.path.join(ROOT, "results", "simulink_compare.json"), "w"), indent=1)

# figure: average phase voltage per node, base case: IEEE vs OpenDSS vs Simulink
fig, ax = plt.subplots(figsize=(7.2, 2.5))
x = np.arange(len(NODES))
ieee_avg = []
import csv  # IEEE published voltages (IEEE PES 34-node test feeder results)
bm = {}
for r in csv.DictReader(open(os.path.join(ROOT, "simulink", "ieee34_published_voltages.csv"))):
    bm[r["node"]] = [float(r[k]) for k in ("Va_pu", "Vb_pu", "Vc_pu") if r[k]]
ax.plot(x, [np.mean(bm[n]) for n in NODES], color="#0b0b0b", lw=0, marker="s", ms=4.5, label="IEEE published", zorder=4)
ax.plot(x, [np.mean(P1["IA"]["Base case"]["V"][n]) for n in NODES], color=C3[0], lw=1.6, marker="o", ms=3, label="OpenDSS (this project)")
ax.plot(x, [np.mean(sim_phases(n, 0)) for n in NODES], color=C3[1], lw=1.6, marker="^", ms=3, label="Simulink phasor model")
limit_lines(ax)
ax.set_xticks(x); ax.set_xticklabels(NODES, rotation=90)
ax.set_ylabel("Average phase voltage (p.u.)"); ax.set_xlabel("Node")
ax.legend(ncol=3, frameon=False, loc="lower left")
fig.savefig(os.path.join(ROOT, "figures", "figA_validation.png")); plt.close(fig)
for c, d in out["profiles"].items():
    print(c, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in d.items()})
