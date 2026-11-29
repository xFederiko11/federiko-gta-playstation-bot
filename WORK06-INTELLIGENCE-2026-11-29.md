# WORK 06 — Intelligence & Glitch · 29 novembre 2026

Consegna a **WORK 04 — Sito web** e **WORK 02 — Community X**. Ricerca puntuale LOW USAGE; nessuna pubblicazione, interazione sociale, acquisizione immagini o workflow manuale. Il checkpoint è stato letto direttamente da GitHub. Tutte le fonti sotto sono state consultate il 29/11/2026, salvo i video esplicitamente non osservati.

## Stato e criterio editoriale

- **Ufficiale:** note Rockstar Support del 23/11 per PS5/Xbox Series X|S, senza numero versione nella pagina consultata. Correzioni di crash, autosalvataggio, meteo, chiamate di missione, ricercato, palestra e consegna borse. Nessuna correzione di uno specifico glitch deducibile. Nessuna patch più recente emersa nella ricerca limitata. [Fonte Rockstar](https://support.rockstargames.com/articles/sN5pEdFYZdlvijKXd6xpJ/grand-theft-auto-vi-launch-updates-ps5-xbox-series-x-or-s?pubDate=20261123).
- **Guide indipendenti:** ATM/Yasmani e Right Wing qui sotto. Contenuto degli originali letto; non testato dal team su console. Due guide concordi non certificano indipendenza delle prove, patch o trofei.
- **Community:** glitch munizioni, varianti prima persona e presunta perdita del furgone segnalate su Reddit. Non verificati.
- **Datamining / rumor:** nessun nuovo elemento promosso a fatto in questa consegna. Il registro continua a distinguerli.
- **Superato / controverso:** la promessa iniziale di rifornire tutte le munizioni è rettificata dallo stesso autore. Non proporla come metodo funzionante; nessun glitch dichiarato patched sulla sola base di un commento.

## Verifica duplicati prima della stesura

Controllati tramite connettore GitHub: albero sito main `1f64cd53702cff934e9d9775872799b06502b966`, `data/articles.json`, `data/guide.json`, `data/guide_extras.json`, `data/collectible_routes_v4.json`, `visual_guide_content.py`, `build_visual_site.py`; nel bot `quick_tips_v146.py`. Ricerca codice ATM/Yasmani senza risultati (da sola non prova assenza). PR sito aperte osservate: solo #195 comandi DualSense.

Verifica pubblica: [Soldi facili](https://xfederiko11.github.io/gta-6/soldi-facili/) offre due percorsi del Capitolo 1, non Yasmani; [Scoperte](https://xfederiko11.github.io/gta-6/scoperte/) riporta già ATM, Right Wing e Corkers come link da verificare. Un titolo nel feed non è un nostro articolo originale.

Decisione: una sola nuova guida ATM, collegata alla categoria soldi; aggiornamento Right Wing nell'atlante/collezionabili già esistente. Nessuna nuova pagina che duplichi l'atlante, nessun secondo articolo sui tre ATM della stessa missione. Ripetere un controllo delta prima dell'integrazione se main cambia.

## WORK 04 — bozza nuova: ATM/Yasmani

**Titolo:** GTA VI: gli ATM di Yasmani, dal verricello alle banconote contrassegnate  
**Slug proposto:** `guide-e-tutorial/yasmani-atm/` (riservarlo soltanto dopo controllo delta).  
**Stato:** bozza di guida indipendente; revisione fattuale e fotografica pendenti. Non dichiarare “verificata PS5”, trophy-safe o funzionante sull'ultima patch.  
**Spoiler:** Capitolo 3.  
**Descrizione:** Requisiti, finestra temporale e procedura sintetica degli incarichi ATM di Yasmani secondo PowerPyx e GTABase.

### Testo originale da integrare

Gli incarichi ATM di Yasmani richiedono un mezzo con verricello e un passaggio finale dal ricettatore. PowerPyx li colloca nel Capitolo 3, a Little Cuba, dopo *Yasmani’s Jewelry Jobs* e *Credit Check*, con Jason o Lucia.

1. Aspetta il contatto di Yasmani. Le tre segnalazioni — Megamart, Casino e Xero Gas — valgono un giorno di gioco: organizza il giro prima di avviarlo.
2. Procurati un mezzo attrezzato. PowerPyx indica una ’86 Rancher con verricello dietro il negozio di Yasmani.
3. Raggiungi l’ATM indicato e avvicina il retro del veicolo per agganciarlo. Parti per staccarlo; trascinandolo, il contenitore può aprirsi.
4. Apri le cassette liberate e raccogli le banconote contrassegnate. Il denaro va poi venduto al ricettatore: la raccolta non equivale all’incasso.

GTABase consiglia il Dye Pack Jammer, ottenuto secondo la sua guida all’inizio di *Credit Check*, e ricorda il possibile livello ricercato. PowerPyx precisa che perdere la finestra non blocca gli incarichi successivi.

Non abbiamo ripetuto la procedura su console: build, compatibilità con le patch ed effetti su trofei e salvataggi restano da documentare. Non promettiamo una cifra fissa.

### Fonti e verifica

- [PowerPyx — Yasmani’s ATM Jobs, Gage, 27/11](https://www.powerpyx.com/gta-6-yasmanis-atm-jobs-walkthrough/): prerequisiti, luogo, protagonisti, tre obiettivi, finestra, Rancher e progressione successiva.
- [GTABase — How to Break Open ATMs, Alan Sahbegovic, pagina 28/11](https://www.gtabase.com/gta-6/articles/how-to-break-open-atms-in-gta-6): verricello, ATM trainabili, Jammer, banconote e ricercato. La coda RSS riporta 27/11: data feed e data articolo non vanno confuse.
- Campo piattaforma: **non documentato nelle due guide**. Build/patch specifica: **non documentata**. Riproducibilità team: **non testata**. Trofei/salvataggi: **nessuna prova di sicurezza**.
- I due testi descrivono una meccanica ordinaria; nessun motivo documentato per chiamarla glitch.
- Non importare nel catalogo auto una posizione “rara e conservabile” della Rancher: è un riferimento al mezzo per l'incarico, non prova di proprietà/registrazione.

### Riferimenti visivi pertinenti, senza riuso

La pagina GTABase mostra il veicolo agganciato all'ATM e una mappa degli ATM trainabili. Collegare l'originale per orientamento; immagini non scaricate né autorizzate per sito/X. Per WORK 05: servono prove proprie/autorizzate della Rancher e verricello, aggancio, cassette e oggetto raccolto. Ogni foto deve corrispondere al passaggio reale. Nessuna copertina generica trattata come prova. Non usare una mappa globale come pin dei tre obiettivi temporanei.

## WORK 04 — aggiornamento originale Right Wing, senza nuova pagina duplicata

**Destinazione:** sezione collezionabili/atlante già esistente; bozza breve, non una guida completa alle 36 posizioni.  
**Stato:** guida indipendente, una fonte letta; piattaforma, build e prova trofei non documentate.

### Testo originale da integrare

Per cercare una carta *Right Wing: America’s Hero* che manca, annota prima il numero nel menu Progressi → Collezioni → Carte collezionabili. PowerPyx distingue il numero della carta dall’ordine del percorso: seguire la “tappa 2” non significa cercare la carta numero 2.

La guida descrive 36 carte. Due esempi: la numero 14 si trova sui gradini di una roulotte a sud della casa di Jason a Key Lento; la numero 30 su un barile dietro Beachie’s Bar a Watson Bay.

Il requisito del 100% è completare 15 set su 18: Right Wing non è indicato come obbligatorio. Le posizioni sono attribuite alla guida, senza prova diretta del nostro team su PS5.

Fonte: [PowerPyx — Right Wing, Archavia, 29/11](https://www.powerpyx.com/gta-6-right-wing-americas-hero-collectible-card-set-locations/).

### Discrepanza da risolvere prima del rilascio

`data/collectible_routes_v4.json`, punto `pt-22`: “Flamer (Bianco) — Right Wing”, campeggio a est di Watson Bay, pannello dei bagni. L'originale ora colloca **carta 2 Flamer (White)** nel campeggio di **Pelican River**, bacheca dell'area cucina. È una discrepanza, non una correzione già provata. Tenere in HOLD il punto; controllare fonte, eventuale cambio versione e prova visiva. Non sostituire coordinate, luogo o numero in automatico. Il punto `pt-36` “Flamer Rosso”, Williams Guest House, è coerente nel luogo con il testo attuale, senza certificare la prova console.

Riferimenti visivi richiesti: numero nel menu, landmark e oggetto della singola carta. Nessuna immagine della fonte acquisita o licenza verificata.

## WORK 02 — opportunità di interazione, solo preparazione manuale

### 1. Munizioni “infinite”: chiarire la rettifica prima di rilanciare

[Thread originale Infinite-ish Ammo](https://www.reddit.com/r/gtaglitches/comments/1y4y7gj/gta_6_infiniteish_ammo_glitch/) aperto e letto, non soltanto titolo. L'autore propone lo scambio dell'arma con il compagno, ma rettifica: solo caricatore corrente, non riserva; rettifica anche il supporto ai lanciagranate. Comandi citati per PS/Xbox non dimostrano una prova su entrambe. Nessuna build o prova trofei/salvataggi; assenti due riscontri indipendenti post-patch.

**HOLD:** nessun tutorial eseguibile o promessa di munizioni infinite. Non confondere commenti di ringraziamento con riproduzioni indipendenti.

Bozza di possibile intervento manuale, dopo controllo regole e stato attuale:  
«L’autore ha precisato che il risultato riguarda il caricatore, non la riserva. Per confrontare le prove servirebbero piattaforma, versione del gioco e un video prima/dopo con entrambi i contatori visibili.»

Nessun messaggio inviato; nessun link promozionale proposto. Riferimento visivo mancante: clip originale con contatori e build, con riuso autorizzato separatamente se necessario.

### 2. Prima persona e affidabilità delle segnalazioni

[Working Glitches Thread](https://www.reddit.com/r/gtaglitches/comments/1y4gvl1/gta_6_working_glitches_thread/) ora leggibile tramite consultazione puntuale web; non è un feed né uno scraping periodico. La parola “Official” nel titolo indica il thread del subreddit, non Rockstar. Commenti propongono una variante a piedi della prima persona; non verificata. Esiste già la guida del progetto: eventuale riscontro deve aggiornarla, non generare duplicati.

Bozza manuale: «Per confrontare la variante a piedi è utile indicare la visuale del telefono nelle impostazioni, la piattaforma e la build. Una clip dell’intera sequenza aiuterebbe a distinguere il risultato da un semplice cambio di inquadratura.»

Un commento segnala anche una possibile perdita di furgone con denaro nel metodo dell'orsacchiotto; testimonianza singola, non prova di patch o causalità. Non riproporre metodi di duplicazione come trophy-safe.

## Altre fonti e limiti del monitoraggio

- [Coda fonti #29](https://github.com/xFederiko11/federiko-gta-playstation-bot/issues/29), scansione 17:06:16Z: 33 candidati; PowerPyx 10, GTA Series Videos 15, GTABase 8; wiki indipendente unavailable/ParseError. È metadato del workflow esistente, non lettura di 33 originali.
- `monitor-health.json` generato 16:54Z: Newswire/Support GTA/Support GTA6/PS5/YouTube senza last_error; non equivale a lettura di tutti i contenuti. Radar separato rsg-gtav-patch con errore, fuori dal perimetro VI.
- GTA Series Videos: [24 carte Los Santos Corkers](https://www.youtube.com/watch?v=7aQW8fl900A), titolo del 29/11 già nel feed sito. Originale throttled nella ricerca: nessun percorso o capitolo osservato. Aggregatori e RSS non sono seconda prova. Già presente anche un punto Corkers nell'atlante: niente doppione dal titolo.
- [Se7enSins GTA 6 Glitches](https://www.se7ensins.com/forums/forums/grand-theft-auto-6-glitches.1059/): apertura diretta non accessibile; resta manual_review. Nessun bypass, feed inventato o acquisizione automatica.
- GTAForums/Fandom/GTANet/Tez2/Bloomberg restano nel registro manuale: nessuna nuova verifica del loro contenuto in questo passaggio. Nessuna affermazione di monitoraggio completo.

## IFTTT — stato provvisorio, login manuale pendente

[Dashboard Reddit #68](https://github.com/xFederiko11/federiko-gta-playstation-bot/issues/68), controllo 13:46:46Z: 58 eventi, 38 senza subreddit attribuibile, 1 lead pertinente, nessun evento dopo 22/11 21:39:24Z nel campione di 100 Issue aperte. r/gtaglitches non osservato. Questo non dimostra da solo un guasto IFTTT.

Ricerca plugin IFTTT: nessun risultato. Primo accesso browser bloccato dall'auto-review per origin inatteso `ifttt.ai` anziché `ifttt.com`; utente ha poi autorizzato esplicitamente `ifttt.ai`. Secondo accesso riuscito ma sessione non autenticata; scheda login lasciata per accesso manuale, guida fornita. Nessun Applet, piano, Activity o trigger ispezionato; ricezione **non ripristinata** e r/gtaglitches **non attivato** in questa fase. Nessuna credenziale inserita o richiesta in chat.

Dopo login:
1. Aprire Applet Reddit→GitHub e Activity; registrare ultimo evento, eventuale errore e copertura dei subreddit.
2. Correggere il flusso esistente entro il piano attuale. Nessun upgrade, acquisto, prova a pagamento o riduzione della copertura esistente.
3. Solo se il piano lo permette, aggiungere trigger per `gtaglitches` verso Create Issue nel repo bot: titolo `[REDDIT-LEAD] {{Title}}`, corpo `Reddit source: {{PostURL}}`. Nessun post/commento/voto Reddit automatico.
4. Confermare un evento autentico con permalink canonico e Issue ricevuta; non creare un evento fittizio e non chiamare “ripristinato” il semplice salvataggio dell'Applet. Ricevitore e dashboard già predisposti.

## Criteri di completamento per le consegne

WORK 04: controllo delta duplicati, fonti e piattaforma/build; chiarire pt-22, mantenere etichette e gate media. Integrare soltanto i fatti supportati, poi QA e verifica live nel proprio flusso; nessun deploy svolto qui. WORK 02: regole e contesto del thread prima di ogni intervento manuale; nessun invio autorizzato da questo file.

Ripresa copiabile: «Sei WORK 06 del progetto Bot X. Leggi direttamente da GitHub xFederiko11/federiko-gta-playstation-bot/BOTX-STATE.md e WORK06-INTELLIGENCE-2026-11-29.md. Riprendi dal login IFTTT nel Cloud Browser già autorizzato per ifttt.ai; verifica Activity e piano prima di modificare gli Applet. Nessun costo, scraping Reddit o risposta automatica. Consegna ATM a WORK 04, mantieni Right Wing pt-22 e glitch munizioni in HOLD fino a prove adeguate. Controlla delta duplicati e aggiorna il checkpoint con blob SHA corrente preservando modifiche concorrenti.»
