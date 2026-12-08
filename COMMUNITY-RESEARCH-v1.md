# GTA VI — fonti specialistiche e community (ricerca editoriale)

Aggiornato: 19 novembre 2026. Questa pagina definisce come le fonti indipendenti supportano articoli, tutorial e novità senza essere scambiate per comunicazioni di Rockstar.

## Gerarchia di affidabilità

| Tipo | Esempi | Utilizzo corretto |
|---|---|---|
| Ufficiali | Rockstar Games, PlayStation e relativi supporti | Conferme su patch, date, SKU, distribuzione e dichiarazioni |
| Guide indipendenti | PowerPyx, GTA Series Videos | Tutorial, walkthrough, checklist, codici e video da confrontare con gioco e patch |
| Database | GTABase, GTANet | Veicoli, luoghi, modelli, meccaniche e link alla fonte primaria |
| Community / wiki | GTAForums, GTA Wiki/Fandom | Segnalazioni e confronti. Possibili spoiler, voci e dati non aggiornati |
| Dataminer | Tez2 (TezFunz2) | Piste basate su file: non dichiarare «Rockstar ha annunciato» |
| Giornalisti | Jason Schreier / Bloomberg | Inchieste e scoop attribuiti: non equivalgono a comunicati ufficiali |

La credibilità personale di una fonte non trasforma una notizia in una conferma ufficiale. Fonti che riprendono il medesimo articolo o video non contano come riscontri indipendenti.

## Cosa è davvero automatizzato

