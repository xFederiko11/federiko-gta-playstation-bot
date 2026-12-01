# CODEX01 — handoff visual GTA VI

Verifica: 1 dicembre 2026 UTC. Base bot `117d7637c163768be9d0d2ccdc3f245fffdeaa2f`. Checkpoint e contratto condiviso ripresi senza riaprire i controlli Reddit o i dossier invariati.

**Esito: 2 riferimenti ufficiali approvati come soli link; 0 nuovi embed verificati; 0 immagini o video approvati per download, copertina o allegato X.** Il blocco `no_valid_reviewed_photo_records` rimane corretto. `photo-rights-review-v1.json` resta vuoto. Questi riferimenti NON costituiscono articoli READY secondo il contratto di pubblicazione e non autorizzano invii.

## Consegna esatta e limiti per canale

| ID | Contenuto pertinente | Sito | X | Stato del visual |
| --- | --- | --- | --- | --- |
| official-trailer-2 | `/articoli/gta-vi-leonida-sei-luoghi/` e, se pertinente, `/immagini-ufficiali/` | Link alla pagina Rockstar e al video originale. Proposta di player YouTube opt-in distinta dal link. | Solo riferimento al video originale nella bozza; card e playback su X non verificati né garantiti. | Embed BLOCKED: oEmbed non confermato; file BLOCKED: concessione assente. |
| official-extended-look | `/immagini-ufficiali/`, come panoramica ufficiale | Come sopra. La pagina Rockstar collega direttamente il video YouTube esatto. | Come sopra. | Come sopra. |

Gli URL e i player esatti sono in `candidates.json`; i link editoriali pronti sono in `reference-links.html`. Applicare solo dove non già presenti. Descrizioni proposte originali, attribuzione Rockstar Games visibile; nessuna affermazione di test personale o copertura della patch corrente. I trailer non dimostrano passaggi di guide, posizioni o ricompense attuali. Non sostituire le foto mancanti con frame estratti.

La documentazione YouTube ammette l'incorporamento attraverso il player della piattaforma. Non è una licenza di esportazione dei file. L'autore può disabilitare l'embed; limiti di età possono rimandare a YouTube. Conservare il player e i suoi controlli, opt-in senza autoplay, nessuna miniatura scaricata, link originale sempre disponibile e Referer reale del sito (non inventato). Sono prescrizioni del percorso proposto, non risultati di playback osservati.

Due sole richieste pubbliche oEmbed, una per ID, sono fallite per `Tunnel connection failed: 403 Forbidden`; prova integrale in `oembed-evidence.json`. Nessun retry o endpoint alternativo. Non è prova che Rockstar abbia disabilitato i video, né che siano incorporabili. Le pagine ufficiali espongono anche player Rockstar esatti: il loro utilizzo interno NON documenta una concessione all'incorporamento da terzi. Restano BLOCKED; non incorniciare intere pagine Rockstar. I termini YouTube italiani non sono stati leggibili tramite lo strumento (robots.txt); nessun aggiramento per paese o login.

## Gate e modifica minima di competenza CODEX02

1. **Link:** nessun asset da approvare e nessun gate da cambiare. Il frammento è materiale di handoff, non una modifica pubblicata. Integrare solo i riferimenti mancanti nel contenuto pertinente sul branch di lavoro; non introdurre una seconda galleria, registro operativo o workflow.
2. **Player sito:** riutilizzare il componente opt-in esistente e `data/editorial_media_registry_v1.json` soltanto dopo prova specifica della funzione di embed del video. Il controllo esistente `creator_video_health_v1.py` riguarda creator curati e non contiene questi ID: non fingere che li abbia verificati e non allargare automaticamente la sua allowlist. La verifica mancante deve essere documentata prima di una futura proposta, non eseguita mediante run manuali o retry in questo handoff.
3. **Foto/copertina e allegato X:** il gate richiede record per URL articolo, tipo e SHA-256 dei byte esatti, ambito `site_and_social` e concessione specifica. Né link, né iframe, né generica policy Rockstar soddisfano quei campi. **Nessuna modifica minima al gate può creare il diritto mancante.** Occorre prima ottenere la prova e un file autorizzato; poi seguire il processo esistente e produrre il JPEG 1200×630 previsto. Non inserire URL YouTube o hash di documenti come hash di foto.
4. **X senza file:** un link originale può essere citato; il publisher corrente con allegato non viene sbloccato. Un eventuale percorso nativo Quote richiede un post Rockstar esatto e una capability già autorizzata; nessun permalink X specifico è stato confermato qui, quindi nessun Quote è pronto. Nessuna garanzia di card video e nessuna nuova API a pagamento. Non cambiare Buffer o percorso distributivo.

