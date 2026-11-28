"""Simulation engine for the EE434 project (OpenDSS via opendssdirect.py)."""
import os
import numpy as np
import opendssdirect as dss

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.join(HERE, "IEEE34_project.dss")

SBASE_KVA = 1000.0
IBASE = {24.9: SBASE_KVA / (np.sqrt(3) * 24.9), 4.16: SBASE_KVA / (np.sqrt(3) * 4.16)}

# IEEE 34 nodes reported (regulator output buses 814r/852r are internal and excluded)
NODES = ["800", "802", "806", "808", "810", "812", "814", "850", "816", "818", "820", "822",
         "824", "826", "828", "830", "854", "856", "852", "832", "858", "864", "834", "842",
         "844", "846", "848", "860", "836", "840", "862", "838", "888", "890"]

TRACT = {}
for t, ns in {101: ["800", "802", "806", "808", "810"],
              103: ["812", "814", "850"],
              104: ["816", "818", "820", "822", "824", "826"],
              102: ["828", "830", "854", "852", "856"],
              105: ["832", "858", "864", "834", "842", "844", "846", "848", "860", "888"],
              106: ["890", "836", "862", "838", "840"]}.items():
    for n in ns:
        TRACT[n] = t

PV_NODES = ["806", "812", "824", "828", "830", "844", "848", "860", "840", "890"]
EV_NODES = ["828", "830", "856", "890", "836", "840", "838", "822", "824", "826"]


def compile_model():
    cwd = os.getcwd()
    os.chdir(HERE)
    dss.Text.Command(f"Compile [{MASTER}]")
    os.chdir(cwd)
    dss.Text.Command("Set ControlMode=Static")


def rated_load_totals():
    P = Q = 0.0
    for name in dss.Loads.AllNames():
        dss.Loads.Name(name)
        if name.startswith("ev_"):
            continue
        P += dss.Loads.kW()
        Q += dss.Loads.kvar()
    return P, Q


def node_base_kw():
    """Rated (base-case) active power per node from the general loads."""
    out = {}
    for name in dss.Loads.AllNames():
        if name.startswith("ev_"):
            continue
        dss.Loads.Name(name)
        dss.Circuit.SetActiveElement(f"Load.{name}")
        bus = dss.CktElement.BusNames()[0].split(".")[0]
        out[bus] = out.get(bus, 0.0) + dss.Loads.kW()
    return out


R_SHUNT = 1.0e8   # ohm per phase: "large resistance" in parallel with each PV current source (<0.1 kW total)


def add_pv(total_kw, nodes=PV_NODES, scale=1.0):
    """PV = ideal 3-phase current source in parallel with a large resistance (project brief).
    Current magnitude = rated power at nominal voltage x irradiance ratio (scale = S/1000);
    its angle is aligned with the local phase-A voltage in solve() -> unity power factor.
    Temperature and inverter losses ignored."""
    per = total_kw / len(nodes)
    for n in nodes:
        kv = 4.16 if n == "890" else 24.9
        amps = per * scale / (np.sqrt(3) * kv)          # kW / kV -> A (per phase)
        dss.Text.Command(f"New Isource.pv_{n} bus1={n} phases=3 amps={amps:.6f} angle=0 sequence=pos")
        dss.Text.Command(f"New Reactor.rpv_{n} bus1={n} phases=3 conn=wye R={R_SHUNT} X=0")
    return per


def _align_pv_angles():
    """Set each PV current-source angle to its node's phase-A voltage angle (unity pf). Returns max change."""
    worst = 0.0
    for name in dss.Isource.AllNames():
        if not name.startswith("pv_"):
            continue
        dss.Isource.Name(name)
        dss.Circuit.SetActiveBus(name[3:])
        ang = dss.Bus.puVmagAngle()[1]
        worst = max(worst, abs(ang - dss.Isource.AngleDeg()))
        dss.Isource.AngleDeg(ang)
    return worst


