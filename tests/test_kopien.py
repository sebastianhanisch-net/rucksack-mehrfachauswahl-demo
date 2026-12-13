"""Kopier-Test der gemeinsamen Module (Besitzer: rucksack-core-demo, Stück 1): `rma_rng.py` und `rma_dp01.py` sind die Dateien `rsk_rng.py` und `rsk_dp.py`
bis auf das Präfix. Die CI sieht nur diesen Ordner, deshalb stehen die Prüfsummen und die eingefrorenen Werte hier (Stand der Freigabe 2026-12-13 09:35).

`rma_dp01.py` (0/1-Rucksack-DP) wird nur in Tests benutzt: Kreuztest „0/1-Aufgabe als Mehrfachauswahl mit zwei Stufen je Klasse“."""
import hashlib
import itertools
import random
from pathlib import Path

import pytest

import rma_dp
import rma_dp01
import rma_rng

ROOT = Path(__file__).resolve().parent.parent
SHA_RNG = "c3ae6658557903202bbf2d575a7d320e85740b112de796b7e6c526a4138e8547"
SHA_DP = "581e28398374532a3ed36db3e894e6a83512b7012c95bd95431b6644d247ba42"
VORLAGE_SHA256 = "d69b2b2fd67c1234cc0d79249676a662a2189d02803eea7d2edfb04b7a505a3f"
TRENNER = "\n\n# " + "-" * 117 + "\n# Ergänzungen der Rucksack-Familie"


def _als_rsk(name):
    text = (ROOT / name).read_bytes().decode("utf-8")
    return text.replace("rma_", "rsk_")


def test_kopie_der_zufallsquelle_ist_die_datei_aus_stueck_1_bis_auf_das_praefix():
    assert hashlib.sha256(_als_rsk("rma_rng.py").encode("utf-8")).hexdigest() == SHA_RNG


def test_kopie_der_dp_ist_die_datei_aus_stueck_1_bis_auf_das_praefix():
    assert hashlib.sha256(_als_rsk("rma_dp01.py").encode("utf-8")).hexdigest() == SHA_DP


def test_vorlage_der_website_unveraendert_oberhalb_der_trennlinie():
    text = (ROOT / "rma_rng.py").read_bytes().decode("utf-8")
    assert TRENNER in text
    assert hashlib.sha256(text.split(TRENNER, 1)[0].encode("utf-8")).hexdigest() == VORLAGE_SHA256


def test_bekannte_folge_zum_zufalls_seed_null_und_anker():
    r = rma_rng.SplitMix64(0)
    assert [r.next_u64() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]
    r = rma_rng.SplitMix64(42)
    assert [r.random().hex() for _ in range(2)] == ["0x1.7bae644c5fd6dp-1", "0x1.477f199d93378p-3"]


def test_eingefrorene_werte_der_ergaenzungen():
    assert rma_rng.mix_seed(1, 2, 3) == 18257785809785240901
    assert rma_rng.mix_seed(51000, 20, 20, 0) == 17025858816996470170
    assert rma_rng.rand_bits(rma_rng.SplitMix64(7), 40) == 980748996055


def test_rint_ist_lo_plus_below():
    a, b = rma_rng.SplitMix64(777), rma_rng.SplitMix64(777)
    for _ in range(200):
        assert a.rint(5, 15) == 5 + b.below(11)
    assert rma_rng.SplitMix64(3).rint(4, 4) == 4


def _aufzaehlung01(w, p, c):
    best = 0
    for x in itertools.product((0, 1), repeat=len(w)):
        if sum(a * b for a, b in zip(x, w)) <= c:
            best = max(best, sum(a * b for a, b in zip(x, p)))
    return best


@pytest.mark.parametrize("seed", range(30))
def test_kreuztest_01_aufgabe_als_mehrfachauswahl_mit_zwei_stufen(seed):
    """Jeder Gegenstand (w, p) ist eine Klasse mit den Stufen (0, 0) und (w, p): das Optimum der Mehrfachauswahl ist das des 0/1-Rucksacks."""
    rnd = random.Random(seed)
    n = rnd.randint(1, 9)
    w = [rnd.randint(1, 12) for _ in range(n)]
    p = [rnd.randint(1, 30) for _ in range(n)]
    c = rnd.randint(0, sum(w))
    klassen = [([0, wi], [0, pi]) for wi, pi in zip(w, p)]
    z, lsg, _ = rma_dp.loese(klassen, c)
    assert z == rma_dp01.dp_wert(w, p, c) == _aufzaehlung01(w, p, c)
