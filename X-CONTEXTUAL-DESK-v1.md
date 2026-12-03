# Social Desk contestuale · solo revisione

La coda sceglie fino a cinque **bozze**: 2 italiane, 3 globali in inglese. La proporzione è un obiettivo di selezione, non una quota di invii. Se mancano post utili non sostituire una lingua o un buon contesto con numeri.

## Come preparare le proposte

1. Parti dall’[Issue #48](https://github.com/xFederiko11/federiko-gta-playstation-bot/issues/48), che verifica permalink attraverso API ufficiale (solo se già autorizzata per i costi) o attraverso RSS e oEmbed ufficiale. Una ricerca generica o un risultato parziale non è un post letto. Se il radar non ha risultati, una persona può leggere un post pubblico da un link esatto. Non automatizzare il browser per raccogliere o interagire.
2. Leggi davvero il post e la sezione della conversazione a cui rispondi. Trascrivi un estratto utile di massimo 100 caratteri e ancora il contributo a un dettaglio riconoscibile. Su un video serve l'azione o il passaggio, non solo il titolo. Riporta l'ora di lettura. Se manca un dettaglio chiave, fai una domanda circoscritta; se non aggiungi nulla, salta il post.
3. Scrivi nella lingua del post (italiano o inglese in v1), rispondi al punto prima di tutto ed evita inviti a seguirci, link, hashtag, menzioni e frasi riciclate. Per un fatto esterno aggiungi la fonte controllata al fascicolo, non al reply. Conserva una breve chiave editoriale uguale anche se lo stesso contributo viene tradotto.
4. Applica la coda offline e torna al permalink originale prima di una decisione umana. Lascia non pubblicato se il post è cambiato, non permette più risposte, la persona ha chiesto di non essere contattata o il contributo non ha più senso. L'unico registro dei commenti inviati è la conferma manuale con il permalink verificato; l'ID del post origine è distinto dall'ID del reply.

## Integrare senza toccare Buffer o la pubblicazione

La CLI non legge X, GitHub, YouTube o Reddit e non manda nulla. Prende JSON già verificato per uso locale e scrive su stdout. Campi di primo livello: schema gta6-x-contextual-input-v1, candidates, previously_suggested_ids, manual_sent_ids, excluded_authors. Gli ultimi tre sono facoltativi ma non vanno omessi in produzione. Inserire in manual_sent_ids l'ID dell'originale associato a una ricevuta confermata, non l'ID della nostra risposta. Una proposta già fatta viene esclusa separatamente; non chiamarla inviata.

- Ogni candidato contiene post_url, language, reply_language, verified_by (x_api_v2_recent_search, x_official_oembed o manual_original), original_read, reply_settings, published_utc, original_read_utc, source_excerpt, context_anchor, why_reply, draft_kind, draft_reply, idea_key.
- draft_kind: question, observation o verified_fact con fact_source (url HTTPS canonico, supports, checked_utc). Le prove dichiarate dai dati di ingresso non vengono riconfermate da una CLI offline; serve la revisione umana.
- Mantiene una proposta per autore, URL/ID, idea editoriale e testo normalizzato, esclude autori che chiedono di non essere contattati, richiede post entro 48 ore e lettura entro 12. Se fonte e autore sono incerti non colma il buco.
- Esecuzione locale: python x_contextual_review_queue_v1.py local-input.json --markdown. Non pubblicare nell'Issue pubblica i dossier o la lista di esclusione.
- La pipeline esistente non è modificata in questa fase. Una futura integrazione deve esportare un fascicolo privato solo dopo lettura reale e mantenere ricevute manuali separatamente da suggerimenti. Non introdurre nuovi cron, costi, credenziali o azioni esterne senza le relative autorizzazioni.
- Reddit e YouTube possono fornire piste e video pertinenti; tenerli in sezioni separate con permalinks e regole del subreddit/canale, solo bozze da rivedere, senza contarli nel 40/60 di X o riusare i testi tra piattaforme.

Le [regole ufficiali X](https://help.x.com/en/rules-and-policies/x-automation) vietano risposte automatiche a estranei trovati per parola chiave, richiedono consenso del destinatario e condizioni aggiuntive per le risposte automatizzate, approvazione scritta preventiva di X per i bot di risposte IA e vietano i like automatici. L'autorizzazione del titolare del profilo non sostituisce queste condizioni. Qui non esistono endpoint per invio, click, repost o follow.
