-- Domanda 9. Quanti posti letto ci sono ogni 100 studenti da fuori? Solo province con almeno 15000 studenti da fuori nel 2025/2026 e presenti in posti_letto.
--
-- Colonne, in quest'ordine: nome della provincia, da_fuori, posti, posti_ogni_100 (1 decimale)
-- Ordine: dalla più bassa alla più alta
-- Tabelle: provenienza, posti_letto, province
-- Novità: due with
-- Attenzione: In posti_letto una provincia ha più righe: vanno sommate, enti regionali e collegi insieme.
--
-- Scrivi la query qui sotto, salva ed esegui: .venv\Scripts\python.exe esegui.py 9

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
)
select nome, da_fuori, posti, round(100 * posti / da_fuori, 1) as posti_ogni_100
from fuori
join letti on provincia = provincia_sede
join province on codice = provincia_sede
order by posti_ogni_100;
