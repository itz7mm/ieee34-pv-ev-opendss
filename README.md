# Impact of Solar PV and EV Charging on the IEEE 34-Node Distribution Feeder

Power-flow study of the **IEEE 34-node test feeder** with rooftop solar PV and electric-vehicle (EV) charging, built in **OpenDSS driven from Python** and cross-validated in **MATLAB/Simulink**. The study covers load-level analysis, conservation voltage reduction (CVR), PV hosting, time-of-day PV for Jazan (Saudi Arabia), EV demand, mitigation of the worst case, and an energy-justice assessment.

*Course project – EE434 Advanced Power Systems, Jazan University (November 2026).*

![Feeder map](figures/figA_feeder_map.png)

## Key results

| Item | Result |
|---|---|
| Model vs IEEE published voltages (published regulator taps) | max error **0.0006 p.u.** |
| OpenDSS vs Simulink phasor model (base case) | max difference **0.019 p.u.**, same violations (nodes 814, 890) |
| CVR, −5 % source voltage | −5.6 % active power with taps locked; only −0.4 % with regulators active |
| PV at 80 %, light load | 411 kW reverse flow, 1.072 p.u. upstream of Reg-1 |
| Worst case (20 % PV, 5:30 pm, 100 % EV) | 11 nodes out of ±5 %, 0.721 p.u., transformer XFM-1 at **209 %**, 749 kW losses |
| Best mitigation: TOU tariff (40 % shift) + 300 kW / 900 kWh battery at node 890 | 2 nodes out, 0.928 p.u., losses −58 %, XFM-1 at 97 % |
| Energy justice | Battery funded by an EV tariff gives the lowest non-adopter burden (NBS 0.31) |

![Mitigation](figures/fig_IID_mitigation.png)

## Method

- **Network:** IEEE 34-node data (line configurations 300–304, XFM-1, capacitors, two regulators with RegControl), ideal 1.05 p.u. source at node 800, distributed loads lumped at the downstream node, ZIP load types from the IEEE data.
- **PV:** ideal three-phase current source in parallel with a large resistance (OpenDSS `Isource` + 10^8 Ω), angle aligned to the local voltage for unity power factor, 10 three-phase nodes; output scaled by clear-sky irradiance (Haurwitz model) for 21 June in Jazan.
- **EV:** aggregate constant-power loads at 10 nodes chosen from census-tract income and home-ownership data.
- **Validation:** IEEE published results and the Simulink phasor IEEE 34-node model (A. Suresh & S. Kamalasadan, MATLAB File Exchange 123225) run at 70 / 100 / 150 % load.
- **Energy justice:** Non-adopter Burden Share (distributional) and a vulnerability-weighted Recognition Justice Index.

![Validation](figures/figA_validation.png)

## Repository layout

```
model/       OpenDSS network files and Python scripts
  build_model.py            generates IEEE34_project.dss
  sim.py                    PV/EV elements, solver, result extraction
  irradiance.py             clear-sky irradiance (Steps 1–6)
  run_part1.py              model check, load levels, CVR, PV at rated output
  run_part2.py              12 PV/EV scenarios
  run_mitigation_justice.py worst case, mitigation, justice metrics
  run_simulink_compare.py   OpenDSS vs Simulink vs IEEE
  scenarios/*.dss           stand-alone OpenDSS scripts (worst case, best solution)
simulink/    MATLAB script and results of the Simulink cross-validation
results/     every number used in the study (JSON / CSV)
figures/     plots and screenshots
```

## How to run

```bash
pip install -r requirements.txt
cd model
python build_model.py
python run_part1.py
python run_part2.py
python run_mitigation_justice.py
python run_simulink_compare.py
```

![Command Prompt run](figures/figA_console_win.png)

## Tools

OpenDSS (opendssdirect.py) · Python (NumPy, Matplotlib) · MATLAB/Simulink R2023a (Specialized Power Systems)

## References

1. IEEE PES Distribution Test Feeders – 34-node test feeder.
2. A. Suresh, S. Kamalasadan, *IEEE 34 Bus Distribution Feeder – Phasor Simulink Model*, MATLAB Central File Exchange 123225.
3. EPRI, OpenDSS; DSS-Extensions, opendssdirect.py.

## Author

**Mohammed Saadi** – Electrical Engineering, Jazan University
