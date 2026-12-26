-- Domanda 3. Quanto si paga in media in ogni ateneo statale, fra chi paga?
--
-- Colonne, in quest'ordine: nome, citta, media_paganti
-- Ordine: dal più caro al meno caro
-- Tabelle: tasse, atenei
-- Novità: join, where su un'altra tabella
-- Attenzione: La colonna gestione di atenei vale 'statale' oppure 'non statale'.
--
-- Scrivi la query qui sotto, salva ed esegui: .venv\Scripts\python.exe esegui.py 3

select nome, citta, media_paganti
from tasse
join atenei on codice = ateneo
where gestione = 'statale'
order by media_paganti desc