## Immagini ufficiali e terzi

Il catalogo Rockstar è una fonte di provenienza, non una licenza editoriale documentata per sito e X. Non sono stati scelti o scaricati file da quel catalogo. La policy generale Rockstar include limiti sull'editoria digitale e indica un contatto per richieste specifiche; non è una concessione specifica a GTA VI Italia. Il gate la rifiuta già come prova autonoma. Il testo da sottoporre, non inviato, è in `permission-request.md`.

Non sono emerse in questa ricerca prove sufficienti di licenze per immagini statiche da allegare su entrambi i canali. Non è una dichiarazione che nessuna licenza esista. I lead fotografici Toronto/New York già esclusi rimangono esclusi: la licenza del fotografo non dimostra i diritti sull'artwork raffigurato. Rimando alle prove già salvate in `WORK05-MEDIA-LEADS-2026-11-29.md`, senza ripetere download o revisione.

La ricerca mirata su press kit/licenze ha restituito anche affermazioni di siti terzi sull'uso editoriale e offerte di agenzie a pagamento. Le prime non sono una concessione del titolare a questo progetto; le seconde non documentano un diritto gratuito già acquisito e non rientrano nel vincolo di costo. Nessun acquisto, contatto, accesso a servizi a pagamento o download effettuato. Non importare come prova il fatto che altri editori usino le stesse immagini.

## Percorso ricorrente per catture originali

Usare il modulo esistente `/screenshot-ps5/invia/` e il processo `data/approved_screenshots_v4.json`; non aprire un secondo intake. Nessuna nuova cattura è stata ricevuta o eseguita qui. `permission-request.md` contiene il pacchetto da richiedere al progetto o al contributor: file originale, autore e consenso esplicito, piattaforma/build, provenienza, mappatura al passaggio, eventuali limiti di terzi e revisione indipendente. Il consenso dell'autore copre solo i diritti che può concedere, non automaticamente quelli Rockstar, di musica o di altri contenuti.

Prima richiesta utile: tre catture separate per `/salvare-auto/`, passi 1 (ingresso Watkins e MW), 2 (WAiNK e No Tracker), 3 (Slim Jim e barra sulla Montagne XL), secondo il dossier già salvato. Confermare il passaggio reale prima dell'approvazione. Non assegnare un ruolo fotografico al numero di passo per automatismo. Per i futuri file autorizzati registrare digest originale e derivato separati, credito/alt e autorizzazioni per crop, JPEG e anteprima X; nessun hash inventato in assenza dei byte.

## Prove e conservazione

`source-evidence.json` registra URL primari, metodo e limiti; `oembed-evidence.json` conserva gli errori effettivi. `SHA256SUMS` identifica i documenti consegnati, **non** asset del gioco. Non sono stati cambiati gate, allowlist, workflow, stati di pubblicazione o registri di diritti. Quattro HOLD e Xbox BLOCKED conservati; nessun run manuale, retry, invio, contatto email o interazione social.

## Prossimo prompt per CODEX02 — da eseguire in una sessione successiva

BOT X CODEX02 — Riprendi xFederiko11/federiko-gta-playstation-bot e xFederiko11/gta-6 dal checkpoint e dalla PR del branch codex01/visual-handoff-2026-12-01. Leggi il dossier reviews/visual-handoff-2026-12-01/README.md e verifica SHA256SUMS. Integra sul branch di lavoro soltanto i due riferimenti READY_REFERENCE_LINK_ONLY, se mancanti e pertinenti, senza promuoverli ad articoli o asset READY. Embed e upload restano BLOCKED: non ripetere le richieste oEmbed già fallite; non scaricare media o modificare gate/allowlist. Il prossimo sblocco richiede una nuova prova specifica di incorporamento o autorizzazione site_and_social e un file originale autorizzato, secondo permission-request.md. Preserva quattro HOLD, Xbox BLOCKED e note concorrenti; aggiorna lo storico con prove nuove soltanto. Nessun run manuale, retry, invio, pubblicazione, deploy, modifica Buffer o interazione social. Restituisci esito, blocchi e prossimo prompt preciso.
