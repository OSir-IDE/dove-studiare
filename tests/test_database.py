"""Il database corrisponde ai file originali? Prima serve: python costruisci.py

I totali attesi sono ricalcolati qui in Python dai file del Ministero, senza passare dal database.
"""
import csv
import sys
from collections import Counter
from pathlib import Path

import duckdb
import pytest

RADICE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
import costruisci  # noqa: E402

pytestmark = pytest.mark.skipif(not costruisci.DATABASE.exists(), reason="database assente: python costruisci.py")


def originale(nome):
    linee = costruisci.testo(costruisci.ORIGINALI / f"{nome}.csv").splitlines()
    return [r for r in csv.DictReader(linee, delimiter=";") if any((v or "").strip() for v in r.values())]


@pytest.fixture(scope="module")
def sql():
    with duckdb.connect(str(costruisci.DATABASE), read_only=True) as con:
        yield lambda q: con.execute(q).fetchall()


# ------------------------------------------------------------- totali uguali agli originali
def test_iscritti_per_anno(sql):
    attesi = Counter()
    for r in originale("iscritti_ateneo"):
        attesi[r["AnnoA"]] += int(r["Iscritti"])
    assert dict(sql("select anno, sum(studenti) from iscritti group by 1")) == dict(attesi)


def test_provenienza_per_anno(sql):
    attesi = Counter()
    for r in originale("iscritti_provenienza"):
        attesi[r["AnnoA"]] += int(r["Iscritti"])
    assert dict(sql("select anno, sum(studenti) from provenienza group by 1")) == dict(attesi)


def test_posti_letto(sql):
    attesi = {g: sum(int(r["NUMERO"]) for r in originale(f))
              for g, f in (("ente regionale", "posti_dsu"), ("collegio", "posti_collegi"))}
    assert dict(sql("select gestore, sum(posti) from posti_letto group by 1")) == attesi


def test_borse(sql):
    attesi = Counter()
    for r in originale("borse"):
        if r["TIPO_ISTITUTO"].strip() == "Ateneo" and r["CODICE_INTERVENTO"].strip() in ("1", "2", "3"):
            attesi[r["CODICE_INTERVENTO"].strip()] += int(r["INTERVENTI_LAUREA"] or 0)
    assert sql("select sum(domande), sum(idonei), sum(concesse) from borse") == [(attesi["1"], attesi["2"], attesi["3"])]


def test_tasse(sql):
    attesi = {r["COD_Ateneo"]: float(r["TASSA_MEDIA_PAGANTI_LAUREA"].replace(",", ".") or "nan")
              for r in originale("tasse") if r["COD_Ateneo"].isdigit()}
    trovati = {a: float(v) if v is not None else float("nan") for a, v in sql("select ateneo, media_paganti from tasse")}
    assert trovati == pytest.approx(attesi, nan_ok=True)


def test_affitti(sql):
    righe = [r for r in originale("affitti") if r["Cod_com"].strip()]
    assert sql("select sum(case_affittate), sum(superficie_mq), sum(canone_annuo) from affitti") == [
        tuple(sum(int(r[k]) for r in righe) for k in ("N_ABITAZIONI_LOCATE_A", "SUPERFICIE_MQ_A", "CANONE_ANNUO_EURO_A"))]


# ------------------------------------------------------------- confronto con numeri pubblicati altrove
def test_affitti_contro_il_rapporto_omi(sql):
    """Rapporto immobiliare 2026, tabella 52: contratti ordinari lunghi 81,5 euro al m² l'anno.
    Qui mancano i comuni con pochi contratti: lo scarto deve restare sotto l'1%."""
    [(canone,)] = sql("select sum(canone_annuo) / sum(superficie_mq) from affitti where segmento = 'ORD_L'")
    assert canone == pytest.approx(81.5, rel=.01)


def test_trasporti_contro_il_comunicato_istat(sql):
    """Valori scritti nel comunicato Istat del 9 settembre 2026."""
    attesi = {"Milano": 16374, "Venezia": 9950, "Roma": 7293, "Firenze": 7072}
    assert {c: v for c, v in sql("select * from trasporti") if c in attesi} == attesi


