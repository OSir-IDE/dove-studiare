# Dove studiare

> **In English:** a website that compares 41 Italian university provinces on rent, fees, grants, student housing and daily life, from official open data. Every number is recalculated by automated tests. The site is in Italian.

Quanto è accessibile studiare fuori casa in Italia, città per città: affitti, tasse, borse di studio, posti letto e trasporti, dai dati aperti di Ministero dell'Università, Agenzia delle entrate e Istat.

**[Apri il sito](https://osir-ide.github.io/dove-studiare/)**

[![La prima schermata del sito: l'Italia all'alba con le scie degli studenti che cambiano provincia](docs/anteprima.jpg)](https://osir-ide.github.io/dove-studiare/)

Si ordinano 41 province per un numero alla volta, oppure con una classifica su misura: ognuno dice quanto contano per lui dieci temi, dall'affitto all'aria. Se ne mettono a confronto fino a tre. Sotto ogni numero c'è scritto che cosa misura e che cosa no.

## Come è nato

È un progetto personale, costruito con l'aiuto di Claude Code: codice, pagina e test sono scritti in gran parte dall'IA. Le scelte su che cosa confrontare e come mostrarlo sono mie. Le dieci domande in `domande/` sono il mio esercizio per imparare SQL, svolto con molti indizi e correzioni dell'IA.

L'IA non è usata nel sito e non produce nessun numero: ogni valore viene dai file ufficiali ed è ricalcolato in Python dai test, senza passare dalle query della pagina.

## Ricostruire il database

```powershell
uv venv --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
.venv\Scripts\python.exe costruisci.py
.venv\Scripts\python.exe -m pytest -q
```

`costruisci.py` scarica i file elencati in `fonti.csv` e crea `dati/universita.duckdb`. Con `--aggiorna` li riscarica. Accanto a ogni file originale c'è una scheda con indirizzo, data e impronta.

## La pagina web

```powershell
.venv\Scripts\python.exe crea_pagina.py
```

Crea `docs/index.html`, che GitHub Pages pubblica: un file solo, che si apre con un doppio clic e non scarica nulla. I numeri vengono da `sql/citta.sql` e `sql/atenei_citta.sql`; testi, stile e movimenti sono in `pagina/modello.html`. Lo sfondo è disegnato da `pagina/sfondo.js` senza librerie: le scie sono gli spostamenti reali fra province (`sql/viaggi.sql`), una ogni 600 studenti circa; coste e coordinate sono approssimate a mano e servono solo al disegno. `tests/test_pagina.py` ricalcola ogni numero in Python, senza quelle query.

## Le tabelle

| Tabella | Una riga per | Colonne | Periodo |
| --- | --- | --- | --- |
| `atenei` | ateneo | `codice`, `nome`, `tipo`, `gestione`, `attivo`, `citta`, `regione` | |
| `province` | provincia | `codice`, `nome` | |
| `iscritti` | anno, ateneo, sesso | `anno`, `ateneo`, `sesso`, `studenti` | 2000/2001 – 2025/2026, senza 2009/2010 |
| `provenienza` | anno, ateneo, provincia della sede, provincia di residenza, gruppo di corsi | `anno`, `ateneo`, `provincia_sede`, `provincia_residenza`, `gruppo`, `studenti` | 2010/2011 – 2025/2026 |
| `tasse` | ateneo | `anno`, `ateneo`, `media_paganti`, `media_tutti` (euro) | 2024/2025 |
| `borse` | ateneo | `anno`, `ateneo`, `domande`, `idonei`, `concesse` | 2024/2025 |
| `posti_letto` | gestore, provincia, comune | `gestore`, `provincia`, `comune`, `posti` | 1° novembre 2025 |
| `esoneri` | ateneo | `anno`, `ateneo`, `esonerati`, `iscritti` (corsi di laurea) | 2024/2025 |
| `affitti` | comune, tipo di contratto | `anno`, `codice_comune`, `comune`, `segmento`, `case_affittate`, `superficie_mq`, `canone_annuo` (euro) | 2025 |
| `trasporti` | comune capoluogo | `comune`, `posti_km_abitante` | 2024 |
| `verde` | comune capoluogo | `comune`, `mq_abitante` (verde fruibile) | 2024 |
| `benessere` | provincia, indicatore | `provincia`, `indicatore` (`aria`, `sicurezza`, `medici`, `lavoro`), `anno`, `valore` | 2024, `lavoro` 2025 |
| `comuni` | comune usato nella pagina | `provincia`, `codice_comune`, `comune`, `nome_istat` | |

`ateneo` corrisponde a `atenei.codice`; `provincia`, `provincia_sede` e `provincia_residenza` corrispondono a `province.codice`. `comuni` è scritta a mano in `comuni.csv`: collega ogni provincia della pagina al capoluogo e, dove l'ateneo è altrove, ai comuni in cui si studia (Rende, Urbino, Fisciano, Baronissi, Cesena). Le tabelle scaricate, non modificate, sono nello schema `originali`.

## Le domande

In `domande/` ci sono 10 domande in ordine di difficoltà, una per file. Si scrive la query nel file, si salva e si esegue:

```powershell
.venv\Scripts\python.exe esegui.py 1
```

`esegui.py` mostra il risultato e lo confronta con quello ricalcolato in `risposte.py`, in Python e senza SQL. Apre il database in sola lettura.

## Limiti dei dati

- **Da fuori provincia non vuol dire fuorisede.** `provenienza` dice dove uno studente risiede, non dove vive: comprende i pendolari.
- **`provenienza` è incompleta.** Il Ministero esclude le università telematiche e i gruppi con meno di 5 studenti. Rispetto agli iscritti degli stessi atenei manca circa il 3%, fino al 10% in un ateneo piccolo come Camerino. Chi viene da lontano è probabilmente il più sottostimato. Per i totali si usa `iscritti`.
- **In `iscritti` manca il 2009/2010**: non c'è nel file del Ministero.
- **I dati 2025/2026 sono provvisori**, secondo il Ministero.
- **`posti_letto` non è tutta l'offerta.** Ci sono gli enti regionali per il diritto allo studio e i collegi universitari; mancano le residenze gestite dagli atenei e quelle private.
- **Una provincia senza righe in `posti_letto`** non compare nei file del Ministero: non è detto che non abbia posti.
- **`borse`** riguarda solo le borse regionali per i corsi di laurea, non quelle pagate dagli atenei.
- **`affitti` non è il prezzo di una stanza.** Sono case affittate per intero, con contratti registrati nel 2025. La pagina mostra il canone medio di 20 m²: la parte di chi divide in quattro una casa da 80 m², spese escluse.
- **`trasporti`** misura quanto servizio c'è, non la puntualità, ed esclude i treni. Riguarda solo i capoluoghi: per Cosenza e Salerno non comprende Rende e Fisciano, per Urbino manca.
- **`esoneri`** conta chi non paga nulla; chi ha solo uno sconto non c'è. Comprende chi ha la borsa (circa 4 su 10 negli atenei statali): `esoneri` e `borse` non vanno sommati.
- **Il punteggio su misura** è la media delle posizioni nei temi scelti (100 la prima, 0 l'ultima; «Molto» pesa il doppio). Con altri pesi metà delle province può spostarsi di oltre venti posti: per questo non c'è una classifica ufficiale della qualità della vita, e i pesi li sceglie chi legge.
- **`benessere`** vale per tutta la provincia. `sicurezza` è una percezione, non i reati; `lavoro` comprende gli studenti che lavorano. `aria` è la centralina peggiore del capoluogo: manca per Catanzaro, Cosenza e Siena e non si usa per Urbino.
- **`tasse`** è una media: non dice quanto paga una persona con un certo reddito.

## Fonti

- Ministero dell'Università e della Ricerca, [portale dei dati dell'istruzione superiore](https://dati-ustat.mur.gov.it), licenza Italian Open Data License v2.0.
- Agenzia delle entrate – OMI, [Catalogo dati OMI](https://catalogodatiomi.agenziaentrate.gov.it/catalogo-omi-be-rest/), scheda 013, licenza CC BY 4.0.
- Istat, [Ambiente urbano, anno 2024](https://www.istat.it/comunicato-stampa/ambiente-urbano-anno-2024/), tavola 9.1 sulla mobilità e 14.1 sul verde, licenza CC BY 4.0.
- Istat, [Bes dei territori 2026](https://www.istat.it/notizia/bes-dei-territori-edizione-2026/), quattro indicatori, licenza CC BY 4.0.

Codici e nomi sono stati uniformati; le regole sono commentate in `sql/tabelle.sql`. Gli enti che pubblicano i dati non hanno partecipato al progetto.

## Licenza

Il codice è distribuito con [licenza MIT](LICENSE). Il carattere Titillium Web, disegnato dagli studenti dell'Accademia di Belle Arti di Urbino, ha la [licenza OFL](pagina/caratteri/OFL.txt). I dati restano sotto le licenze indicate nelle fonti.
