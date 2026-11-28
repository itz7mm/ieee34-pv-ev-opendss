"""Generate the OpenDSS master file for the EE434 IEEE 34-node project model.

Project rules applied (Course Project, Sec. 3.1):
  * Substation = ideal (very stiff) voltage source at node 800, 24.9 kV, 1.05 pu
    (the 69/24.9 kV substation transformer is removed).
  * Distributed loads are lumped as spot loads at the DOWNSTREAM node of each section.
  * Load types follow the IEEE data: Y/D connection, PQ (model 1), Z (model 2), I (model 5).
  * Regulators use OpenDSS built-in RegControl with the IEEE settings.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_CODE = {"PQ": 1, "Z": 2, "I": 5}

# (name, bus, conn, type, {phase: (kW, kvar)})
# For Delta loads, phase 1=AB, 2=BC, 3=CA.
SPOT = [
    ("S860", "860", "Y", "PQ", {1: (20, 16), 2: (20, 16), 3: (20, 16)}),
    ("S840", "840", "Y", "I", {1: (9, 7), 2: (9, 7), 3: (9, 7)}),
    ("S844", "844", "Y", "Z", {1: (135, 105), 2: (135, 105), 3: (135, 105)}),
    ("S848", "848", "D", "PQ", {1: (20, 16), 2: (20, 16), 3: (20, 16)}),
    ("S830", "830", "D", "Z", {1: (10, 5), 2: (10, 5), 3: (25, 10)}),
    ("S890", "890", "D", "I", {1: (150, 75), 2: (150, 75), 3: (150, 75)}),
]
# Distributed loads: (from, to, conn, type, {phase: (kW, kvar)}) -> lumped at 'to'
DIST = [
    ("802", "806", "Y", "PQ", {2: (30, 15), 3: (25, 14)}),
    ("808", "810", "Y", "I", {2: (16, 8)}),
    ("818", "820", "Y", "Z", {1: (34, 17)}),
    ("820", "822", "Y", "PQ", {1: (135, 70)}),
    ("816", "824", "D", "I", {2: (5, 2)}),
    ("824", "826", "Y", "I", {2: (40, 20)}),
    ("824", "828", "Y", "PQ", {3: (4, 2)}),
    ("828", "830", "Y", "PQ", {1: (7, 3)}),
    ("854", "856", "Y", "PQ", {2: (4, 2)}),
    ("832", "858", "D", "Z", {1: (7, 3), 2: (2, 1), 3: (6, 3)}),
    ("858", "864", "Y", "PQ", {1: (2, 1)}),
    ("858", "834", "D", "PQ", {1: (4, 2), 2: (15, 8), 3: (13, 7)}),
    ("834", "860", "D", "Z", {1: (16, 8), 2: (20, 10), 3: (110, 55)}),
    ("860", "836", "D", "PQ", {1: (30, 15), 2: (10, 6), 3: (42, 22)}),
    ("836", "840", "D", "I", {1: (18, 9), 2: (22, 11)}),
    ("862", "838", "Y", "PQ", {2: (28, 14)}),
    ("842", "844", "Y", "PQ", {1: (9, 5)}),
    ("844", "846", "Y", "PQ", {2: (25, 12), 3: (20, 11)}),
    ("846", "848", "Y", "PQ", {2: (23, 11)}),
]
DELTA_NODES = {1: "1.2", 2: "2.3", 3: "3.1"}

LINES = """
New Line.L1   Phases=3 Bus1=800.1.2.3  Bus2=802.1.2.3  LineCode=300 Length=2.58  units=kft
New Line.L2   Phases=3 Bus1=802.1.2.3  Bus2=806.1.2.3  LineCode=300 Length=1.73  units=kft
New Line.L3   Phases=3 Bus1=806.1.2.3  Bus2=808.1.2.3  LineCode=300 Length=32.23 units=kft
New Line.L4   Phases=1 Bus1=808.2      Bus2=810.2      LineCode=303 Length=5.804 units=kft
New Line.L5   Phases=3 Bus1=808.1.2.3  Bus2=812.1.2.3  LineCode=300 Length=37.5  units=kft
New Line.L6   Phases=3 Bus1=812.1.2.3  Bus2=814.1.2.3  LineCode=300 Length=29.73 units=kft
New Line.L7   Phases=3 Bus1=814r.1.2.3 Bus2=850.1.2.3  LineCode=301 Length=0.01  units=kft
New Line.L8   Phases=1 Bus1=816.1      Bus2=818.1      LineCode=302 Length=1.71  units=kft
New Line.L9   Phases=3 Bus1=816.1.2.3  Bus2=824.1.2.3  LineCode=301 Length=10.21 units=kft
New Line.L10  Phases=1 Bus1=818.1      Bus2=820.1      LineCode=302 Length=48.15 units=kft
New Line.L11  Phases=1 Bus1=820.1      Bus2=822.1      LineCode=302 Length=13.74 units=kft
New Line.L12  Phases=1 Bus1=824.2      Bus2=826.2      LineCode=303 Length=3.03  units=kft
New Line.L13  Phases=3 Bus1=824.1.2.3  Bus2=828.1.2.3  LineCode=301 Length=0.84  units=kft
New Line.L14  Phases=3 Bus1=828.1.2.3  Bus2=830.1.2.3  LineCode=301 Length=20.44 units=kft
New Line.L15  Phases=3 Bus1=830.1.2.3  Bus2=854.1.2.3  LineCode=301 Length=0.52  units=kft
New Line.L16  Phases=3 Bus1=832.1.2.3  Bus2=858.1.2.3  LineCode=301 Length=4.9   units=kft
New Line.L17  Phases=3 Bus1=834.1.2.3  Bus2=860.1.2.3  LineCode=301 Length=2.02  units=kft
New Line.L18  Phases=3 Bus1=834.1.2.3  Bus2=842.1.2.3  LineCode=301 Length=0.28  units=kft
New Line.L19  Phases=3 Bus1=836.1.2.3  Bus2=840.1.2.3  LineCode=301 Length=0.86  units=kft
New Line.L20  Phases=3 Bus1=836.1.2.3  Bus2=862.1.2.3  LineCode=301 Length=0.28  units=kft
New Line.L21  Phases=3 Bus1=842.1.2.3  Bus2=844.1.2.3  LineCode=301 Length=1.35  units=kft
New Line.L22  Phases=3 Bus1=844.1.2.3  Bus2=846.1.2.3  LineCode=301 Length=3.64  units=kft
New Line.L23  Phases=3 Bus1=846.1.2.3  Bus2=848.1.2.3  LineCode=301 Length=0.53  units=kft
New Line.L24  Phases=3 Bus1=850.1.2.3  Bus2=816.1.2.3  LineCode=301 Length=0.31  units=kft
New Line.L25  Phases=3 Bus1=852r.1.2.3 Bus2=832.1.2.3  LineCode=301 Length=0.01  units=kft
New Line.L26  Phases=1 Bus1=854.2      Bus2=856.2      LineCode=303 Length=23.33 units=kft
New Line.L27  Phases=3 Bus1=854.1.2.3  Bus2=852.1.2.3  LineCode=301 Length=36.83 units=kft
New Line.L28  Phases=1 Bus1=858.1      Bus2=864.1      LineCode=303 Length=1.62  units=kft
New Line.L29  Phases=3 Bus1=858.1.2.3  Bus2=834.1.2.3  LineCode=301 Length=5.83  units=kft
New Line.L30  Phases=3 Bus1=860.1.2.3  Bus2=836.1.2.3  LineCode=301 Length=2.68  units=kft
New Line.L31  Phases=1 Bus1=862.2      Bus2=838.2      LineCode=304 Length=4.86  units=kft
New Line.L32  Phases=3 Bus1=888.1.2.3  Bus2=890.1.2.3  LineCode=300 Length=10.56 units=kft
"""

EQUIP = """
! In-line transformer XFM-1 24.9/4.16 kV, 500 kVA, R=1.9 %, X=4.08 %
New Transformer.XFM1 Phases=3 Windings=2 Xhl=4.08
~ wdg=1 bus=832 conn=wye kv=24.9 kva=500 %r=0.95
~ wdg=2 bus=888 conn=wye kv=4.16 kva=500 %r=0.95

