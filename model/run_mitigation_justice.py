"""Tasks II-D (mitigation of worst case) and II-E (energy-justice metrics)."""
import json, os
import numpy as np
import opendssdirect as dss
import sim
from run_part2 import run_scenario
from plotstyle import plt, C3, SEQ, GREY, limit_lines

OUT = os.path.join(sim.HERE, "..", "results")
FIG = os.path.join(sim.HERE, "..", "figures")
P2 = json.load(open(os.path.join(OUT, "part2.json")))

# ---------- worst case: lexicographic (no. of nodes outside ±5 %, lowest voltage, losses) ----------
T = P2["IIC"]
worst_id = sorted(T, key=lambda k: (-T[k]["n_out"], T[k]["V_min"], -T[k]["P_loss"]))[0]
W = T[worst_id]
PV, TIME, EV = W["pv_pen"], {"11:00 am": 11.0, "5:30 pm": 17.5}[W["time"]], W["ev_pen"]

TOU_SHIFT = 0.40          # share of evening EV charging moved to off-peak night hours by a TOU tariff
BESS_KW, BESS_H = 450, 3  # community battery at node 890 (behind XFM-1)


def bess(kw):
    def f():
        dss.Text.Command(f"New Storage.bess890 phases=3 bus1=890 kV=4.16 kWrated={kw} kVA={kw} "
                         f"kWhrated={kw*BESS_H} kWhstored={kw*BESS_H} %stored=100 State=DISCHARGING "
                         f"kW={kw} pf=1 dispmode=FOLLOW")
    return f


SOL = {
    "Worst case (no action)": dict(ev=EV, extra=None),
    "S1: TOU tariff (40% EV shift)": dict(ev=EV * (1 - TOU_SHIFT), extra=None),
    "S2: Community BESS 450 kW @890": dict(ev=EV, extra=bess(450)),
    "S3: TOU 40% + BESS 300 kW": dict(ev=EV * (1 - TOU_SHIFT), extra=bess(300)),
}
RES = {}
for name, cfg in SOL.items():
    RES[name] = run_scenario(PV, TIME, cfg["ev"], extra=cfg["extra"])

# reference: no-EV, same PV/time (what the feeder looks like without EVs)
RES["Reference: no EV"] = run_scenario(PV, TIME, 0)

# ---------- energy justice ----------
TRACTS = {  # Table 1
    101: dict(p65=12, p5=21, own=28, dis=15, inc=172500, age=52),
    102: dict(p65=25, p5=10, own=92, dis=2, inc=667500, age=10),
    103: dict(p65=21, p5=14, own=56, dis=4, inc=270000, age=25),
    104: dict(p65=15, p5=7, own=44, dis=7, inc=228750, age=29),
    105: dict(p65=5, p5=4, own=21, dis=19, inc=213750, age=66),
    106: dict(p65=20, p5=16, own=78, dis=3, inc=502500, age=28),
}


def mm(vals, invert=False):
    a = np.array(vals, float); z = (a - a.min()) / (a.max() - a.min())
    return 1 - z if invert else z


ids = list(TRACTS)
comp = {
    "elderly": mm([TRACTS[t]["p65"] for t in ids]),
    "children": mm([TRACTS[t]["p5"] for t in ids]),
    "disability/medical": mm([TRACTS[t]["dis"] for t in ids]),
    "low income": mm([TRACTS[t]["inc"] for t in ids], invert=True),
    "renters": mm([100 - TRACTS[t]["own"] for t in ids]),
}
W_SVI = {"elderly": 1, "children": 1, "disability/medical": 2, "low income": 1, "renters": 1}
SVI = {t: float(sum(W_SVI[k] * comp[k][i] for k in comp) / sum(W_SVI.values())) for i, t in enumerate(ids)}

sim.compile_model()
BASE_KW = sim.node_base_kw()           # customer proxy: rated kW per load node


def dev(vals):
    return float(np.mean([max(0, 0.95 - v) + max(0, v - 1.05) for v in vals]))


def tract_harm(V):
    """customer-weighted voltage deviation per tract (kW·pu)."""
    H = {t: 0.0 for t in ids}
    for n, kw in BASE_KW.items():
        H[sim.TRACT[n]] += kw * dev(V[n])
    return H


