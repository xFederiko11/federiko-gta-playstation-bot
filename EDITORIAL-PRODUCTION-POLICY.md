# Produzione originale e recupero — quattro WORK

## Responsabilità editoriali e consegna a CODEX 02

CODEX 01 — Intelligence & Editorial riunisce ricerca, verifica fattuale, redazione, preparazione dei media e strategia community. Le assegnazioni WORK qui sotto restano riferimenti storici alle competenze, non nuove code o nuovi workflow. CODEX 02 — Publishing & Automation mantiene la responsabilità esclusiva di pubblicazione sul sito e su X, Buffer, deploy, stati di invio, ricevute e automazione distributiva.

Alla ripresa leggere una sola volta il checkpoint condiviso e recuperare contratto operativo, registro e standard correnti. Preservare modifiche concorrenti, ID e storico. Seguire il [contratto operativo vigente](CODEX-PUBLISHING-CONTRACT.md): PR contenuti sito e PR approvazione social bot con stesso ID e fingerprint esatto. Usare gli schemi esistenti della coda del sito, della revisione originale e della review social; la [Issue #29](https://github.com/xFederiko11/federiko-gta-playstation-bot/issues/29) conserva riferimenti e prove di consegna, senza certificare presa in carico o pubblicazione. Se il contratto non è disponibile, proseguire con ricerca e redazione senza inventare interfacce o registri. CODEX01 non amplia gli host dei selettori né modifica policy distributive; un candidato escluso da quei gate resta documentato come bloccato per CODEX02. Le consegne documentali non modificano gli stati dei publisher. Questa policy non costituisce un nuovo contratto tecnico.

La ricerca continua nei cicli già presenti, senza nuovi timer, servizi o API a pagamento. Sono obiettivi editoriali da perseguire con gli accessi disponibili, non dichiarazioni di copertura completa: Rockstar (Newswire, Support, YouTube), PlayStation, Xbox, creator, X, Reddit, GTAForums, Se7enSins, portali, Trends e Search Console. Registrare fonti inaccessibili, disponibilità e limiti reali; usare alternative pubbliche autorizzate senza aggirare restrizioni. Non dedurre una verifica dalla sola risposta HTTP200 o un articolo letto dal titolo RSS.

## Priorità e recupero efficiente

| Priorità | Contenuti |
| --- | --- |
| P0 | Breaking news e annunci ufficiali |
| P1 | Patch, glitch verificati e scoperte emergenti |
| P2 | Guide, tutorial e approfondimenti |
| P3 | Aggiornamenti sostanziali di contenuti esistenti |
| P4 | Evergreen |

Ordinare per tempestività, utilità, rilevanza e interesse documentato. Un annuncio urgente idoneo precede l'arretrato. L'operazione nuovo articolo/aggiornamento è distinta dalla priorità: un aggiornamento sostanziale a una pagina patch può conservare priorità P1.

Contare ogni volta i dossier effettivamente incompleti dal registro persistente. Raggruppare fonti e verifiche comuni, lavorare tutti i dossier recuperabili e consegnare progressivamente ciascun contenuto idoneo senza aspettare la fine del batch. Distinguere piste analizzate, testi completi, aggiornamenti e consegne READY. LOW USAGE riduce letture e controlli ripetuti, non la produzione.

Non riesaminare dossier invariati: conservare collegamento alla revisione, affermazioni supportate, URL e data delle fonti, limiti e condizione concreta di riapertura (nuova fonte, rettifica, nuova patch o nuova prova pertinente). Riattivare il dossier quando emerge quella prova. Se titolo o data di pubblicazione dello stesso lead cambiano nel feed, l'inventario conserva revisione/hash originali e segnala `editorial_review.needs_recheck: true`; i metadati invariati non generano una nuova richiesta. Il segnale richiede controllo, non certifica nuove prove o una nuova revisione e non promuove HOLD/READY. Preferire un aggiornamento della pagina pertinente e conservarne il canonical. I blocchi restano espliciti finché manca l'evidenza; non cancellarli per smaltire la coda.

WORK 02 raccoglie metadati e permalink originali tramite ricerca esistente ogni quattro ore; viste e popolarità sono segnali di interesse, mai conferme. Il nuovo inventario legge tutte le pagine Issues (anche lead archiviati) e i registri persistenti, senza mutarli. L'artifact conserva l'inventario completo; l'Issue riassume 24 righe per il limite tecnico del suo corpo. Non è un tetto alla produzione. Il monitor ufficiale urgente resta indipendente dall'arretrato.

WORK 04 confronta fonti originali e pagine esistenti: aggiornare quando opportuno. Estrarre fatti, non tradurre o riassumere meccanicamente il parlato o la narrazione. Prima della selezione il sito richiede una revisione legata al fingerprint esatto, struttura indipendente, utilità, piattaforma, versione e metodo di verifica. Lo screening di coincidenze letterali non dimostra l'assenza di plagio semantico; l'attestazione deve corrispondere a una revisione reale. Un autore o modello non deve dichiarare prove di gioco mai effettuate.

Template: problema/obiettivo; requisiti e posizione; passaggi numerati e controlli; risultato/ricompensa solo se confermati; limiti; piattaforma e versione; data della verifica; Fonti e approfondimenti con autore/canale originale e collegamenti. Ufficiale, Verificato, Community, Datamining, Rumor e Superato restano distinti. Un segnale community o due titoli simili non confermano un glitch. Senza prove dello stato dopo patch il metodo resta da verificare. Le categorie di ricerca non autorizzano la pubblicazione.

WORK 01 verifica provenienza, diritto di riutilizzo specifico e SHA-256 della copertina JPEG 1200×630; nessun gameplay IA o media esterno senza autorizzazione. Articolo, Open Graph, Twitter Card e X devono condividere l'immagine approvata. Il nuovo recupero non concede alcun diritto né indebolisce i gate.

WORK 03 usa solo la pipeline Buffer esistente, con deduplica permanente, intervalli e limiti configurati. Un vecchio rejected/attempted/unknown non viene riprovato per svuotare la coda. Ricevuta per ID, permalink e visibilità sono prove diverse. Risposte community restano bozze manuali. Nessun browser automatico, nuovo costo o run manuale di pubblicazione.

Non esiste un massimo giornaliero degli articoli. Restano gli slot e i vincoli tecnici documentati, una selezione atomica per ciclo, priorità alle notizie idonee. Il generatore da video è ancora preview: i nuovi lead non vengono trasformati automaticamente in articoli verificati. L'autonomia di ricerca/QA/pubblicazione dei candidati approvati non equivale ad autonomia della verifica fattuale di qualsiasi nuovo argomento.

## Template documentale per la consegna editoriale

Applicare questo elenco ai file di revisione già versionati e collegarli dalla coda condivisa. È una checklist di contenuto, non uno schema macchina aggiunto ai publisher.

| Campo | Contenuto richiesto |
| --- | --- |
| Identità | ID univoco, priorità P0–P4, nuovo articolo o aggiornamento, ID dei dossier recuperati e pagina esistente se pertinente |
| Classificazione | Categoria, sottocategoria, tag già previsti dal progetto; Ufficiale, Verificato, Community, Rumor, Leak, Datamining o Speculazione esplicitamente distinti |
| Testo completo | Titolo, risposta iniziale utile, articolo originale completo, eventuali passaggi numerati, limiti e Fonti e approfondimenti con permalink originali e autori/creator |
| Guide e glitch | Piattaforma, patch/versione, prerequisiti, posizione, passaggi, ricompense e limitazioni quando applicabili; dichiarare ciò che manca e distinguere verifica documentale da gameplay realmente eseguito |
| SEO | Titolo SEO, descrizione, slug/canonical previsto, collegamenti interni pertinenti e data effettiva di verifica/aggiornamento |
| Prove | Affermazioni supportate per ogni fonte letta, provenienza, data della fonte e della consultazione, contraddizioni e loro esito; nessun riscontro indipendente dedotto da fonti che riprendono lo stesso originale |
| Media | JPEG1200×630, file/riferimento e SHA-256, provenienza e prova dei diritti per ciascun canale, attribuzione, alt e descrizione; eventuale embed originale consentito senza download o riuso di fotogrammi |
| X | Bozza originale del post, pertinente all'articolo, con emoji e permalink quando utili; nessun invio, modifica Buffer o promozione di un esito incerto |
| Versione | Percorso e commit del contenuto consegnato, fingerprint/SHA-256 dei byte esatti e delle copertine; ogni modifica successiva richiede una nuova revisione della versione interessata |
| Esito editoriale | READY solo con requisiti editoriali soddisfatti; altrimenti HOLD con motivi effettivi e prova necessaria a riaprirlo. Separare sempre dall'esito dei gate finali, deploy, Buffer e visibilità X, registrati da CODEX 02 |

Nessuna immagine di gameplay generata con IA, asset ingannevole o materiale protetto senza autorizzazione. Un'illustrazione originale va dichiarata tale e non sostituisce una prova di gioco. Un diritto per il sito non concede automaticamente l'allegato su X; se il canale necessario non è coperto, documentare il blocco invece di aggirare il gate media.

Le opportunità community richiedono il permalink effettivamente letto e una bozza contestuale originale, in italiano o inglese. Visualizzazioni e coinvolgimento segnalano interesse, non attendibilità. Nessuna risposta, like, follow o altra interazione automatica non autorizzata. Usare solo performance effettivamente fornite da CODEX 02, distinguendo impression, clic, ricevute e visibilità pubblica.

Il report di ripresa include nuovi argomenti, testi completi, aggiornamenti, READY consegnati, dossier bloccati, opportunità community, modifiche permanenti, prove/link e prossimo prompt operativo. Non dichiarare autonomia di verifica o consegna che il sistema non possiede. Aggiornare registro e checkpoint tramite coordinamento esistente, su branch separati e preservando lo storico.
