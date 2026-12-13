"""Verdikte (reine Funktionen in rma_evaluation.py): jede Kategorie an handgesetzten Zählwerten, die Ränder, und jeder Satz in allen Reglerrändern wahr (DEMO-PLAYBOOK §11a Punkt 7)."""
import pytest

import rma_constants as C
import rma_evaluation as E
import rma_instanzen as G


def _r1(m=30, dom=0, hull=0, gea=0, dg=0, mittel=0.0, maxi=0.0):
    return dict(m=m, dom_aktiv=dom, hull_plus=hull, geaendert=gea, dom_geaendert=dg, verlust_mittel=mittel, verlust_max=maxi)


# --------------------------------------------------------------------------- Experiment 1: sechs Fälle
@pytest.mark.parametrize("args,kategorie", [
    (dict(dom=5, hull=3, gea=0, dg=1), "FEHLER_DOMINANZ"),
    (dict(dom=0, hull=0), "NICHTS_GESTRICHEN"),
    (dict(dom=12, hull=0), "NUR_DOMINANZ"),
    (dict(dom=0, hull=30, gea=0), "HUELLE_OHNE_VERLUST"),
    (dict(dom=0, hull=30, gea=1), "RAUSCHEN"),
    (dict(dom=0, hull=30, gea=2), "RAUSCHEN"),
    (dict(dom=0, hull=30, gea=3), "HUELLE_VERLIERT"),
    (dict(dom=0, hull=30, gea=30), "HUELLE_VERLIERT"),
])
def test_kategorie_streichen(args, kategorie):
    r = _r1(**args)
    assert E.kategorie_streichen(r["m"], r["dom_aktiv"], r["hull_plus"], r["geaendert"], r["dom_geaendert"]) == kategorie


def test_eine_einzelne_instanz_hat_keine_rauschregel():
    assert E.kategorie_streichen(1, 1, 1, 1, 0) == "HUELLE_VERLIERT"
    assert E.kategorie_streichen(1, 1, 1, 0, 0) == "HUELLE_OHNE_VERLUST"


def test_texte_streichen_nennen_zaehler_und_nenner():
    kind, t = E.verdikt_streichen(_r1(hull=30, gea=7, mittel=0.0123, maxi=0.2))
    assert kind == "warning" and "7 von 30" in t and "1,2 %" in t and "20,0 %" in t and "mit 0" in t
    kind, t = E.verdikt_streichen(_r1(hull=30, gea=2))
    assert kind == "info" and "2 von 30" in t and "kein klarer Unterschied" in t
    kind, t = E.verdikt_streichen(_r1(hull=30, gea=0))
    assert "in allen 30 gleich" in t and "kein Effekt" in t
    kind, t = E.verdikt_streichen(_r1(dom=12, hull=0))
    assert "12 von 30" in t and "in keiner" in t
    kind, t = E.verdikt_streichen(_r1(dom=5, hull=3, dg=1))
    assert kind == "error" and "Programmfehler" in t


# --------------------------------------------------------------------------- Experiment 2: fünf Fälle
@pytest.mark.parametrize("m,ab,wf,kategorie", [
    (30, 30, 30, "ALLE_EXAKT"), (30, 0, 0, "NIE_EXAKT"), (30, 12, 12, "GLEICHSTAND_ABWEICHUNG"), (30, 12, 13, "RAUSCHEN"), (30, 12, 14, "RAUSCHEN"),
    (30, 12, 15, "ABWEICHUNG"), (30, 12, 25, "ABWEICHUNG"), (30, 29, 30, "RAUSCHEN"),
])
def test_kategorie_greedy(m, ab, wf, kategorie):
    assert E.kategorie_greedy(m, ab, wf) == kategorie


def test_texte_greedy():
    kind, t = E.verdikt_greedy(dict(m=30, exakt_ab=30, exakt_wf=30), gleiche_schrittweite=True)
    assert kind == "success" and "in 30 von 30" in t and "aus dem Aufbau" in t
    kind, t = E.verdikt_greedy(dict(m=30, exakt_ab=30, exakt_wf=30), gleiche_schrittweite=False)
    assert "keine Regel" in t
    kind, t = E.verdikt_greedy(dict(m=30, exakt_ab=12, exakt_wf=25))
    assert kind == "warning" and "12 von 30" in t and "25 von 30" in t
    assert "keiner der 30" in E.verdikt_greedy(dict(m=30, exakt_ab=0, exakt_wf=0))[1]
    assert "beide Fassungen sind gleich gut" in E.verdikt_greedy(dict(m=30, exakt_ab=12, exakt_wf=12))[1]
    assert "kein klarer Unterschied" in E.verdikt_greedy(dict(m=30, exakt_ab=12, exakt_wf=13))[1]


# --------------------------------------------------------------------------- Experiment 3: vier Fälle
@pytest.mark.parametrize("start,z,gestr,n,kategorie", [
    (15, 14, 3, 10, "UNZULAESSIG"), (-1, 14, 3, 10, "UNZULAESSIG"), (14, 14, 10, 10, "ALLE_FALLEN"), (0, 14, 0, 10, "NICHTS"), (13, 14, 5, 10, "STREICHT"),
])
def test_kategorie_schranke(start, z, gestr, n, kategorie):
    assert E.kategorie_schranke(start, z, gestr, n) == kategorie


