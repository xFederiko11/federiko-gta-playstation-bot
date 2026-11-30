# Bot X — autonomia operativa permanente

Bot e sito devono funzionare senza sessioni ChatGPT, WORK, Mac o iPhone.
GitHub Actions e integrazioni autorizzate sono il motore permanente.
A ogni intervento verificare risultati reali, non solo il colore del workflow:
- ricerca: heartbeat e fonti;
- sito: build, deploy e controlli pubblici;
- coda: stato persistente, idempotenza, errori e recupero dei soli passi sicuri;
- X: ricevute Buffer Sent, media allegato e permalink quando disponibili;
- Reddit: ricezione autentica e digest programmato.

Usare i workflow esistenti, con controllo delle dipendenze, retry limitati per
letture/HTTP e normali cicli schedulati. Non ritentare automaticamente invii
incerti, non inventare prove, non aggirare diritti media, non acquistare nuovi
servizi, non riattivare credenziali scollegate senza autorizzazione.
Un blocco di qualita' e' uno stato di revisione, non un guasto da aggirare.
Non dichiarare il progetto autonomo end-to-end finche' le consegne non sono
documentate. Se il progetto e' bloccato, isolare la causa, correggere su branch,
testare e integrare in ordine, verificare produzione e aggiornare BOTX-STATE.md.
Mai auto-merge indiscriminati. Le otto WORK coordinano sviluppo e revisione,
non sono prerequisito per i cicli programmati. Controllare il checkpoint e le
PR esistenti prima di ogni modifica.

## Guide autonome da video

Direttiva dell'utente del 30 novembre 2026: il normale ciclo deve essere
video selezionato dal bot → contenuto effettivamente acquisito →
guida italiana comprensibile a un lettore di 12 anni → articolo sul sito →
post X con link. Nessun caricamento manuale del video o richiesta di una
sessione WORK come requisito ordinario. Non proporre una procedura di upload
come soluzione finale all'autonomia.

La guida deve spiegare dove andare, cosa serve, un'azione alla volta,
quale comando usare solo se documentato, cosa vedere dopo ogni azione e come
riconoscere il risultato. Spiegare i termini tecnici quando compaiono.
Collegare ogni passaggio alla fonte/minuto reale; un titolo, una miniatura,
oEmbed e una descrizione non dimostrano il contenuto del filmato.
Quando il contenuto non è acquisibile, scartare temporaneamente quel candidato,
registrare la causa e passare al successivo senza inventare istruzioni.
Usare fotogrammi pertinenti secondo la specifica direttiva editoriale
registrata in BOTX-STATE.md; non trasformare tale direttiva in una licenza del creator.

Evitare duplicati per video, argomento e URL. Pubblicare l'articolo soltanto
dopo verifiche automatiche di contenuto, sorgenti, rendering e canonical.
Il post X deve seguire la verifica dell'URL realmente online, con stato
persistente e deduplica: distinguere selezione, generazione, deploy, invio
e ricevuta. Nessun retry cieco di un invio incerto. Conservare i limiti
di frequenza esistenti e il vincolo di nessun costo aggiuntivo.

Stato verificato il 30 novembre: questa catena completa non è implementata.
free_editor.py genera schede deterministiche senza AI;
community_editorial_queue_v1.py raccoglie lead e non scrive guide dal video;
daily_editorial.py pubblica candidati già composti e revisionati.
La successiva implementazione deve aggiungere acquisizione del contenuto e
sintesi grounded, non dichiarare risolto il problema cambiando solo i gate.
GitHub Models non è un backend disponibile: servizio ritirato il 30 luglio
2026, come documentato in https://docs.github.com/en/github-models.
Prima di attivare un backend alternativo verificarne accesso, qualità,
runtime e rispetto del budget; non assumere una quota AI inclusa in Actions.
