"""No-cost publication report. X impressions/followers are NEVER invented."""
from __future__ import annotations
from collections import Counter
from datetime import date, datetime, timedelta, timezone
import csv
import json
import re
from pathlib import Path
from zoneinfo import ZoneInfo

from editorial_director_v142 import read_reservations

MANUAL=Path("metrics-manual-v142.csv")
OUTPUT=Path("_site/metrics.json")
ROME=ZoneInfo("Europe/Rome")
POST_FIELDS=("impressions","likes","reposts","replies","link_clicks")
ENGAGEMENT_FORMULA="100 * (likes + replies + reposts) / impressions"


def engagement(values):
    """A partial numerator or absent/zero impressions cannot yield a rate."""
    required=("impressions","likes","reposts","replies")
    if any(values.get(k) is None for k in required) or values["impressions"]<=0:
        return None
    return round(100*sum(values[k] for k in required[1:])/values["impressions"],4)


def seven_day_metrics(actual, reservations, now):
    """Seven Rome calendar dates, including the explicitly partial current day.

    Manual CSV rows are post observations, not a complete account export.
    Missing dates/cells remain null; neither reservations nor screenshot
    follower counts can supply reach, followers, sessions or website clicks.
    """
    end=now.astimezone(ROME).date()
    start=end-timedelta(days=6)
    daily=[]
    for offset in range(7):
        day=start+timedelta(days=offset)
        posts=[p for p in actual if p["date"]==day.isoformat()]
        ledger=Counter(r["status"] for r in reservations
                       if r["at"]<=now and r["at"].astimezone(ROME).date()==day)
        values={k:sum(p[k] for p in posts)
                if posts and all(p.get(k) is not None for p in posts) else None
                for k in POST_FIELDS}
        daily.append({"date":day.isoformat(),"partial_day":day==end,
                      "observed_post_rows":len(posts),
                      "reservations_by_status":dict(ledger),
                      **values,"engagement_rate_percent":engagement(values),
                      "followers":None,"net_followers":None,
                      "profile_visits":None,"website_sessions":None,"website_clicks":None})
    totals={k:sum(d[k] for d in daily) if all(d[k] is not None for d in daily) else None
            for k in POST_FIELDS}
    best=sorted((p for p in actual if start.isoformat()<=p["date"]<=end.isoformat()
                 and engagement(p) is not None),key=engagement,reverse=True)[:3]
    return {"timezone":"Europe/Rome","start":start.isoformat(),"end":end.isoformat(),
            "coverage":"observed_post_rows_only_not_account_totals",
            "engagement_formula":ENGAGEMENT_FORMULA,"daily":daily,
            "rolling_7_days":{**totals,"engagement_rate_percent":engagement(totals),
                              "followers":None,"net_followers":None,"profile_visits":None,
                              "website_sessions":None,"website_clicks":None},
            "best_observed_posts_by_engagement_rate":[{**p,"engagement_rate_percent":engagement(p)} for p in best]}


def seven_day_markdown(window):
    def show(value):return "non disponibile" if value is None else str(value)
    lines=["## Metriche giornaliere e finestra mobile di 7 giorni","",
           f"Periodo {window['start']}–{window['end']}, Europe/Rome; giornata corrente parziale.",
           "Fonte: sole righe per post del CSV manuale X, raggruppate per la data dichiarata. Un solo rilevamento per post; non sommare snapshot cumulativi dello stesso post. Non sono totali dell'account né incrementi giornalieri di interazioni; date o celle mancanti restano non disponibili.","",
           "| Data | Impressioni osservate | Like | Risposte | Repost | Clic link | Coinvolgimento % |",
           "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for row in window["daily"]:
        lines.append("| "+" | ".join([row["date"]]+[show(row[k]) for k in
            ("impressions","likes","replies","reposts","link_clicks","engagement_rate_percent")])+" |")
    totals=window["rolling_7_days"]
    lines.extend(["| 7 giorni (campione completo richiesto) | "+" | ".join(show(totals[k]) for k in
        ("impressions","likes","replies","reposts","link_clicks","engagement_rate_percent"))+" |","",
        "Formula: `"+window["engagement_formula"]+"`; calcolata solo con tutti i termini disponibili e impressioni > 0.",
        "Follower, variazione netta, visite profilo, sessioni e clic verso il sito: **non disponibili** senza un report effettivo con periodo e fonte. I nuovi follower attribuiti a un post non sono la variazione netta dell'account.",
        "Prenotazioni e stati Buffer sono separati dai dati di coinvolgimento; non provano visibilità online.",""])
    best=window["best_observed_posts_by_engagement_rate"]
    if best:
        lines.append("Contenuti migliori nel solo campione, per tasso di coinvolgimento:")
        lines.extend(f"- [{p['date']}]({p['post_url']}): {p['engagement_rate_percent']}%." for p in best)
    else:
        lines.append("Contenuti migliori: **non disponibili**, mancano misure confrontabili.")
    lines.extend(["","Prossima azione concreta: acquisire un export aggregato autentico di X/Buffer e Umami per il periodo indicato, senza nuovi abbonamenti; inserire solo conteggi effettivi, lasciando vuote le celle non disponibili.",""])
    return "\n".join(lines)

def report(ledger_path=Path(".state"), manual_path=MANUAL, *, now=None):
    now=now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("Timezone-aware timestamp required")
    rows=read_reservations(ledger_path)
    by_source=Counter()
    by_day=Counter()
    by_status=Counter()
    for r in rows:
        by_source[r["workflow"]]+=1
        by_day[r["at"].date().isoformat()]+=1
        by_status[r["status"]]+=1
    # These data exist only when the user exports/views them in X analytics.
    actual=[]
    if manual_path.exists():
        with manual_path.open(newline="",encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if not re.fullmatch(r"https://x\.com/[A-Za-z0-9_]{1,15}/status/[0-9]{1,25}",row.get("post_url") or ""):
                    continue
                clean={"post_url":row["post_url"],"date":row.get("date","")}
                for field in (*POST_FIELDS,"profile_visits","new_followers"):
                    raw=(row.get(field) or "").strip()
                    if raw and (not raw.isdigit() or int(raw)<0):
                        raise ValueError("Invalid manually entered metric "+field)
                    clean[field]=int(raw) if raw else None
                date.fromisoformat(clean["date"])
                if any(p["post_url"]==clean["post_url"] for p in actual):
                    raise ValueError("Duplicate manual post observation (cumulative snapshots cannot be summed)")
                actual.append(clean)
    return {
        "schema":"gta-growth-v142",
        "generated_at":now.astimezone(timezone.utc).isoformat(),
        "source":"GitHub public Buffer delivery ledgers + optional manual X data",
        "delivery_reservations":len(rows),
        "by_ledger":dict(by_source),
        "by_day":dict(by_day),
        "by_status":dict(by_status),
        "actual_x_metrics_available":any(any(p.get(k) is not None for k in POST_FIELDS) for p in actual),
        "x_metrics":actual,
        "seven_day_metrics":seven_day_metrics(actual,rows,now),
        "warning":"Buffer sent is NOT X reach. Empty/null metrics indicate unavailable X analytics, not zero."
    }

def main():
    summary=report()
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    OUTPUT.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("GROWTH_REPORT",json.dumps({k:v for k,v in summary.items() if k!="x_metrics"},ensure_ascii=False))
if __name__=="__main__":
    main()
