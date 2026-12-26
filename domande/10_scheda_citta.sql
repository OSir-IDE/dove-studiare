-- Domanda 10. La scheda di ogni città: per le province della domanda 9, aggiungi la tassa media.
--
-- Colonne, in quest'ordine: nome della provincia, da_fuori, posti_ogni_100 (1 decimale), tassa_media (senza decimali)
-- Ordine: dalla tassa più bassa alla più alta
-- Tabelle: le tabelle della domanda 9, più tasse
-- Novità: media pesata
-- Attenzione: La tassa media di una provincia è la media di media_tutti pesata sugli studenti che ogni ateneo ha in quella provincia
-- nel 2024/2025, l'anno delle tasse: sum(studenti * media_tutti) / sum(studenti). Contano solo gli atenei presenti in tasse.
--
-- Scrivi la query qui sotto, salva ed esegui: .venv\Scripts\python.exe esegui.py 10

with fuori as (
    select provincia_sede, sum(studenti) as da_fuori
    from provenienza
    where anno = '2025/2026' and provincia_residenza <> provincia_sede
    group by provincia_sede
    having sum(studenti) >= 15000
),
letti as (
    select provincia, sum(posti) as posti
    from posti_letto
    group by provincia
),
costi as (
    select provincia_sede, sum(studenti * media_tutti) / sum(studenti) as tassa
    from provenienza
    join tasse on tasse.ateneo = provenienza.ateneo
              and tasse.anno = provenienza.anno
    group by provincia_sede
)
select nome, da_fuori,
       round(100 * posti / da_fuori, 1) as posti_ogni_100,
       round(tassa) as tassa_media
from fuori
join letti on provincia = fuori.provincia_sede
join costi on costi.provincia_sede = fuori.provincia_sede
join province on codice = fuori.provincia_sede
order by tassa_media asc;
