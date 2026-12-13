"""Erzeugt `rma_eingefroren.json`: alle Messreihen der Demo (README und App lesen nur diese Datei, tests/test_claims.py rechnet sie nach).

Aufruf (Test-venv, ohne stdin):  <python> -X utf8 -B tools/rma_make_tables.py [--teil reihen|start|schritt|milp|presets] [--check]
  ohne --teil: alle Teile; ohne --check: schreibt (nur die gewählten Teile werden ersetzt, der Rest der Datei bleibt);
  --check: rechnet die gewählten Teile neu und vergleicht mit der Datei (Gleitkommasummen mit relativer Toleranz 1e-9, alles andere exakt; nur die Zeit-
  und Knotenzahlen des MILP als Band), Ausgabe `GESAMT: <n> Prüfungen, <m> Fehler`. Rechenzeit gesamt etwa 10 bis 20 Minuten; ein Rechenprozess, ein Faden.

VORAB FESTGELEGT (vor dem ersten Lauf, 2026-12-13; nichts davon wurde nach den Ergebnissen geändert):
* Zufallsquelle `rma_rng` (SplitMix64); Mess-Seeds ab 100000: Reihe A Basis 100001, Reihe B Basis 100002 (Seed = mix_seed(Basis, Kennung, ...)); Abstimm-Seeds gibt es
  nicht (der Erzeuger hat keinen abgestimmten Parameter); die Zufalls-Seeds der Oberfläche (1 bis 100) liegen unter 100000 und sind keine Mess-Seeds.
* Reihen A und B: 6 Familien × k in {5, 10, 20, 30} × φ in {0,2; 0,5; 0,8} × dwmax in {5, 20, 100} × 40 Instanzen = je 8 640 Instanzen.
  Messgrößen je Instanz: Optimum z* (DP, mit eigenem Prüfer neu gerechnet), Optimum nach Dominanz, Optimum auf der Hülle, Greedy auf der Hülle (zwei Fassungen),
  Schrankentest mit zwei Startwerten (Greedy mit Weiterfüllen, Hüllen-DP); die Dominanz muss das Optimum in jeder Instanz erhalten (Prüfung), der Zielwert des
  Schrankentests ebenso. Eine Verletzung ist ein Fehler, kein Befund.
* Vorab-Regel „Hülle ändert das Optimum“: sichtbar in einer Familie, wenn der Anteil der Instanzen mit z_Hülle < z* mindestens 0,10 beträgt (beide Reihen gepoolt);
  das Stück bleibt eigenständig, wenn das in mindestens zwei der drei reinen Familien (konkav, s_foermig, gestuft) gilt. Das war die Regel des Plans.
* Teil start: 720 Instanzen (6 Familien × 4 k × 3 φ × 10, dwmax 20), sieben Startwerte (0, ⌊z*/2⌋, ⌊0,9 z*⌋, Greedy abgerundet, Greedy mit Weiterfüllen, Hüllen-DP, z*).
  Regel: „der gestrichene Anteil hängt am Startwert“ gilt, wenn der Mittelwert „Schranke allein“ bei Startwert Greedy mit Weiterfüllen mindestens 0,30 über dem bei Startwert 0 liegt.
* Teil schritt: exakt konkave Instanzen, 6 Schrittweiten-Regeln × (4 k × 3 φ × 30) = 360 je Regel. Satz (Skalierung): bei gleicher Schrittweite in allen Maßnahmen ist Greedy
  abgerundet in jeder Instanz exakt (Prüfung). „Einheitsschritte nötig“ gilt als widerlegt, wenn das für alle Schritte 2 und 5 hält.
* Teil milp: die ersten 5 Instanzen jeder Zelle der Reihen A und B (je 1 080): MILP (HiGHS, mip_rel_gap = 0, ein Faden) gegen die DP, Knotenzahl, LP (highs-ds) gegen den LP-Wert der Hülle,
  Zahl der gebrochenen Variablen der Eckpunktlösung.
* Teil presets: je Voreinstellung der Oberfläche Zufalls-Seeds 1 bis 100 (Kategorie je Seed). Eine Voreinstellung ist tauglich, wenn ihr Titel die Kategorie bei Zufalls-Seed 1 und bei
  mindestens 90 der 100 Zufalls-Seeds trifft.
"""
import argparse
import json
import math
import os
import sys
import time

import numpy as np

HIER = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HIER)
sys.path.insert(0, ROOT)

