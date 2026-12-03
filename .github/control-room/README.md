# BOT X — Control Room v1

The chat can inspect GitHub directly. The GitHub connector cannot directly create workflow dispatch events; this bridge accepts a strictly typed request in `.github/control-room/request.json` on main. No additional tokens, server, scheduled job, or paid runner.

| action | existing workflow | safety mode |
|---|---|---|
| grafica | gta6-photo-review-inbox-v1.yml | preview (no paid X API) |
| community | gta6-x-verified-social-radar-v1.yml | preview (no paid X API, manual drafts only) |
| pubblicazione | gta6-editorial-autopilot-v137.yml | preview (no Buffer calls or posting) |
| sito | site-editorial-integration-v1.yml | read-only site verification |

Only the repository's authenticated main-branch writers can send a command. No public comment, issue, arbitrary workflow, branch, shell, or input is accepted. A main-branch commit changing the mailbox triggers one bounded GitHub job. It uses GitHub's ephemeral token with actions:write only in the dispatch job. The PR validation job is read-only. The target workflows retain their normal safety and permissions.

## Operation

1. Read the latest mailbox and existing workflow runs. Reuse an active or recent result rather than creating a new request.
2. Update the mailbox using the current file SHA on main, with only the action and current UTC timestamp (seconds, ending Z). Submit only one command at a time; do not overwrite a command before its controller run has completed.
3. Inspect the controller workflow's result once. ACCEPTED means GitHub accepted the dispatch, not that the target finished. SKIPPED means no new target was started.
4. Inspect the target workflow once on a later check; do not poll or retry uncertain deliveries.

Requests older than the previous request, expired after 30 minutes, over 2 minutes in the future, superseded, already running, or with a target scheduled/manual run in the last 60 minutes are rejected/skipped. Reruns and force pushes cannot dispatch. An idle request is a no-op. No manual publication, Buffer writes, social replies, paid API scan, or changes to schedules are enabled by this bridge. It does not control ChatGPT WORK sessions.

The mailbox is public; do not put personal information, credentials, or article drafts in it. Never route around a failed authorization. If write permissions or branch rules prevent a request, use the existing GitHub Actions UI or the scheduled run. The controller's result is authoritative only for its own dispatch.

## Reddit Community Intelligence

[Apri il pannello Reddit](reddit.html) · [Dashboard #68](https://github.com/xFederiko11/federiko-gta-playstation-bot/issues/68) · [Ultimi artifact aggiornati](https://github.com/xFederiko11/federiko-gta-playstation-bot/actions/workflows/gta6-reddit-intake-v1.yml). Il file HTML versionato è uno snapshot; ogni ciclo esistente produce il pannello corrente come artifact, senza hosting o nuovo servizio. Aprirlo localmente per utilizzare Copia.

Le nuove community sono ammesse al ricevitore, non dichiarate connesse a IFTTT finché manca un evento autentico. Nessun comando Reddit viene aggiunto alla mailbox di dispatch. Per confermare una risposta già inviata manualmente: `python reddit_community_v1.py --confirm-post POST_URL --comment COMMENT_PERMALINK --actor xFederiko11`, poi rivedere e committare SOLO data/reddit-community-v1.json. Non simulare conferme. Il post è escluso dai cicli successivi anche con slug diverso.

Per abilitare Copia, un revisore registra le regole realmente lette nella voce communities (status reviewed, comments_allowed, reviewed_by, checked_on ed evidence), più la lettura del singolo post in post_reviews[POST_ID] (context_read, reviewed_by, post_url, checked_on e text originale). La scadenza è30giorni per le regole e il giorno UTC corrente per la bozza. Sono attestazioni manuali, non prove certificate dal software. Nessuna autopromozione o URL nella bozza.

## Stato distribuzione X · 3 dicembre 2026

Il [consumer delle 09:56 CET](https://github.com/xFederiko11/federiko-gta-playstation-bot/actions/runs/47071047698) ha ricevuto HTTP 429 nella lettura del canale Buffer. Accesso operativo successivo al ripristino segnalato alle 05:19 CET ancora da confermare. Nel [registro osservato](https://github.com/xFederiko11/federiko-gta-playstation-bot/blob/153bd00/.state/editorial-buffer-slots-v1.json) risultano 10 pending per evergreen_unresolved_delivery e 2 rejected. Guardaroba ha ricevuta Scheduled (6b101333e7740a867be82dfe), Sent e visibilità non ancora verificabili. Per Remote Play il registro documenta Sent e [permalink verificato](https://x.com/xFederiko11/status/2128082111852646714) il 2 dicembre.
