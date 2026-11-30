# Guide da video e ripresa in LOW USAGE

## Implementazione disponibile

`video_guide_pipeline_v1.py` seleziona fino a due video dal digest già prodotto
dal workflow di ricerca. Usa soltanto creator registrati, titoli espliciti GTA VI
e guide recenti; esclude altri GTA, duplicati e il video con accesso già negato.
Acquisisce sottotitoli pubblici, poi produce una sola bozza italiana tramite
Qwen2.5 1.5B GGUF su CPU locale. Nessuna API AI a pagamento, nuova chiave,
sessione ChatGPT o caricamento manuale richiesto dal processo.

Un digest più vecchio di 30 ore è rifiutato. Sono consentiti al massimo 12.000
caratteri di trascrizione e 5.500 token di ingresso al modello: i filmati lunghi
non vengono troncati fingendo una procedura completa. Se mancano sottotitoli
si passa al candidato successivo, senza proxy, cookie o accessi alternativi.
I video muti non sono ancora supportati; manca trascrizione audio/OCR.

La bozza contiene azione, controllo, ID delle frasi di supporto, timecode reale,
digest di evidenza e modello. I controlli automatici rifiutano, tra l'altro,
segmenti inesistenti, alcuni numeri/pulsanti non presenti nelle frasi citate,
output troncati, azioni duplicate, frasi troppo lunghe e affermazioni di test
personali. Questi controlli non provano da soli l'accuratezza semantica.

Il workflow `gta6-video-guide-v1.yml` esegue test su PR/push e una anteprima
con `workflow_dispatch` dopo l'integrazione in main. Non ha ancora un timer:
la prima prova reale deve misurare qualità e runtime prima di una attivazione
ricorrente. Riusa l'ultimo artifact di
ricerca programmata; scarica modello e dipendenze solo se acquisisce una
trascrizione. Runner standard, repository pubblico obbligatorio, timeout15min,
nessun runner a pagamento. Non vengono configurati acquisti, GPU o servizi AI.
Runtime, download e qualità reale del piccolo modello devono essere misurati;
non sono già dimostrati dai test offline. Dipendenze di esecuzione fissate;
il GGUF ufficiale è scaricato da main e il digest effettivo è registrato: dopo
la prima prova fissare revisione e SHA del modello accettato.

## Limite attuale

È il motore di anteprima, non ancora la catena di pubblicazione completa.
Il bundle dichiara `validated_preview`, `site:not_published`, `x:not_sent` e
fotogrammi `not_acquired`. La trascrizione non prova riproduzione del video,
compatibilità con patch o diritti. Non viene caricata integralmente negli
artifact; report e bozza non espongono i sottotitoli completi.

Restano: prova di inferenza reale, valutazione semantica, timer automatico, fotogrammi reali,
stato persistente/idempotenza fra run, articolo nel sito e post tramite il
publisher Buffer esistente. Il motore non assegna licenze o consensi fittizi e
non modifica i gate di pubblicazione preesistenti. L'eccezione editoriale
richiesta dall'utente va registrata come tale, distinta da una concessione del
creator.

## Prompt 1 Verificare il motore reale

```text
BOT X LOW USAGE. Repo bot xFederiko11/federiko-gta-playstation-bot, sito
xFederiko11/gta-6. Leggi da GitHub le prime sezioni di BOTX-STATE.md e
VIDEO-GUIDE-LOW-USAGE.md. Riprendi dalla PR/commit lì registrati, senza rifare
l'audit e senza proporre upload manuali. Verifica QA sull'head corrente.
Prova una sola esecuzione del workflow gta6-video-guide-v1.yml se non esiste
già un artifact utile: nessun invio Buffer. Per avviarla dal connettore usa
il comando video della Control Room esistente (request.json con SHA corrente,
una sola richiesta UTC; verifica dispatch e risultato, senza retry incerti).
Verifica trascrizione realmente
acquisita, inferenza CPU, tempi, memoria, qualità italiana e ogni passo contro
le frasi sorgente. Non confondere i test sintetici con una guida reale.
Se il primo candidato non è accessibile, lascia al codice il secondo tentativo;
non aggirare accessi negati. Correggi il primo errore concreto, riesegui solo
i test pertinenti, fissa revisione/SHA del modello effettivamente accettato.
Registra prova, limiti e prossimo passo nel checkpoint preservando modifiche
concorrenti. Nessun nuovo costo, API AI a pagamento o workflow duplicato.
Non attivare il timer mentre qualità e durata non sono verificate.
```

## Prompt 2 Fotogrammi e articolo sul sito

```text
BOT X LOW USAGE. Repo bot xFederiko11/federiko-gta-playstation-bot e sito
xFederiko11/gta-6. Leggi BOTX-STATE.md da GitHub e VIDEO-GUIDE-LOW-USAGE.md.
Usa il bundle reale già validato; non rigenerarlo né riscaricare il modello
se l'artifact è disponibile. Completa acquisizione consentita dei fotogrammi
ai minuti pertinenti, associazione all'istruzione e rendering sul sito.
Registra la direttiva editoriale dell'utente senza inventare permessi del
creator. Implementa stato persistente per video/argomento/URL, deduplica e
avanzamento acquisito→generato→validato→pubblicato. Collega il rilascio al
workflow sito esistente; niente segreti nei dati pubblici. Testa canonical,
sitemap, fonti/minuti, immagini reali e rendering390/768/1440. Integra solo
dopo QA verde e verifica una pagina effettivamente online. Aggiorna il
checkpoint con commit, deploy e URL; nessun post X o costo aggiuntivo.
```

## Prompt 3 Collegare X senza duplicare il publisher

```text
BOT X LOW USAGE. Repo bot xFederiko11/federiko-gta-playstation-bot e sito
xFederiko11/gta-6. Leggi BOTX-STATE.md da GitHub. Riprendi dall'articolo da
video già pubblicato e verificato; non rifare acquisizione, inferenza o deploy.
Integra il suo feed nel publisher Buffer esistente: URL online, testo semplice
che spiega l'utilità, immagine pertinente e provenienza coerente, stato
persistente e deduplica. Implementa l'eccezione editoriale per questi contenuti
senza falsificare licenze o disabilitare indiscriminatamente le altre regole.
Mantieni quote, finestre e limiti di frequenza; nessuna nuova API X a pagamento.
Prenota prima dell'invio; esito incerto senza retry automatico. Verifica un solo
ciclo consentito con ricevuta Buffer, allegato e permalink; distingui da X
visibile. Registra l'esito e il residuo nel checkpoint preservando le altre WORK.
```

## Prompt 4 Chiudere l'autonomia

```text
BOT X LOW USAGE. Leggi da GitHub BOTX-STATE.md e VIDEO-GUIDE-LOW-USAGE.md nei
repo xFederiko11/federiko-gta-playstation-bot e xFederiko11/gta-6. Usa le misure
reali già registrate per completare il collegamento al ciclo programmato
esistente, senza duplicare timer; rispetta il budget verificato. Verifica il
primo ciclo naturale completo video nuovo→contenuto acquisito→guida semplice
con evidenze→articolo online→ricevuta X. Un solo controllo dei nuovi risultati,
nessun polling continuo, reinvio o nuova pipeline. Conferma deduplica fra run,
recupero dopo crash e selezione del successivo candidato quando uno fallisce.
Se manca una fase, correggi quella e non dichiarare autonomia completa.
Riporta numeri reali, commit, URL, ricevute e limiti; aggiorna il checkpoint.
Nessun costo aggiuntivo e nessun caricamento manuale come requisito ordinario.
```
