"""Part II: Tasks II-A (variable PV), II-B (EV), II-C (12 scenarios)."""
import json, os
import numpy as np
import sim
from irradiance import irradiance

OUT = os.path.join(sim.HERE, "..", "results")


def run_scenario(pv_pen, t_local, ev_pen, extra=None, loadmult=1.0):
    """Base-case load profile + PV at chosen nodes scaled by irradiance + EV load."""
    sim.compile_model()
    P0, Q0 = sim.rated_load_totals(); S0 = float(np.hypot(P0, Q0))
    base_kw = sim.node_base_kw()
    ratio = irradiance(t_local)["ratio"]
    sim.add_pv(pv_pen / 100 * S0, scale=ratio)
    sim.add_ev(ev_pen / 100, base_kw=base_kw)
    if extra:
        extra()
    sim.solve(loadmult=loadmult)
    s = sim.summary()
    s.update(V=sim.node_voltages(), taps=sim.taps(), irr_ratio=ratio)
    return s


if __name__ == "__main__":
    R = {"irradiance": {"11:00 am": irradiance(11.0), "5:30 pm": irradiance(17.5)}}
    T = {}
    sid = 1
    for pv in (20, 50):
        for tname, t in (("11:00 am", 11.0), ("5:30 pm", 17.5)):
            for ev in (20, 50, 100):
                s = run_scenario(pv, t, ev)
                s.update(pv_pen=pv, time=tname, ev_pen=ev)
                T[f"II-{sid}"] = s
                sid += 1
    R["IIC"] = T
    json.dump(R, open(os.path.join(OUT, "part2.json"), "w"), indent=1, default=float)
    for t, r in R["irradiance"].items():
        print(f"Irradiance {t:>8s}: S = {r['S']:7.1f} W/m2  ->  P/Prated = {r['ratio']:.3f}")
    print()
    print(f"{'ID':6s}{'PV%':>5s}{'Time':>10s}{'EV%':>5s}{'Psub kW':>10s}{'Qsub kvar':>11s}"
          f"{'Loss kW':>9s}{'Vmax':>8s}{'Vmin':>8s}{'@node':>7s}{'Out':>5s}")
    print("-" * 84)
    for k, s in T.items():
        print(f"{k:6s}{s['pv_pen']:>5d}{s['time']:>10s}{s['ev_pen']:>5d}{s['P_sub']:>10.1f}{s['Q_sub']:>11.1f}"
              f"{s['P_loss']:>9.1f}{s['V_max']:>8.4f}{s['V_min']:>8.4f}{s['V_min_node']:>7s}{s['n_out']:>5d}")
