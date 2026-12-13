"""Schrankentest (Variablenfixierung) für die Mehrfachauswahl.

Ist ⌊UB_i⌋ <= z_start, wobei UB_i die obere LP-Schranke aller Lösungen mit Stufe i ist und z_start der Wert einer **erreichbaren** Lösung,
dann kann Stufe i keine Lösung über z_start liefern und darf fallen. Der **Zielwert** bleibt erhalten: z* = max(z_start, Optimum des Rests).
Die optimale Lösung selbst kann mit herausfallen (steht ihr Wert schon als Startwert da, fällt sogar jede Stufe). Ein Startwert über dem Optimum
ist keine erreichbare Lösung und wird abgelehnt.
"""
from rma_dp import optimum_oder_none
from rma_dominanz import teilklassen
from rma_lp import Schranke


class UnzulaessigerStartwert(ValueError):
    pass


def schrankentest(klassen, keep_idx, st, c, z_start):
    """Streicht aus den Stufen `keep_idx` (je Klasse, schon nach der Dominanz) alle, die allein schwerer als c sind oder deren abgerundete
    Schranke höchstens z_start ist. Rückgabe (Indizes je Klasse der verbleibenden Stufen, Zahl der gestrichenen, Zahl der „allein zu schweren“)."""
    sch = Schranke(st, c)
    rest_idx = []
    gestrichen = 0
    zu_schwer = 0
    for ci, (ws, ps) in enumerate(klassen):
        neu = []
        for i in keep_idx[ci]:
            if ws[i] > c:
                gestrichen += 1
                zu_schwer += 1
                continue
            if sch.floor_ub(ci, ws[i], ps[i]) <= z_start:
                gestrichen += 1
            else:
                neu.append(i)
        rest_idx.append(neu)
    return rest_idx, gestrichen, zu_schwer


def zielwert_nach_schranke(klassen, keep_idx, st, c, z_start, z_opt=None):
    """Führt Schrankentest und DP auf dem Rest aus. Rückgabe dict: rest_idx, gestrichen, zu_schwer, uebrig (Stufen nach der Dominanz),
    rest_opt (Optimum des Rests oder None), ziel = max(z_start, rest_opt), zellen (DP-Zellen des Rests). Ist `z_opt` bekannt (Optimum), wird ein
    Startwert darüber abgelehnt (UnzulaessigerStartwert), ebenso ein negativer."""
    if z_start < 0 or (z_opt is not None and z_start > z_opt):
        raise UnzulaessigerStartwert(f"Startwert {z_start} ist keine erreichbare Lösung")
    rest_idx, gestrichen, zu_schwer = schrankentest(klassen, keep_idx, st, c, z_start)
    rest_cl = teilklassen(klassen, rest_idx)
    rest_opt = optimum_oder_none(rest_cl, c)
    uebrig = sum(len(x) for x in keep_idx)
    zellen = sum(len(ws) for ws, _ in rest_cl) * (c + 1)   # verbleibende Stufen mal (c + 1); ohne Abkürzung bei einer leeren Klasse
    return dict(rest_idx=rest_idx, gestrichen=gestrichen, zu_schwer=zu_schwer, uebrig=uebrig, rest_opt=rest_opt,
                ziel=max(z_start, rest_opt if rest_opt is not None else -1), zellen=zellen)
