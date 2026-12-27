"""I numeri della pagina, ricalcolati in Python senza le query di sql/citta.sql."""
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import duckdb
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import costruisci  # noqa: E402
import crea_pagina  # noqa: E402

pytestmark = pytest.mark.skipif(not costruisci.DATABASE.exists(), reason="database assente: python costruisci.py")


@pytest.fixture(scope="module")
def con():
    with duckdb.connect(str(costruisci.DATABASE), read_only=True) as c:
        yield c


@pytest.fixture(scope="module")
def dati(con):
    return crea_pagina.raccogli(con)


@pytest.fixture(scope="module")
def citta(dati):
    return dati["DATI"]


@pytest.fixture(scope="module")
def attese(con):
    def tutto(tabella):
        return con.execute(f"select * from {tabella}").fetchall()
    gestione = {a[0]: a[3] for a in tutto("atenei")}
    tassa = {t[1]: float(t[3]) for t in tutto("tasse")}
    concesse = {b[1]: b[4] for b in tutto("borse")}
    iscritti = defaultdict(int)
    for anno, ateneo, _, n in tutto("iscritti"):
        if anno == "2024/2025":
            iscritti[ateneo] += n
    posti = defaultdict(int)
    for _, provincia, _, n in tutto("posti_letto"):
        posti[provincia] += n
    def originale(nome):
        return list(csv.DictReader(costruisci.testo(costruisci.ORIGINALI / f"{nome}.csv").splitlines(), delimiter=";"))
    iscritti_tasse = {r["COD_ATENEO"]: int(r["ISCRITTI_LAUREA"]) for r in originale("iscritti_tasse")
                      if r["CODICE_ISCRIZIONE"].strip() == "T1"}
    esonerati = defaultdict(int)
    for r in originale("esoneri"):
        esonerati[r["COD_ATENEO"]] += int(r["ESONERO_TOTALE_LAUREA"]) if r["ESONERO_TOTALE_LAUREA"].strip().isdigit() else 0
    with open(costruisci.RADICE / "comuni.csv", encoding="utf-8", newline="") as f:
        comuni = list(csv.DictReader(f, delimiter=";"))
    provincia_di = {r["codice_comune"]: r["provincia"] for r in comuni}
    canone, metri, case = defaultdict(int), defaultdict(int), defaultdict(int)
    for r in originale("affitti"):
        if r["Cod_com"] in provincia_di:
            p = provincia_di[r["Cod_com"]]
            canone[p] += int(r["CANONE_ANNUO_EURO_A"])
            metri[p] += int(r["SUPERFICIE_MQ_A"])
            case[p] += int(r["N_ABITAZIONI_LOCATE_A"])
    posti_km = {re.sub(r" \(\w\)$", "", r["comune"]): int(r["posti_km_abitante"]) for r in originale("trasporti")}
    mezzi = defaultdict(list)
    for r in comuni:
        if r["nome_istat"]:
            mezzi[r["provincia"]].append(posti_km[r["nome_istat"]])
    mq = {re.sub(r" \(\w\)$", "", r["comune"]): float(r["mq_abitante"]) for r in originale("verde")}
    bes = {(r["codice"], r["territorio"]): r["valore"] for r in originale("benessere")}
    nomi = dict(tutto("province"))
    capoluoghi = {r["provincia"] for r in comuni if r["nome_istat"]}
    parchi = defaultdict(list)
    for r in comuni:
        if r["nome_istat"]:
            parchi[r["provincia"]].append(mq[r["nome_istat"]])
    def indicatore(codice, provincia):
        try:
            return float(bes[codice, nomi[provincia]].replace(",", "."))
        except ValueError:      # "...." = dato mancante
            return None
    s = defaultdict(lambda: defaultdict(float))
    for anno, ateneo, sede, casa, _, n in tutto("provenienza"):
        p = s[sede]
        if anno == "2025/2026":
            p["studenti"] += n
            p["da_fuori"] += n if casa != sede else 0
        elif anno == "2024/2025":
            if ateneo in tassa:
                p[gestione[ateneo] + " n"] += n
                p[gestione[ateneo] + " euro"] += n * tassa[ateneo]
            if gestione[ateneo] == "statale" and ateneo in iscritti_tasse:
                p["liberi n"] += n
                p["liberi"] += n * 100 * esonerati[ateneo] / iscritti_tasse[ateneo]
            if ateneo in concesse:
                p["borse n"] += n
                p["borse"] += n * 100 * concesse[ateneo] / iscritti[ateneo]
    return {k: {"studenti": p["studenti"], "da_fuori": p["da_fuori"], "posti": posti[k],
                "quota_da_fuori": 100 * p["da_fuori"] / p["studenti"], "posti_ogni_100": 100 * posti[k] / p["da_fuori"],
                "tassa_statali": p["statale euro"] / p["statale n"] if p["statale n"] else None,
                "tassa_non_statali": p["non statale euro"] / p["non statale n"] if p["non statale n"] else None,
                "borse_ogni_100": p["borse"] / p["borse n"], "esonerati_ogni_100": p["liberi"] / p["liberi n"],
                "affitto_mq": canone[k] / metri[k] / 12, "affitto": 20 * canone[k] / metri[k] / 12, "case_affittate": case[k],
                "trasporti": sum(mezzi[k]) / len(mezzi[k]) if mezzi[k] else None,
                "verde": sum(parchi[k]) / len(parchi[k]) if parchi[k] else None,
                "aria": indicatore("10AMB002P", k) if k in capoluoghi else None,
                "sicurezza": indicatore("07SIC020P", k), "medici": indicatore("12SER002P", k),
                "lavoro": indicatore("03LAV003P-N22", k)}
            for k, p in s.items() if p["da_fuori"] >= 5000}


