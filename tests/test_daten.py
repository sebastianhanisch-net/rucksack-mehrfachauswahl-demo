"""Die eingefrorene Datei `rma_eingefroren.json` gegen eine Neurechnung: Stichproben-Zellen der Reihen, die Teile start und schritt ganz, die ersten Zufalls-Seeds der Voreinstellungen.

Das komplette Neurechnen aller Teile macht `tools/rma_make_tables.py --check` (etwa 4 Minuten, nicht Teil der Suite). Plattformabhängiges (MILP-Knotenzahlen, Zeiten) steht nur als Band
oder gar nicht in den Tests."""
import importlib.util
import json
from pathlib import Path

import pytest

import rma_daten as DA
import rma_instanzen as G

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("rma_make_tables", ROOT / "tools" / "rma_make_tables.py")
MT = importlib.util.module_from_spec(spec)
spec.loader.exec_module(MT)

STICHPROBEN = [("s_foermig", 5, 2, 5), ("gestuft", 10, 5, 20), ("konkav_rausch", 5, 8, 100), ("gemischt", 30, 2, 5), ("konkav_einheit", 20, 5, 20), ("konkav", 10, 8, 100)]


def _zelle(reihe, fam, k, phi, dw):
    return next(z for z in DA.lade()["reihen"][reihe]["zellen"] if (z["fam"], z["k"], z["phi"], z["dw"]) == (fam, k, phi, dw))


@pytest.mark.parametrize("reihe", ["A", "B"])
@pytest.mark.parametrize("fam,k,phi,dw", STICHPROBEN)
def test_zelle_neu_gerechnet_stimmt_mit_der_datei(reihe, fam, k, phi, dw):
    fi = G.FAMILIEN.index(fam)
    z = MT.messe_zelle(MT.Zaehler(), MT.BASEN[reihe], fi, fam, k, phi, dw)
    soll = _zelle(reihe, fam, k, phi, dw)
    assert set(z) == set(soll)
    for key, v in z.items():
        if isinstance(v, float):
            assert v == pytest.approx(soll[key], rel=1e-9, abs=1e-12), key
        else:
            assert v == soll[key], key


def test_aufbau_der_reihen():
    d = DA.lade()
    for r in ("A", "B"):
        zellen = d["reihen"][r]["zellen"]
        assert len(zellen) == 6 * 4 * 3 * 3 and all(z["m"] == 40 for z in zellen)
        assert {z["fam"] for z in zellen} == set(G.FAMILIEN)
    assert d["reihen"]["A"]["basis"] == 100001 and d["reihen"]["B"]["basis"] == 100002          # Mess-Seeds ab 100000
    assert DA.summen()["m"] == 17280 and DA.summen()["dom_geaendert"] == 0


def test_teil_start_und_schritt_neu_gerechnet():
    zaehler = MT.Zaehler()
    d = DA.lade()
    for name, teil in (("start", MT.teil_start), ("schritt", MT.teil_schritt)):
        z2 = MT.Zaehler()
        neu = teil(z2)
        assert z2.fehler == 0 and z2.n > 1000, name
        MT.vergleiche(json.loads(json.dumps(d[name])), json.loads(json.dumps(neu)), name, zaehler)
    assert zaehler.fehler == 0, zaehler.meldungen


def test_presets_erste_zufalls_seeds_neu_gerechnet():
    import rma_constants as C
    d = DA.lade()["presets"]
    assert set(d) == set(C.MESS_PRESETS)
    for name, p in C.MESS_PRESETS.items():
        neu = MT.kategorien_preset(p, seeds=range(1, 6))
        soll = d[name]["je_seed"][:5]
        assert [x["kat"] for x in neu] == [x["kat"] for x in soll], name
        for n, s in zip(neu, soll):
            for key in n:
                if isinstance(n[key], str):                   # Text (etwa die Kategorie) wird verglichen, nicht gerundet
                    assert n[key] == s[key], (name, key)
                else:
                    assert n[key] == pytest.approx(s[key], rel=1e-9, abs=1e-12), (name, key)


def test_milp_teil_ist_vollstaendig_und_ohne_abweichung():
    m = DA.lade()["milp"]
    for r, v in m["reihen"].items():
        assert v["n"] == 6 * 4 * 3 * 3 * m["je_zelle"] == 1080
        assert v["status0"] == v["gleich_dp"] == v["lp_gleich"] == v["n"]
        assert sum(v["frac"].values()) == v["n"] and v["frac"]["1"] == 0 and v["frac"]["mehr"] == 0 and v["frac_eine_klasse"] == v["n"]
        assert len(v["knoten_median_je_fam_k"]) == 24
