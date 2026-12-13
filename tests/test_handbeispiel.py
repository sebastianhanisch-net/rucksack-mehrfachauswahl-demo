"""Handbeispiel „Mini-Haus“: jede Zahl von Hand nachgerechnet (README, Experiment 4) und gegen die Module geprüft.

Von Hand (Budget 5): Stufen A (0,0) (3,9) (6,12); B (0,0) (1,2) (3,8) (4,10); C (0,0) (1,3) (4,3) (5,7). 3 mal 4 mal 4 = 48 Kombinationen, 15 zulässig.
Das Optimum 14 ist A (3,9) + B (1,2) + C (1,3) (Gewicht 5). C (4,3) wird von C (1,3) beherrscht (leichter, gleich gut). B (1,2) liegt unter der Strecke
(0,0)-(3,8), die bei Aufwand 1 die Höhe 8/3 = 2,67 hat: LP-beherrscht. Ohne B (1,2) ist das Optimum 13, nämlich A (0,0) + B (4,10) + C (1,3) mit Aufwand 5
(die Aufzählung unten bestätigt, dass ohne B (1,2) nichts Besseres zulässig ist)."""
from fractions import Fraction

import pytest

import rma_dominanz as D
import rma_dp
import rma_lp as LP
import rma_pruefer as PR
import rma_schranken as S
from rma_scenario import MINI_BUDGET, MINI_KLASSEN

BUDGET_TABELLE = {0: (0, 0), 1: (3, 3), 2: (5, 3), 3: (9, 9), 4: (12, 12), 5: (14, 13), 6: (17, 17), 7: (20, 20), 8: (22, 22), 9: (22, 22)}


def test_kombinationen_und_optimum(mini):
    kl, c = mini
    assert 3 * 4 * 4 == 48
    zul = PR.aufzaehlen(kl, c)
    assert len(zul) == 15
    assert zul[0] == (14, 5, (1, 1, 1))
    assert zul[1][0] == 13 and zul[1][2] == (0, 3, 1)
    assert [z[0] for z in zul].count(14) == 1
    z, lsg, zellen = rma_dp.loese(kl, c)
    assert z == 14 and lsg == [1, 1, 1] and PR.pruefe_loesung(kl, c, lsg, z)
    assert zellen == 11 * (c + 1) == 66


def test_dominanz_streicht_genau_eine_stufe(mini):
    kl, c = mini
    und, _ = D.reduziere(kl)
    assert [sorted(set(range(len(ws))) - set(u)) for (ws, _), u in zip(kl, und)] == [[], [], [2]]      # C (4,3) wird von C (1,3) beherrscht
    assert PR.optimum_aufzaehlung(D.teilklassen(kl, und), c) == 14
    assert rma_dp.loese(D.teilklassen(kl, und), c)[0] == 14
    assert [PR.beherrscht_nach_definition(ws, ps) for ws, ps in kl] == [set(), set(), {2}]


def test_huelle_streicht_b1_und_kostet_ein_optimum_von_14_auf_13(mini):
    kl, c = mini
    und, hul = D.reduziere(kl)
    assert [sorted(set(u) - set(h)) for u, h in zip(und, hul)] == [[], [1], []]
    assert 2 < Fraction(8, 3)                                    # B (1,2) liegt unter der Strecke (0,0)-(3,8)
    assert [PR.lp_beherrscht_nach_definition(ws, ps, set(u)) for (ws, ps), u in zip(kl, und)] == [set(), {1}, set()]
    z_hull, lsg, _ = rma_dp.loese(D.teilklassen(kl, hul), c)
    assert z_hull == 13 and PR.optimum_aufzaehlung(D.teilklassen(kl, hul), c) == 13
    assert Fraction(14 - 13, 14) == Fraction(1, 14)               # Verlust 7,1 %
    assert D.zaehle(kl) == (11, 10, 9)


