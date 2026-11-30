"""GTA VI organic X growth planner: GitHub-native, no social mutations.

Generates a human-reviewed seven-day rotating mix of original Italian posts
using only existing site pages. Never invents engagement metrics or contacts
users on X. Buffer quick-tips recovery gate is completely separate.
"""
from __future__ import annotations

import argparse
import json
from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
import re

from editorial_autopilot_v137 import weight_x
from growth_metrics_v142 import report as growth_report, seven_day_markdown
from editorial_director_v142 import read_reservations, current_limits
from x_community_review_v1 import plan as conversation_plan, markdown as conversation_markdown
from growth_social_desk_v2 import render_file as render_social_desk
from growth_funnel_v1 import markdown as verified_own_conversations

PUBLIC = "https://xfederiko11.github.io/gta-6/"
START_DATE = date(2026, 11, 19)
ISSUE_TITLE = "GTA VI - Crescita organica X"
SCHEMA = "gta6-organic-x-plan-v1"
MAX_X_WEIGHT = 280
PROFILE_STATE = Path("data/x-profile-status-v1.json")
PROFILE_SCHEMA = "gta6-x-profile-status-v1"


def load_profile_status(path=PROFILE_STATE):
    """Manual screenshot snapshot, never a live X API read or proof of verification."""
    data=json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema")!=PROFILE_SCHEMA or data.get("evidence")!="user_provided_screenshots_not_live_x_api":
        raise ValueError("Unknown or unproven X profile state")
    for key in ("website_link_visible","pinned_welcome_post_visible","authenticity_prompt_visible"):
        if type(data.get(key)) is not bool:
            raise ValueError("Invalid screenshot observation: "+key)
    if data.get("authenticity_verified") is not None:
        raise ValueError("Manual popup screenshot cannot prove live X authenticity verification")
    if data.get("followers_live") is not None:
        raise ValueError("Static screenshot is not live follower analytics")
    if data.get("preview_card_status") not in ("uncertain_grey_placeholder","unknown","checked_ok"):
        raise ValueError("Unknown social preview state")
    return data



PINNED = (
    "🎮 GTA VI / GTA 6 ITALIA | PS5 & PS5 Pro\n\n"
    "🏆 Trofei e platino con checklist\n"
    "⚡ Guide rapide in italiano\n"
    "📺 HDR OLED per codice TV\n"
    "🔎 Notizie con fonti e verifica\n\n"
    "Niente rumor spacciati per fatti.\n"
    "👇 " + PUBLIC + "\n\n#GTAVI #PS5"
)
BIO = (
    "🎮 GTA VI in italiano | Fan indipendente\n"
    "🎮 PS5 & PS5 Pro | 🏆 Trofei e guide\n"
    "📺 HDR OLED per modello\n"
    "🔎 Fonti, rumor etichettati. Non affiliato"
)

