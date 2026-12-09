# Pianifica la manutenzione, senza aprire PR

Il workflow esistente **Publication Health (read-only)**, che controlla anche
i registri editoriali, allega `autodevelopment-plan-v1.json` allo stesso
artefatto diagnostico. Riusa la pianificazione ogni sei ore (`17 */6 * * *`)
e gli altri trigger già presenti. Non crea un altro workflow, non legge token
o contenuto di issue/PR e non contatta X o Buffer. L'artefatto scade dopo sette
giorni come il report esistente; il repository non viene modificato dal job.

## Criteri e confini

- **Massimo tre proposte**, ordinate per priorità e con ID stabili sulle prove.
  Le stesse prove non diventano lavori diversi al cambio dell'orario.
- **QA locale soltanto:** incongruenze di conteggio o errori strutturati dei
  registri, oppure timestamp del monitor mancante, futuro o oltre sei ore.
  Il report di pubblicazione dev'essere generato da non più di 90 minuti.
  Gli unici file candidabili sono il generatore del report e i suoi test.
- **Revisione soltanto:** fino a 48 ore prima di una riapertura di Buffer
  documentata, con almeno due articoli pubblicati verificati e zero
  pubblicazioni X osservate nel riepilogo, oppure due articoli con prove
  esatte nel preflight. Una pausa scaduta non è un via libera.
- **Revisione prove sito → X:** quando il preflight opzionale ha al massimo
  24 ore, i registri risultano caricati, non è registrata una pausa e ci
  sono almeno due articoli pubblici esatti senza revisione applicabile.
  L'input di performance deve corroborare il divario; baseline, fonte non
  supportata e consegna dubbia non diventano proposte. Non vengono create
  bozze di post, approvazioni o modifiche ai registri.

I testi estranei non vengono copiati nel piano. Risultato vuoto significa
«nessuna proposta supportata dagli input», non assenza di problemi.
La deduplica tra esecuzioni è opzionale: passando un precedente artefatto
di massimo sette giorni con `--previous` il CLI omette gli ID già proposti.
Il workflow non scarica artefatti precedenti o effettua notifiche.
Non fornisce nemmeno il preflight opzionale: la regola per le singole revisioni
sito → X rimane inattiva nell'esecuzione programmata finché il preflight non
viene fornito esplicitamente.

## Prova locale

```bash
python -m unittest -q test_autodevelopment_planner_v1 test_publishing_health_launch_v1
python publishing_health_v1.py > /tmp/gta-publication-health.json
# Uscita 2 del report = attenzione; l'output rimane utilizzabile.
python autodevelopment_planner_v1.py \
  --health /tmp/gta-publication-health.json \
  --performance data/publishing-performance-v1.json \
  --slots .state/editorial-buffer-slots-v1.json
```

Per simulare da dischi, aggiungi `--as-of AWARE_ISO_TIMESTAMP` coerente con
i file, `--preflight /tmp/preflight.json` (quando disponibile) o
`--previous /tmp/previous-plan.json`. L'unico output del programma è stdout.

Il piano non esegue azioni. Per preparare automaticamente una PR serve
un esecutore separato e autorizzato per il repository e il tipo di intervento:
deve verificare di nuovo il piano, limitare i file al perimetro ammesso,
controllare i duplicati, lavorare su un ramo e lasciare merge e pubblicazione
a un'altra decisione. Non elevare i permessi di questo workflow per farlo.