import rma_constants as C  # noqa: E402
import rma_dominanz as D  # noqa: E402
import rma_dp  # noqa: E402
import rma_evaluation as E  # noqa: E402
import rma_instanzen as G  # noqa: E402
import rma_lp as LP  # noqa: E402
import rma_pruefer as PR  # noqa: E402
import rma_schranken as S  # noqa: E402
from rma_rng import SplitMix64, mix_seed  # noqa: E402

JSON_PFAD = os.path.join(ROOT, "rma_eingefroren.json")
KS = [5, 10, 20, 30]
PHIS = [2, 5, 8]
DWS = [5, 20, 100]
REPS = 40
BASEN = {"A": 100001, "B": 100002}
KENNUNG_REIHE = 31
KENNUNG_START = 32
KENNUNG_SCHRITT = 33
MILP_JE_ZELLE = 5


class Zaehler:
    def __init__(self):
        self.n = 0
        self.fehler = 0
        self.meldungen = []

    def pruefung(self, ok, text):
        self.n += 1
        if not ok:
            self.fehler += 1
            if len(self.meldungen) < 30:
                self.meldungen.append(text)


# ------------------------------------------------------------------------------------------------ Teil reihen
def messe_zelle(zaehler, base, fi, fam, k, phi10, dwmax, reps=REPS):
    """Eine Zelle (Familie, k, φ, dwmax) mit `reps` Instanzen: ganzzahlige Summen und Zähler (Gleitkomma nur bei verlust_sum)."""
    zl = dict(fam=fam, k=k, phi=phi10, dw=dwmax, m=0, dom_aktiv=0, hull_plus=0, geaendert=0, dom_geaendert=0, verlust_sum=0.0, verlust_max=0.0,
              N=0, Nu=0, Nh=0, g0_exakt=0, g1_exakt=0, zellen_voll=0, zellen_und=0, zellen_hull=0,
              g_uebrig=0, g_schr=0, g_zellen=0, g_alle=0, h_uebrig=0, h_schr=0, h_zellen=0, h_alle=0, max_zellen=0, max_zellen_N=0, max_zellen_c=0)
    for inst in range(reps):
        rng = SplitMix64(mix_seed(base, KENNUNG_REIHE, fi, k, phi10, dwmax, inst))
        klassen, c = G.gen_instanz(fam, k, phi10, rng, dwmax)
        a = E.analysiere(klassen, c)
        zaehler.pruefung(PR.pruefe_loesung(klassen, c, a.lsg, a.z), f"DP-Lösung ungültig {fam} {k} {phi10} {dwmax} {inst}")
        zaehler.pruefung(a.z_und == a.z, f"Dominanz ändert das Optimum {fam} {k} {phi10} {dwmax} {inst}")
        zaehler.pruefung(a.z_hull <= a.z and a.z <= math.floor(a.lp + 1e-7), f"Hülle oder LP-Wert unstimmig {fam} {k} {phi10} {dwmax} {inst}")
        zaehler.pruefung(a.g0 <= a.g1 <= a.z, f"Greedy-Ordnung {fam} {k} {phi10} {dwmax} {inst}")
        zl["m"] += 1
        zl["dom_aktiv"] += int(a.Nu < a.N)
        zl["hull_plus"] += int(a.Nh < a.Nu)
        zl["geaendert"] += int(a.z_hull < a.z)
        zl["dom_geaendert"] += int(a.z_und != a.z)
        zl["verlust_sum"] += a.verlust
        zl["verlust_max"] = max(zl["verlust_max"], a.verlust)
        zl["N"] += a.N
        zl["Nu"] += a.Nu
        zl["Nh"] += a.Nh
        zl["g0_exakt"] += int(a.g0 == a.z)
        zl["g1_exakt"] += int(a.g1 == a.z)
        zl["zellen_voll"] += a.zellen_voll
        zl["zellen_und"] += a.zellen_und
        zl["zellen_hull"] += a.zellen_hull
        if a.zellen_voll > zl["max_zellen"]:
            zl["max_zellen"], zl["max_zellen_N"], zl["max_zellen_c"] = a.zellen_voll, a.N, c
        for pref, start in (("g", a.g1), ("h", a.z_hull)):
            r = E.schranke_auswerten(a, start)
            zaehler.pruefung(r["ziel"] == a.z, f"Schrankentest verliert den Zielwert {fam} {k} {phi10} {dwmax} {inst} Start {start}")
            zl[pref + "_uebrig"] += r["uebrig"]
            zl[pref + "_schr"] += r["gestrichen"]
            zl[pref + "_zellen"] += r["zellen"]
            zl[pref + "_alle"] += int(r["alle_fallen"])
    zl["verlust_sum"] = round(zl["verlust_sum"], 12)
    zl["verlust_max"] = round(zl["verlust_max"], 12)
    return zl


