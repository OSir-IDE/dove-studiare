"""Le risposte attese alle 10 domande, ricalcolate in Python senza SQL.

Servono a controllare le query di domande/. Ogni funzione restituisce le righe attese.
ORDINE dice su quale colonna (da 0) ordinare: positivo crescente, negativo decrescente, None libero.
"""
from collections import defaultdict

ANNO, ANNO_TASSE = "2025/2026", "2024/2025"
ORDINE = {1: (1, -1), 2: (2, -1), 3: (2, -1), 4: None, 5: (0, 1), 6: (1, -1), 7: (2, -1), 8: (1, -1), 9: (3, 1), 10: (3, 1)}


class Dati:
    def __init__(self, con):
        self.con = con

    def __getattr__(self, tabella):
        cursore = self.con.cursor().execute(f"select * from {tabella}")
        colonne = [c[0] for c in cursore.description]
        righe = [dict(zip(colonne, r)) for r in cursore.fetchall()]
        setattr(self, tabella, righe)
        return righe


def somma(righe, chiave, valore="studenti"):
    totali = defaultdict(int)
    for r in righe:
        totali[r[chiave]] += r[valore]
    return dict(totali)


def per_codice(righe):
    return {r["codice"]: r for r in righe}


def iscritti(d, anno):
    return somma([r for r in d.iscritti if r["anno"] == anno], "ateneo")


def sedi(d):
    """Per provincia della sede: tutti gli studenti e quelli da fuori."""
    anno = [r for r in d.provenienza if r["anno"] == ANNO]
    return (somma(anno, "provincia_sede"),
            somma([r for r in anno if r["provincia_residenza"] != r["provincia_sede"]], "provincia_sede"))


def r1(d):
    return list(iscritti(d, ANNO).items())


def r2(d):
    a = per_codice(d.atenei)
    primi = sorted(iscritti(d, ANNO).items(), key=lambda x: -x[1])[:10]
    return [(a[c]["nome"], a[c]["citta"], n) for c, n in primi]


def r3(d):
    a = per_codice(d.atenei)
    return [(a[t["ateneo"]]["nome"], a[t["ateneo"]]["citta"], t["media_paganti"])
            for t in d.tasse if a[t["ateneo"]]["gestione"] == "statale"]


def r4(d):
    a, gruppi = per_codice(d.atenei), defaultdict(list)
    for c, n in iscritti(d, ANNO).items():
        gruppi[a[c]["gestione"]].append(n)
    return [(g, len(n), sum(n)) for g, n in gruppi.items()]


def r5(d):
    a, anni = per_codice(d.atenei), defaultdict(lambda: [None, None])
    for r in d.iscritti:
        i = 0 if a[r["ateneo"]]["tipo"] == "Universita Telematica" else 1
        anni[r["anno"]][i] = (anni[r["anno"]][i] or 0) + r["studenti"]
    return [(anno, *v) for anno, v in anni.items()]


def r6(d):
    p = per_codice(d.province)
    return [(p[c]["nome"], n) for c, n in sorted(sedi(d)[1].items(), key=lambda x: -x[1])[:10]]


def r7(d):
    p, (tutti, fuori) = per_codice(d.province), sedi(d)
    return [(p[c]["nome"], n, 100 * fuori.get(c, 0) / n) for c, n in tutti.items() if n >= 10000]


def r8(d):
    a, n = per_codice(d.atenei), iscritti(d, ANNO_TASSE)
    return [(a[b["ateneo"]]["nome"], 100 * b["concesse"] / n[b["ateneo"]]) for b in d.borse if b["ateneo"] in n]


def r9(d):
    p, fuori, posti = per_codice(d.province), sedi(d)[1], somma(d.posti_letto, "provincia", "posti")
    return [(p[c]["nome"], n, posti[c], 100 * posti[c] / n) for c, n in fuori.items() if n >= 15000 and c in posti]


def r10(d):
    media = {t["ateneo"]: float(t["media_tutti"]) for t in d.tasse}
    nome, spesa, studenti = {r["codice"]: r["nome"] for r in d.province}, defaultdict(float), defaultdict(int)
    for r in d.provenienza:
        if r["anno"] == ANNO_TASSE and r["ateneo"] in media:
            spesa[nome[r["provincia_sede"]]] += r["studenti"] * media[r["ateneo"]]
            studenti[nome[r["provincia_sede"]]] += r["studenti"]
    return [(n, fuori, ogni, spesa[n] / studenti[n]) for n, fuori, _, ogni in r9(d)]


RISPOSTE = {1: r1, 2: r2, 3: r3, 4: r4, 5: r5, 6: r6, 7: r7, 8: r8, 9: r9, 10: r10}
DECIMALI = {(7, 2): 1, (8, 1): 1, (9, 3): 1, (10, 2): 1, (10, 3): 0}
