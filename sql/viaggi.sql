-- Gli spostamenti disegnati nello sfondo: da quale provincia a quale provincia, e quanti studenti.
-- Senza l'estero, e solo le tratte con almeno 100 studenti: sono 9 studenti su 10.
select provincia_residenza as da,
       provincia_sede as a,
       sum(studenti) as studenti
from provenienza
where anno = '2025/2026'
  and provincia_residenza <> provincia_sede
  and provincia_residenza not in ('998', '999')
group by provincia_residenza, provincia_sede
having sum(studenti) >= 100
order by studenti desc, da, a;
