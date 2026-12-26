-- Domanda 7. In quali province la quota di studenti da fuori è più alta nel 2025/2026? Solo province con almeno 10000 studenti.
--
-- Colonne, in quest'ordine: nome della provincia, studenti, percentuale_da_fuori (1 decimale)
-- Ordine: dalla più alta alla più bassa
-- Tabelle: provenienza, province
-- Novità: having, round
-- Attenzione: where filtra le righe prima di raggrupparle, having filtra i gruppi dopo.
--
-- Scrivi la query qui sotto, salva ed esegui: .venv\Scripts\python.exe esegui.py 7

select nome,
       sum(studenti) as totale,
       round(100 * sum(studenti) filter (where provincia_residenza <> provincia_sede)
                 / sum(studenti), 1) as percentuale
from provenienza
join province on codice = provincia_sede
where anno = '2025/2026'
group by nome
having sum(studenti) >= 10000
order by percentuale desc