def test_lp_greedy_und_gebrochene_stufen(mini):
    kl, c = mini
    _, hul = D.reduziere(kl)
    st = LP.schritte(D.teilklassen(kl, hul))
    wert, gebrochen = LP.lp_exakt(st, c)
    assert wert == Fraction(44, 3)
    assert gebrochen == [(1, 0, Fraction(1, 3))]                  # ein Schritt in Klasse B (Fenster), zu 1/3
    assert abs(LP.lp_wert(st, c) - 44 / 3) < 1e-12
    assert Fraction(44, 3) - 14 == Fraction(2, 3) and Fraction(2, 3) / 14 == Fraction(1, 21)   # Lücke 1/21
    assert LP.greedy_ganzzahlig(st, c, False) == 12 and LP.greedy_ganzzahlig(st, c, True) == 12


def test_lp_wert_gegen_scipy(mini):
    linprog = pytest.importorskip("scipy.optimize").linprog
    kl, c = mini
    n = sum(len(ws) for ws, _ in kl)
    cost, wrow = [], []
    eq = [[0.0] * n for _ in kl]
    pos = 0
    for ci, (ws, ps) in enumerate(kl):
        for w, p in zip(ws, ps):
            cost.append(-p)
            wrow.append(w)
            eq[ci][pos] = 1.0
            pos += 1
    res = linprog(cost, A_ub=[wrow], b_ub=[c], A_eq=eq, b_eq=[1] * len(kl), bounds=(0, 1), method="highs-ds")
    assert abs(-res.fun - 44 / 3) < 1e-9
    assert sum(1 for v in res.x if 1e-9 < v < 1 - 1e-9) == 2     # zwei gebrochene Variablen, beide in Klasse B (Eckpunktlösung)


@pytest.mark.parametrize("start,streicht,zellen", [(0, 2, 54), (12, 3, 48), (13, 6, 30)])
def test_schrankentest_nach_startwert(mini, start, streicht, zellen):
    kl, c = mini
    und, hul = D.reduziere(kl)
    st = LP.schritte(D.teilklassen(kl, hul))
    r = S.zielwert_nach_schranke(kl, und, st, c, start, z_opt=14)
    assert r["ziel"] == 14                                         # der Zielwert bleibt in jedem Fall
    assert (11 - r["uebrig"]) + r["gestrichen"] == streicht        # Dominanz und Schranke zusammen, von 11 Stufen
    assert r["zellen"] == (11 - streicht) * (c + 1) == zellen      # verbleibende Stufen mal (c + 1)


def test_schrankentest_startwert_13_laesst_fuenf_stufen_und_30_zellen(mini):
    kl, c = mini
    und, hul = D.reduziere(kl)
    st = LP.schritte(D.teilklassen(kl, hul))
    r = S.zielwert_nach_schranke(kl, und, st, c, 13, z_opt=14)
    assert r["rest_idx"] == [[1], [1, 2], [0, 1]]                  # A (3,9); B (1,2), B (3,8); C (0,0), C (1,3): B (1,2) bleibt, die Schranke streicht sie nicht
    assert r["zellen"] == 5 * (c + 1) == 30
    assert r["rest_opt"] == 14


def test_schrankentest_startwert_0_streicht_nur_die_allein_zu_schwere_stufe(mini):
    kl, c = mini
    und, hul = D.reduziere(kl)
    st = LP.schritte(D.teilklassen(kl, hul))
    r = S.zielwert_nach_schranke(kl, und, st, c, 0, z_opt=14)
    assert r["gestrichen"] == 1 and r["zu_schwer"] == 1            # A (6,12) wiegt 6 > 5
    assert r["rest_idx"][0] == [0, 1]                              # A (0,0) und A (3,9) bleiben


def test_startwert_14_laesst_alles_fallen_und_15_wird_abgelehnt(mini):
    kl, c = mini
    und, hul = D.reduziere(kl)
    st = LP.schritte(D.teilklassen(kl, hul))
    r = S.zielwert_nach_schranke(kl, und, st, c, 14, z_opt=14)
    assert r["gestrichen"] == 10 and r["zellen"] == 0 and r["rest_opt"] is None and r["ziel"] == 14
    with pytest.raises(S.UnzulaessigerStartwert):
        S.zielwert_nach_schranke(kl, und, st, c, 15, z_opt=14)
    with pytest.raises(S.UnzulaessigerStartwert):
        S.zielwert_nach_schranke(kl, und, st, c, -1, z_opt=14)


