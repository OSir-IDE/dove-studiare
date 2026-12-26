-- Domanda 6. Quali 10 province attirano più studenti residenti altrove nel 2025/2026?
--
-- Colonne, in quest'ordine: nome della provincia, da_fuori
-- Ordine: dalla più alta alla più bassa
-- Tabelle: provenienza, province
-- Novità: confronto fra due colonne con <>
-- Attenzione: Sono da fuori gli studenti con provincia_residenza diversa da provincia_sede.
--
-- Scrivi la query qui sotto, salva ed esegui: .venv\Scripts\python.exe esegui.py 6

select nome, sum(studenti) as da_fuori
from provenienza
join province on codice = provincia_sede
where anno = '2025/2026'
  and provincia_residenza <> provincia_sede
group by nome
order by da_fuori desc
limit 10