def test_schranke_texte_an_der_mini_instanz():
    a = E.mini_analyse()
    for start, kat in ((0, "STREICHT"), (13, "STREICHT"), (14, "ALLE_FALLEN")):
        r = E.schranke_auswerten(a, start)
        assert E.kategorie_schranke(r["start"], r["z"], r["gestrichen"], r["uebrig"]) == kat
    kind, t = E.verdikt_schranke(E.schranke_auswerten(a, 13))
    assert "5 von 10" in t and "Zielwert bleibt 14" in t and "optimalen Lösung" not in t
    kind, t = E.verdikt_schranke(E.schranke_auswerten(a, 0))
    assert "1 von 10" in t and "davon 1 allein schwerer" in t
    kind, t = E.verdikt_schranke(E.schranke_auswerten(a, 14))
    assert kind == "success" and "Alle 10 Stufen fallen" in t and "optimal bewiesen" in t
    kind, t = E.verdikt_schranke(dict(start=15, z=14, gestrichen=0, uebrig=10, zu_schwer=0, ziel=None))
    assert kind == "error" and "keine erreichbare Lösung" in t


def test_schranke_alle_benannten_startwerte_bewahren_den_zielwert():
    for fam in G.FAMILIEN:
        klassen, c = E.instanz_satz(fam, 8, 5, 20, 1, 2)
        a = E.analysiere(klassen, c)
        for name, wert in E.startwerte(a).items():
            r = E.schranke_auswerten(a, wert)
            assert 0 <= wert <= a.z and r["ziel"] == a.z, (fam, name)
            assert E.kategorie_schranke(wert, a.z, r["gestrichen"], r["uebrig"]) != "UNZULAESSIG"


# --------------------------------------------------------------------------- Experiment 4: drei Fälle
@pytest.mark.parametrize("z,zh,kategorie", [(0, 0, "OPTIMUM_NULL"), (14, 14, "KEIN_VERLUST"), (14, 13, "VERLUST")])
def test_kategorie_budget(z, zh, kategorie):
    assert E.kategorie_budget(z, zh) == kategorie


def test_budget_texte():
    assert "Optimum ist 0" in E.verdikt_budget(0, 0, 0)[1]
    assert "verliert hier nichts" in E.verdikt_budget(3, 9, 9)[1]
    kind, t = E.verdikt_budget(2, 5, 3)
    assert kind == "warning" and "40,0 %" in t and "2 von 5" in t
    kind, t = E.verdikt_budget(5, 14, 13)
    assert "7,1 %" in t


def test_prozentformat_mit_dezimalkomma():
    assert E.pct(0.0712) == "7,1 %" and E.pct(0.00123, 2) == "0,12 %" and E.pct(0) == "0,0 %"


# --------------------------------------------------------------------------- jeder Satz in den Reglerrändern wahr
@pytest.mark.parametrize("fam", G.FAMILIEN)
@pytest.mark.parametrize("k,phi10,dw", [(C.K_MIN, 1, 5), (C.K_MIN, 9, 100), (C.K_MAX, 1, 5), (C.K_MAX, 9, 100), (10, 5, 20)])
def test_verdikt_streichen_an_den_reglerraendern(fam, k, phi10, dw):
    r = E.satz_streichen(fam, k, phi10, dw, 1)
    assert r["dom_geaendert"] == 0 and 0 <= r["geaendert"] <= r["hull_plus"] <= r["m"]
    assert r["verlust_max"] >= r["verlust_mittel"] >= 0 and (r["geaendert"] > 0 or r["verlust_max"] == 0)
    kat = E.kategorie_streichen(r["m"], r["dom_aktiv"], r["hull_plus"], r["geaendert"], r["dom_geaendert"])
    kind, text = E.verdikt_streichen(r)
    assert kat != "FEHLER_DOMINANZ" and kind != "error"
    if fam in ("konkav", "konkav_einheit"):
        assert kat == "NICHTS_GESTRICHEN" and r["hull_plus"] == 0 and r["dom_aktiv"] == 0
    if kat == "HUELLE_VERLIERT":
        assert f"{r['geaendert']} von {r['m']}" in text and r["geaendert"] >= E.RAUSCH
    if kat == "NUR_DOMINANZ":
        assert r["dom_aktiv"] > 0 and r["hull_plus"] == 0


@pytest.mark.parametrize("sw", G.SCHRITTWEITEN)
@pytest.mark.parametrize("k,phi10", [(C.K_MIN, 1), (C.K_MIN, 9), (C.K_MAX, 1), (C.K_MAX, 9)])
def test_verdikt_greedy_an_den_reglerraendern(sw, k, phi10):
    r = E.satz_greedy(sw, k, phi10, 1)
    assert 0 <= r["exakt_ab"] <= r["exakt_wf"] <= r["m"]
    kat = E.kategorie_greedy(r["m"], r["exakt_ab"], r["exakt_wf"])
    if sw in C.GLEICHE_SCHRITTWEITE:
        assert kat == "ALLE_EXAKT" and "aus dem Aufbau" in E.verdikt_greedy(r, True)[1]    # Satz der Skalierung, in jeder Reglerstellung
    kind, text = E.verdikt_greedy(r, sw in C.GLEICHE_SCHRITTWEITE)
    assert f"{r['exakt_ab']} von {r['m']}" in text or kat == "NIE_EXAKT"