def test_le_province_sono_quelle(citta, attese):
    assert {c["codice"] for c in citta} == set(attese) and len(citta) == 41


@pytest.mark.parametrize("colonna, tolleranza", [
    ("studenti", 0), ("da_fuori", 0), ("posti", 0), ("quota_da_fuori", .0501), ("posti_ogni_100", .0501),
    ("borse_ogni_100", .0501), ("tassa_statali", .501), ("tassa_non_statali", .501),
    ("esonerati_ogni_100", .0501), ("affitto", .501), ("affitto_mq", .00501), ("case_affittate", 0), ("trasporti", .501),
    ("verde", .0501), ("aria", 0), ("sicurezza", 0), ("medici", 0), ("lavoro", 0)])
def test_numeri(citta, attese, colonna, tolleranza):
    for c in citta:
        atteso = attese[c["codice"]][colonna]
        if atteso is None:
            assert c[colonna] is None
        else:
            assert c[colonna] == pytest.approx(atteso, abs=tolleranza), c["nome"]


def test_dati_mancanti_dichiarati(citta):
    """Le stesse assenze scritte nelle note della pagina."""
    def senza(chiave):
        return [c["nome"] for c in citta if c[chiave] is None]
    assert senza("trasporti") == senza("verde") == ["Pesaro e Urbino"]
    assert senza("aria") == ["Catanzaro", "Cosenza", "Pesaro e Urbino", "Siena"]
    assert senza("sicurezza") == senza("medici") == senza("lavoro") == []
    for c in citta:
        assert all(c[k] is not None for k in ("tassa_statali", "posti_ogni_100", "borse_ogni_100", "quota_da_fuori",
                                             "affitto", "esonerati_ogni_100")), c["nome"]
        assert c["atenei"]


def test_viaggi(con, dati):
    attesi = defaultdict(int)
    for anno, _, sede, casa, _, n in con.execute("select * from provenienza").fetchall():
        if anno == "2025/2026" and casa != sede and casa not in ("998", "999"):
            attesi[casa, sede] += n
    grandi = {k: n for k, n in attesi.items() if n >= 100}
    assert {(da, a): n for da, a, n in dati["VIAGGI"]} == grandi
    assert .9 <= sum(grandi.values()) / sum(attesi.values()) < 1       # «9 studenti su 10»
    assert {k for coppia in grandi for k in coppia} <= set(dati["LUOGHI"])


def test_la_pagina_contiene_i_dati_e_non_carica_nulla(dati):
    pagina = crea_pagina.crea(dati)
    for nome, chiave in (("CITTA", "DATI"), ("VIAGGI", "VIAGGI"), ("LUOGHI", "LUOGHI")):
        assert json.loads(re.search(rf"^const {nome} = (.*);$", pagina, re.M).group(1)) == dati[chiave]
    # icona e caratteri sono scritti dentro la pagina: ammessi solo come data:
    assert not re.search(r"""(src=|<link(?! rel="icon" href="data:)|@import|url\((?!data:)|fetch\()""", pagina)


def test_la_pagina_pubblicata_e_aggiornata(dati):
    assert crea_pagina.PAGINA.read_text(encoding="utf-8") == crea_pagina.crea(dati), "esegui crea_pagina.py"


def test_quattro_esonerati_su_dieci_hanno_la_borsa(con):
    statali = {c for c, g in con.execute("select codice, gestione from atenei").fetchall() if g == "statale"}
    righe = [(r["DESCRIZIONE_ESONERO_TOTALE"], int(r["ESONERO_TOTALE_LAUREA"])) for r in csv.DictReader(
        costruisci.testo(costruisci.ORIGINALI / "esoneri.csv").splitlines(), delimiter=";")
        if r["COD_ATENEO"] in statali and r["ESONERO_TOTALE_LAUREA"].strip().isdigit()]
    con_borsa = sum(n for tipo, n in righe if tipo.startswith("Beneficiari") or "e Beneficiari" in tipo)
    assert .35 < con_borsa / sum(n for _, n in righe) < .45


def test_un_nome_non_puo_chiudere_lo_script(dati):
    assert "</script><b>" not in crea_pagina.crea({**dati, "DATI": [{"nome": "</script><b>"}]})
