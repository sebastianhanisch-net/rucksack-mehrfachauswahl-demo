"""Misst die Live-Rechenzeit der Oberfläche an den Reglerrändern (Satz aus 30 Instanzen, Experiment 1 und 2, Experiment 3 an einer Instanz).

Aufruf: <python> -X utf8 -B tools/rma_zeit.py < /dev/null      (OMP_NUM_THREADS=1). Zeiten sind plattform- und lastabhängig: nur zur Planung der Zeitgrenze, nie in einem Test."""
import os
import sys
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))

import rma_evaluation as E  # noqa: E402


def zeit(f, *args, wiederholungen=3):
    ts = []
    for _ in range(wiederholungen):
        t0 = time.perf_counter()
        f(*args)
        ts.append(time.perf_counter() - t0)
    return min(ts), max(ts)


for fam in ("s_foermig", "gestuft", "konkav_rausch", "gemischt"):
    for k, phi10, dw in ((10, 5, 20), (30, 8, 100), (30, 2, 5), (3, 5, 20)):
        lo, hi = zeit(E.satz_streichen, fam, k, phi10, dw, 1)
        print(f"Experiment 1 {fam:14s} k={k:2d} phi={phi10 / 10:.1f} dwmax={dw:3d}: {lo:.2f} bis {hi:.2f} s", flush=True)
for sw in ("einheit", "klassenweise", "zufall_1_20"):
    for k, phi10 in ((10, 5), (30, 8)):
        lo, hi = zeit(E.satz_greedy, sw, k, phi10, 1)
        print(f"Experiment 2 {sw:14s} k={k:2d} phi={phi10 / 10:.1f}: {lo:.2f} bis {hi:.2f} s", flush=True)
klassen, c = E.instanz_satz("gemischt", 30, 8, 100, 1, 0)
a = E.analysiere(klassen, c)
lo, hi = zeit(lambda: [E.schranke_auswerten(a, s) for s in E.startwerte(a).values()])
print(f"Experiment 3 (alle sieben Startwerte, k=30, phi=0,8, dwmax=100): {lo:.2f} bis {hi:.2f} s; N = {a.N}, c = {a.c}")
