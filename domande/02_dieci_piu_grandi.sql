-- Domanda 2. Quali sono i 10 atenei con più studenti nel 2025/2026?
--
-- Colonne, in quest'ordine: nome, citta, studenti
-- Ordine: dal più grande al più piccolo
-- Tabelle: iscritti, atenei
-- Novità: join, limit
-- Attenzione: iscritti ha solo il codice: nome e città stanno in atenei.
--
-- Scrivi la query qui sotto, salva ed esegui: .venv\Scripts\python.exe esegui.py 2

select nome, citta, sum(studenti) as totale
from iscritti
join atenei on ateneo = codice
where anno = '2025/2026'
group by nome, citta
order by totale desc
limit 10
