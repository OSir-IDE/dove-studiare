"""Scarica i dati aperti di Ministero, Agenzia delle entrate e Istat e ricostruisce il database da zero.

    python costruisci.py              usa i file già scaricati, scarica solo quelli mancanti
    python costruisci.py --aggiorna   riscarica tutto

Risultato: dati/universita.duckdb. Le tabelle pulite sono definite in sql/tabelle.sql.
"""
import base64
import csv
import hashlib
import io
import json
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen

import duckdb
from openpyxl import load_workbook

RADICE = Path(__file__).resolve().parent
ORIGINALI = RADICE / "dati" / "originali"
DATABASE = RADICE / "dati" / "universita.duckdb"
PORTALE = "https://dati-ustat.mur.gov.it/api/3/action/resource_show?id="
CATALOGO_OMI = "https://catalogodatiomi.agenziaentrate.gov.it/catalogo-omi-be-rest/"
ANNO_AFFITTI = "2025"


def leggi_fonti() -> list[dict]:
    with open(RADICE / "fonti.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def dal_ministero(risorsa_id: str) -> tuple[bytes, dict]:
    # L'indirizzo del file cambia quando il Ministero lo corregge; l'identificativo della risorsa no.
    with urlopen(PORTALE + risorsa_id, timeout=60) as r:
        risorsa = json.load(r)["result"]
    with urlopen(risorsa["url"], timeout=60) as r:
        contenuto = r.read()
    return contenuto, {"nome_ufficiale": risorsa["name"], "indirizzo": risorsa["url"],
                       "aggiornato_dal_ministero": (risorsa.get("last_modified") or "")[:10]}


def dal_catalogo_omi(scheda_id: str) -> tuple[bytes, dict]:
    """Il catalogo risponde con un JSON che contiene il CSV codificato."""
    corpo = json.dumps({"id": scheda_id, "configuration": {"anno": ANNO_AFFITTI}}).encode()
    richiesta = Request(CATALOGO_OMI + "api/OMI/downloadFile", corpo, {"Content-Type": "application/json"})
    with urlopen(richiesta, timeout=60) as r:
        risposta = json.load(r)
    return base64.b64decode(risposta["body"]), {"nome_ufficiale": risposta["nomeFile"], "indirizzo": CATALOGO_OMI}


def archivio_istat(indirizzo: str) -> zipfile.ZipFile:
    with urlopen(Request(indirizzo, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as r:
        return zipfile.ZipFile(io.BytesIO(r.read()))


def da_istat_citta(risorsa: str) -> tuple[bytes, dict]:
    """risorsa è archivio|file|tavola|colonna. Della tavola restano comune e valore del 2024."""
    indirizzo, file, tavola, colonna = risorsa.split("|")
    cartella = load_workbook(io.BytesIO(archivio_istat(indirizzo).read(file)), read_only=True, data_only=True)
    # il nome del foglio è "9.1" oppure "Tav 14.1 - verde urbano"
    foglio = next(f for f in cartella if tavola in f.title.split())
    tabella = [r for r in foglio.iter_rows(values_only=True) if r[0]]
    posto = next([str(c) for c in r].index("2024") for r in tabella if "2024" in map(str, r))
    linee = [f"{str(r[0]).strip()};{r[posto]}" for r in tabella if isinstance(r[posto], (int, float)) and r[posto] != 2024]
    return "\n".join([f"comune;{colonna}", *linee]).encode(), {
        "nome_ufficiale": f"{file}, tavola {tavola}", "indirizzo": indirizzo}


# Indicatori del Bes dei territori usati nella pagina, con l'anno più recente che copre le 41 province.
INDICATORI_BES = {"10AMB002P": 2024, "07SIC020P": 2024, "12SER002P": 2024, "03LAV003P-N22": 2025}


def da_istat_bes(indirizzo: str) -> tuple[bytes, dict]:
    archivio = archivio_istat(indirizzo)
    file = next(n for n in archivio.namelist() if "Indicatori_per_provincia" in n)
    testa, *dati = load_workbook(io.BytesIO(archivio.read(file)), read_only=True).worksheets[0].iter_rows(values_only=True)
    linee = []
    for r in (dict(zip(testa, r)) for r in dati):
        anno = INDICATORI_BES.get(r["CODICE"])
        if anno and r["SESSO"] == "Totale":
            linee.append(f"{r['CODICE']};{r['INDICATORE']};{anno};{r['TERRITORIO']};{r[f'V{anno}'] or ''}")
    return "\n".join(["codice;indicatore;anno;territorio;valore", *linee]).encode(), {
        "nome_ufficiale": file.split("/")[-1], "indirizzo": indirizzo}


SCARICA_DA = {"mur": dal_ministero, "omi": dal_catalogo_omi, "istat_citta": da_istat_citta, "istat_bes": da_istat_bes}


def scarica(fonte: dict, aggiorna: bool) -> None:
    """Salva il file originale così com'è, più una scheda con indirizzo, data e impronta."""
    destinazione = ORIGINALI / f"{fonte['nome']}.csv"
    if destinazione.exists() and not aggiorna:
        return
    contenuto, scheda = SCARICA_DA[fonte["fonte"]](fonte["risorsa"])
    if b";" not in contenuto[:1000]:
        raise ValueError(f"{fonte['nome']}: il file scaricato non sembra una tabella CSV")
    destinazione.write_bytes(contenuto)
    scheda |= {"scaricato_il": str(date.today()), "sha256": hashlib.sha256(contenuto).hexdigest()}
    destinazione.with_suffix(".json").write_text(json.dumps(scheda, ensure_ascii=False, indent=2), encoding="utf-8")


def testo(percorso: Path) -> str:
    """Alcuni file sono in UTF-8, altri nella vecchia codifica di Windows."""
    contenuto = percorso.read_bytes()
    try:
        return contenuto.decode("utf-8-sig")
    except UnicodeDecodeError:
        return contenuto.decode("cp1252")


def righe(percorso: Path) -> list[list[str]]:
    """Intestazione e righe del file, senza le righe del tutto vuote."""
    return [r for r in csv.reader(testo(percorso).splitlines(), delimiter=";") if any(c.strip() for c in r)]


def costruisci() -> None:
    # Si lavora su un file provvisorio: se qualcosa fallisce, il database precedente resta intatto.
    provvisorio = DATABASE.with_suffix(".nuovo")
    provvisorio.unlink(missing_ok=True)
    pulito = ORIGINALI.parent / "pulito.csv"
    with duckdb.connect(str(provvisorio)) as con:
        con.execute("create schema originali").fetchall()
        for fonte in leggi_fonti():
            intestazione, *dati = righe(ORIGINALI / f"{fonte['nome']}.csv")
            colonne = [c.strip().lower().replace(" ", "_") or f"vuota_{i}" for i, c in enumerate(intestazione)]
            storte = [r for r in dati if len(r) != len(colonne)]
            if storte:
                raise ValueError(f"{fonte['nome']}: {len(storte)} righe con un numero di colonne sbagliato, es. {storte[0]}")
            with open(pulito, "w", encoding="utf-8", newline="") as f:
                csv.writer(f, quoting=csv.QUOTE_ALL).writerows([colonne, *([c.strip() for c in r] for r in dati)])
            con.execute(f"create table originali.{fonte['nome']} as select * from "
                        f"read_csv('{pulito.as_posix()}', header=true, all_varchar=true, delim=',', quote='\"')").fetchall()
        con.execute(f"create table comuni as select * from read_csv('{(RADICE / 'comuni.csv').as_posix()}', "
                    "header=true, all_varchar=true, delim=';')").fetchall()
        for comando in (RADICE / "sql" / "tabelle.sql").read_text(encoding="utf-8").split(";\n"):
            if comando.strip():
                con.execute(comando).fetchall()
    pulito.unlink()
    provvisorio.replace(DATABASE)


def main() -> None:
    ORIGINALI.mkdir(parents=True, exist_ok=True)
    aggiorna = "--aggiorna" in sys.argv
    with ThreadPoolExecutor(4) as gruppo:
        list(gruppo.map(lambda f: scarica(f, aggiorna), leggi_fonti()))
    costruisci()
    with duckdb.connect(str(DATABASE), read_only=True) as con:
        for (tabella,) in con.execute("select table_name from information_schema.tables "
                                      "where table_schema = 'main' order by 1").fetchall():
            print(f"{tabella:<24}{con.execute(f'select count(*) from {tabella}').fetchall()[0][0]:>9} righe")
    print(f"Database pronto: {DATABASE}")


if __name__ == "__main__":
    main()
