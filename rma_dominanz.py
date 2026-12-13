"""Streichregeln einer Mehrfachauswahl-Aufgabe: Dominanz (verlustfrei) und obere Hülle (nur für das LP).

Vokabular: Klasse = Maßnahme, Stufe = Gegenstand der Klasse (Gewicht w = Aufwand, Gewinn p = Wirkung). Jede Klasse hat die Nullstufe (0, 0)
(„Maßnahme nicht durchführen“); gewählt wird genau eine Stufe je Klasse. Eine Klasse ist ein Paar (ws, ps) aus Listen gleicher Länge.

* **Beherrscht (IP-Dominanz):** Stufe i wird von einer anderen Stufe j derselben Klasse beherrscht, wenn w_j <= w_i und p_j >= p_i gilt
  (bei identischen Stufen bleibt die mit der kleinsten Nummer). Das Streichen ändert das Optimum nie (Satz: j kann i in jeder Lösung ersetzen).
* **LP-beherrscht:** unter den unbeherrschten Stufen liegt i auf oder unter der Strecke zwischen einer leichteren und einer schwereren Stufe.
  Übrig bleiben die Ecken der oberen Hülle. Für das LP ändert das nichts, für die ganzzahlige Aufgabe kann es das Optimum senken.
"""


def unbeherrscht(ws, ps):
    """Indizes der unbeherrschten Stufen, nach Gewicht aufsteigend und Gewinn streng aufsteigend."""
    idx = sorted(range(len(ws)), key=lambda i: (ws[i], -ps[i], i))
    keep = []
    bester = None
    for i in idx:
        if bester is None or ps[i] > bester:
            keep.append(i)
            bester = ps[i]
    return keep


def huelle(ws, ps, keep):
    """Ecken der oberen konkaven Hülle der unbeherrschten Stufen `keep` (Gewicht aufsteigend); Punkte auf oder unter einer Verbindung fallen weg."""
    st = []
    for i in keep:
        while len(st) >= 2:
            a, b = st[-2], st[-1]
            if (ps[b] - ps[a]) * (ws[i] - ws[a]) <= (ps[i] - ps[a]) * (ws[b] - ws[a]):
                st.pop()
            else:
                break
        st.append(i)
    return st


def teilklassen(klassen, idx_je_klasse):
    """Die Klassen, eingeschränkt auf die Stufen mit den angegebenen Indizes (Reihenfolge der Indizes bleibt)."""
    return [([ws[i] for i in ix], [ps[i] for i in ix]) for (ws, ps), ix in zip(klassen, idx_je_klasse)]


def reduziere(klassen):
    """Rückgabe (unbeherrschte Indizes je Klasse, Hüllen-Indizes je Klasse)."""
    und = [unbeherrscht(ws, ps) for ws, ps in klassen]
    hul = [huelle(ws, ps, ku) for (ws, ps), ku in zip(klassen, und)]
    return und, hul


def zaehle(klassen):
    """(alle Stufen, nach der Dominanz übrige, Hüllenpunkte)."""
    und, hul = reduziere(klassen)
    return sum(len(ws) for ws, _ in klassen), sum(len(x) for x in und), sum(len(x) for x in hul)
