"""Follow-up checks on sim.py, on the test section (800 m to the end):
1) pure pursuit with longer look-ahead: does it survive more delay, and what does it cost?
2) MPC that believes the wrong dead time.
3) MPC that knows no dead time, with gentler weights than the tuned ones.

usage: robustness.py poses_05.txt oxts_timestamps.txt
"""
import sys

from sim import load_reference, make, simulate

ref = load_reference(sys.argv[1], sys.argv[2])
TEST = (800.0, None)


def fmt(r):
    return "LOST" if r["lost"] else f"p95 {r['p95']:.3f} max {r['max']:.3f} rate {r['steer_rate']:.3f}"


for p in [(0.4, 2.0), (0.6, 4.0), (0.9, 6.0), (1.2, 6.0), (1.5, 8.0)]:
    for speed in (1.0, 1.5):
        for delay in (0.1, 0.2, 0.3):
            print("pp", p, speed, delay, fmt(simulate(ref, make("pp", p), delay, speed, *TEST)), flush=True)
for believed in (0.1, 0.2, 0.3):
    for speed in (1.0, 1.5):
        for delay in (0.1, 0.2, 0.3):
            r = simulate(ref, make("mpc", (10.0, 10.0, 100.0), believed), delay, speed, *TEST)
            print("mpc believes", believed, speed, delay, fmt(r), flush=True)
for speed in (1.0, 1.5):
    for delay in (0.0, 0.1, 0.2, 0.3):
        r = simulate(ref, make("mpc", (1.0, 10.0, 1000.0), 0.0), delay, speed, *TEST)
        print("mpc blind, gentle", speed, delay, fmt(r), flush=True)
