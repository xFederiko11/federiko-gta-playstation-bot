# Contratto operativo CODEX 01 / CODEX 02 — v1

Europe/Rome. Questo contratto coordina file e prove esistenti, non crea un secondo CMS.

## Proprietà di scrittura

| Proprietario | File / responsabilità |
| --- | --- |
| CODEX 01, branch `codex01/*` | Sito: `data/daily_editorial_queue.json`, testi/guide, `editorial/reviews/production-v1.json`, media originali e relative prove. Bot: `daily-article-social-review-v1.json`, registri specifici di diritti/foto/infografiche, dossier e ricerca. |
| CODEX 02, branch `codex02/*` | Workflow, selezione, distribuzione, `data/publishing-policy-v1.json`, codice publisher e contratto; nessuna modifica editoriale ai fatti di CODEX01. |
| Automazione sito, mantenuta da CODEX 02 | `data/daily_editorial_releases.json` (registrazione dopo QA, non prova pubblica); `data/publication-events-v1.json` (solo dopo verifica HTTP/SEO/media). |
| Automazione bot, mantenuta da CODEX 02 | `.state/editorial-buffer-slots-v1.json` con `entries` e fallback `pending`; `data/publishing-performance-v1.json`. Nessun reset di tentativi/rifiuti/incerti. |

Entrambi possono aggiungere note a BOTX-STATE.md, con fetch tecnico immediatamente prima della scrittura, SHA concorrente e prepend preservando lo storico. Non modificare la sezione dell'altro CODEX. PR separati, QA verde; niente force-push su main. Se il push di prenotazione fallisce, nessuna mutazione Buffer.

## Stati e compatibilità

DISCOVERED = lead/Bozza senza verifica; VERIFYING = In revisione; BLOCKED = prove mancanti/gate fallito/errore/uncertain/rejected, con motivo. READY = contenuto revisionato con fingerprint, fonti e media approvati; la semplice presenza in coda non basta. PUBLISHED_SITE richiede HTTP200, canonical, metadati, copertina e sitemap verificati; il solo registro release non basta. QUEUED_X richiede ID Buffer, stato Scheduled e dueAt coincidente. PUBLISHED_X richiede ricevuta Sent e permalink verificato pubblicamente. `SENT_X_UNVERIFIED` conserva il vecchio Sent senza trasformarlo in visibilità online. Non cambiare i campi legacy, aggiungere la proiezione e le prove.

## Handoff e consumo

CODEX01 prepara le due PR (contenuto sito e approvazione social bot) con lo stesso ID/revisione. Per articoli quotidiani usa gli schemi esistenti: classificazione, revisione originale legata al contenuto, fonte/evidence, copertina JPEG1200×630 e review social con `article_sha256`, `cover_sha256`, `channels:[site,x]`, copy originale senza URL aggiuntivi, finestra di validità e prova specifica dei diritti. Il publisher aggiunge solo un'emoji se il budget lo permette e il link canonico. Mai presupporre licenza da un credito o da una pagina pubblica.

Per aggiornamenti sostanziali di guide già online la review social ha un ID di revisione nuovo, `publication_type:substantial_update`, `substantial_update:true`, `public_path`, `content_selector` semplice (article/main/.classe/#id), `content_sha256` = SHA256 UTF8 di `' '.join(element.stripped_strings)` nel contenuto pubblico approvato, titolo/copy, date e hash cover. I media devono passare il registro foto già esistente o `approved_media_entry` esatto verificabile dal gate infografiche. Una correzione cosmetica non è una revisione sostanziale. Nessun permesso media nuovo deriva da questo schema.

CODEX02 seleziona TUTTI i candidati dovuti che superano i gate, news prima degli evergreen; batch atomico dopo QA, nessun massimo giornaliero. Gli embarghi espliciti `publish_after` restano rispettati. Solo le due vecchie attese introdotte da CODEX02 per i candidati PS5 già revisionati sono rimosse tramite override dei fingerprint esatti nella policy, senza alterare testi o approvazioni. CODEX01 non modifica quella policy: segnala un vero embargo nella sua review/PR.

Dopo deploy, il sito emette eventi nel registro pubblico verificato. Il bot reagisce automaticamente al completamento della QA su push dei suoi handoff (workflow_run, solo main dello stesso repository); attende il registro sito fino a9 minuti, fuori dal lock globale, poi rivalida pagina/media/fonti prima di Buffer. Il ricevitore `repository_dispatch:site-published-v1` è disponibile ma non è una notifica cross-repository già configurata: il GITHUB_TOKEN di un repo non concede scrittura sull'altro. L'accesso a secrets/variables è risultato403 nella sessione. Nessuna nuova credenziale creata o presunta; un eventuale collegamento diretto richiede un'autorizzazione già disponibile, da verificare. Payload di notifica mai fidato come contenuto: si rileggono sempre prove pubbliche e review.

Se l'evento arriva tardi o manca, il ciclo editoriale esistente ogni15 minuti recupera dal registro persistente. GitHub Actions può ritardare: nessun SLA. Il controllo4-orario già esistente resta attivo. Gli slot12/20 diventano obiettivi base, non attese obbligatorie per un nuovo articolo approvato.

## Cadenza e ricevute

Obiettivo5–15 minuti dalla verifica pubblica al Sent quando le condizioni lo consentono. La pianificazione usa customScheduled alla prima opportunità verificata, con granularità5 minuti. Mantiene07–23 Roma, gap globale120 minuti, limiti mobili configurati e evergreen20 ore, comprese prenotazioni future di tutti i publisher e lettura Buffer completa entro i limiti tecnici. Se i gate impediscono la pubblicazione, salva il motivo e lascia il contenuto nel fallback; nessun invio forzato.

Prenotazione/tentativo sono salvati e pushati PRIMA di createPost. Scheduled, Sent, permalink e visibilità sono prove distinte. Nessuna ricreazione dopo attempted/uncertain/rejected; riconciliazione periodica per lo stesso ID. La verifica pubblica usa oEmbed positivo su ID, autore e URL dell'articolo, senza browser o API X a pagamento; un fallimento lascia SENT_X_UNVERIFIED, mai zero post dedotto.

Le metriche in `data/publishing-performance-v1.json` sono perimetro del consumer, non totali dell'account. Il ritardo usa primo controllo pubblico osservato e Buffer sentAt, non il timestamp di inserimento in coda. Valori null = non disponibili. CODEX01 legge queste prove per la selezione; non scrive i ricevimenti o i contatori. Nessuna stima di follower, impressioni, clic o sessioni.