def teil_reihen(zaehler, reihen=("A", "B")):
    out = {}
    for name in reihen:
        zellen = []
        for fi, fam in enumerate(G.FAMILIEN):
            for k in KS:
                for phi10 in PHIS:
                    for dwmax in DWS:
                        zellen.append(messe_zelle(zaehler, BASEN[name], fi, fam, k, phi10, dwmax))
            print(f"  Reihe {name}: {fam} fertig", flush=True)
        out[name] = dict(basis=BASEN[name], kennung=KENNUNG_REIHE, je_zelle=REPS, zellen=zellen)
    return out


# ------------------------------------------------------------------------------------------------ Teil start
def teil_start(zaehler):
    je = {name: dict(n=0, schr_sum=0.0, schwer_sum=0.0, alle=0, zellen_verh_sum=0.0, je_fam={f: dict(n=0, schr_sum=0.0) for f in G.FAMILIEN}) for name in E.STARTWERTE}
    for fi, fam in enumerate(G.FAMILIEN):
        for k in KS:
            for phi10 in PHIS:
                for inst in range(10):
                    rng = SplitMix64(mix_seed(BASEN["A"], KENNUNG_START, fi, k, phi10, 20, inst))
                    klassen, c = G.gen_instanz(fam, k, phi10, rng, 20)
                    a = E.analysiere(klassen, c)
                    for name, z_start in E.startwerte(a).items():
                        zaehler.pruefung(0 <= z_start <= a.z, f"Startwert unzulässig {name}")
                        r = E.schranke_auswerten(a, z_start)
                        zaehler.pruefung(r["ziel"] == a.z, f"Schrankentest verliert den Zielwert {name} {fam} {k} {phi10} {inst}")
                        je[name]["n"] += 1
                        je[name]["schr_sum"] += r["anteil_schranke"]
                        je[name]["schwer_sum"] += r["zu_schwer"] / r["uebrig"]
                        je[name]["alle"] += int(r["alle_fallen"])
                        je[name]["zellen_verh_sum"] += r["zellen"] / a.zellen_voll
                        je[name]["je_fam"][fam]["n"] += 1
                        je[name]["je_fam"][fam]["schr_sum"] += r["anteil_schranke"]
    for name in je:
        je[name]["schr_sum"] = round(je[name]["schr_sum"], 10)
        je[name]["schwer_sum"] = round(je[name]["schwer_sum"], 10)
        je[name]["zellen_verh_sum"] = round(je[name]["zellen_verh_sum"], 10)
        for f in je[name]["je_fam"]:
            je[name]["je_fam"][f]["schr_sum"] = round(je[name]["je_fam"][f]["schr_sum"], 10)
    return dict(basis=BASEN["A"], kennung=KENNUNG_START, instanzen=720, dwmax=20, startwerte=je)


# ------------------------------------------------------------------------------------------------ Teil schritt
def teil_schritt(zaehler):
    out = {}
    for fi, sw in enumerate(G.SCHRITTWEITEN):
        je_k = {}
        for k in KS:
            ab = wf = hull_streicht = m = 0
            for phi10 in PHIS:
                for inst in range(30):
                    rng = SplitMix64(mix_seed(BASEN["A"], KENNUNG_SCHRITT, fi, k, phi10, inst))
                    klassen, c = G.instanz_schritt(sw, k, phi10, rng)
                    a = E.analysiere(klassen, c)
                    zaehler.pruefung(PR.pruefe_loesung(klassen, c, a.lsg, a.z), f"DP-Lösung ungültig {sw} {k} {phi10} {inst}")
                    zaehler.pruefung(a.g0 <= a.g1 <= a.z, f"Greedy-Ordnung {sw} {k} {phi10} {inst}")
                    if sw in ("einheit", "gleich_2", "gleich_5"):
                        zaehler.pruefung(a.g0 == a.z, f"Satz Skalierung verletzt {sw} {k} {phi10} {inst}")
                    ab += int(a.g0 == a.z)
                    wf += int(a.g1 == a.z)
                    hull_streicht += int(a.Nh < a.N)
                    m += 1
            je_k[str(k)] = dict(m=m, exakt_ab=ab, exakt_wf=wf, hull_streicht=hull_streicht)
        out[sw] = je_k
    return dict(basis=BASEN["A"], kennung=KENNUNG_SCHRITT, je_regel_und_k=out)


