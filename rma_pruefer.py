"""Unabhängige Prüfer auf Rohdaten: nach der Definition gerechnet, ohne Code aus rma_dominanz, rma_dp oder rma_lp.

* `pruefe_loesung`: eine Stufe je Klasse, Gewicht <= c, Gewinn neu aus den Stufen summiert.
* `aufzaehlen`: alle Kombinationen (nur für kleine Aufgaben, Zahl der Kombinationen begrenzt).
* `beherrscht_nach_definition`, `lp_beherrscht_nach_definition`: O(n^2) und O(n^3) nach den Definitionen.
"""
import itertools

MAX_KOMBINATIONEN = 2_000_000


def pruefe_loesung(klassen, c, lsg, wert):
    if lsg is None or len(lsg) != len(klassen):
        return False
    gw = 0
    gp = 0
    for (ws, ps), t in zip(klassen, lsg):
        if not (0 <= t < len(ws)):
            return False
        gw += ws[t]
        gp += ps[t]
    return gw <= c and gp == wert


def aufzaehlen(klassen, c):
    """Alle zulässigen Kombinationen als Liste (Wert, Gewicht, Stufen-Tupel), absteigend nach Wert (dann Gewicht, dann Tupel)."""
    zahl = 1
    for ws, _ in klassen:
        zahl *= max(1, len(ws))
    if zahl > MAX_KOMBINATIONEN:
        raise ValueError(f"{zahl} Kombinationen: zu viele zum Aufzählen")
    out = []
    for t in itertools.product(*[range(len(ws)) for ws, _ in klassen]):
        w = sum(klassen[i][0][t[i]] for i in range(len(klassen)))
        p = sum(klassen[i][1][t[i]] for i in range(len(klassen)))
        if w <= c:
            out.append((p, w, t))
    out.sort(key=lambda x: (-x[0], x[1], x[2]))
    return out


def optimum_aufzaehlung(klassen, c):
    zul = aufzaehlen(klassen, c)
    return zul[0][0] if zul else None


def beherrscht_nach_definition(ws, ps):
    """Menge der beherrschten Indizes: eine andere Stufe ist nicht schwerer und nicht schlechter (bei Gleichheit gewinnt die kleinere Nummer)."""
    out = set()
    for i in range(len(ws)):
        for j in range(len(ws)):
            if j != i and ws[j] <= ws[i] and ps[j] >= ps[i] and ((ws[j], ps[j]) != (ws[i], ps[i]) or j < i):
                out.add(i)
                break
    return out


def lp_beherrscht_nach_definition(ws, ps, keep):
    """Unter den unbeherrschten Stufen `keep`: i liegt auf oder unter der Strecke zwischen einer leichteren und einer schwereren Stufe."""
    ks = sorted(keep)
    out = set()
    for i in ks:
        for j in ks:
            if ws[j] >= ws[i]:
                continue
            for l in ks:
                if ws[l] > ws[i] and (ps[l] - ps[j]) * (ws[i] - ws[j]) >= (ps[i] - ps[j]) * (ws[l] - ws[j]):
                    out.add(i)
    return out
