"""Das Handbeispiel „Mini-Haus“: drei erfundene Maßnahmen mit Stufen, Budget 5. Jede Zahl lässt sich von Hand nachrechnen (README, tests/test_handbeispiel.py).

Jede Klasse ist ein Paar (Aufwände, Wirkungen); Stufe 0 ist „nicht durchführen“ (0, 0)."""

MINI_NAMEN = ["Dämmung (konkav)", "Fenster (S-förmig)", "Heizung (Schwelle)"]
MINI_KLASSEN = [
    ([0, 3, 6], [0, 9, 12]),
    ([0, 1, 3, 4], [0, 2, 8, 10]),
    ([0, 1, 4, 5], [0, 3, 3, 7]),
]
MINI_BUDGET = 5
MINI_BUDGET_MAX = 9      # Schieber des Experiments 4: Budget 0 bis 9
