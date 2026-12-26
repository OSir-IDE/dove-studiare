"""Esegue la query di una domanda e dice se il risultato torna.

    .venv\\Scripts\\python.exe esegui.py 1
"""
import re
import sys
from decimal import Decimal
from pathlib import Path

import duckdb

import risposte
from costruisci import DATABASE, RADICE

RIGHE_MOSTRATE = 15


def query(numero: int) -> str:
    percorso = next((RADICE / "domande").glob(f"{numero:02d}_*.sql"))
    return percorso.read_text(encoding="utf-8-sig")


def vuota(sql: str) -> bool:
    return not re.sub(r"--[^\n]*", "", sql).strip(" \n\r\t;")


def tabella(colonne: list[str], righe: list[tuple]) -> str:
    def scrivi(v):
        return "" if v is None else str(v)
    mostrate = [[scrivi(v) for v in r] for r in righe[:RIGHE_MOSTRATE]]
    larghe = [max(len(r[i]) for r in [colonne, *mostrate]) for i in range(len(colonne))]
    testo = ["  ".join(v.ljust(n) for v, n in zip(r, larghe)).rstrip() for r in [colonne, ["-" * n for n in larghe], *mostrate]]
    if len(righe) > RIGHE_MOSTRATE:
        testo.append(f"... e altre {len(righe) - RIGHE_MOSTRATE} righe")
    return "\n".join(testo)


def uguali(numero: int, colonna: int, trovato, atteso) -> bool:
    if trovato is None or atteso is None:
        return trovato is None and atteso is None
    if isinstance(atteso, (int, float, Decimal)):
        if isinstance(trovato, str):
            return False
        cifre = risposte.DECIMALI.get((numero, colonna))
        tolleranza = 0.001 if cifre is None else 0.5 * 10 ** -cifre + 1e-6
        return abs(float(trovato) - float(atteso)) <= tolleranza
    return trovato == atteso


def correggi(numero: int, righe: list[tuple], attese: list[tuple]) -> str | None:
    """None se il risultato è giusto, altrimenti un indizio che non svela la risposta."""
    if not righe:
        return "La query non restituisce nessuna riga: controlla le condizioni in where."
    if len(righe[0]) != len(attese[0]):
        return f"Le colonne sono {len(righe[0])}, ne servono {len(attese[0])}: guarda l'elenco in cima al file."
    if len(righe) != len(attese):
        return f"Le righe sono {len(righe)}, ne servono {len(attese)}: forse manca un filtro o un raggruppamento."
    per_nome = {r[0]: r for r in attese}
    for r in righe:
        if r[0] not in per_nome:
            return f"Nella prima colonna non mi aspettavo «{r[0]}»."
        for i, (trovato, atteso) in enumerate(zip(r, per_nome[r[0]])):
            if not uguali(numero, i, trovato, atteso):
                return f"Per «{r[0]}» la colonna {i + 1} vale {trovato}, ma non torna."
    if len({r[0] for r in righe}) != len(righe):
        return "Qualche riga è ripetuta."
    if ordine := risposte.ORDINE[numero]:
        colonna, verso = ordine
        valori = [r[colonna] for r in righe]
        if valori != sorted(valori, reverse=verso < 0):
            return "I numeri sono giusti, manca solo l'ordine richiesto."
    return None


def main() -> int:
    if len(sys.argv) != 2 or not sys.argv[1].isdigit() or int(sys.argv[1]) not in risposte.RISPOSTE:
        print("Uso: esegui.py N, con N da 1 a 10")
        return 2
    if not DATABASE.exists():
        print("Manca il database: esegui prima costruisci.py")
        return 2
    numero = int(sys.argv[1])
    sql = query(numero)
    if vuota(sql):
        print("Il file è ancora vuoto: scrivi la query sotto i commenti e salvalo.")
        return 1
    with duckdb.connect(str(DATABASE), read_only=True) as con:      # sola lettura: non si può rovinare nulla
        try:
            cursore = con.execute(sql)
            colonne, righe = [c[0] for c in cursore.description], cursore.fetchall()
        except duckdb.Error as errore:
            print(f"La query ha un errore:\n\n{errore}")
            return 1
        print(tabella(colonne, righe), end="\n\n")
        problema = correggi(numero, righe, risposte.RISPOSTE[numero](risposte.Dati(con)))
    print(f"NON ANCORA. {problema}" if problema else "GIUSTO.")
    return 1 if problema else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