DRAFTS = (
    {
        "id": "cecchino-checklist", "format": "Soluzione rapida + risorsa",
        "text": (
            "🎯 GTA VI | Trofeo Cecchino (PS5)\n\n"
            "Le medaglie Oro dei poligoni non sono le medaglie delle missioni storia. "
            "La checklist ti aiuta a segnare le prove una per una.\n\n"
            "🔗 " + PUBLIC + "trofei/trofeo-17-cecchino/\n\n#GTAVI #Platino"
        ),
        "url": PUBLIC + "trofei/trofeo-17-cecchino/",
    },
    {
        "id": "hdr-tre-valori", "format": "Passaggi brevi + fonte",
        "text": (
            "📺 GTA VI su OLED (PS5)\n\n"
            "Options → Impostazioni → Schermo → Calibrazione HDR.\n"
            "Controlla Max Brightness, Black Levels e Paper White. "
            "Non copiare i numeri di un pannello differente.\n\n"
            "🔗 " + PUBLIC + "hdr-oled/\n\n#GTAVI #OLED"
        ),
        "url": PUBLIC + "hdr-oled/",
    },
    {
        "id": "trophy-safety", "format": "Consiglio originale (senza link)",
        "text": (
            "🏆 Glitch in GTA VI? Prima di usarlo per il platino, verifica:\n\n"
            "1️⃣ La patch PS5 effettiva\n"
            "2️⃣ L'effetto sui trofei\n"
            "3️⃣ Il rischio per i salvataggi\n\n"
            "Un video con scritto «working» non è una prova aggiornata.\n\n#GTAVI #PS5"
        ), "url": None,
    },
    {
        "id": "oled-model-search", "format": "Trucco di navigazione",
        "text": (
            "📺 Hai una LG, Samsung, Sony o Philips OLED?\n\n"
            "Per GTA VI cerca il codice completo della TV, non solo la marca: "
            "le impostazioni HDR variano tra famiglie e diagonali.\n\n"
            "🔎 " + PUBLIC + "hdr-oled/\n\n#GTAVI #PS5Pro"
        ),
        "url": PUBLIC + "hdr-oled/",
    },
    {
        "id": "community-question", "format": "Conversazione autentica (manuale)",
        "text": (
            "🎮 GTA VI | PS5 e PS5 Pro\n\n"
            "Quale guida ti sarebbe utile adesso: trofei, veicoli, missioni "
            "oppure calibrazione HDR?\n\n"
            "Sto organizzando i tutorial per andare subito al punto, "
            "senza passaggi inutili. Mi interessa capire le priorità reali.\n\n#GTAVI"
        ), "url": None,
    },
    {
        "id": "scoperte-etichettate", "format": "Trasparenza e fiducia",
        "text": (
            "🔎 GTA VI | Scoperta ≠ conferma.\n\n"
            "Distinguiamo guide specialistiche, community, rumor e datamining. "
            "Fonti e date sono visibili: trofei e glitch richiedono prove separate.\n\n"
            "📖 " + PUBLIC + "scoperte/\n\n#GTAVI"
        ), "url": PUBLIC + "scoperte/",
    },
    {
        "id": "platino-roadmap", "format": "Valore della guida + risorsa",
        "text": (
            "🏆 GTA VI | Puntiamo al platino su PS5.\n\n"
            "Raccolgo requisiti, attività, checklist e avvisi sulle scelte "
            "da non perdere. Le guide restano collegate alle fonti originali.\n\n"
            "🔗 " + PUBLIC + "trofei/\n\n#GTAVI #Platino"
        ), "url": PUBLIC + "trofei/",
    },
)


def validate_drafts() -> None:
    seen = set()
    for draft in DRAFTS:
        ident = draft["id"]
        if not re.fullmatch(r"[a-z0-9-]{4,60}", ident) or ident in seen:
            raise ValueError("Invalid or duplicated draft ID")
        seen.add(ident)
        text = draft["text"]
        if not 40 <= weight_x(text) <= MAX_X_WEIGHT:
            raise ValueError("X length limit exceeded: " + ident)
        links = re.findall(r"https://[^\s]+", text)
        for link in links:
            p = urlsplit(link)
            if p.scheme != "https" or p.hostname != "xfederiko11.github.io" or not p.path.startswith("/gta-6/"):
                raise ValueError("Unexpected link host")
        if links != ([draft["url"]] if draft["url"] else []):
            raise ValueError("Draft URL does not match its source")
    if weight_x(PINNED) > MAX_X_WEIGHT or weight_x(BIO) > 160:
        raise ValueError("Profile setup exceeds character budget")


def cadence_snapshot(now: datetime, ledger_root=Path(".state")) -> dict:
    """Assess ledger reservations only; no X reach, follower data or live API."""
    if now.tzinfo is None:
        raise ValueError("Timezone-aware clock required")
    start=now.astimezone(timezone.utc)-timedelta(hours=24)
    rows=read_reservations(ledger_root)
    delivery=[r for r in rows
              if r["status"] in ("sent","accepted")
              and start <= r["at"] <= now.astimezone(timezone.utc)]
    by_workflow={}
    for r in delivery:
        by_workflow[r["workflow"]]=by_workflow.get(r["workflow"],0)+1
    return {
        "window_hours":24,
        "sent_or_accepted_ledger_entries":len(delivery),
        "by_workflow":by_workflow,
        "review_high_volume":len(delivery)>=8,
        "not_x_reach_or_guaranteed_post_visibility":True,
    }


