-- Domanda 4. Quanti atenei e quanti studenti hanno gli statali e i non statali nel 2025/2026?
--
-- Colonne, in quest'ordine: gestione, atenei, studenti
-- Ordine: ordine libero
-- Tabelle: iscritti, atenei
-- Novità: count(distinct ...)
-- Attenzione: Contando le righe ogni ateneo varrebbe due volte: una per F e una per M.
--
-- Scrivi la query qui sotto, salva ed esegui: .venv\Scripts\python.exe esegui.py 4

select gestione, count(distinct codice) as atenei, sum(studenti) as studenti
from iscritti
join atenei on codice = ateneo
where anno = '2025/2026'
group by gestione
