# Slot editoriali e limiti effettivi

Europe/Rome. Il selettore del sito apre gli slot base alle10:00 e18:00, non prima. Ogni release salva release_slot nel registro; lo stesso slot e lo stesso ID non possono essere consumati due volte. I record storici senza slot non vengono trasformati in orari inventati.

Rimosso il limite di un articolo per giorno: nessun massimo giornaliero nel registro o nel selettore. Un candidato per ciclo naturale resta l’unità atomica già esistente. Notizie revisionate hanno priorità e possono essere selezionate in ogni ciclo. Ulteriori candidati possono usare publish_after con timestamp ISO8601 e fuso esplicito, passato il quale lo slot è disponibile. Anche questi contenuti devono superare tutti i gate di fonte, novità, link, immagine e QA. Il limite di30 candidati per singola coda è un vincolo di dimensione dell’input, non un tetto giornaliero.

Sono mantenuti i cicli quattro-orari esistenti per recupero/notizie, aggiunti i due controlli base timezone-aware. Il cron non garantisce puntualità: build, QA, ritardi GitHub e deploy possono spostare l’effettiva visibilità. Sono soglie di selezione, non appuntamenti di pubblicazione confermati. Nessun servizio esterno gratuito con SLA è configurato per Pages.

La registrazione avviene dopo QA sul fingerprint esatto e prima del deploy, come prima; se Pages fallisce il record resta e i successivi artifact lo ricostruiscono senza creare una seconda release. Il push è fast-forward-only: un main cambiato impedisce la registrazione e lascia il recupero al normale ciclo successivo. Non si ritenta un post X.

X12:00/20:00: obiettivi, non coda Buffer. Il publisher usa shareNow; una futura integrazione customScheduled deve prima verificare URL pubblico, media del contenuto/canale, duplicati e gap120min anche rispetto alle consegne future di tutti i publisher, salvando prenotazione prima della mutazione e receipt dopo. Non è stato aggiunto un percorso che salti tali gate. Due evergreen nello stesso giorno a8h restano bloccati dal cooldown20h.

Community15:00/19:00: preparazione manuale nel workflow organico esistente, non invio di risposte. Conversazioni non validate non vengono fabbricate per occupare lo slot. Ricerca e monitor periodici preesistenti restano attivi; il motore video attuale è un’anteprima non schedulata, non genera ancora due candidati pubblicabili ogni giorno. Stock assente e tempi precisi rimangono blocchi reali.
