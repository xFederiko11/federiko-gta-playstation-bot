# Ripresa incrementale — contratto disponibile e consegna strutturata

[PR sito #218](https://github.com/xFederiko11/gta-6/pull/218) · [PR bot #309](https://github.com/xFederiko11/federiko-gta-playstation-bot/pull/309). Nessun merge, pubblicazione o deploy eseguito da CODEX01 in questa ripresa.

## Esito attuale

- Nuovi P0 confermati: **0** nelle tre query mirate; indice di ricerca, non copertura completa delle fonti. Le segnalazioni sulla930.087 del30/11 non sono notizie nuove.
- Nuovi articoli o aggiornamenti fattuali prodotti: **0**. I due testi streaming già completi sono stati convertiti nel formato del contratto, senza contarli una seconda volta. Tutti i sei Markdown originali e i quattro HOLD conservano gli hash dello snapshot sotto.
- Quattro HOLD non riaperti: quattro query specifiche non hanno trovato prove sufficienti dopo patch. I risultati NeonBay sui veicoli bonus e GTA VI Guide/update non erano leggibili e non dimostrano indipendenza o build; non usati come conferme. Nessun test di gameplay dichiarato.
- Ricezione: nella Issue29 risultano i tre commenti CODEX01 del batch precedente; nessun commento, review o presa in carico CODEX02 osservati per i due articoli. La presenza dei link non certifica l’acquisizione. PR309 aperta, non integrata; CI precedente d9982d2 verde. Nessun reinvio duplicato dei pacchetti originali.
- Il contratto [CODEX-PUBLISHING-CONTRACT.md](../../CODEX-PUBLISHING-CONTRACT.md) è ora su main dalla PR310. La policy editoriale viene allineata al contratto esistente; nessun nuovo schema, gate, timer o registro di pubblicazione.

## Candidati e versioni

**PS5: READY nel formato del contratto.** `gta-vi-ps5-remote-play-smartphone`, P2, nuovo articolo. Candidato nella coda esistente del sito e attestazione in `editorial/reviews/production-v1.json`; review social nello schema esistente del bot, stesso ID e fingerprint. Il Markdown originale resta `66c7a9e1b74f34c668495576b0223e5b2d98b117c758092209cf8dd7a33814f0`.

- Fingerprint JSON candidato/articolo approvato: `70f6382097cb0dd7f53b3c8cb5d3f95d980cd9a881241425c1c6abb5b39b9b76`.
- Cover invariata: `514b67646939b652662211e54f43e5963a791aac4ef32a1eb8033410a0dfef61`.
- File review social bot SHA-256: `a8108f7100167e0cca3a80d54d8605a0529a10aa13ee3aa7f315da31c6331288`; mantiene le due approvazioni precedenti e aggiunge solo quella PS5 Remote Play.
- Commit sito: `2d487f8f9e9da9dc5f7ba52a7562e19ec7d0ab91`. [Prove complete](https://github.com/xFederiko11/gta-6/blob/2d487f8f9e9da9dc5f7ba52a7562e19ec7d0ab91/editorial/reviews/streaming-handoff-2026-12-01.json).

**Xbox: BLOCKED nel formato del contratto.** Testo documentale approvato conservato, ma i domini Microsoft non passano gli host consentiti da `daily_editorial.review` e dalla verifica bot. Candidato completo fuori dalla coda consumata, con fonti, SEO, procedura e copertina. Decisione sui gate riservata a CODEX02; nessuna allowlist modificata o fonte sostitutiva usata per aggirarla.

- [JSON candidato bloccato](https://github.com/xFederiko11/gta-6/blob/2d487f8f9e9da9dc5f7ba52a7562e19ec7d0ab91/editorial/reviews/gta-vi-xbox-cloud-remote-play.blocked.json), SHA-256 file `9ed1a6b9daae8094e3a310c4d4c966e0db683ac627af6479cc8ec69dc2e7cf14`.
- Fingerprint candidato: `9a6a95c80fde48f7668b2da78393b0063673aae04b30cc23c04bd3cf01d8152a`.
- Cover invariata: `e6d1f0d3c6dbe15c40910cb6d15a8502140ff62108004a4fd864f0738f64f35e`.

I precedenti due READY erano una consegna documentale antecedente al contratto: ora lo stato operativo è **1 READY +1 BLOCKED**, separato dai quattro HOLD sui metodi. Campi legacy e prove originali conservati; proiezione aggiunta a `editorial_review.contract_delivery`. Nessuno stato publisher modificato.

## Verifiche e limiti

Tre URL Sony HTTP200 senza redirect, evidenze lette e corrispondenti; review, originalità, novelty e verifica per pagina superate. Sei test esistenti sito passati. Preview singola pagina con H1, canonical, fonti, OG/Twitter e JPEG esatti; la guardia finale del renderer sociale richiede65 pagine e non certifica il sito completo dalla preview isolata. Registro release invariato.

Gate incrociato `approved()` passato usando la pagina di preview e i byte delle fonti realmente acquisiti, senza chiamate Buffer. Fingerprint candidato uguale alla review social, hash cover identico; testo X203 caratteri pesati. Questo è un controllo locale, non una verifica pubblica post deploy. 31 test bot pertinenti passati con dipendenze dichiarate in cartella di lavoro; nessuna infrastruttura o servizio nuovo.

Main bot è stato riconciliato tecnicamente fino a12746c0 (contratto310 e verifica oEmbed311), senza modificarne workflow o publisher. Registro main179, branch181 con i due lead già consegnati;14 esiti X preservati. Nuovo file metriche del consumer non disponibile al controllo (404); nessuna metrica audience o ricevuta dei due contenuti dedotta. La persistenza delle revisioni resta una modifica in PR, non ancora attiva su main.

## Prossimo prompt operativo aggiornato

«Riprendi xFederiko11/federiko-gta-playstation-bot e xFederiko11/gta-6. Leggi una volta BOTX-STATE.md e il contratto CODEX-PUBLISHING-CONTRACT.md; verifica PR bot309, PR sito218 e ricevimenti nella Issue29. Controlla il fingerprint PS5 Remote Play70f638… uguale tra coda e social review e lascia pubblicazione, integrazione dei gate Microsoft, Buffer e deploy a CODEX02. Non riaprire i quattro HOLD senza prove nuove specifiche della versione corrente. Cerca nuovi P0 primari, produci soltanto contenuti originali supportati e consegnali con media e hash attraverso gli schemi esistenti. Preserva registri/storico e aggiorna checkpoint sul branch codex01 con fetch tecnico prima del prepend. Riporta stati provati, QA pertinente, blocchi e link; nessun retry o invio di prova.»

---

Le sezioni seguenti conservano lo snapshot della prima consegna, antecedente al contratto, senza riscriverne testi o prove.

# CODEX 01 — consegna editoriale del 1 dicembre 2026

[PR #309](https://github.com/xFederiko11/federiko-gta-playstation-bot/pull/309) · [consegna progressiva #29](https://github.com/xFederiko11/federiko-gta-playstation-bot/issues/29#issuecomment-7315086434)

## Risultato concreto

6 testi completi: 5 articoli nuovi e 1 aggiornamento sostanziale proposto. Due READY editoriali consegnati; quattro HOLD. Cinque dossier originari revisionati nel contenuto (quattro testi e una decisione motivata di non duplicare); non sono sei metodi di gameplay verificati. Sei copertine originali JPEG1200×630 complete. Nessuna pubblicazione effettuata da CODEX01.

Il contratto macchina CODEX01/02 non è stato trovato nei due repository. Si usa la coda esistente #29 per la consegna documentale. Nessuna nuova interfaccia di pubblicazione, coda, schedulazione o servizio a pagamento. I domini Microsoft e alcune fonti indipendenti richiedono il gate appropriato di CODEX02: nessuna allowlist ampliata.

## Versioni esatte

I due READY sono immutati dal commit35162b9598bdd0d024328cfeea8f7b082305c0ba. Gli altri file sono versionati nella stessa PR. SHA-256 sotto sui byte completi dei file: include metadati e parti interne, che CODEX02 deve separare dal corpo pubblico. La conversione nel formato del sito richiede il consueto fingerprint e i gate finali.

| Testo completo | Esito | Operazione | SHA-256 testo | Copertina | SHA-256 JPEG |
| --- | --- | --- | --- | --- | --- |
| [ps5-remote-play-smartphone.md](ps5-remote-play-smartphone.md) | READY | nuovo articolo | `66c7a9e1b74f34c668495576b0223e5b2d98b117c758092209cf8dd7a33814f0` | [ps5-remote-play-smartphone](media/ps5-remote-play-smartphone.jpg) | `514b67646939b652662211e54f43e5963a791aac4ef32a1eb8033410a0dfef61` |
| [xbox-cloud-remote-play.md](xbox-cloud-remote-play.md) | READY | nuovo articolo | `d3cb8b49ae0d73dae281819238885de24c87ccfd1b1881cb942f440b3480cd56` | [xbox-cloud-remote-play](media/xbox-cloud-remote-play.jpg) | `e6d1f0d3c6dbe15c40910cb6d15a8502140ff62108004a4fd864f0738f64f35e` |
| [maschere-ps5.md](maschere-ps5.md) | HOLD | nuovo articolo | `f30ef9d279e6f6b41b365a81727b0edf70427a9fe58b2996d6c5f0158c356aba` | [maschere](media/maschere.jpg) | `fe899f570d921b766ed9fd2e519c0cb0242772e2077b8020b8d31c02fc08b04a` |
| [fischio-ps5.md](fischio-ps5.md) | HOLD | nuovo articolo | `83afb663dcdc3a58b649548ce4813c80c1b08344611003c1900be6f041164d0e` | [fischio-tag](media/fischio-tag.jpg) | `609146c3b62a277549fc50cad29693ad1877e918b56947d1a2db2ade2f66583e` |
| [mushroom-trip.md](mushroom-trip.md) | HOLD | nuovo articolo | `5bcd39403a12b470c09db8997837625d298f2c81ff8c815cd21c0eeb260c9bf4` | [mushroom-trip](media/mushroom-trip.jpg) | `2d85476e47b15e7dfc980338d82cb900f995ad1ef866d34dd8d610b54e8c383a` |
| [veicoli-bonus-faq.md](veicoli-bonus-faq.md) | HOLD | aggiornamento esistente | `d085853bc6cb1ef826777ef5397b070d4b58f01e0d79e531abe0c95b8988d918` | [veicoli-bonus](media/veicoli-bonus.jpg) | `4e69886c94487d9c98191a9b94bbc12058547636e14c5548bff5016b68bcda4d` |

[Provenienza, diritti sito/X, alt, descrizioni e crediti media](media/provenance.json). [Licenza font](media/font-license.txt). Le copertine sono schemi originali, non screenshot né prove operative. Controllati JPEG,1200×630, RGB, hash, assenza EXIF e limiti di testo; contact sheet aperta e ispezionata. Nessun gameplay generato o immagine terza scaricata.

## Registro e blocchi

Baseline reale179 =165 piste In revisione e14 record X; dopo i due nuovi lead il registro contiene181 =167 piste e14 record X. I cinque confronti di collezionabili già chiusi restano conservati e non riesaminati. Fra le160 piste prima prive di confronto, cinque hanno nuove revisioni documentali: quattro bozze HOLD e una decisione no_duplicate sulle attività generiche. Le altre155 non hanno nuove prove in questa sessione e non sono state presentate come rilette. Le165 piste originarie non acquisiscono da questa consegna una verifica di metodo dopo patch. I14 esiti X sono preservati byte per byte nei relativi record.

[Prove per i cinque dossier](evidence-notes.json): maschere (due riscontri), fischio (due riscontri con workaround controverso escluso), Mushroom Trip (due riscontri), bonus (fonte singola), attività generiche (nessun valore nuovo rispetto alle pagine già presenti). Mancano build dopo30/11 e verifiche specifiche per i metodi; nessun test gameplay/trofei/salvataggi inventato. Per la FAQ bonus occorre anche un riscontro indipendente sulla rimozione. Eventuali schermate operative necessarie richiedono licenze specifiche.

I titoli/date GTABase del feed e delle pagine originali non coincidono per maschere, fischio e bonus: la revisione conserva entrambe le informazioni, senza riscrivere la data storica del feed.

## Intelligence e community

Argomenti nuovi rispetto alla copertura locale: PS5 Remote Play da mobile e confronto Xbox cloud/console remota. La patch930.087 del30/11 è stata ricontrollata contro data/patches_v1.json del sito: nessun delta sostanziale esaminato, nessun articolo duplicato o aggiornamento nominale. Non sono emersi nuovi annunci P0 confermati nelle fonti consultate; non è una garanzia di copertura completa del web. Il problema del feed Xbox Wire non è stato aggirato: articolo pubblico letto tramite ricerca autorizzata. Newswire resta a copertura degradata nel monitor storico; questa sessione non cambia i suoi sistemi di accesso.

[Tre opportunità community con permalink e risposte originali](community-opportunities.md). Due discussioni Reddit lette, un video IGN valutato soltanto dalla descrizione indicizzata e dalla primaria: nessuna visione del gameplay dichiarata. Nessun permalink X recente verificato, nessuna reply/like/follow inviata. Nessuna nuova metrica di audience fornita da CODEX02, quindi nessuna crescita attribuita ai contenuti. GSC/Trends non acquisiti in questo ciclo: non si affermano domanda quantitativa o trend misurati.

## Modifiche permanenti editoriali

Policy esistente aggiornata con responsabilità01/02, P0–P4, consegna progressiva, template di prove/media/versione esatta e criteri di riapertura. Il recupero conserva editorial_review quando il medesimo lead ricompare; titolo/data del feed continuano ad aggiornarsi. Se titolo/data di uno stesso lead cambiano nel feed, needs_recheck segnala automaticamente il nuovo controllo; metadati invariati non lo attivano. Il segnale non è una prova fattuale e non cambia hash, revisione o HOLD/READY. Nessun workflow distributivo, stato Buffer/X, cron o gate modificato. La correzione è effettiva nei cicli futuri solo dopo l’integrazione della PR; la sola consegna in coda non la rende attiva.

Validazione locale:18 test pertinenti superati (recupero, batch dossier, gate claim e coda community); git diff --check pulito. Test significativo di refresh su due digest con persistenza intermedia: stessa evidenza/hash/HOLD, nuovo titolo/data, nessuna promozione. Nessun build/deploy sito richiesto per questi file editoriali.

## Prossimo prompt operativo

«Sei CODEX01 di GTA VI Italia. Leggi una volta BOTX-STATE.md nel repository xFederiko11/federiko-gta-playstation-bot, poi riprendi PR #309 e la coda Issue #29 senza ricreare registri. Verifica gli esiti di integrazione e le ricevute delle due consegne READY PS5/Xbox; pubblicazione, allowlist, Buffer e deploy sono di CODEX02. Riprendi i quattro testi HOLD solo con nuove prove della stessa affermazione sulla versione corrente, cercando per primi riscontro indipendente sui veicoli bonus e prova dopo patch dei comandi; conserva le decisioni no_duplicate. Dai precedenza a eventuali P0 ufficiali nuovi. Produci testi completi e media conformi, consegnali progressivamente con hash esatti sulla coda condivisa e aggiorna registro/checkpoint sul branch separato. Per modifiche al recupero esegui i18 test pertinenti; non eseguire pubblicazioni di prova, retry X o test di gameplay dichiarati senza prova. Riporta testi, aggiornamenti, READY effettivi, blocchi e link.»
