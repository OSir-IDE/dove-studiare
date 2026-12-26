-- Domanda 1. Quanti studenti ha ogni ateneo nel 2025/2026?
--
-- Colonne, in quest'ordine: ateneo (il codice), studenti
-- Ordine: dal più grande al più piccolo
-- Tabelle: iscritti
-- Novità: where, sum, group by, order by
-- Attenzione: Ogni ateneo ha due righe, F e M: vanno sommate.
--
-- Scrivi la query qui sotto, salva ed esegui: .venv\Scripts\python.exe esegui.py 1

select ateneo, sum(studenti) as totale
from iscritti
where anno = '2025/2026'
group by ateneo
order by totale desc
