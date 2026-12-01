# Reddit Community Intelligence — CODEX01

Estensione dell'intake GitHub/IFTTT esistente, non crawler Reddit. Community ammesse: GTA6, GTAVI, GTA, gtaglitches, GTADupe, CyberLeekk, GTA6unmoderated, GTA6_News, Trophies, italygames e GTASeries. Fuori dalle community specifiche GTA VI sono obbligatori GTA VI/6 esplicito e assenza di GTA V/Online. Titoli e provenienza non dimostrano i fatti. Rarità auto, missioni, trofei e glitch restano materiale da verificare. Corretto il match `auto` che classificava anche parole come “author” e falsi temi nei titoli delle carte.

## Prove del 1 dicembre2026

- Issue68 letta:30 link irrisolti nel campione della dashboard, rispetto ai29 indicati. Inventario GitHub tutte4 pagine:312 Issue,126 lead Reddit storici. Controllo dedicato sui38 link unici di lead pertinenti negli ultimi7giorni, non sui126 storici:38 destinazioni canoniche ammesse risolte. Ogni esito ha URL, target, metodo e timestamp in data/reddit-link-audit-v1.json. Solo HEAD/GET al dominio ift.tt già ammesso, nessun redirect seguito verso Reddit; non è verifica del contenuto dei post. Cache24ore per non ripetere subito gli stessi controlli.
- Regole: aperte le pagine pubbliche /about/rules/ di tutte11community tramite ricerca autorizzata. Restituiscono shell/login senza testo delle regole. Stato unavailable, mai “verificato” o “permesso” dedotto. Nessun bypass o scraping dei post.
- Snapshot locale:4 segnalazioni ricevute nelle ultime24ore;0 contributi copiabili,0 interazioni confermate. Date GitHub esplicite, data originale Reddit non inventata. I titoli sono solo triage. Il nuovo lead trofei Issue312 viene aggiunto al registro fattuale esistente come In revisione, non READY; le altre piste già presenti non vengono duplicate.
- Test:36 pertinenti offline passati, inclusi budget giornaliero persistente, esclusione globale per post ID dopo conferma manuale, regole scadute, copy disabilitato senza attestazioni, escaping HTML e filtro giochi estranei. Nessuna chiamata Reddit/Buffer nei test.

## Uso e confini

Il singolo workflow gta6-reddit-intake-v1.yml conserva cron e Issue68. Legge fino1000 Issue aperte del proprietario, espande i soli short link ammessi, aggiorna dashboard e genera HTML/JSON artifact del Control Center. Persistenza solo dei tre file dati autorizzati, push fast-forward: una concorrenza impedisce la scrittura invece di sovrascrivere. Nessun trigger ricorsivo sui file dati persistiti. Nessun nuovo workflow, cron, server, token o servizio. Non tocca publisher, Buffer, journal di invio, regole distributive o deploy CODEX02.

`data/reddit-community-v1.json` contiene regole, attestazioni di lettura, interazioni manuali e ID selezionati per giorno UTC. Massimo10 ID distinti al giorno fra tutti i cicli; confermare un commento non libera un posto per un undicesimo. L'esclusione usa l'ID del post, anche cambiando slug. Il registro non certifica autonomamente che una persona abbia davvero inviato il commento: conserva l'attestazione esplicita e il permalink della risposta. Nessuna conferma fittizia inizializzata.

Il Control Center nella Control Room esistente aggiunge link a discussione/regole/registro e pulsanti Copia solo per testo specifico attestato, senza link promozionali. L'HTML versionato è uno snapshot locale; il prossimo ciclo produce l'artifact corrente. Aprire l'artifact HTML localmente per le funzioni clipboard; nessuna sessione Reddit, invio o scrittura GitHub dal browser. I dati dei post sono escaped.

Le piste editoriali usano `data/editorial-recovery-state-v1.json`, deduplicando per permalink e Issue origine. Non viene creato un secondo registro di articoli. Lo stato resta In revisione; pubblicazione richiede i gate editoriali/media e CODEX02.

## IFTTT: copertura effettiva

Il ricevitore esteso non dimostra l'attivazione di nuovi trigger IFTTT. La ricezione autentica delle community precedenti è desumibile dagli eventi, non dall'accesso al pannello account. Non è stato acquisito un accesso autenticato all'Activity/agli Applet in questo intervento; nessuna configurazione cambiata o piano acquistato. Per le nuove fonti usare soltanto trigger già inclusi nel piano esistente, stessa azione GitHub Create Issue, stesso prefisso e dominio, poi attendere evento reale. Se il piano non permette l'ampliamento gratuito, restano ingressi manuali del proprietario. Non attivare nuovi Applet a pagamento.

Le regole vanno lette e attestate prima delle conversazioni. In assenza di un testo verificabile, il flusso resta ricerca editoriale e i pulsanti restano bloccati. Ulteriori community richiedono nome esplicito, prova di pertinenza e verifica di accesso/regole; nessuna scansione indiscriminata.

Il cache conserva anche20 riscontri storici aggiuntivi prodotti dalla CLI preesistente durante la prova di integrazione. La CLI ora esclude gli eventi oltre7giorni dai lookup, riusa tutte le destinazioni già verificate prima del budget di20nuove richieste e conserva lo storico senza ripetizioni.

## Ripresa di verifica

PR309 e218 integrate;315 retargettata su main. Ultimo schedule Reddit disponibile46727052784 del01/12 19:30:18UTC usa vecchio codice d4b887c,25test e18segnalazioni; dashboard68 ha scansione19:30:32, non un ciclo dell’estensione. Nessuna regola o nuovo trigger confermato senza nuova evidenza.

Risolta la doppia identità dell’Issue312 generata in parallelo dalla forma ift.tt e dal permalink: ID main conservato, secondoID come lead_aliases,190record unici. Il recupero mantiene ID, URL risolto e origine anche al ritorno di metadati con shortlink e al successivo ingresso dello stesso permalink dal feed.37test pertinenti passati; nessun gate editoriale o stato publisher promosso.