def tract_benefit(name):
    """EV charging served + PV energy at the snapshot, per tract (kW)."""
    cfg = SOL[name]
    B = {t: 0.0 for t in ids}
    for n in sim.EV_NODES:
        B[sim.TRACT[n]] += cfg["ev"] / 100 * BASE_KW[n]
    pv_each = RES[name]["P_pv"] / len(sim.PV_NODES)
    for n in sim.PV_NODES:
        B[sim.TRACT[n]] += pv_each
    return B


def shares(d):
    s = sum(d.values()); return {k: (v / s if s > 0 else 0.0) for k, v in d.items()}


# --- mitigation-cost allocation (who pays for each kW of relief) ---
cons = {t: 0.0 for t in ids}
for n, kw in BASE_KW.items():
    cons[sim.TRACT[n]] += kw
ev_kw_t = {t: 0.0 for t in ids}
for n in sim.EV_NODES:
    ev_kw_t[sim.TRACT[n]] += BASE_KW[n]
socialised = shares(cons)        # BESS in the utility rate base: paid in proportion to consumption
ev_pays = shares(ev_kw_t)        # TOU shift / EV-funded measures: borne by EV adopters
MEAS = {  # relief kW per measure and its cost-allocation rule
    "Worst case (no action)": [],
    "S1: TOU tariff (40% EV shift)": [(TOU_SHIFT * EV / 100 * sum(ev_kw_t.values()), ev_pays)],
    "S2: Community BESS 450 kW @890": [(450, socialised)],
    "S3: TOU 40% + BESS 300 kW": [(TOU_SHIFT * EV / 100 * sum(ev_kw_t.values()), ev_pays), (300, socialised)],
    "S3*: S3 with EV-tariff-funded BESS": [(TOU_SHIFT * EV / 100 * sum(ev_kw_t.values()), ev_pays), (300, ev_pays)],
}
SOL["S3*: S3 with EV-tariff-funded BESS"] = SOL["S3: TOU 40% + BESS 300 kW"]
RES["S3*: S3 with EV-tariff-funded BESS"] = RES["S3: TOU 40% + BESS 300 kW"]


def cost_share(name):
    m = MEAS[name]
    if not m:
        return None
    tot = sum(k for k, _ in m)
    return {t: sum(k * alloc[t] for k, alloc in m) / tot for t in ids}


SVI_MEAN = float(np.mean(list(SVI.values())))


def ev_kw_at(name):
    ev = SOL[name]["ev"] / 100
    return {n: (ev * BASE_KW[n] if n in sim.EV_NODES else 0.0) for n in BASE_KW}


JUST = {}
for name in MEAS:
    V = RES[name]["V"]; evn = ev_kw_at(name)
    # voltage harm split between non-adopters (general load) and EV adopters at each node
    h_non = sum(BASE_KW[n] * dev(V[n]) for n in BASE_KW)
    h_ev = sum(evn[n] * dev(V[n]) for n in BASE_KW)
    hv_non = h_non / (h_non + h_ev) if (h_non + h_ev) > 0 else 0.0
    # cost of mitigation paid by non-adopters
    m = MEAS[name]
    if m:
        tot = sum(k for k, _ in m)
        base_tot = sum(BASE_KW.values()); ev_tot = sum(evn.values())
        c_non = sum(k * (base_tot / (base_tot + ev_tot) if alloc is socialised else 0.0) for k, alloc in m) / tot
        NBS = 0.5 * hv_non + 0.5 * c_non
    else:
        c_non = None; NBS = hv_non
    # tract-level burden (for recognition)
    H = tract_harm(V); hv = shares(H); c = cost_share(name)
    burden = hv if c is None else {t: 0.5 * hv[t] + 0.5 * c[t] for t in ids}
    RJI = sum(SVI[t] * burden[t] for t in ids) / SVI_MEAN
    JUST[name] = dict(H=H, harm_share=hv, cost_share=c, burden=burden, NBS=NBS, harm_nonadopter=hv_non,
                      cost_nonadopter=c_non, RJI=RJI, VWH=sum(SVI[t] * H[t] for t in ids),
                      H_total=h_non + h_ev)

# cost-causation: share of a socialised BESS cost paid by tracts with no EV adopters
ev_tracts = {sim.TRACT[n] for n in sim.EV_NODES}
nonadopter_share = sum(cons[t] for t in ids if t not in ev_tracts) / sum(cons.values())

