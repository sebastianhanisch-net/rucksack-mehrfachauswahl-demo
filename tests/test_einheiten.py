"""Einheiten und Randfälle: Dominanz, Hülle, DP, LP, Schranke, Erzeuger. Jede Einheit an Handwerten (Mini-Instanzen) und an Eigenschaften."""
from fractions import Fraction

import pytest

import rma_dominanz as D
import rma_dp
import rma_evaluation as E
import rma_instanzen as G
import rma_lp as LP
import rma_pruefer as PR
import rma_schranken as S
from rma_rng import SplitMix64, mix_seed


# --------------------------------------------------------------------------- Dominanz und Hülle
def test_dominanz_handwerte():
    assert D.unbeherrscht([0, 1, 4, 5], [0, 3, 3, 7]) == [0, 1, 3]          # (4,3) wird von (1,3) beherrscht
    assert D.unbeherrscht([0, 2, 2], [0, 5, 6]) == [0, 2]                    # (2,5) wird von (2,6) beherrscht
    assert D.unbeherrscht([0, 3], [0, 5]) == [0, 1]


def test_huelle_handwerte():
    ws, ps = [0, 1, 3, 4], [0, 2, 8, 10]
    assert D.huelle(ws, ps, D.unbeherrscht(ws, ps)) == [0, 2, 3]            # (1,2) liegt unter der Strecke (0,0)-(3,8)
    ws, ps = [0, 1, 2], [0, 1, 2]                                           # kollinear: der mittlere Punkt liegt auf der Strecke und fällt
    assert D.huelle(ws, ps, [0, 1, 2]) == [0, 2]


def test_huelle_streicht_bei_nur_schwach_konkaver_kurve_die_mittlere_stufe():
    ws, ps = [0, 1, 2, 3], [0, 10, 20, 25]                                  # gleiche Steigungen 10 und 10, dann 5: nur schwach konkav
    assert D.huelle(ws, ps, D.unbeherrscht(ws, ps)) == [0, 2, 3]            # (1,10) liegt auf der Strecke (0,0)-(2,20) und fällt
    ws, ps = [0, 1, 2, 3], [0, 10, 19, 25]                                  # Steigungen 10, 9, 6: streng konkav, nichts fällt
    assert D.huelle(ws, ps, D.unbeherrscht(ws, ps)) == [0, 1, 2, 3]


def test_klasse_nur_mit_nullstufe():
    kl = [([0], [0]), ([0, 2], [0, 5])]
    und, hul = D.reduziere(kl)
    assert und == [[0], [0, 1]] and hul == [[0], [0, 1]]
    z, lsg, zellen = rma_dp.loese(kl, 3)
    assert z == 5 and lsg == [0, 1] and zellen == 3 * 4


def test_alle_stufen_schwerer_als_das_budget_ausser_der_nullstufe():
    kl = [([0, 7], [0, 9]), ([0, 8], [0, 4])]
    assert rma_dp.loese(kl, 5)[0] == 0
    assert rma_dp.loese(kl, 0)[0] == 0                                       # Budget 0: nur die Nullstufen


def test_budget_0_und_eine_einzelne_klasse():
    kl = [([0, 2, 4], [0, 1, 10])]
    assert rma_dp.loese(kl, 0)[0] == 0
    assert rma_dp.loese(kl, 3)[0] == 1 and rma_dp.loese(kl, 4)[0] == 10


def test_identische_und_kollineare_stufen():
    ws, ps = [0, 3, 3, 6], [0, 5, 5, 10]
    assert D.unbeherrscht(ws, ps) == [0, 1, 3]                               # eine der beiden identischen Stufen bleibt
    assert D.huelle(ws, ps, D.unbeherrscht(ws, ps)) == [0, 3]                # (3,5) liegt auf der Strecke (0,0)-(6,10)


def test_dp_ohne_zulaessige_auswahl_gibt_none():
    assert rma_dp.loese([([5], [7])], 3)[0] is None                           # nur gebaut für Klassen ohne Nullstufe: nichts zulässig
    assert rma_dp.optimum_oder_none([([], [])], 3) is None


# --------------------------------------------------------------------------- LP, Greedy, Schranke
def test_lp_verlangt_die_nullstufe():
    with pytest.raises(ValueError):
        LP.schritte([([1, 2], [3, 4])])


def test_greedy_ohne_schritte_und_ohne_budget():
    st = LP.schritte([([0], [0])])
    assert st == [] and LP.lp_wert(st, 5) == 0 and LP.greedy_ganzzahlig(st, 5, False) == 0
    st = LP.schritte([([0, 2], [0, 6])])
    assert LP.greedy_ganzzahlig(st, 0, True) == 0 and LP.lp_wert(st, 1) == 3.0


def test_lp_exakt_ist_der_bruch_zum_gleitkommawert():
    kl = [([0, 3], [0, 10]), ([0, 2], [0, 7])]       # Steigungen 10/3 und 7/2: erst die zweite Maßnahme (Aufwand 2), dann zwei Drittel der ersten
    st = LP.schritte(kl)
    wert, gebr = LP.lp_exakt(st, 4)
    assert wert == Fraction(7) + Fraction(2, 3) * 10 == Fraction(41, 3)
    assert gebr == [(0, 0, Fraction(2, 3))]
    assert abs(float(wert) - LP.lp_wert(st, 4)) < 1e-12


