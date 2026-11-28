"""Clear-sky irradiance for Jazan on 21 June (project Sec. 4.1, Steps 1-6, Haurwitz model)."""
import numpy as np

LAT, LON, LSTD, N = 16.89, 42.55, 45.0, 172
d2r = np.radians


def irradiance(t_local_h, lat=LAT, lon=LON, n=N):
    delta = 23.45 * np.sin(d2r(360 * (284 + n) / 365))                    # Step 1
    B = 360 * (n - 81) / 364
    eot = 9.87 * np.sin(d2r(2 * B)) - 7.53 * np.cos(d2r(B)) - 1.5 * np.sin(d2r(B))  # Step 2
    t_solar = t_local_h + (4 * (lon - LSTD) + eot) / 60                    # Step 3
    omega = 15 * (t_solar - 12)                                            # Step 4
    cosz = (np.sin(d2r(lat)) * np.sin(d2r(delta))
            + np.cos(d2r(lat)) * np.cos(d2r(delta)) * np.cos(d2r(omega)))  # Step 5
    S = 1098 * cosz * np.exp(-0.057 / cosz) if cosz > 0 else 0.0           # Step 6
    return dict(t_local=t_local_h, delta=delta, B=B, EoT=eot, t_solar=t_solar, omega=omega,
                cos_z=cosz, zenith=np.degrees(np.arccos(cosz)), elevation=90 - np.degrees(np.arccos(cosz)),
                S=S, ratio=S / 1000)


if __name__ == "__main__":
    for t in (11.0, 17.5):
        r = irradiance(t)
        print({k: round(float(v), 4) for k, v in r.items()})