def add_ev(pen, nodes=EV_NODES, base_kw=None):
    """Aggregate EV load: constant power, unity pf, split equally over available phases."""
    base_kw = base_kw or node_base_kw()
    total = 0.0
    for n in nodes:
        p = pen * base_kw[n]
        total += p
        phs = phases_at(n)
        kv_ln = (4.16 if n == "890" else 24.9) / np.sqrt(3)
        for ph in phs:
            dss.Text.Command(
                f"New Load.ev_{n}_{ph} bus1={n}.{ph} phases=1 conn=wye kV={kv_ln:.4f} "
                f"kW={p/len(phs):.4f} pf=1 model=1 Vminpu=0.7 Vmaxpu=1.3")
    return total


def phases_at(bus):
    dss.Circuit.SetActiveBus(bus)
    return [int(x) for x in dss.Bus.Nodes()]


def solve(loadmult=1.0, src_pu=None, lock_taps=False):
    dss.Solution.LoadMult(loadmult)
    if src_pu is not None:
        dss.Vsources.Name("source")
        dss.Vsources.PU(src_pu)
    dss.Text.Command("Set ControlMode=OFF" if lock_taps else "Set ControlMode=Static")
    dss.Solution.Solve()
    for _ in range(30):                     # outer loop: keep PV current in phase with voltage
        if _align_pv_angles() < 1e-3:
            break
        dss.Solution.Solve()
    assert dss.Solution.Converged(), "power flow did not converge"


def node_voltages():
    """dict node -> list of phase magnitudes (pu)."""
    out = {}
    for n in NODES:
        dss.Circuit.SetActiveBus(n)
        pu = dss.Bus.puVmagAngle()[0::2]
        out[n] = list(pu)
    return out


def line_current_pu(line):
    dss.Circuit.SetActiveElement(f"Line.{line}")
    nph = dss.CktElement.NumPhases()
    mags = dss.CktElement.CurrentsMagAng()[0:2 * nph:2]
    return [m / IBASE[24.9] for m in mags]


def taps():
    out = {}
    for r in dss.RegControls.AllNames():
        dss.RegControls.Name(r)
        out[r] = dss.RegControls.TapNumber()
    return out


def summary():
    dss.Circuit.SetActiveElement("Vsource.source")
    pw = dss.CktElement.Powers()
    psub = -sum(pw[0:6:2])
    qsub = -sum(pw[1:6:2])
    p_load = q_load = p_ev = 0.0
    for name in dss.Loads.AllNames():
        dss.Circuit.SetActiveElement(f"Load.{name}")
        p = sum(dss.CktElement.Powers()[0::2][:dss.CktElement.NumConductors()])
        if name.startswith("ev_"):
            p_ev += p
        else:
            p_load += p
    p_pv = 0.0
    for name in dss.Isource.AllNames():          # net PV injection = current source - shunt resistor
        if name.startswith("pv_"):
            dss.Circuit.SetActiveElement(f"Isource.{name}")
            p_pv += -sum(dss.CktElement.Powers()[0::2][:3])
            dss.Circuit.SetActiveElement(f"Reactor.r{name}")
            p_pv -= sum(dss.CktElement.Powers()[0::2][:3])
    p_st = 0.0
    for name in dss.Storages.AllNames():
        dss.Circuit.SetActiveElement(f"Storage.{name}")
        p_st += -sum(dss.CktElement.Powers()[0::2][:3])
    v = node_voltages()
    allv = [x for vals in v.values() for x in vals]
    tol = 1e-4
    outside = [n for n, vals in v.items() if min(vals) < 0.95 - tol or max(vals) > 1.05 + tol]
    ploss = psub + p_pv + p_st - (p_load + p_ev)
    return dict(P_sub=psub, Q_sub=qsub, S_sub=float(np.hypot(psub, qsub)), P_load=p_load,
                P_ev=p_ev, P_pv=p_pv, P_storage=p_st, P_loss=ploss,
                P_loss_dss=dss.Circuit.Losses()[0] / 1000.0,
                V_max=max(allv), V_min=min(allv),
                V_max_node=max(v, key=lambda n: max(v[n])),
                V_min_node=min(v, key=lambda n: min(v[n])),
                n_out=len(outside), nodes_out=outside, XFM1_kVA=xfm1_kva())


def xfm1_kva():
    dss.Circuit.SetActiveElement("Transformer.XFM1")
    p = dss.CktElement.Powers()
    return float(np.hypot(sum(p[0:6:2]), sum(p[1:6:2])))
