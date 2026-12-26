-- Gli atenei presenti in ogni provincia della pagina, con la loro tassa media.
select provincia_sede as codice,
       nome,
       gestione,
       sum(studenti) as studenti,
       round(max(media_tutti)) as tassa
from provenienza
join atenei on atenei.codice = provenienza.ateneo
left join tasse on tasse.ateneo = provenienza.ateneo
where provenienza.anno = '2025/2026'
group by provincia_sede, nome, gestione
having sum(studenti) >= 100
order by provincia_sede, studenti desc;