json.dump(dict(worst_id=worst_id, worst=dict((k, v) for k, v in W.items() if k != "V"),
               solutions={k: {kk: vv for kk, vv in v.items()} for k, v in RES.items()},
               SVI=SVI, SVI_components={k: dict(zip(ids, map(float, v))) for k, v in comp.items()},
               justice=JUST, tract_consumption_kW=cons, nonadopter_cost_share=nonadopter_share,
               tou_shift=TOU_SHIFT, bess_h=BESS_H),
          open(os.path.join(OUT, "mitigation_justice.json"), "w"), indent=1, default=float)

for k, s in RES.items():
    print(f"{k:32s} P={s['P_sub']:7.1f} Q={s['Q_sub']:6.1f} loss={s['P_loss']:6.1f} "
          f"Vmax={s['V_max']:.4f} Vmin={s['V_min']:.4f}({s['V_min_node']}) out={s['n_out']} "
          f"XFM1={s['XFM1_kVA']:.0f} EV={s['P_ev']:.0f} BESS={s['P_storage']:.0f} {s['nodes_out']}")
print("SVI", {t: round(v, 3) for t, v in SVI.items()})
for k, j in JUST.items():
    print(k, "NBS=", round(j["NBS"], 3), "hv_non", round(j["harm_nonadopter"],3), "c_non", j["cost_nonadopter"], "RJI=", round(j["RJI"], 3), "VWH=", round(j["VWH"], 2),
          "H=", {t: round(v, 2) for t, v in j["H"].items()}, "burden=", {t: round(v, 3) for t, v in j["burden"].items()})
print("non-adopter share of socialised cost", round(nonadopter_share, 3), cons)

# ---------- figures ----------
nodes = sim.NODES
fig, ax = plt.subplots(figsize=(7.2, 2.5))
cols = ["#8a8984", C3[1], C3[2], C3[0]]
for (name, c) in zip(list(SOL)[:4], cols):
    ax.plot(nodes, [min(RES[name]["V"][n]) for n in nodes], color=c, lw=2, marker="o", ms=3, label=name)
limit_lines(ax)
ax.set_xticks(range(len(nodes))); ax.set_xticklabels(nodes, rotation=90)
ax.set_ylabel("Lowest phase voltage (p.u.)"); ax.set_xlabel("Node")
ax.legend(ncol=2, frameon=False, loc="lower left")
fig.savefig(os.path.join(FIG, "fig_IID_mitigation.png")); plt.close(fig)

fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.3))
x = np.arange(len(ids))
names = list(MEAS); short = ["Worst", "S1", "S2", "S3", "S3-EV"]
xm = np.arange(len(names)); w = 0.36
axs[0].bar(xm - w/2, [JUST[n]["NBS"] for n in names], w*0.92, color=C3[0], label="NBS (distributional)")
axs[0].bar(xm + w/2, [JUST[n]["RJI"] for n in names], w*0.92, color=C3[1], label="RJI (recognition)")
for xi, n in zip(xm, names):
    axs[0].text(xi - w/2, JUST[n]["NBS"] + 0.02, f"{JUST[n]['NBS']:.2f}", ha="center", fontsize=6, color=GREY)
    axs[0].text(xi + w/2, JUST[n]["RJI"] + 0.02, f"{JUST[n]['RJI']:.2f}", ha="center", fontsize=6, color=GREY)
axs[0].set_xticks(xm); axs[0].set_xticklabels(short); axs[0].set_ylim(0, 1.05)
axs[0].set_ylabel("Index (lower = fairer)"); axs[0].set_title("Energy-justice metrics")
axs[0].legend(frameon=False, fontsize=6.5, loc="upper left")
axs[1].bar(x, [SVI[t] for t in ids], 0.55, color=SEQ[2])
for xi, t in zip(x, ids):
    axs[1].text(xi, SVI[t] + 0.01, f"{SVI[t]:.2f}", ha="center", fontsize=6.5, color=GREY)
axs[1].set_xticks(x); axs[1].set_xticklabels(ids); axs[1].set_xlabel("Census tract")
axs[1].set_ylabel("SVI (0–1)"); axs[1].set_title("Social vulnerability index"); axs[1].set_ylim(0, 1)
fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_IIE_justice.png")); plt.close(fig)