def make_plan(*, now: datetime | None = None, ledger_root=Path(".state"),
              manual_path=Path("metrics-manual-v142.csv"), profile_path=PROFILE_STATE) -> dict:
    validate_drafts()
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("Timezone-aware timestamp required")
    day = max(0, (now.astimezone(timezone.utc).date() - START_DATE).days)
    upcoming = [dict(DRAFTS[(day+i) % len(DRAFTS)]) for i in range(3)]
    metrics = growth_report(ledger_path=ledger_root, manual_path=manual_path,now=now)
    profile = load_profile_status(profile_path)
    pace = cadence_snapshot(now, ledger_root)
    limit, gap = current_limits(now)
    # A busy new account should not be prompted to add even more original
    # posts; discovery searches remain available for selective human reading.
    if pace["review_high_volume"]:
        upcoming=[]
    community = conversation_plan(now)
    return {
        "schema": SCHEMA,
        "generated_utc": now.astimezone(timezone.utc).isoformat(),
        "mode": "manual_review_only_no_buffer_no_x_api",
        "account": "@xFederiko11",
        "pinned_draft": PINNED,
        "bio_suggestion": BIO,
        "profile_website": PUBLIC,
        "profile_snapshot": profile,
        "cadence": pace,
        "publishing_policy": {"max_rolling_24h":limit,"minimum_gap_minutes":int(gap.total_seconds()/60)},
        "community_queue": community,
        "drafts": upcoming,
        "delivery_reservations": metrics["delivery_reservations"],
        "delivery_status": metrics["by_status"],
        "actual_x_metrics_available": metrics["actual_x_metrics_available"],
        "x_metrics_count": len(metrics["x_metrics"]),
        "seven_day_metrics":metrics["seven_day_metrics"],
        "warning": "Buffer sent is not impressions or followers. Never infer growth.",
    }


