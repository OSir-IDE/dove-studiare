-- Dalle tabelle originali del Ministero (tutto testo) alle tabelle pulite su cui si fanno le domande.
-- I codici sono testo: quello di un ateneo ha 5 cifre (05801), quello di una provincia 3 (058).

-- Una riga per provincia. 998 = estero, 999 = non definita.
-- Il Sud Sardegna non esiste più: serve per 85 studenti di Cagliari fra il 2010 e il 2014.
create table province as
select distinct lpad(codistatprov, 3, '0') as codice, provinciares as nome
from originali.iscritti_residenza
union all
select '111', 'Sud Sardegna (provincia soppressa)';

-- Una riga per ateneo.
create table atenei as
select cod_ateneo as codice,
       nomeoperativo as nome,
       descrizione as tipo,
       case statalelibera when 'S' then 'statale' when 'L' then 'non statale' end as gestione,
       status = 'A' as attivo,
       citta,
       regione
from originali.atenei;

-- Totale ufficiale per ateneo, anno e sesso. Comprende le telematiche.
create table iscritti as
select annoa as anno, lpad(ateneocod, 5, '0') as ateneo, sesso, iscritti::integer as studenti
from originali.iscritti_ateneo;

-- Da dove vengono e dove studiano. Mancano le telematiche e i gruppi con meno di 5 studenti:
-- in tutto circa il 3% degli iscritti, soprattutto fra chi viene da lontano.
create table provenienza as
select i.annoa as anno,
       lpad(i.ateneocod, 5, '0') as ateneo,
       -- in questo file le città metropolitane hanno 200 in più: 258 è Roma (058)
       case when i.sedep::integer between 201 and 299 then lpad((i.sedep::integer - 200)::varchar, 3, '0')
            when i.sedep = '90' then '312'       -- vecchio codice di Sassari
            when i.sedep = '91' then '114'       -- vecchio codice di Nuoro
            else lpad(i.sedep, 3, '0') end as provincia_sede,
       p.codice as provincia_residenza,
       i.gruppocodice as gruppo,
       sum(i.iscritti::integer) as studenti      -- somma: Firenze compare sia come 48 sia come 248
from originali.iscritti_provenienza i
left join province p on p.nome = i.residenzap
group by all;

-- Tassa media dei corsi di laurea, in euro. I tre totali nazionali del file sono esclusi.
create table tasse as
select replace(anno_accademico, '-', '/') as anno,
       cod_ateneo as ateneo,
       replace(tassa_media_paganti_laurea, ',', '.')::decimal(10, 2) as media_paganti,
       replace(tassa_media_totale_iscritti_laurea, ',', '.')::decimal(10, 2) as media_tutti
from originali.tasse
where cod_ateneo not in ('TTTTT', 'SSSSS', 'LLLLL');

-- Borse di studio regionali, corsi di laurea. Le sedi distaccate hanno 2 cifre in più nel codice:
-- le prime 5 sono sempre l'ateneo, quindi qui sono sommate.
create table borse as
select replace(anno_accademico, '-', '/') as anno,
       left(codice_istituto, 5) as ateneo,
       sum(interventi_laurea::integer) filter (codice_intervento = '1') as domande,
       sum(interventi_laurea::integer) filter (codice_intervento = '2') as idonei,
       sum(interventi_laurea::integer) filter (codice_intervento = '3') as concesse
from originali.borse
where tipo_istituto = 'Ateneo' and codice_intervento in ('1', '2', '3')
group by all;

-- Posti letto al 1° novembre 2025. Per la Sardegna il file usa le province vecchie: qui sono aggiornate.
create table posti_letto as
with tutti as (
    select 'ente regionale' as gestore, codice_provincia, nome_comune, numero from originali.posti_dsu
    union all
    select 'collegio', codice_provincia, nome_comune, numero from originali.posti_collegi
)
select gestore,
       case when nome_comune = 'OLBIA' then '113'
            when codice_provincia = '090' then '312'
            when codice_provincia = '091' then '114'
            when codice_provincia = '092' then '318'
            else codice_provincia end as provincia,
       nome_comune as comune,
       sum(numero::integer) as posti
from tutti
group by all;

-- Quanti iscritti ai corsi di laurea non pagano le tasse, per qualsiasi motivo (reddito, borsa, disabilità...).
-- I tipi di esonero non si sovrappongono: ogni studente è contato una volta. "N" vuol dire non comunicato.
create table esoneri as
select replace(e.anno_accademico, '-', '/') as anno,
       e.cod_ateneo as ateneo,
       sum(try_cast(esonero_totale_laurea as integer)) as esonerati,
       max(try_cast(i.iscritti_laurea as integer)) as iscritti
from originali.esoneri e
join originali.iscritti_tasse i on i.cod_ateneo = e.cod_ateneo and i.codice_iscrizione = 'T1'
group by all;

-- Case affittate per intero con un contratto registrato nel 2025. Le ultime righe del file raccolgono
-- i comuni con troppo pochi contratti e non hanno codice: sono escluse.
create table affitti as
select anno,
       cod_com as codice_comune,
       comune,
       segmento,
       n_abitazioni_locate_a::integer as case_affittate,
       superficie_mq_a::integer as superficie_mq,
       canone_annuo_euro_a::bigint as canone_annuo
from originali.affitti
where cod_com <> '';

-- Posti offerti da autobus, tram e metropolitana per i chilometri percorsi, per abitante del capoluogo, 2024.
create table trasporti as
select regexp_replace(comune, ' \([a-z*]\)$', '') as comune, posti_km_abitante::integer as posti_km_abitante
from originali.trasporti
where comune not like '%(*)' and comune not like 'Capoluoghi%';

-- Metri quadrati di verde urbano fruibile per abitante del capoluogo, 2024.
create table verde as
select regexp_replace(comune, ' \([a-z*]\)$', '') as comune, mq_abitante::double as mq_abitante
from originali.verde
where comune not like '%(*)' and comune not like 'Capoluoghi%';

-- Quattro indicatori del Bes dei territori, solo per le province. "...." vuol dire che il dato manca.
create table benessere as
select province.codice as provincia,
       case b.codice when '10AMB002P' then 'aria'
                     when '07SIC020P' then 'sicurezza'
                     when '12SER002P' then 'medici'
                     when '03LAV003P-N22' then 'lavoro' end as indicatore,
       anno,
       try_cast(replace(valore, ',', '.') as decimal(6, 1)) as valore
from originali.benessere b
join province on province.nome = b.territorio;
