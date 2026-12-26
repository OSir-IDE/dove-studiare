-- Domanda 8. Quante borse regionali sono state concesse ogni 100 iscritti nel 2024/2025, ateneo per ateneo?
--
-- Colonne, in quest'ordine: nome, borse_ogni_100 (1 decimale)
-- Ordine: dalla più alta alla più bassa
-- Tabelle: borse, iscritti, atenei
-- Novità: with
-- Attenzione: Prima si sommano gli iscritti per ateneo, poi si uniscono alle borse: al contrario le borse si contano due volte.
--
-- Scrivi la query qui sotto, salva ed esegui: .venv\Scripts\python.exe esegui.py 8

with totali as (
    select ateneo, sum(studenti) as n
    from iscritti
    where anno = '2024/2025'
    group by ateneo
)
select nome, round(100 * concesse / n, 1) as borse_ogni_100
from borse
join totali on borse.ateneo = totali.ateneo
join atenei on codice = borse.ateneo
order by borse_ogni_100 desc;