def test_esoneri_coerenti_con_le_tasse(sql):
    """Chi non paga si ricava anche da media di tutti / media di chi paga: due file diversi, stessa risposta."""
    scarti = sql("select abs(100 * esonerati / iscritti - 100 * (1 - media_tutti / media_paganti)) from esoneri "
                 "join tasse using (ateneo) join atenei on codice = ateneo where gestione = 'statale' and media_paganti > 0")
    assert len(scarti) > 55 and max(s for (s,) in scarti) < 4


def test_iscritti_contro_totale_ufficiale(sql):
    """Il file nazionale e quello per ateneo sono due pubblicazioni diverse: possono scostarsi di poco."""
    ufficiali = {r["AnnoA"]: int(r["Iscritti"].replace(".", "")) for r in originale("iscritti_anno")}
    for anno, totale in sql("select anno, sum(studenti) from iscritti where anno >= '2015' group by 1"):
        assert abs(totale - ufficiali[anno]) <= 0.001 * ufficiali[anno], anno


# ------------------------------------------------------------- codici che si abbinano, niente doppioni
@pytest.mark.parametrize("tabella, colonna, elenco", [
    ("iscritti", "ateneo", "atenei"), ("provenienza", "ateneo", "atenei"), ("tasse", "ateneo", "atenei"),
    ("borse", "ateneo", "atenei"), ("provenienza", "provincia_sede", "province"),
    ("provenienza", "provincia_residenza", "province"), ("posti_letto", "provincia", "province"),
    ("esoneri", "ateneo", "atenei"), ("comuni", "provincia", "province")])
def test_ogni_codice_esiste(sql, tabella, colonna, elenco):
    assert sql(f"select distinct {colonna} from {tabella} where {colonna} is null "
               f"or {colonna} not in (select codice from {elenco})") == []


@pytest.mark.parametrize("tabella, chiave", [
    ("atenei", "codice"), ("province", "codice"), ("province", "nome"), ("iscritti", "anno, ateneo, sesso"),
    ("tasse", "anno, ateneo"), ("borse", "anno, ateneo"), ("esoneri", "anno, ateneo"),
    ("affitti", "codice_comune, segmento"), ("trasporti", "comune"), ("verde", "comune"), ("benessere", "provincia, indicatore"), ("comuni", "codice_comune"), ("posti_letto", "gestore, provincia, comune"),
    ("provenienza", "anno, ateneo, provincia_sede, provincia_residenza, gruppo")])
def test_niente_doppioni(sql, tabella, chiave):
    assert sql(f"select {chiave} from {tabella} group by all having count(*) > 1") == []


# ------------------------------------------------------------- casi controllati a mano
@pytest.mark.parametrize("comune, provincia", [
    ("ROMA", "Roma"), ("CAGLIARI", "Cagliari"), ("SASSARI", "Sassari"), ("ALGHERO", "Sassari"),
    ("OLBIA", "Gallura Nord-Est Sardegna"), ("NUORO", "Nuoro")])
def test_provincia_del_comune(sql, comune, provincia):
    assert sql(f"select distinct p.nome from posti_letto l join province p on p.codice = l.provincia "
               f"where comune = '{comune}'") == [(provincia,)]


def test_sede_principale_nella_citta_giusta(sql):
    """La provincia in cui un ateneo ha più studenti è quella della sua sede, per le grandi città."""
    casi = {"05801": "Roma", "01502": "Milano", "06301": "Napoli", "09201": "Cagliari", "09001": "Sassari"}
    trovati = dict(sql("select ateneo, arg_max(nome, n) from (select v.ateneo, p.nome, sum(studenti) n from provenienza v "
                       "join province p on p.codice = v.provincia_sede group by all) group by 1"))
    assert {a: trovati.get(a) for a in casi} == casi


def test_borse_in_ordine_logico(sql):
    """Non possono esserci più idonei che domande, né più borse che idonei."""
    assert sql("select a.nome, domande, idonei, concesse from borse b join atenei a on a.codice = b.ateneo "
               "where idonei > domande or concesse > idonei") == []


def test_provenienza_mai_oltre_il_totale(sql):
    assert sql("""with t as (select anno, ateneo, sum(studenti) n from iscritti group by all),
                       p as (select anno, ateneo, sum(studenti) n from provenienza group by all)
                  select * from p left join t using (anno, ateneo) where t.n is null or p.n > t.n""") == []
