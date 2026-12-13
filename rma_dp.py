"""Dynamische Programmierung für die Mehrfachauswahl (MCKP): exakt, ganzzahlig, mit Rückverfolgung. Privat in dieser Demo.

Je Klasse genau eine Stufe, Summe der Gewichte höchstens c, Summe der Gewinne maximal. Aufwand: (Zahl aller Stufen) mal (c + 1) Zellen;
diese Zahl heißt hier „DP-Zellen“ und ist die Zähleinheit aller Aufwandsvergleiche der Demo.
"""
import numpy as np

_NEG = -(1 << 60)


def loese(klassen, c):
    """Rückgabe (Optimum oder None, Stufenindex je Klasse oder None, DP-Zellen). None, wenn keine Auswahl zulässig ist
    (nur möglich, wenn eine Klasse keine Stufe hat oder alle Stufen schwerer als das Budget sind)."""
    c = int(c)
    dp = np.full(c + 1, _NEG, dtype=np.int64)
    dp[0] = 0
    wahl = []
    zellen = 0
    for ws, ps in klassen:
        neu = np.full(c + 1, _NEG, dtype=np.int64)
        wahl_k = np.full(c + 1, -1, dtype=np.int32)
        for t, (w, p) in enumerate(zip(ws, ps)):
            if w <= c:
                cand = dp[: c + 1 - w] + p
                seg = neu[w:]
                besser = cand > seg
                seg[besser] = cand[besser]
                wahl_k[w:][besser] = t
        dp = neu
        wahl.append(wahl_k)
        zellen += len(ws) * (c + 1)
    j = int(np.argmax(dp))
    best = int(dp[j])
    if best < 0:
        return None, None, zellen
    lsg = [0] * len(klassen)
    for ci in range(len(klassen) - 1, -1, -1):
        t = int(wahl[ci][j])
        lsg[ci] = t
        j -= klassen[ci][0][t]
    return best, lsg, zellen


def optimum_oder_none(klassen, c):
    """Nur der Zielwert; None, wenn eine Klasse leer ist oder nichts zulässig ist."""
    if any(len(ws) == 0 for ws, _ in klassen):
        return None
    return loese(klassen, c)[0]
