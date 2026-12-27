-- I numeri della pagina: una riga per provincia con almeno 5000 studenti da fuori nel 2025/2026.
-- È la domanda 10 con altre colonne: tasse divise fra statali e non statali, esoneri, borse, quota da fuori,
-- affitti, trasporti e vita in città. I comuni di ogni provincia sono scelti a mano in comuni.csv.
with fuori as (
    select provincia_sede,
           sum(studenti) as studenti,
           sum(studenti) filter (provincia_residenza <> provincia_sede) as da_fuori
    from provenienza
    where anno = '2025/2026'
    group by provincia_sede
),
letti as (
    select provincia, sum(posti) as posti
    from posti_letto
    group by provincia
),
-- Media pesata sugli studenti che ogni ateneo ha in quella provincia (domanda 10).
costi as (
    select provincia_sede,
           sum(studenti * media_tutti) filter (gestione = 'statale')
             / sum(studenti) filter (gestione = 'statale') as tassa_statali,
           sum(studenti * media_tutti) filter (gestione = 'non statale')
             / sum(studenti) filter (gestione = 'non statale') as tassa_non_statali
    from provenienza
    join tasse on tasse.ateneo = provenienza.ateneo and tasse.anno = provenienza.anno
    join atenei on atenei.codice = provenienza.ateneo
    group by provincia_sede
),
-- Statali: su 100 iscritti quanti non pagano. Pesata come le tasse.
liberi as (
    select provincia_sede, sum(studenti * 100 * esonerati / iscritti) / sum(studenti) as esonerati_ogni_100
    from provenienza
    join esoneri on esoneri.ateneo = provenienza.ateneo and esoneri.anno = provenienza.anno
    join atenei on atenei.codice = provenienza.ateneo
    where gestione = 'statale'
    group by provincia_sede
),
-- Canone totale diviso superficie totale: le case grandi pesano di più. Diviso 12 è al mese.
canoni as (
    select provincia,
           sum(canone_annuo) / sum(superficie_mq) / 12 as al_mq,
           sum(case_affittate) as case_affittate
    from affitti
    join comuni using (codice_comune)
    group by provincia
),
zone as (
    select provincia, string_agg(comune, ', ' order by comuni.rowid) as comuni_affitto,
           string_agg(nome_istat, ', ' order by comuni.rowid) as comuni_trasporti
    from comuni
    group by provincia
),
-- Forlì e Cesena sono due capoluoghi: media semplice.
mezzi as (
    select provincia, avg(posti_km_abitante) as trasporti
    from comuni
    join trasporti on trasporti.comune = comuni.nome_istat
    group by provincia
),
parchi as (
    select provincia, avg(mq_abitante) as verde
    from comuni
    join verde on verde.comune = comuni.nome_istat
    group by provincia
),
-- L'aria è quella dei capoluoghi: per Pesaro e Urbino misura Pesaro, quindi non si usa.
vita as (
    select provincia,
           max(valore) filter (indicatore = 'aria' and provincia in (select provincia from comuni where nome_istat is not null)) as aria,
           max(valore) filter (indicatore = 'sicurezza') as sicurezza,
           max(valore) filter (indicatore = 'medici') as medici,
           max(valore) filter (indicatore = 'lavoro') as lavoro
    from benessere
    group by provincia
),
-- Le borse si conoscono per ateneo, non per sede: ogni ateneo porta in tutte le sue province
-- la stessa quota (domanda 8), pesata sugli studenti che ha lì. È una stima.
totali as (
    select ateneo, sum(studenti) as n
    from iscritti
    where anno = '2024/2025'
    group by ateneo
),
quote as (
    select borse.ateneo, 100 * concesse / n as ogni_100
    from borse
    join totali on totali.ateneo = borse.ateneo
),
aiuti as (
    select provincia_sede, sum(studenti * ogni_100) / sum(studenti) as borse_ogni_100
    from provenienza
    join quote on quote.ateneo = provenienza.ateneo
    where anno = '2024/2025'
    group by provincia_sede
)
select fuori.provincia_sede as codice,
       nome,
       studenti,
       da_fuori,
       round(100 * da_fuori / studenti, 1) as quota_da_fuori,
       posti,
       round(100 * posti / da_fuori, 1) as posti_ogni_100,
       round(tassa_statali) as tassa_statali,
       round(tassa_non_statali) as tassa_non_statali,
       round(borse_ogni_100, 1) as borse_ogni_100,
       round(esonerati_ogni_100, 1) as esonerati_ogni_100,
       round(20 * al_mq) as affitto,
       round(al_mq, 2) as affitto_mq,
       case_affittate,
       comuni_affitto,
       round(trasporti) as trasporti,
       comuni_trasporti,
       round(verde, 1) as verde,
       aria, sicurezza, medici, lavoro
from fuori
join province on province.codice = fuori.provincia_sede
left join letti on letti.provincia = fuori.provincia_sede
left join costi on costi.provincia_sede = fuori.provincia_sede
left join aiuti on aiuti.provincia_sede = fuori.provincia_sede
left join liberi on liberi.provincia_sede = fuori.provincia_sede
left join canoni on canoni.provincia = fuori.provincia_sede
left join zone on zone.provincia = fuori.provincia_sede
left join mezzi on mezzi.provincia = fuori.provincia_sede
left join parchi on parchi.provincia = fuori.provincia_sede
left join vita on vita.provincia = fuori.provincia_sede
where da_fuori >= 5000
order by nome;
