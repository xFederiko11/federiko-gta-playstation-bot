# Breaking News Watch: verifica fonti e pausa Buffer

Il Newswire resta la fonte primaria. Se la scansione non riesce, il ciclo prova una sola lettura
della sezione Featured News della pagina ufficiale [GTA VI](https://www.rockstargames.com/VI).
Legge solo schede datate di GTA VI su Rockstar e distingue tra fonte indisponibile,
struttura non riconosciuta e copertura parziale. Un risultato parziale senza segnalazioni non
dimostra che non esistano novità. La data è quella visibile sulla scheda, non l'orario di uscita.
Gli ID Rockstar evitano di confondere varianti dello stesso link.

Le note `featured_review_only` sono piste per la verifica umana sull'articolo ufficiale,
mai elementi della coda di pubblicazione. Non sostituiscono le note patch o GTA+ e non
richiedono immagini, account, chiavi o download di pacchetti.

La ricerca resta attiva mentre Buffer è in pausa. Il Watch legge il registro di pausa esistente
prima di riservare e nuovamente prima di aprire un client Buffer. Una pausa attiva o un
registro illeggibile fermano la consegna; nessun tentativo o reinvio. Non cambiano la cadenza,
le regole di pubblicazione, il calendario o la data di chiusura del Watch.

Prova locale, senza pubblicare e senza contattare Buffer:

```sh
python -m pip install -r requirements-free.txt
python -m unittest -q test_official_newswire_fallback_v1 test_buffer_backoff_v1 test_launch_cadence_v1
```