def markdown(plan: dict, *, radar_report: Path | str | None = None) -> str:
    if plan.get("schema") != SCHEMA:
        raise ValueError("Unexpected organic growth plan schema")
    fence = "~" * 3
    lines = [
        "<!-- gta6-organic-growth-v1 -->",
        "# GTA VI - Crescita organica di @xFederiko11", "",
        "**Questa issue non invia post, commenti, menzioni, follow o like.**",
        "Follower e impression non vengono letti direttamente da X.", "",
        "## Profilo: stato osservato dagli screenshot", "",
        "Stato da screenshot del **"+plan["profile_snapshot"]["observed_date"]+"**, non un controllo live di X. "
        "Non mostra follower aggiornati, impression o un risultato di autenticità.",
        "- [x] Sito web visibile nel profilo." if plan["profile_snapshot"]["website_link_visible"]
        else "- [ ] Verificare manualmente il collegamento al sito web.",
        "- [x] Post di presentazione fissato in alto." if plan["profile_snapshot"]["pinned_welcome_post_visible"]
        else "- [ ] Pubblicare e fissare un post di presentazione originale.",
        "- [x] Bio GTA VI/soldi/auto/mappe/platino aggiornata nello screenshot del 20/11." if plan["profile_snapshot"].get("bio_updated_visible")
        else "- [ ] Verificare che la bio spieghi cosa riceve chi segue il canale.",
        "- [ ] Esaminare personalmente l'avviso «Sblocca di più su X» nell'app ufficiale; "
        "non significa automaticamente shadowban, né prova che X abbia richiesto "
        "una verifica biometrica. Se una verifica autentica appare, seguirne solo il percorso ufficiale."
        if plan["profile_snapshot"]["authenticity_prompt_visible"] else
        "- [ ] Verificare se il profilo ha limitazioni effettive nella ricerca o nei suggerimenti.",
        "- [x] Il nuovo post fissato usa testo nativo. La vecchia anteprima grigia "
        "non richiede ulteriori interventi sul profilo.",
        "- [ ] Seguire e commentare manualmente soltanto account GTA e PlayStation di vero interesse.",
        "", "### Bio alternativa (archivio, non sostituire quella già aggiornata)", fence+"text", plan["bio_suggestion"], fence,
        "Sito web: " + plan["profile_website"], "",
        "### Post da fissare - archivio (già visibile nel profilo)" if plan["profile_snapshot"]["pinned_welcome_post_visible"]
        else "### Post da fissare - non pubblicato", fence+"text",
        plan["pinned_draft"], fence, "",
        "## Tre bozze da verificare prima di pubblicare", "",
        "Non sono nella coda Buffer. Mai copiarle tutte in blocco; "
        "verificare i fatti, aggiornare il contesto e variarne la forma.", "",
    ]
    # Put the five-minute review queue immediately below the Issue heading.
    # On a phone the reader should not scroll through archived profile copies.
    if radar_report is not None:
        now=datetime.fromisoformat(plan["generated_utc"])
        social_lines=render_social_desk(radar_report,now).rstrip().splitlines()
        lines[6:6]=social_lines+[""]+verified_own_conversations().rstrip().splitlines()+[""]
    if not plan["drafts"]:
        lines.extend([
            "**Bozze promozionali sospese nella coda di crescita**: volume recente "
            "elevato. Non aggiungere altri post soltanto per aumentare la visibilità; "
            "concentrati su lettura e risposte autentiche se realmente utili.", "",
        ])
    for d in plan["drafts"]:
        lines.extend([
            "### " + escape(d["format"]) + " - " + d["id"],
            fence+"text", d["text"], fence,
            "Caratteri stimati X: " + str(weight_x(d["text"])) + "/280. "
            "**Stato: revisione e pubblicazione manuale**.", "",
        ])
    lines.extend(conversation_markdown(plan["community_queue"]).rstrip().splitlines())
    lines.append("")
    states = plan["delivery_status"]
    status_line = (", ".join(escape(k)+": "+str(v)
                             for k,v in sorted(states.items())) if states else "non disponibili")
    actual = ("disponibili per "+str(plan["x_metrics_count"])+" post"
              if plan["actual_x_metrics_available"] else "non disponibili")
    lines.extend([
        "## Monitor di prudenza: cadenza del bot nelle ultime 24 ore", "",
        "- Righe ledger `sent` o `accepted` nelle ultime 24 ore: " +
        str(plan["cadence"]["sent_or_accepted_ledger_entries"]) +
        ". Sono stati delle prenotazioni/pubblicazioni Buffer, **non impression X**.",
        "- Workflow coinvolti: " +
        (", ".join(k+": "+str(v) for k,v in sorted(
            plan["cadence"]["by_workflow"].items())) or "nessuno") + ".",
        ("- ⚠️ **Volume elevato da riesaminare manualmente.** "
         "Su un account nuovo evitare di aumentare la frequenza; "
         "questo dato non prova shadowban o violazioni della piattaforma."
         if plan["cadence"]["review_high_volume"] else
         "- Nessuna soglia di attenzione superata dal ledger osservato. "
         "Non significa che X consideri l'account verificato."),
        "Il monitor delle **notizie** continua anche quando gli invii sono trattenuti. "
        "Il coordinatore automatico limita le **prenotazioni pubblicabili** "
        "a "+str(plan["publishing_policy"]["max_rolling_24h"])+" nelle 24 ore mobili, con almeno "
        +str(plan["publishing_policy"]["minimum_gap_minutes"])+
        " minuti di intervallo complessivo. Il boost del lancio termina il 30/11/2026 "
        "(successivamente 6 operazioni / 24h e almeno 120 minuti). "
        "Soglie volontarie, NON limiti ufficiali di X; "
        "un thread può contenere più di un tweet. Non garantiscono immunità da restrizioni. "
        "Il controllo non elimina post, non riscrive ledger e non ferma la ricerca delle notizie.", "",
        "## Numeri effettivi, non impression inventate", "",
        "- Prenotazioni dei workflow nei ledger: " + str(plan["delivery_reservations"]) +
        " (non equivalgono a post letti su X).",
        "- Esiti ledger: " + status_line + ".",
        "- Metriche X compilate manualmente: " + actual + ".",
        "- Se il file X è vuoto, i nuovi follower sono **non disponibili**, "
        "non automaticamente zero.", "",
        "Metriche da confrontare, quando disponibili: impression, visite al profilo, "
        "nuovi follower, risposte pertinenti e clic sul sito. "
        "Misurare almeno una settimana prima di cambiare formato.", "",
        "## Piano iniziale: guadagnare attenzione prima dei follower", "",
        "Il proprietario ha segnalato zero follower il 21/11/2026; questo è",
        " un resoconto del proprietario, **non una lettura automatica X**.",
        " Non dedurre che X stia limitando l'account.", "",
        "1. **Prima la consegna:** controlla [stato Buffer #50](https://github.com/xFederiko11/federiko-gta-playstation-bot/issues/50).",
        " Se la coda è in pausa o il workflow fallisce, non aumentare le bozze: correggere",
        " l'errore e verificare una pubblicazione reale sul profilo.", "",
        "2. **Un contenuto di valore, non un titolo:** pubblica tramite lo stesso slot",
        " editoriale una guida PS5 con passaggio breve e copertina unica,",
        " preferibilmente carte/riviste legate ai capitoli o un salvataggio utile.",
        " Il thread di risposta contiene la fonte; non ripetere visual generici.", "",
        "3. **Un'interazione concreta:** scegli un solo post X recente",
        " dalla coda verificata sopra. Se la coda è vuota, usa la ricerca X,",
        " leggi davvero il messaggio e rispondi soltanto se puoi risolvere una domanda.",
        " Non incollare link promozionali non richiesti o risposte preconfezionate fuori contesto.", "",
        "4. **Misura correttamente:** il sito conta gli intenti di apertura profilo e",
        " pulsante Segui con Umami, **non** follower acquisiti. Per seguaci effettivi",
        " serve leggere la metrica nel profilo X. Controlla su una finestra settimanale",
        " impression reali, visite profilo, follower netti e clic qualificati.",
        " Se nessun contenuto raggiunge persone, studia linguaggio, tema, orari",
        " e partecipazione alle discussioni prima di pubblicare di più.", "",
        "## Priorità iniziali finché l'account è nuovo", "",
        "- Non aumentare le automazioni solo perché lo screenshot mostra 0 follower; "
        "il numero è un'osservazione storica, non una metrica live.",
        "- Preferire contenuti unici, originali e verificati: una risposta breve e utile può "
        "generare più fiducia di una sequenza di titoli di video.",
        "- Non aprire ticket né usare servizi di sblocco a pagamento sulla base del solo popup.",
        "- Niente follow/unfollow, like o risposte automatiche. "
        "L'account deve restare riconoscibilmente gestito da una persona.", "",
        "## Routine manuale senza spam", "",
        "1. Leggere un post recente rilevante su GTA VI/PS5. "
        "Rispondere solo quando si ha un dettaglio utile sul caso reale.",
        "2. Rispondere a chi commenta il proprio account, "
        "correggendo gli errori con fonti verificabili.",
        "3. Alternare consigli rapidi, notizie confermate e conversazioni sincere. "
        "Non imporsi una quota di risposte o follower.",
        "4. Inserire solo dati effettivi letti da X in metrics-manual-v142.csv.", "",
        "## Limiti non negoziabili", "",
        "- No follower acquistati, scambi di engagement, follow/unfollow massivo, "
        "risposte automatizzate non richieste, like automatici o commenti seriali.",
        "- Quick Tips Buffer restano sospesi fino alla riconferma; "
        "questo workflow non modifica alcuna variabile.",
        "- Rumor, community e video non sono comunicati Rockstar. "
        "Un titolo non prova la sicurezza dei trofei.",
        "- Nessuna chiamata API a X o Buffer, nessuna modifica ai ledger.", "",
        "Regole: https://help.x.com/en/rules-and-policies/x-automation "
        "e https://help.x.com/en/rules-and-policies/authenticity", "",
        "_Questa coda propone attività di qualità ma non garantisce follower._"
    ])
    lines.extend(["",seven_day_markdown(plan["seven_day_metrics"])])
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--radar-report", type=Path, default=Path(".runtime/verified-social-radar-issue.md"))
    args = parser.parse_args()
    plan = make_plan()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(markdown(plan,radar_report=args.radar_report), encoding="utf-8")
    print("ORGANIC_GROWTH", len(plan["drafts"]),
          "manual_only=true x_metrics_available="+str(plan["actual_x_metrics_available"]))


if __name__ == "__main__":
    main()
