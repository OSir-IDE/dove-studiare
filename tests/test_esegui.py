"""La correzione riconosce il risultato giusto e gli errori più comuni (dati finti, nessuna soluzione qui)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import esegui  # noqa: E402
import risposte  # noqa: E402

ATTESE = [("A", 30), ("B", 20), ("C", 10)]


@pytest.mark.parametrize("righe, indizio", [
    ([("A", 30), ("B", 20), ("C", 10)], None),
    ([], "nessuna riga"),
    ([("A",), ("B",), ("C",)], "colonne"),
    ([("A", 30), ("B", 20)], "righe"),
    ([("A", 30), ("B", 21), ("C", 10)], "non torna"),
    ([("A", 30), ("Z", 20), ("C", 10)], "non mi aspettavo"),
    ([("A", 30), ("A", 30), ("B", 20)], "ripetuta"),
    ([("C", 10), ("B", 20), ("A", 30)], "ordine")])
def test_correggi(righe, indizio):
    esito = esegui.correggi(1, righe, ATTESE)
    assert esito is None if indizio is None else indizio in esito


def test_arrotondamento():
    assert esegui.uguali(7, 2, 33.3, 100 / 3) and not esegui.uguali(7, 2, 33.5, 100 / 3)


def test_ogni_domanda_ha_un_file_e_una_risposta():
    for numero in risposte.RISPOSTE:
        assert esegui.query(numero).startswith(f"-- Domanda {numero}.")


def test_file_con_soli_commenti():
    assert esegui.vuota("-- solo un commento\n\n;") and not esegui.vuota("-- commento\nselect 1")