def test_schranke_floor_ub_gegen_bruchrechnung(mini):
    kl, c = mini
    und, hul = D.reduziere(kl)
    st = LP.schritte(D.teilklassen(kl, hul))
    sch = LP.Schranke(st, c)
    for ci, (ws, ps) in enumerate(kl):
        for i in und[ci]:
            if ws[i] > c:
                assert sch.floor_ub(ci, ws[i], ps[i]) is None
                continue
            rest, wert = Fraction(c - ws[i]), Fraction(ps[i])
            for _, dw, dpv, cj, _ in st:
                if cj == ci:
                    continue
                if dw <= rest:
                    rest -= dw
                    wert += dpv
                else:
                    wert += Fraction(dpv) * rest / dw
                    break
            assert sch.floor_ub(ci, ws[i], ps[i]) == int(wert // 1)          # abgerundet, exakt


def test_startwert_ueber_dem_optimum_wird_abgelehnt(mini):
    kl, c = mini
    und, hul = D.reduziere(kl)
    st = LP.schritte(D.teilklassen(kl, hul))
    with pytest.raises(S.UnzulaessigerStartwert):
        S.zielwert_nach_schranke(kl, und, st, c, 15, z_opt=14)


# --------------------------------------------------------------------------- Erzeuger
def test_erzeuger_nullstufe_gewichte_und_kapazitaet():
    for fam in G.FAMILIEN:
        for dw in (5, 20, 100):
            klassen, c = G.gen_instanz(fam, 7, 5, SplitMix64(mix_seed(1, 2, dw)), dw)
            assert len(klassen) == 7
            for ws, ps in klassen:
                assert ws[0] == 0 and ps[0] == 0 and 4 <= len(ws) <= 9
                assert all(1 <= b - a <= (1 if fam == "konkav_einheit" else dw) for a, b in zip(ws, ws[1:]))
                assert all(isinstance(p, int) for p in ps)
            assert c == sum(ws[-1] for ws, _ in klassen) * 5 // 10


def test_konkave_familien_sind_exakt_konkav_und_ohne_dominanz():
    for fam in ("konkav", "konkav_einheit"):
        for s in range(40):
            klassen, c = G.gen_instanz(fam, 6, 5, SplitMix64(mix_seed(9, s)), 20)
            for ws, ps in klassen:
                steigungen = [(ps[i + 1] - ps[i]) / (ws[i + 1] - ws[i]) for i in range(len(ws) - 1)]
                assert all(a > b for a, b in zip(steigungen, steigungen[1:]))
            und, hul = D.reduziere(klassen)
            assert all(len(u) == len(ws) for u, (ws, _) in zip(und, klassen)) and hul == und


def test_s_foermige_klassen_steigen_erst_und_fallen_dann():
    for s in range(40):
        klassen, c = G.gen_instanz("s_foermig", 5, 5, SplitMix64(mix_seed(8, s)), 20)
        for ws, ps in klassen:
            sl = [(ps[i + 1] - ps[i]) / (ws[i + 1] - ws[i]) for i in range(len(ws) - 1)]
            top = sl.index(max(sl))
            assert all(a <= b for a, b in zip(sl[: top + 1], sl[1: top + 1])) and all(a >= b for a, b in zip(sl[top:], sl[top + 1:]))


def test_schrittweiten_regeln():
    for sw, erwartet in (("einheit", {1}), ("gleich_2", {2}), ("gleich_5", {5})):
        klassen, _ = G.instanz_schritt(sw, 8, 5, SplitMix64(mix_seed(3, 3)))
        assert {b - a for ws, _ in klassen for a, b in zip(ws, ws[1:])} == erwartet
    klassen, _ = G.instanz_schritt("klassenweise", 12, 5, SplitMix64(mix_seed(3, 4)))
    for ws, _ in klassen:
        assert len({b - a for a, b in zip(ws, ws[1:])}) == 1
    klassen, _ = G.instanz_schritt("zufall_1_20", 12, 5, SplitMix64(mix_seed(3, 5)))
    assert max(b - a for ws, _ in klassen for a, b in zip(ws, ws[1:])) > 3
    with pytest.raises(ValueError):
        G.instanz_schritt("unsinn", 3, 5, SplitMix64(1))
    with pytest.raises(ValueError):
        G.gen_klasse("unsinn", SplitMix64(1))


def test_eingefrorene_instanzen():
    """Eingefroren aus dem ersten Lauf dieser Demo: ändert jemand die Zufallsnutzung des Erzeugers, bricht dieser Test (und mit ihm alle Messreihen)."""
    klassen, c = G.gen_instanz("s_foermig", 3, 5, SplitMix64(mix_seed(1, 7, 0)), 20)
    assert c == 81 and klassen[0] == ([0, 2, 4, 14, 22, 23], [0, 228, 686, 4126, 5958, 6072])
    klassen, c = G.gen_instanz("gestuft", 3, 5, SplitMix64(mix_seed(1, 7, 0)), 20)
    assert c == 80 and klassen[0] == ([0, 2, 4, 14, 22, 23], [0, 651, 1256, 1634, 1634, 1634])
    klassen, c = G.instanz_schritt("klassenweise", 3, 5, SplitMix64(mix_seed(1, 8, 0)))
    assert c == 20 and klassen[0] == ([0, 3, 6, 9, 12, 15, 18, 21], [0, 1146, 2157, 2817, 3318, 3744, 4083, 4359])


def test_analysiere_ist_in_sich_stimmig():
    for fam in G.FAMILIEN:
        klassen, c = E.instanz_satz(fam, 6, 5, 20, 1, 0)
        a = E.analysiere(klassen, c)
        assert PR.pruefe_loesung(klassen, c, a.lsg, a.z)
        assert a.z_und == a.z and a.z_hull <= a.z <= int(a.lp + 1e-7) and a.g0 <= a.g1 <= a.z
        assert a.N >= a.Nu >= a.Nh and a.zellen_voll == a.N * (c + 1)
