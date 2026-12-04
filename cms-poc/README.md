# CODEX02 — prova CMS locale privata

Esperimento separato dalla produzione. **Nessun merge produttivo**, collegamento a Buffer, nuovo cron, servizio hosted, App GitHub, DNS o diritti media. Fonte: PR319, commit `030ff26b532b049ecde44656bb7fc49b3e039483`; i sei file originali in `reviews/cms-evaluation-2026-12-02/` restano immutati. I risultati nuovi sono in `results.json`.

## Eseguito realmente

- WordPress **7.1.5**, MariaDB11.4, immagini ufficiali risolte a digest immutabili (vedi risultati). Reti Docker `--internal`, database senza porte pubblicate. Solo un ponte temporaneo di test su **127.0.0.1:3100**, nessun portale/tunnel: Docker29 non pubblica porte su una rete interna. Il ponte usa un container e una destinazione127.0.0.1:80 fissi, non è un proxy generico; non registra richieste o credenziali.
- Quattro campioni dal commit sito `a51b10a31dcb7a205378bfe77817fa21e49cb7ad`: auto, patch30/11, glitch prima persona, Southside. Hash dei record e dipendenze verificati; conteggi7/6/8 passaggi conservati. Renderer originali eseguiti offline con output intercettato. Testo campionato conservato nei blocchi core semplici e confrontato dopo rilettura; campi originali, fonti, avvisi, date disponibili e mapping conservati nel payload. I timestamp WordPress indicano l'importazione locale, non una nuova pubblicazione né una data originale inventata per i campioni senza data.
- Quattro `draft`, zero `publish`, zero allegati. Le immagini, mappe e i player non vengono importati: solo testo e collegamenti alle fonti. Southside conserva il riferimento PowerPyx e i timestamp nel contratto originale; nessuna nuova attestazione di playback o diritti. Gli avvisi storici/non riconfermati del glitch rimangono presenti.
- Account `botx_drafter` distinto dall'owner, senza pubblicazione, upload, cancellazione, gestione o modifica di post altrui. Application Password effettiva in file0600 fuori Git, poi revocata con successiva risposta401. Bot autorizzato alle sole scritture dell'adattatore; richieste di altri stati rifiutate. Ogni salvataggio dei post della prova è forzato a bozza anche per l'owner.
- Due tabelle locali effimere aggiungono vincoli univoci e lock transazionali, **non una seconda coda del progetto**. Quattro consegne concorrenti dello stesso campione → stesso ID; quattro prime consegne concorrenti di un ID isolato → un solo post (poi rimosso). Stessa revisione/payload diverso →409. Modifica tramite `wp_update_post` del core → revisione incrementata, update bot con revisione vecchia409, testo umano conservato; ripresa solo con nuova revisione che riconosce quella umana. Questa è una prova tecnica del core, non un test di Federico nell'editor.
- Esito incerto simulato come ricevuta ignorata: sola riconciliazione GET per ID, nessuna ricreazione. Nessun timeout di rete reale indotto o dichiarato.
- Dieci percorsi anonimi negati401: home, percorso campione, anteprima, REST custom/core, feed, ricerca, sitemap, allegato, robots. Non sono stati importati allegati: non è una prova di un attachment binario esistente. Tentativi di upload e campi per JPEG non autorizzato/thumbnail/frame rifiutati.
- Login owner e anteprima autenticata HTTP reali. Chromium headless:5pagine ×3larghezze360/390/430 ×zoom CSS1/2 =30casi, zero overflow, corpo18px, controlli misurati almeno44×44, focus visibile, contrasti misurati17,07:1 testo e8,53:1 link. Ricerca e navigazione home nella prima schermata. Zero immagini/player esterni, richieste browser fuori loopback bloccate. **CSS zoom2 non equivale a zoom Safari o test iPhone fisico.** Nessun test editor completo da telefono o provider.
- Export SQL e archivio completo `wp-content`, ripristino in una seconda istanza/DB/volumi isolati. Identici4ID, contenuti, date, revisioni, mapping, payload e operazioni; hash del MU plugin uguale. Configurazione DB e URL ambientali separati; file/configurazione di prova riproducibili dal codice/digest. Non è un restore di backup del provider. Dump, archivi, account e runtime restano esclusi dal repository.
- Pages CMS: soltanto `pages.example.yml`, **non** `.pages.yml`. Configurazione non attiva e modello locale di merge JSON:4campioni e un test con campi futuri preservati. Nessuna chiamata hosted/API/App Pages CMS; il modello non certifica il comportamento del servizio.

## Riprodurre solo in ambiente locale autorizzato

Dipendenze del test host: Python3 con requests, BeautifulSoup, PyYAML, Playwright/Chromium; Docker gestito. Non eseguire questi comandi in Actions o contro server remoti. Controllare prima che le porte3100/3101 siano libere. `runtime.py` usa i tag ufficiali solo per risolverli una volta ai digest, poi riutilizza quei digest nel restore; per riprodurre la versione esatta scaricare i digest di `results.json` e assegnare i tag locali equivalenti.

1. `python cms-poc/runtime.py` crea rete/volumi e stampa soltanto il percorso privato del runtime e dati non segreti. Se URL persistito o prerequisiti falliscono, non importare nulla.
2. In un terminale di test: `python cms-poc/loopback_bridge.py PERCORSO_RUNTIME`. Resta vincolato a127.0.0.1.
3. `python cms-poc/prepare_samples.py CHECKOUT_SITO_PINNATO PERCORSO_RUNTIME`.
4. `python cms-poc/verify_local.py PERCORSO_RUNTIME` esegue le prove API locali e revoca infine la credenziale; per un nuovo test completo creare una nuova istanza effimera, senza riutilizzare token revocati.
5. `python cms-poc/verify_mobile.py PERCORSO_RUNTIME`, `python cms-poc/verify_pages.py PERCORSO_RUNTIME`, `python -m unittest -q cms-poc/test_pages_roundtrip.py`.
6. `python cms-poc/verify_restore.py PERCORSO_RUNTIME` crea la seconda istanza; vedere `restore-runtime-path.json` privato.
7. Fermare il ponte e invocare `cleanup.py` su entrambe le directory runtime. Eliminare container/volumi/reti effimeri e file segreti/dump; conservare solo prove sanitizzate e, localmente, le catture diagnostiche.

## Problemi incontrati e corretti

Socket Docker non accessibile nel sandbox ordinario: usato l'accesso gestito autorizzato, senza cambiare daemon. Mappatura UID Docker sui secret: trasferimento solo in memoria e ricreazione0600 dell'utente workspace. URL CLI inizialmente vuoto: URL loopback esplicito e verifica del valore persistito prima dell'importazione. MU plugin inizialmente0600: solo il codice pubblico è reso0644 per Apache, mentre i segreti restano0600. Il primo test concorrente ha rilevato un deadlock nell'upgrade di lock di INSERT IGNORE: sostituito con upsert che ottiene subito il lock esclusivo; vincolo post_id nullable per le prenotazioni di prime consegne. Prove ripetute solo localmente dopo queste correzioni, nessun retry distributivo.

## Bloccato / non attestato

iPhone fisico e prova cronometrata di Federico; canale privato autenticato per quel dispositivo; compatibilità e restore provider; comportamento hosted Pages CMS; migrazione/redirect del vecchio github.io. Nessuna autorizzazione di acquisto/hosting o pubblicazione deriva dalla prova locale. L'ambiente effimero viene spento/rimosso a fine sessione: nessuna nuova autonomia produttiva WordPress dichiarata. Quattro HOLD, Xbox BLOCKED e rejected non sono modificati.
