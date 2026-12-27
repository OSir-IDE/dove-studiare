"""Crea la pagina web dal database: python crea_pagina.py

Esegue sql/citta.sql, sql/atenei_citta.sql e sql/viaggi.sql, mette i numeri e pagina/sfondo.js dentro pagina/modello.html e scrive
docs/index.html, che GitHub Pages pubblica: un file solo, che si apre con un doppio clic e non chiede nulla a internet.
"""
import base64
import csv
import json
import sys

import duckdb

from costruisci import DATABASE, RADICE

MODELLO = RADICE / "pagina" / "modello.html"
PAGINA = RADICE / "docs" / "index.html"


def numero(valore):
    """I decimali di DuckDB diventano numeri normali, interi quando lo sono."""
    if valore is None or isinstance(valore, (str, int)):
        return valore
    return int(valore) if valore == int(valore) else float(valore)


def righe(con, file: str) -> list[dict]:
    cursore = con.execute((RADICE / "sql" / file).read_text(encoding="utf-8"))
    colonne = [c[0] for c in cursore.description]
    return [dict(zip(colonne, map(numero, r))) for r in cursore.fetchall()]


def raccogli(con) -> dict:
    citta = righe(con, "citta.sql")
    atenei = righe(con, "atenei_citta.sql")
    for c in citta:
        c["atenei"] = [{k: v for k, v in a.items() if k != "codice"} for a in atenei if a["codice"] == c["codice"]]
    with open(RADICE / "pagina" / "coordinate.csv", encoding="utf-8", newline="") as f:
        luoghi = {r["codice"]: [float(r["lat"]), float(r["lon"])] for r in csv.DictReader(f, delimiter=";")}
    return {"DATI": citta, "VIAGGI": [list(v.values()) for v in righe(con, "viaggi.sql")], "LUOGHI": luoghi}


def caratteri() -> str:
    """Titillium Web dentro la pagina: stesso aspetto ovunque, senza chiedere nulla a internet."""
    regole = []
    for peso in (400, 600, 700):
        dati = base64.b64encode((RADICE / "pagina" / "caratteri" / f"titillium-{peso}.woff2").read_bytes()).decode()
        regole.append(f'@font-face {{ font-family: "Titillium Web"; font-weight: {peso}; font-display: swap; '
                      f'src: url(data:font/woff2;base64,{dati}) format("woff2"); }}')
    return "\n".join(regole)


def crea(dati: dict) -> str:
    pagina = MODELLO.read_text(encoding="utf-8")
    # "<" codificato: un nome non può mai chiudere lo <script>
    parti = {f"/*{nome}*/null": json.dumps(v, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
             for nome, v in dati.items()}
    parti["/*CARATTERI*/"] = caratteri()
    parti["/*SFONDO*/"] = (RADICE / "pagina" / "sfondo.js").read_text(encoding="utf-8")
    for segnaposto, testo in parti.items():
        if pagina.count(segnaposto) != 1:
            raise ValueError(f"In {MODELLO.name} il segnaposto {segnaposto} deve comparire una volta sola")
        pagina = pagina.replace(segnaposto, testo)
    return pagina


def main() -> int:
    if not DATABASE.exists():
        print("Manca il database: esegui prima costruisci.py")
        return 2
    with duckdb.connect(str(DATABASE), read_only=True) as con:
        dati = raccogli(con)
    PAGINA.write_text(crea(dati), encoding="utf-8", newline="\n")
    print(f"{len(dati['DATI'])} città in {PAGINA}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