! Shunt capacitors (100 and 150 kvar per phase)
New Capacitor.C844 Bus1=844 Phases=3 kVAR=300 kV=24.9
New Capacitor.C848 Bus1=848 Phases=3 kVAR=450 kV=24.9

! Voltage regulators: three single-phase units each, built-in RegControl, IEEE settings
"""
for reg, (b1, b2, vreg, R, X) in {"reg1": ("814", "814r", 122, 2.7, 1.6),
                                  "reg2": ("852", "852r", 124, 2.5, 1.5)}.items():
    for ph, p in zip("abc", "123"):
        EQUIP += (f"New Transformer.{reg}{ph} phases=1 windings=2 bank={reg} buses=({b1}.{p} {b2}.{p}) "
                  f"conns='wye wye' kvs='14.376 14.376' kvas='20000 20000' XHL=0.01 %loadloss=0.0001\n"
                  f"New RegControl.c{reg}{ph} transformer={reg}{ph} winding=2 vreg={vreg} band=2 "
                  f"ptratio=120 ctprim=100 R={R} X={X} maxtapchange=16\n")


def load_lines():
    out = []
    items = [(n, b, c, t, ph) for (n, b, c, t, ph) in SPOT]
    items += [(f"D{f}_{to}", to, c, t, ph) for (f, to, c, t, ph) in DIST]
    for name, bus, conn, typ, phases in items:
        for ph, (kw, kvar) in phases.items():
            if conn == "Y":
                nodes, kv, cn = f"{ph}", 14.376, "wye"
            else:
                nodes, kv, cn = DELTA_NODES[ph], 24.9, "delta"
            if bus == "890":
                kv = 4.16 if conn == "D" else 2.4017
            out.append(f"New Load.{name}_{'abc'[ph-1]} Bus1={bus}.{nodes} Phases=1 Conn={cn} "
                       f"Model={MODEL_CODE[typ]} kV={kv} kW={kw} kvar={kvar} Vminpu=0.70 Vmaxpu=1.30")
    return "\n".join(out)


def write_master(path=os.path.join(HERE, "IEEE34_project.dss")):
    txt = f"""! EE434 Course Project - IEEE 34-node test feeder (project model)
Clear
Set DefaultBaseFrequency=60
! Ideal substation source at node 800: 24.9 kV, 1.05 pu (IEEE base case), very stiff
New Circuit.IEEE34 bus1=800 basekv=24.9 pu=1.05 angle=0 MVAsc3=1e7 MVAsc1=1e7
Redirect IEEE34_LineCodes.dss
{LINES}
{EQUIP}
! Loads (distributed loads lumped at downstream node)
{load_lines()}

Set VoltageBases=[24.9, 4.16]
CalcVoltageBases
Set MaxControlIter=100
Set MaxIterations=100
"""
    open(path, "w").write(txt)
    return path


if __name__ == "__main__":
    print(write_master())
