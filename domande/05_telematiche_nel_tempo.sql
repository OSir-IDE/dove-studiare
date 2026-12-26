-- Domanda 5. Come sono cambiati gli iscritti, anno per anno, nelle telematiche e in tutti gli altri atenei?
--
-- Colonne, in quest'ordine: anno, telematiche, altri
-- Ordine: dal primo anno all'ultimo
-- Tabelle: iscritti, atenei
-- Novità: sum(...) filter (where ...)
-- Attenzione: La colonna tipo di atenei vale 'Universita Telematica' (senza accento) per le telematiche.
--
-- Scrivi la query qui sotto, salva ed esegui: .venv\Scripts\python.exe esegui.py 5

select anno,
       sum(studenti) filter (where tipo = 'Universita Telematica') as telematiche,
       sum(studenti) filter (where tipo <> 'Universita Telematica') as altri
from iscritti
join atenei on codice = ateneo
group by anno
order by anno
