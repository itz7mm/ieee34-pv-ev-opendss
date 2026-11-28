"""Part I: model check, Task I-A (load profiles), I-B (CVR), I-C (PV at rated output)."""
import json, os
import numpy as np
import opendssdirect as dss
import sim
from plotstyle import plt, C3, SEQ, limit_lines

OUT = os.path.join(sim.HERE, "..", "results")
FIG = os.path.join(sim.HERE, "..", "figures")
os.makedirs(OUT, exist_ok=True); os.makedirs(FIG, exist_ok=True)

CASES = {"Base case": 1.0, "Light load": 0.7, "Heavy load": 1.5}
LINES = {"802-806": "L2", "824-828": "L13", "860-836": "L30"}
R = {}

# ---------- Model check ----------
PUBLISHED = {  # IEEE 34-node published power-flow results (|V| pu, phases A,B,C)
    "800": [1.0500, 1.0500, 1.0500], "814": [0.9467, 0.9945, 0.9893],
    "850": [1.0176, 1.0255, 1.0203], "832": [1.0359, 1.0345, 1.0360],
    "840": [1.0303, 1.0287, 1.0308], "890": [0.9167, 0.9235, 0.9177]}
check = {}
for mode in ("published_taps", "auto_taps"):
    sim.compile_model()
    if mode == "published_taps":
        for r, t in zip(["reg1a", "reg1b", "reg1c", "reg2a", "reg2b", "reg2c"], [12, 5, 5, 13, 11, 12]):
            dss.Text.Command(f"Transformer.{r}.wdg=2 Tap={1 + 0.00625 * t}")
        sim.solve(lock_taps=True)
    else:
        sim.solve()
    v = sim.node_voltages()
    check[mode] = {"V": {n: v[n] for n in PUBLISHED}, "summary": sim.summary(), "taps": sim.taps()}
R["model_check"] = {"published": PUBLISHED, **check}

# ---------- Task I-A ----------
IA = {}
for case, m in CASES.items():
    sim.compile_model(); sim.solve(loadmult=m)
    IA[case] = {"V": sim.node_voltages(), "I": {k: sim.line_current_pu(l) for k, l in LINES.items()},
                "summary": sim.summary(), "taps": sim.taps()}
R["IA"] = IA

# Fig: node voltages (average of phases)
nodes = sim.NODES
fig, ax = plt.subplots(figsize=(7.2, 2.6))
w = 0.27
x = np.arange(len(nodes))
for i, (case, c) in enumerate(zip(CASES, C3)):
    vals = [np.mean(IA[case]["V"][n]) for n in nodes]
    ax.bar(x + (i - 1) * w, vals, w * 0.92, color=c, label=case)
limit_lines(ax)
ax.set_xticks(x); ax.set_xticklabels(nodes, rotation=90)
ax.set_ylim(0.85, 1.10); ax.set_ylabel("Average phase voltage (p.u.)"); ax.set_xlabel("Node")
ax.legend(ncol=3, loc="upper right", frameon=False)
fig.savefig(os.path.join(FIG, "fig_IA_voltages.png")); plt.close(fig)

# Fig: line currents per phase
fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.2), sharey=False)
for ax, (ln, _) in zip(axs, LINES.items()):
    for i, (case, c) in enumerate(zip(CASES, C3)):
        ax.bar(np.arange(3) + (i - 1) * w, IA[case]["I"][ln], w * 0.92, color=c, label=case)
    ax.set_xticks(range(3)); ax.set_xticklabels(["Phase A", "Phase B", "Phase C"])
    ax.set_title(f"Line {ln}"); ax.set_ylabel("Current (p.u.)")
fig.legend(*axs[0].get_legend_handles_labels(), ncol=3, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.07))
fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_IA_currents.png")); plt.close(fig)

# ---------- Task I-B: CVR (source 1.05 -> 0.9975 pu, i.e. -5 %) ----------
IB = {}
for case, m in CASES.items():
    sim.compile_model(); sim.solve(loadmult=m)
    before = sim.summary(); tp = sim.taps()
    sim.solve(loadmult=m, src_pu=1.05 * 0.95, lock_taps=True)
    locked = sim.summary()
    sim.compile_model(); sim.solve(loadmult=m, src_pu=1.05 * 0.95)
    active = sim.summary(); tp2 = sim.taps()
    IB[case] = {"before": before, "cvr_taps_locked": locked, "cvr_regs_active": active,
                "taps_before": tp, "taps_after_active": tp2}
R["IB"] = IB

# Load-type breakdown of the base-case demand (for discussion)
sim.compile_model(); sim.solve()
mix = {}
for name in dss.Loads.AllNames():
    dss.Loads.Name(name); mdl = dss.Loads.Model()
    mix[mdl] = mix.get(mdl, 0) + dss.Loads.kW()
R["load_mix_kW"] = {{1: "PQ", 2: "Z", 5: "I"}[k]: v for k, v in mix.items()}

# ---------- Task I-C: PV at rated output ----------
P0, Q0 = sim.rated_load_totals()
S0 = float(np.hypot(P0, Q0))
R["S_rated_load_kVA"] = S0
IC = {}
sid = 1
for case, m in CASES.items():
    for pen in (20, 50, 80):
        sim.compile_model()
        per = sim.add_pv(pen / 100 * S0)
        sim.solve(loadmult=m)
        IC[f"I-{sid}"] = {"case": case, "pen": pen, "pv_per_node_kW": per, **sim.summary(), "taps": sim.taps()}
        IC[f"I-{sid}"]["V"] = sim.node_voltages()
        sid += 1
R["IC"] = IC

# Fig: base-case voltage profile vs PV penetration (min phase voltage per node)
fig, ax = plt.subplots(figsize=(7.2, 2.4))
sim.compile_model(); sim.solve()
v0 = sim.node_voltages()
ax.plot(nodes, [np.mean(v0[n]) for n in nodes], color=SEQ[0], lw=2, marker="o", ms=3, label="No PV")
for pen, c in zip((20, 50, 80), SEQ[1:]):
    sidk = [k for k, v in IC.items() if v["case"] == "Base case" and v["pen"] == pen][0]
    ax.plot(nodes, [np.mean(IC[sidk]["V"][n]) for n in nodes], color=c, lw=2, marker="o", ms=3,
            label=f"PV {pen}%")
limit_lines(ax)
ax.set_xticks(range(len(nodes))); ax.set_xticklabels(nodes, rotation=90)
ax.set_ylabel("Average phase voltage (p.u.)"); ax.set_xlabel("Node")
ax.legend(ncol=4, frameon=False, loc="lower left")
fig.savefig(os.path.join(FIG, "fig_IC_profile.png")); plt.close(fig)

json.dump(R, open(os.path.join(OUT, "part1.json"), "w"), indent=1, default=float)
print("done")
