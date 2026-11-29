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