- PowerPyx: feed di guide **già attivo** nell'Editorial Autopilot, con regole di deduplicazione e attribuzione.
- GTA Series Videos: RSS/Atom YouTube via ID canale pubblico, raccolto dal nuovo **ricercatore in sola lettura**. I titoli dei video possono entrare separatamente nell'Editorial Autopilot solo dopo le stesse regole di traduzione, antirumor, dedupe e attribuzione come contenuti di un creator indipendente; non copia video o screenshot.
- GTAForums, GTA Wiki/Fandom, GTABase, GTANet, Tez2, Jason Schreier: elenco consultabile in \`community-research-sources-v1.json\` come fonti di ricerca/verifica. Nessuna acquisizione automatica finché non è stato individuato e autorizzato un feed affidabile. GTAForums può rifiutare l'accesso automatizzato; non aggiriamo la protezione.
- Rockstar: **resta nel monitor ufficiale esistente**, non viene duplicato nel ricercatore.

### Workflow

\`.github/workflows/gta6-community-research-v1.yml\` controlla i due feed pubblici ogni quattro ore (sei scansioni al giorno, orario UTC) e tramite avvio manuale.

Il workflow di ricerca ha permesso di lettura del repository e permesso limitato `issues:write` per aggiornare una sola Issue editoriale. **Non riceve credenziali Buffer e non può pubblicare su X**. Esegue test offline, filtra argomenti pertinenti e titoli rumorosi, limita le fonti agli host esplicitamente autorizzati, e deposita il file \`gta6-community-research\` come artifact per sette giorni.

Il digest contiene **piste** per articoli; non è una pubblicazione e non dimostra che tutti gli articoli proposti siano confermati. Ogni elemento segnala titolo, URL originale, data, tipo e fonte. I nuovi feed si aggiungono solo con dominio, permesso e prova di accessibilità validati.

## Da pista ad articolo originale

1. Apri il link originale e verifica data, provenienza, titolo, video/screenshot e versione del gioco. Non riutilizzare media terzi senza diritti.
2. Segnala distintamente: **ufficiale**, **riportato da testata**, **community/testimonianza**, **rumor**, **storico/patched**. I post di Tez2 e le notizie Bloomberg vanno attribuiti.
3. Per **trucchi** confronta esattamente sequenza dei tasti, modalità di inserimento, PS5, patch, requisiti e impatto su trofei e salvataggi. Un codice controverso resta «incerto» o viene temporaneamente escluso.
4. Per **glitch** richiedi almeno due riscontri indipendenti dopo l'ultima patch, indicando il rischio trofei; se incerto, non presentarlo come migliore metodo per il platino.
5. Per **notizie** prediligi testo editoriale italiano originale che aggiunge contesto, confronto, procedure e fonte. Niente parafrasi integrali o riproduzioni automatiche da forum/wiki. Conserva un link diretto all'originale e dati SEO veritieri (canonical, data di aggiornamento reale e metadati).

**Se una fonte non è accessibile o offre soltanto un indice obsoleto, non affermare di averne letto gli aggiornamenti.** Conserva il link e registra il limite.

## Fonti principali

- https://www.powerpyx.com/gta-6-all-cheats/
- https://gtaforums.com/
- https://gta.fandom.com/wiki/Grand_Theft_Auto_VI
- https://gta.wiki/
- https://gtaseries.com/
- https://www.youtube.com/@GTASeriesVideos
- https://www.gtabase.com/
- https://www.gtanet.com/
- https://x.com/TezFunz2
- https://www.bloomberg.com/authors/AUyIKVhIKU8/jason-schreier

La pagina è una policy operativa: **non promette** che ogni sito fornisca feed, API, o nuovi contenuti disponibili oggi.

## Autonomia del monitor (v1)

Il workflow GitHub Actions esegue la scansione sei volte al giorno indipendentemente da ChatGPT. Un job con soli permessi di lettura acquisisce i feed pubblici e produce un artifact JSON e un riepilogo. Un secondo job (solo ramo `main`) può creare/aggiornare una **sola GitHub Issue** chiamata `GTA VI - Coda fonti community`, con etichette `GUIDA INDIPENDENTE`, `COMMUNITY`, `DATAMINING` e `RUMOR` e indicazioni su errori feed. Un fallimento fa fallire il workflow invece di passare inosservato. Il bot Buffer conserva il proprio filtro più restrittivo: l'inserimento nella coda NON equivale a pubblicazione su X o sul sito, né a conferma della notizia.

Il ricercatore conserva i rumor nei risultati *soltanto* per poterli segnalare come non verificati. Non elude protezioni di GTAForums o Fandom; queste fonti restano di consultazione manuale fino a validazione di un feed pubblico. Non possiamo garantire disponibilità eterna di GitHub Actions, RSS, Buffer o servizi esterni: manutenzione e controllo credenziali rimangono necessari.

### Coda GitHub e health check autonomi

Le guide emerse entrano in una sola issue `GTA VI - Coda fonti community`, aggiornata periodicamente dal workflow di ricerca. È un flusso editoriale che non deve pubblicare affermazioni non verificate e non richiede ChatGPT. Un secondo workflow `.github/workflows/gta6-bot-health-v1.yml` controlla due volte al giorno workflow, deployment del sito e preflight Buffer in sola lettura, aprendo/aggiornando la issue `GTA VI - Bot Health Alerts` se necessario. In tutti i casi le autorizzazioni GitHub sono limitate a lettura e modifica delle Issue: le azioni di ricerca non possiedono le credenziali Buffer.


## Revisione automatica delle guide (senza invenzione di prove)

`guide_evidence_review_v1.py` analizza i titoli dei feed pubblici di **PowerPyx, GTA Series Videos e GTABase** ogni quattro ore. Raggruppa le segnalazioni per argomento (trucchi, glitch, trofei, missioni, veicoli, collezionabili, HDR), suggerisce quali pagine del sito confrontare e allega una checklist alla stessa Issue editoriale già esistente. Non apre nuove Issue per ogni notizia.

**Limiti documentati:** due notizie che parlano genericamente di veicoli non confermano lo stesso metodo o glitch. Le segnalazioni del feed non costituiscono prova dei passaggi, della patch o dello stato dei trofei. Per questo i campi `claim_verified`, `platform_verified`, `patch_verified`, `trophy_safe_verified` e `ready_to_publish` rimangono tutti `false`: nessuna guida, codice o articolo viene aggiornato automaticamente **nei suoi fatti** senza un sistema di verifica dei dettagli. Il sito può aggiornare automaticamente soltanto i collegamenti alle fonti pertinenti, chiaramente etichettati come non verificati. Anche i rumor sono mantenuti come piste, ma restano fuori dall'editoriale automatico X.

GTABase dispone di un endpoint RSS news indicato da strumenti pubblici di monitoraggio; viene controllato in sola lettura. Se non risponde in GitHub Actions, il guasto viene registrato, senza aggirare protezioni o interrompere gli altri feed. GTAForums e le wiki collaborative restano in verifica manuale finché non avremo un accesso pubblico strutturato valido e rispettoso dei loro sistemi.



## GTA Wiki e Fandom: acquisizione diversa

La nuova fonte sperimentale **GTA Wiki (independent), gta.wiki** usa soltanto l'interfaccia pubblica MediaWiki `action=feedrecentchanges` in formato Atom, per individuare titoli e collegamenti delle modifiche recenti. La sua disponibilità è verificata a runtime: un errore HTTP/permesso risulta `unavailable` nell'issue GitHub, senza aggirare restrizioni. Una modifica wiki non conferma che il contenuto sia vero.

**GTA Wiki/Fandom (`gta.fandom.com`) e GTAForums** restano fonti manuali fino a una prova affidabile di accessibilità di feed/API consentiti. Non confondere il wiki indipendente con Fandom. Entrambi sono community: mai etichettarli ufficiali Rockstar.

## Gate per la correzione delle guide PS5

Il motore `guide_claim_evidence_gate.py` legge `data/guide-claim-dossiers-v1.json` ed emette `previews/claim-gate-review.json` in ogni scansione. Un dossier associa una singola affermazione alle URL originali, un resoconto della prova e alla data della revisione. Richiede:

- Due fonti distinte e valutate indipendentemente sulla **stessa** affermazione, senza contraddizioni. Wiki e Fandom non contano come due fonti indipendenti.
- Piattaforma PS5, identificazione della patch e verifica separata dell'effetto su trofei/salvataggi.
- URL HTTPS dei domini ammessi e data di verifica recente. Titoli RSS e metadati automatici non soddisfano questi requisiti.
- Tutti gli esiti restano `auto_publish: false`: **anche un dossier pronto produce soltanto una richiesta di revisione, non riscrive le guide né pubblica su Buffer**. La flag `reviewed_original` è una dichiarazione del revisore; il programma non può certificare da solo che il video/pagina supporti il testo osservato.

Il file iniziale contiene `claims: []`. È intenzionale: non inseriamo prove o affermazioni inesistenti solo per mostrare contenuti. Il bot continua comunque a generare automaticamente la coda delle guide da controllare, con collegamenti a fonti, date, patch/trofei da verificare e relative pagine.

**Limite attuale dichiarato:** si automatizzano scoperta, indicizzazione, controlli, collegamenti e QA; la riscrittura fattuale delle istruzioni richiede una fonte verificata nel contenuto, non solo nel titolo. Non è abilitato alcun auto-edit potenzialmente distruttivo delle procedure.

### Glitch: ingresso Reddit r/gtaglitches (solo revisione)

Il ricevitore esistente `reddit_intake_v1.py` accetta ora il permalink canonico
di r/gtaglitches da Issue del proprietario, con prefisso `[REDDIT-LEAD]`.
Sono ammessi solo titoli con GTA VI/6 esplicito e tema glitch; GTA V/5,
GTA Online e titoli generici restano esclusi. La priorità P1 non significa
che la procedura sia funzionante o trophy-safe.

Per acquisire automaticamente i nuovi post occorre configurare, **solo se
compreso nel piano esistente**, il trigger Reddit autorizzato di IFTTT
(Any new post in subreddit, subreddit `gtaglitches`) verso la stessa azione
GitHub Create Issue, stesso repository, titolo `[REDDIT-LEAD] {{Title}}`,
corpo `Reddit source: {{PostURL}}`. Non cambiare gli Applet esistenti senza
verificarne la copertura. Nessun acquisto e nessuna nuova credenziale nel repo.
Il ricevitore non dimostra l'attivazione dell'Applet: verificare un evento
autentico proveniente dal subreddit prima di dichiarare la fonte automatizzata.
La fonte Se7enSins resta manuale fino alla verifica di un feed pubblico consentito.
Nessuno scraping, download di immagini, pubblicazione o interazione automatica.

### Radar Community (pilota di revisione)

Il nuovo artifact `community-signal-review.json` e la sezione del consueto
report separano i titoli del feed dalle testimonianze riviste, tramite
`data/community-signal-pilot-v1.json`. Le parole chiave collegano le nuove
piste al dossier, senza promuoverle. Dopo aver letto una testimonianza,
associare il permalink originale, l'ID del tema, l'autore, l'origine e se
l'osservazione è diretta. Dare lo stesso ID di origine alle riprese dello
stesso contenuto. Non contare gli account che si limitano a riprendere la fonte.

* **Segnalazione**: non ci sono ancora due testimonianze indipendenti.
* **Community**: due testimonianze dirette, pertinenti, di autori e origini
  differenti. Su almeno una delle due: **50 visualizzazioni oppure 10
  interazioni**. Le interazioni sommano soltanto i repost, i commenti e i like
  osservati sullo stesso contenuto originale (esempio: 4 like + 6 commenti).
  Le visualizzazioni restano separate; non si uniscono fonti o piattaforme.
* **Revisione metriche**: ci sono due riscontri ma nessun contatore qualificante;
  una metrica mancante resta non disponibile.
* **Working da revisionare**: richiede un test ripetibile, passaggi,
  piattaforma e versione corrente verificata. Se la versione cambia o
  ci sono riscontri in contrasto, riesaminare; la popolarità non basta.
* **Ufficiale** non viene assegnato da questo radar. Annunci, sito e post X
  restano distinti e non sono pubblicati da questa fase.

Il pilota di Southside distingue due temi. Per il metodo dei cinque murales,
il video con più visualizzazioni non conta come riscontro diretto. Per
l'assenza del post @1010 in Snapmatic, due segnalazioni originali distinte
e almeno 10 commenti visibili sul primo thread costituiscono un segnale
Community. Non confermano né un limite di avanzamento né una soluzione.
Nessun input dell'artifact modifica il registro, il CMS, le autorizzazioni
media o Buffer.

Ogni osservazione da registrare in `audience_metrics` contiene `kind`
(`views`, `reposts`, `comments` o `likes`), `value` (intero non negativo),
`url` del contenuto misurato e `observed_utc` con fuso orario. Se il valore
è un minimo dimostrabile ma non un totale, aggiungere `"count_type":"at_least"`.
Il singolo campo preesistente `audience` resta supportato. Non riusare i
contatori del thread per un suo commento né equiparare voti o score ai like.
Le osservazioni future o più vecchie di sette giorni sono ignorate. A parità
di tipo conta l'osservazione più recente. Il report JSON espone
`audience_thresholds`, `qualifying_signal` (o null) e i contatori validi in
`evidence[].metrics`. Se il segnale è di interazione, `components` registra ogni
contatore incluso con il suo orario. L'orario del totale è quello del
componente meno recente. Un contatore assente non viene aggiunto come zero;
il totale è un minimo se un contatore manca o è un minimo osservato.
Queste informazioni non cambiano lo stato di una notizia già pubblicata.

Il feed Atom YouTube già autorizzato può aggiornare il contatore quando
pubblica esplicitamente le view del medesimo video già rivisto. Il contatore
non attribuisce nuove testimonianze. Nessuna chiamata aggiuntiva a YouTube,
X, Reddit o forum; dove il dato non è esposto resta da verificare.