# ------------------------------------------------------------------------------------------------ Teil milp
def _milp_und_lp(klassen, c):
    from scipy.optimize import LinearConstraint, Bounds, linprog, milp
    from scipy.sparse import lil_matrix
    N = sum(len(ws) for ws, _ in klassen)
    k = len(klassen)
    A = lil_matrix((k, N))
    wrow = np.zeros(N)
    cost = np.zeros(N)
    owner = np.zeros(N, dtype=int)
    pos = 0
    for ci, (ws, ps) in enumerate(klassen):
        for w, p in zip(ws, ps):
            A[ci, pos] = 1
            wrow[pos] = w
            cost[pos] = -p
            owner[pos] = ci
            pos += 1
    A = A.tocsr()
    cons = [LinearConstraint(A, lb=np.ones(k), ub=np.ones(k)), LinearConstraint(wrow.reshape(1, -1), lb=-np.inf, ub=c)]
    res = milp(cost, constraints=cons, integrality=np.ones(N), bounds=Bounds(0, 1), options={"mip_rel_gap": 0.0, "time_limit": 20, "disp": False})
    z_m = None if res.x is None else int(round(-res.fun))
    lp = linprog(cost, A_ub=wrow.reshape(1, -1), b_ub=[c], A_eq=A, b_eq=np.ones(k), bounds=(0, 1), method="highs-ds")
    frac = [i for i in range(N) if 1e-7 < lp.x[i] < 1 - 1e-7]
    return res.status, z_m, int(getattr(res, "mip_node_count", -1)), -lp.fun, len(frac), len({int(owner[i]) for i in frac})


def teil_milp(zaehler):
    out = {}
    for name in ("A", "B"):
        knoten_je_zelle = []
        agg = dict(n=0, status0=0, gleich_dp=0, lp_gleich=0, frac={"0": 0, "1": 0, "2": 0, "mehr": 0}, frac_eine_klasse=0, knoten_max=0)
        for fi, fam in enumerate(G.FAMILIEN):
            for k in KS:
                knoten = []
                for phi10 in PHIS:
                    for dwmax in DWS:
                        for inst in range(MILP_JE_ZELLE):
                            rng = SplitMix64(mix_seed(BASEN[name], KENNUNG_REIHE, fi, k, phi10, dwmax, inst))
                            klassen, c = G.gen_instanz(fam, k, phi10, rng, dwmax)
                            a = E.analysiere(klassen, c)
                            status, z_m, nodes, z_lp, nfrac, nfk = _milp_und_lp(klassen, c)
                            agg["n"] += 1
                            agg["status0"] += int(status == 0)
                            agg["gleich_dp"] += int(status == 0 and z_m == a.z)
                            zaehler.pruefung(status == 0 and z_m == a.z, f"MILP gegen DP {name} {fam} {k} {phi10} {dwmax} {inst}")
                            ok_lp = abs(z_lp - a.lp) <= 1e-6 * max(1.0, abs(z_lp))
                            agg["lp_gleich"] += int(ok_lp)
                            zaehler.pruefung(ok_lp, f"LP der Hülle gegen linprog {name} {fam} {k} {phi10} {dwmax} {inst}")
                            agg["frac"]["mehr" if nfrac > 2 else str(nfrac)] += 1
                            agg["frac_eine_klasse"] += int(nfk <= 1)
                            agg["knoten_max"] = max(agg["knoten_max"], nodes)
                            knoten.append(nodes)
                knoten_je_zelle.append(float(np.median(knoten)))
        agg["knoten_median_je_fam_k"] = knoten_je_zelle
        out[name] = agg
        print(f"  MILP Reihe {name} fertig", flush=True)
    return dict(je_zelle=MILP_JE_ZELLE, reihen=out)


