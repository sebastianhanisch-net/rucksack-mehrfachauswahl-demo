"""Gibt die Kennzahlen aus rma_eingefroren.json aus (zum Schreiben der README; jede Zahl der README steht hier mit Zähler und Nenner).
Aufruf: <python> -X utf8 -B tools/rma_zeige_daten.py < /dev/null"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import rma_daten as DA  # noqa: E402
import rma_instanzen as G  # noqa: E402

lade = DA.lade()
print("== B1 Hülle ändert das Optimum (je Familie, Reihe A | B | A+B); Verlust im Mittel über alle Instanzen; größter Verlust ==")
for fam in G.FAMILIEN:
    teile = []
    for r in ("A", "B"):
        s = DA.summen((r,), fam=fam)
        teile.append(f"{r}: {s['geaendert']} von {s['m']} ({s['geaendert'] / s['m']:.3f}), Verlust-Mittel {s['verlust_sum'] / s['m']:.5f}, größter {s['verlust_max']:.3f}")
    s = DA.summen(fam=fam)
    print(f"{fam:15s} " + " | ".join(teile) + f" | A+B: {s['geaendert']} von {s['m']} ({s['geaendert'] / s['m']:.3f}), Verlust {s['verlust_sum'] / s['m']:.5f}, größter {s['verlust_max']:.3f}")
print("\n== B1 je k (A+B) ==")
for fam in G.FAMILIEN:
    zeile = f"{fam:15s}"
    for k in DA.KS:
        s = DA.summen(fam=fam, k=k)
        zeile += f" | k={k}: {s['geaendert']}/{s['m']} ({100 * s['geaendert'] / s['m']:.1f} %), Verlust {100 * s['verlust_sum'] / s['m']:.3f} %"
    print(zeile)
print("\n== B1 je k und Reihe (nur Anteile in %) ==")
for fam in ("s_foermig", "gestuft", "konkav_rausch", "gemischt"):
    for k in DA.KS:
        a = DA.summen(("A",), fam=fam, k=k)
        b = DA.summen(("B",), fam=fam, k=k)
        print(f"{fam:14s} k={k:2d}: A {100 * a['geaendert'] / a['m']:.1f} %  B {100 * b['geaendert'] / b['m']:.1f} %")
print("\n== B1 gepoolt über alle nicht konkaven Familien und alle Instanzen ==")
alle = DA.summen()
print(f"alle: geaendert {alle['geaendert']} von {alle['m']}; Verlust-Mittel alle Familien {alle['verlust_sum'] / alle['m']:.5f}")
print("\n== B2 Eingriff: Dominanz entfernt mindestens eine Stufe; Hülle über Dominanz hinaus; je Familie A+B ==")
for fam in G.FAMILIEN:
    for r in ("A", "B"):
        s = DA.summen((r,), fam=fam)
        print(f"{fam:15s} {r}: Dominanz {s['dom_aktiv']} von {s['m']} | Hülle+ {s['hull_plus']} von {s['m']} | geändert unter Hülle+ {s['geaendert']} von {s['hull_plus']}"
              f" | entfernter Anteil Dominanz {(s['N'] - s['Nu']) / s['N']:.3f}, Hülle einschl. Dominanz {(s['N'] - s['Nh']) / s['N']:.3f}")
for r in ("A", "B"):
    s = DA.summen((r,))
    print(f"Summe Reihe {r}: Dominanz entfernt etwas in {s['dom_aktiv']} von {s['m']}; Dominanz ändert das Optimum in {s['dom_geaendert']}")
k_ = [DA.summen((r,), fam=f) for r in ("A", "B") for f in ("konkav", "konkav_einheit")]
print("konkav + konkav_einheit: Hülle+ in", sum(x["hull_plus"] for x in k_), "von", sum(x["m"] for x in k_), "; Dominanz in", sum(x["dom_aktiv"] for x in k_))
print("\n== B2 Schranke in den Reihen (Startwert Greedy mit Weiterfüllen | Hüllen-DP), je Reihe und gesamt ==")
for r in ("A", "B", None):
    s = DA.summen(("A", "B") if r is None else (r,))
    print(f"Reihe {r}: alle Stufen fallen: Greedy {s['g_alle']} von {s['m']}, Hüllen-DP {s['h_alle']} von {s['m']}; Schranke allein Greedy {s['g_schr'] / s['g_uebrig']:.3f},"
          f" Hüllen-DP {s['h_schr'] / s['h_uebrig']:.3f}; DP-Zellen / volle DP: Dominanz {s['zellen_und'] / s['zellen_voll']:.3f}, Hülle {s['zellen_hull'] / s['zellen_voll']:.3f},"
          f" Greedy-Start {s['g_zellen'] / s['zellen_voll']:.3f}, Hüllen-DP-Start {s['h_zellen'] / s['zellen_voll']:.3f}")
print("\n== Greedy auf der Hülle je Familie (A+B): abgerundet | mit Weiterfüllen exakt ==")
for fam in G.FAMILIEN:
    s = DA.summen(fam=fam)
    print(f"{fam:15s} {s['g0_exakt']} | {s['g1_exakt']} von {s['m']}")
print("\n== Größte Instanz je Reihe ==")
for r in ("A", "B"):
    s = DA.summen((r,))
    print(r, s["max_zellen"], "Zellen, N =", s["max_zellen_N"], ", c =", s["max_zellen_c"])
print("\n== Startwerte (720 Instanzen) ==")
for name, v in DA.startwert_tabelle().items():
    print(f"{name:25s} Schranke allein {v['schranke_allein']:.3f} | zu schwer {v['zu_schwer']:.3f} | alle fallen {v['alle']} von {v['n']} | Zellen/voll {v['zellen']:.3f} | " +
          " ".join(f"{f[:5]} {x:.3f}" for f, x in v["je_fam"].items()))
print("\n== Schrittweiten (360 je Regel) ==")
for sw, (ab, wf, m, hs) in DA.schrittweiten_tabelle().items():
    print(f"{sw:13s} abgerundet {ab} von {m}, mit Weiterfüllen {wf} von {m}; Hülle streicht in {hs}")
for sw, je_k in lade["schritt"]["je_regel_und_k"].items():
    print(sw, {k: (v["exakt_ab"], v["exakt_wf"], v["m"]) for k, v in je_k.items()})
print("\n== MILP ==")
for r, v in lade["milp"]["reihen"].items():
    print(r, {k: v[k] for k in v if k != "knoten_median_je_fam_k"}, "Knoten-Median je (Familie, k):", sorted(set(v["knoten_median_je_fam_k"])), "Zellen", len(v["knoten_median_je_fam_k"]))
print("\n== Voreinstellungen ==")
for name, p in lade["presets"].items():
    s1 = p["je_seed"][0]
    gea = [x.get("geaendert", x.get("exakt_ab")) for x in p["je_seed"]]
    print(f"{name:40s} Seed 1: {s1['kat']} {({k: v for k, v in s1.items() if k not in ('seed', 'kat')})}; 100 Seeds: {p['kategorien']}; Spanne {min(gea)} bis {max(gea)}")
