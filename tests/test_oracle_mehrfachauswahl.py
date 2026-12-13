"""Orakel gegen die DEFINITION (nicht gegen den eigenen Code): Aufzählung aller Kombinationen auf kleinen Erzeuger-Instanzen (3 bis 5 Maßnahmen),
Dominanz und Hülle nach den Definitionen (O(n^2) und O(n^3)), „gestrichene Stufe kommt in keiner Lösung über dem Startwert vor“, MILP gegen DP, LP gegen linprog.

Die Aufzählung rechnet mit numpy-Feldern über alle Kombinationen, unabhängig von rma_dp (Tabelle über das Budget) und von rma_pruefer.aufzaehlen (itertools).
Der Test zählt außerdem, **wie oft die Streichregeln überhaupt etwas streichen**: Ohne diese Zählung wäre „0 Abweichungen“ zur Hälfte ein Test ohne Streichung."""
import numpy as np
import pytest

import rma_dominanz as D
import rma_dp
import rma_instanzen as G
import rma_lp as LP
import rma_pruefer as PR
import rma_schranken as S
from rma_rng import SplitMix64, mix_seed

ANZAHL = 216            # 6 Kurvenformen × 3 Maßnahmenzahlen × 12


def _aufzaehlung(klassen, c):
    """(Optimum, bester zulässiger Wert je Stufe (Klasse, Nummer)); Felder über alle Kombinationen."""
    k = len(klassen)
    form = [len(ws) for ws, _ in klassen]
    W = np.zeros(form, dtype=np.int64)
    V = np.zeros(form, dtype=np.int64)
    for ci, (ws, ps) in enumerate(klassen):
        sh = [1] * k
        sh[ci] = len(ws)
        W = W + np.array(ws, dtype=np.int64).reshape(sh)
        V = V + np.array(ps, dtype=np.int64).reshape(sh)
    val = np.where(W <= c, V, -1)
    mit = {(ci, t): int(np.take(val, t, axis=ci).max()) for ci in range(k) for t in range(form[ci])}
    return int(val.max()), mit


