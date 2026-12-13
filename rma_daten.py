"""Zugriff auf die eingefrorenen Messreihen (`rma_eingefroren.json`, erzeugt von tools/rma_make_tables.py).

Die App zeigt nur, was hier steht; die README-Zahlen und tests/test_claims.py lesen dieselben Funktionen. Zähler und Nenner jeder Zahl sind Teil der Rückgabe."""
import json
from functools import lru_cache
from pathlib import Path

import rma_instanzen as G

PFAD = Path(__file__).resolve().parent / "rma_eingefroren.json"
REIHEN = ("A", "B")
KS = (5, 10, 20, 30)
REIN = ("konkav", "s_foermig", "gestuft")
SUMMEN = ("m", "dom_aktiv", "hull_plus", "geaendert", "dom_geaendert", "verlust_sum", "N", "Nu", "Nh", "g0_exakt", "g1_exakt",
          "zellen_voll", "zellen_und", "zellen_hull", "g_uebrig", "g_schr", "g_zellen", "g_alle", "h_uebrig", "h_schr", "h_zellen", "h_alle")


@lru_cache(maxsize=1)
def lade():
    with open(PFAD, encoding="utf-8") as fh:
        return json.load(fh)


def summen(reihen=REIHEN, **filt):
    """Summe aller Zählgrößen über die Zellen der Reihen, die dem Filter (fam, k, phi, dw) entsprechen; dazu `verlust_max` als Maximum und `max_zellen`."""
    out = {key: 0 for key in SUMMEN}
    out["verlust_max"] = 0.0
    out["max_zellen"] = 0
    out["max_zellen_N"] = 0
    out["max_zellen_c"] = 0
    out["zellen"] = 0
    for r in reihen:
        for z in lade()["reihen"][r]["zellen"]:
            if all(z[a] == b for a, b in filt.items()):
                out["zellen"] += 1
                for key in SUMMEN:
                    out[key] += z[key]
                out["verlust_max"] = max(out["verlust_max"], z["verlust_max"])
                if z["max_zellen"] > out["max_zellen"]:
                    out["max_zellen"], out["max_zellen_N"], out["max_zellen_c"] = z["max_zellen"], z["max_zellen_N"], z["max_zellen_c"]
    return out


def anteil(zaehler, nenner):
    return zaehler / nenner if nenner else float("nan")


def schrittweiten_tabelle():
    """{Regel: (exakt abgerundet, exakt mit Weiterfüllen, m, Hülle streicht)} über alle k."""
    out = {}
    for sw, je_k in lade()["schritt"]["je_regel_und_k"].items():
        out[sw] = tuple(sum(v[key] for v in je_k.values()) for key in ("exakt_ab", "exakt_wf", "m", "hull_streicht"))
    return out


def startwert_tabelle():
    """{Startwert: dict(n, schranke_allein (Mittel), zu_schwer (Mittel), alle (Zahl der Instanzen), zellen (Mittel des Verhältnisses))}."""
    out = {}
    for name, v in lade()["start"]["startwerte"].items():
        out[name] = dict(n=v["n"], schranke_allein=v["schr_sum"] / v["n"], zu_schwer=v["schwer_sum"] / v["n"], alle=v["alle"],
                         zellen=v["zellen_verh_sum"] / v["n"], je_fam={f: x["schr_sum"] / x["n"] for f, x in v["je_fam"].items()})
    return out


def preset_verteilung(name):
    """(Kategorie bei Zufalls-Seed 1, {Kategorie: Zahl der Zufalls-Seeds 1..100}, Liste je Seed)."""
    p = lade()["presets"][name]
    return p["je_seed"][0]["kat"], p["kategorien"], p["je_seed"]


def fam_namen():
    return G.FAMILIEN