# ------------------------------------------------------------------------------------------------ Teil presets
def kategorien_preset(p, seeds=range(1, 101)):
    """Rechnet eine Voreinstellung (Experiment 1 oder 2) über die Zufalls-Seeds 1 bis 100; Rückgabe je Seed die Zählwerte und die Kategorie."""
    je_seed = []
    for zs in seeds:
        if p["art"] == "streichen":
            r = E.satz_streichen(p["fam"], p["k"], p["phi10"], p["dwmax"], zs)
            je_seed.append(dict(seed=zs, kat=E.kategorie_streichen(r["m"], r["dom_aktiv"], r["hull_plus"], r["geaendert"], r["dom_geaendert"]),
                                geaendert=r["geaendert"], dom_aktiv=r["dom_aktiv"], hull_plus=r["hull_plus"], dom_geaendert=r["dom_geaendert"],
                                verlust_mittel=round(r["verlust_mittel"], 12), verlust_max=round(r["verlust_max"], 12)))
        else:
            r = E.satz_greedy(p["schrittweite"], p["k"], p["phi10"], zs)
            je_seed.append(dict(seed=zs, kat=E.kategorie_greedy(r["m"], r["exakt_ab"], r["exakt_wf"]), exakt_ab=r["exakt_ab"], exakt_wf=r["exakt_wf"]))
    return je_seed


def teil_presets(zaehler):
    out = {}
    for name, p in C.MESS_PRESETS.items():
        je_seed = kategorien_preset(p)
        if p["art"] == "streichen":
            zaehler.pruefung(all(r["dom_geaendert"] == 0 for r in je_seed), f"Dominanz ändert das Optimum (Preset {name})")
        kats = {}
        for r in je_seed:
            kats[r["kat"]] = kats.get(r["kat"], 0) + 1
        out[name] = dict(art=p["art"], soll=p["soll"], je_seed=je_seed, kategorien=dict(sorted(kats.items())))
        print(f"  Preset {name}: {out[name]['kategorien']}", flush=True)
    return out


TEILE = {"reihen": teil_reihen, "start": teil_start, "schritt": teil_schritt, "milp": teil_milp, "presets": teil_presets}


def vergleiche(a, b, pfad, zaehler):
    """Rekursiver Vergleich zweier JSON-Bäume: Gleitkomma mit relativer Toleranz, MILP-Knotenzahlen nur als Band, sonst exakt."""
    if isinstance(a, dict) and isinstance(b, dict):
        zaehler.pruefung(set(a) == set(b), f"{pfad}: Schlüssel verschieden")
        for key in a:
            if key in b:
                vergleiche(a[key], b[key], f"{pfad}/{key}", zaehler)
    elif isinstance(a, list) and isinstance(b, list):
        zaehler.pruefung(len(a) == len(b), f"{pfad}: Länge verschieden")
        for i, (x, y) in enumerate(zip(a, b)):
            vergleiche(x, y, f"{pfad}[{i}]", zaehler)
    elif isinstance(a, float) or isinstance(b, float):
        zaehler.pruefung(abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b)), f"{pfad}: {a} gegen {b}")
    elif pfad.endswith("knoten_max") or "knoten_median_je_fam_k" in pfad:
        zaehler.pruefung(abs(a - b) <= max(5, 0.5 * max(abs(a), abs(b))), f"{pfad}: Band verletzt {a} gegen {b}")
    else:
        zaehler.pruefung(a == b, f"{pfad}: {a} gegen {b}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--teil", choices=list(TEILE) + ["alle"], default="alle")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    teile = list(TEILE) if args.teil == "alle" else [args.teil]
    vorhanden = {}
    if os.path.exists(JSON_PFAD):
        with open(JSON_PFAD, encoding="utf-8") as fh:
            vorhanden = json.load(fh)
    zaehler = Zaehler()
    t0 = time.perf_counter()
    for t in teile:
        t1 = time.perf_counter()
        print(f"Teil {t} ...", flush=True)
        neu = TEILE[t](zaehler)
        print(f"Teil {t} fertig nach {time.perf_counter() - t1:.1f} s", flush=True)
        if args.check:
            zaehler.pruefung(t in vorhanden, f"Teil {t} fehlt in der Datei")
            if t in vorhanden:
                vergleiche(vorhanden[t], neu, t, zaehler)
        else:
            vorhanden[t] = neu
    if not args.check:
        with open(JSON_PFAD, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(vorhanden, fh, ensure_ascii=False, indent=0, sort_keys=True)
            fh.write("\n")
    for m in zaehler.meldungen:
        print("FEHLER:", m)
    print(f"GESAMT: {zaehler.n} Prüfungen, {zaehler.fehler} Fehler")
    print(f"Laufzeit {time.perf_counter() - t0:.1f} s")
    sys.exit(1 if zaehler.fehler else 0)


if __name__ == "__main__":
    main()