def _instanzen():
    for fi, fam in enumerate(G.FAMILIEN):
        for k in (3, 4, 5):
            for j in range(ANZAHL // 18):
                phi10 = (2, 5, 8)[j % 3]
                dw = (5, 20, 100)[(j // 3) % 3]
                klassen, c = G.gen_instanz(fam, k, phi10, SplitMix64(mix_seed(7, fi, k, j)), dw)
                yield fam, klassen, c


def test_streichregeln_gegen_aufzaehlung_und_definitionen():
    n = dom_streicht = hull_streicht = hull_aendert = schr_streicht = 0
    for fam, klassen, c in _instanzen():
        n += 1
        tag = f"{fam} {n}"
        und, hul = D.reduziere(klassen)
        for ci, (ws, ps) in enumerate(klassen):
            assert set(und[ci]) == set(range(len(ws))) - PR.beherrscht_nach_definition(ws, ps), tag
            assert set(hul[ci]) == set(und[ci]) - PR.lp_beherrscht_nach_definition(ws, ps, set(und[ci])), tag
        z_enum, mit = _aufzaehlung(klassen, c)
        assert rma_dp.loese(klassen, c)[0] == z_enum, tag
        und_cl, hul_cl = D.teilklassen(klassen, und), D.teilklassen(klassen, hul)
        assert _aufzaehlung(und_cl, c)[0] == z_enum, f"Dominanz ändert das Optimum {tag}"
        z_h_enum = _aufzaehlung(hul_cl, c)[0]
        assert z_h_enum == rma_dp.loese(hul_cl, c)[0] and z_h_enum <= z_enum, tag
        dom_streicht += int(any(len(u) < len(ws) for u, (ws, _) in zip(und, klassen)))
        hull_streicht += int(any(len(h) < len(u) for h, u in zip(hul, und)))
        hull_aendert += int(z_h_enum < z_enum)
        st = LP.schritte(hul_cl)
        g0, g1 = LP.greedy_ganzzahlig(st, c, False), LP.greedy_ganzzahlig(st, c, True)
        assert g0 <= g1 <= z_enum <= int(LP.lp_wert(st, c) + 1e-7), tag
        if fam == "konkav_einheit":
            assert g0 == z_enum, tag                                      # Einheitsschritte: Greedy exakt
        for start in sorted({g1, z_h_enum, max(0, z_enum - 1), z_enum}):
            assert 0 <= start <= z_enum
            rest_idx, gestrichen, _ = S.schrankentest(klassen, und, st, c, start)
            for ci in range(len(klassen)):
                for t in set(und[ci]) - set(rest_idx[ci]):
                    assert mit[(ci, t)] <= start, f"gestrichene Stufe {(ci, t)} kommt in einer Lösung über {start} vor {tag}"   # nach Definition verlustfrei
                if start < z_enum:                                         # unter dem Optimum fällt keine Stufe einer optimalen Lösung
                    for t in range(len(klassen[ci][0])):
                        if mit[(ci, t)] == z_enum:
                            assert t not in set(und[ci]) - set(rest_idx[ci]), tag
            schr_streicht += int(gestrichen > 0)
            r = S.zielwert_nach_schranke(klassen, und, st, c, start, z_opt=z_enum)
            assert r["ziel"] == z_enum, tag
    assert n == ANZAHL
    # nicht leer: die Regeln greifen in vielen der Proben tatsächlich ein
    assert dom_streicht >= 60 and hull_streicht >= 100 and hull_aendert >= 15 and schr_streicht >= 100, (dom_streicht, hull_streicht, hull_aendert, schr_streicht)


def test_gegenprobe_die_huelle_verliert_in_einer_instanz_und_zeigt_den_unterschied():
    """Gegenprobe zur Absolutaussage „Hülle ändert das Optimum nie“ ohne Zusatz: Mini-Haus, Budget 5: 14 gegen 13."""
    from rma_scenario import MINI_BUDGET, MINI_KLASSEN
    kl = [(list(ws), list(ps)) for ws, ps in MINI_KLASSEN]
    _, hul = D.reduziere(kl)
    assert _aufzaehlung(kl, MINI_BUDGET)[0] == 14 and _aufzaehlung(D.teilklassen(kl, hul), MINI_BUDGET)[0] == 13


def test_milp_gegen_dp_und_lp_gegen_linprog():
    optimize = pytest.importorskip("scipy.optimize")
    sparse = pytest.importorskip("scipy.sparse")
    zahl = 0
    for fam, klassen, c in _instanzen():
        zahl += 1
        if zahl % 4:
            continue
        N = sum(len(ws) for ws, _ in klassen)
        k = len(klassen)
        A = sparse.lil_matrix((k, N))
        wrow, cost = np.zeros(N), np.zeros(N)
        pos = 0
        for ci, (ws, ps) in enumerate(klassen):
            for w, p in zip(ws, ps):
                A[ci, pos], wrow[pos], cost[pos] = 1, w, -p
                pos += 1
        A = A.tocsr()
        res = optimize.milp(cost, constraints=[optimize.LinearConstraint(A, lb=np.ones(k), ub=np.ones(k)), optimize.LinearConstraint(wrow.reshape(1, -1), lb=-np.inf, ub=c)],
                            integrality=np.ones(N), bounds=optimize.Bounds(0, 1), options={"mip_rel_gap": 0.0, "disp": False})
        assert res.status == 0 and int(round(-res.fun)) == rma_dp.loese(klassen, c)[0], (fam, zahl)
        lp = optimize.linprog(cost, A_ub=wrow.reshape(1, -1), b_ub=[c], A_eq=A, b_eq=np.ones(k), bounds=(0, 1), method="highs-ds")
        und, hul = D.reduziere(klassen)
        assert abs(-lp.fun - LP.lp_wert(LP.schritte(D.teilklassen(klassen, hul)), c)) < 1e-6 * max(1.0, -lp.fun), (fam, zahl)
        frac = [i for i in range(N) if 1e-7 < lp.x[i] < 1 - 1e-7]
        assert len(frac) in (0, 2)                                      # Eckpunktlösung: 0 oder 2 gebrochene Variablen (hier nur bestätigt, kein Beweis)
    assert zahl == ANZAHL


def test_eigene_pruefer_bestaetigen_die_dp_loesung_und_lehnen_falsche_ab(mini):
    kl, c = mini
    z, lsg, _ = rma_dp.loese(kl, c)
    assert PR.pruefe_loesung(kl, c, lsg, z)
    assert not PR.pruefe_loesung(kl, c, lsg, z + 1)                    # falscher Wert
    assert not PR.pruefe_loesung(kl, c, [2, 3, 3], 29)                 # Gewicht 6 + 4 + 5 = 15 über dem Budget
    assert not PR.pruefe_loesung(kl, c, [1, 1], 11)                    # falsche Länge
    assert not PR.pruefe_loesung(kl, c, [1, 1, 9], 11)                 # Stufe gibt es nicht