@pytest.mark.parametrize("budget", sorted(BUDGET_TABELLE))
def test_budgettabelle(mini, budget):
    kl, _ = mini
    _, hul = D.reduziere(kl)
    zo, zh = BUDGET_TABELLE[budget]
    assert PR.optimum_aufzaehlung(kl, budget) == zo and rma_dp.loese(kl, budget)[0] == zo
    assert rma_dp.loese(D.teilklassen(kl, hul), budget)[0] == zh


def test_die_huelle_verliert_nur_bei_budget_2_und_5():
    assert [b for b, (zo, zh) in BUDGET_TABELLE.items() if zh < zo] == [2, 5]
    assert Fraction(5 - 3, 5) == Fraction(2, 5)                    # Budget 2: B (1,2) + C (1,3) = 5 gegen nur C (1,3) = 3


def test_greedy_bei_einheitsschritten_und_gleicher_schrittweite():
    e1, e2 = ([0, 1, 2, 3], [0, 4, 7, 9]), ([0, 1, 2, 3], [0, 5, 8, 10])
    for c in range(7):
        st = LP.schritte([e1, e2])
        assert LP.greedy_ganzzahlig(st, c, False) == PR.optimum_aufzaehlung([e1, e2], c)
    g1, g2 = ([0, 2, 4, 6], [0, 8, 14, 18]), ([0, 2, 4, 6], [0, 10, 16, 20])
    for c in range(14):                                            # gleiche Schrittweite 2, auch ungerade Budgets
        st = LP.schritte([g1, g2])
        assert LP.greedy_ganzzahlig(st, c, False) == PR.optimum_aufzaehlung([g1, g2], c)


def test_greedy_bei_verschiedenen_schrittweiten_kann_weit_daneben_liegen():
    k1, k2 = ([0, 4, 7], [0, 16, 22]), ([0, 2, 4], [0, 10, 14])   # konkav, nichts wird gestrichen
    st = LP.schritte([k1, k2])
    assert PR.optimum_aufzaehlung([k1, k2], 4) == 16
    assert LP.greedy_ganzzahlig(st, 4, False) == 10 and LP.greedy_ganzzahlig(st, 4, True) == 14
    assert LP.lp_wert(st, 4) == 18
    assert D.reduziere([k1, k2])[1] == [[0, 1, 2], [0, 1, 2]]


def test_die_huelle_kann_alles_verlieren_und_ist_gleichstand_bei_anderem_budget():
    s1 = ([0, 2, 4], [0, 1, 10])
    und, hul = D.reduziere([s1])
    assert hul == [[0, 2]] and PR.lp_beherrscht_nach_definition(*s1, set(und[0])) == {1}
    assert PR.optimum_aufzaehlung([s1], 2) == 1 and PR.optimum_aufzaehlung(D.teilklassen([s1], hul), 2) == 0
    assert PR.optimum_aufzaehlung([s1], 4) == 10 == PR.optimum_aufzaehlung(D.teilklassen([s1], hul), 4)


def test_gleichstaende_der_dominanz():
    assert PR.beherrscht_nach_definition([0, 2, 3, 3], [0, 5, 5, 5]) == {2, 3}   # (3,5) neben (2,5) wird beherrscht
    assert PR.beherrscht_nach_definition([0, 3, 3], [0, 5, 5]) == {2}            # von zwei identischen Stufen bleibt die kleinere Nummer
    assert D.unbeherrscht([0, 3, 3], [0, 5, 5]) == [0, 1]
    assert D.unbeherrscht([0, 2, 3, 3], [0, 5, 5, 5]) == [0, 1]


def test_mini_konstanten_stimmen_mit_dem_text():
    assert [len(ws) for ws, _ in MINI_KLASSEN] == [3, 4, 4] and MINI_BUDGET == 5
