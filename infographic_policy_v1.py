"""Separate, fail-closed gate for the owner's approved original diagrams.

No external image grants, no photo registry changes, no arbitrary feed copy.
Only exact reviewed text, article, renderer and independently reproduced JPEG.
"""
from datetime import datetime,date,timedelta,timezone
from pathlib import Path
import hashlib,json,os
import requests
import infographic_cards_v1 as inf
from editorial_seo_v135 import x_weight
from site_article_rotation_v1 import ArticleCover
from social_media_gate_v2 import cover_for
from game_photo_policy_v1 import probe_cover_digest

SOURCE="Infografiche GTA VI Italia"
MODE="approved_original_infographic"
START=date(2026,11,29)
STATE=Path(".state/editorial-autopilot-v137.json")
REPEAT_GAP=timedelta(days=7)
GAP=timedelta(hours=20)
PENDING={"reserved","attempted","accepted_pending","scheduled","uncertain","review"}
FIELDS=("key","url","source","title","text","media_url","media_mode",
        "infographic_id","infographic_revision","cover_sha256")


def stamp(value):
    try:
        d=datetime.fromisoformat(str(value).replace("Z","+00:00"))
        return d.astimezone(timezone.utc) if d.tzinfo else None
    except (ValueError,TypeError):
        return None


def in_review(c,now):
    if now.tzinfo is None:
        return False
    from quality_publish_policy_v1 import local
    day=local(now).date()
    return START<=day and date.fromisoformat(c["reviewed_on"])<=day<=date.fromisoformat(c["valid_through"])


def item_for(c):
    url=inf.BASE+c["path"]
    key=hashlib.sha256(("original-infographic-v1:"+c["id"]).encode()).hexdigest()[:24]
    copy=c["copy"]+"\n\n"+url+"\n#GTAVI"
    if x_weight(copy)>235:
        raise ValueError("Infographic copy exceeds attachment budget")
    return {"key":key,"sig":"","source":SOURCE,"title":c["headline"],
            "url":url,"text":copy,"thread":None,"media_url":cover_for(url),
            "media_mode":MODE,"infographic_id":c["id"],
            "infographic_revision":inf.revision(c),"cover_sha256":inf.jpeg_digest(c)}


class DiagramCover(ArticleCover):
    def __init__(self):
        super().__init__()
        self.meta={}
    def handle_starttag(self,tag,attrs):
        super().handle_starttag(tag,attrs)
        a=dict(attrs)
        if tag=="meta":
            for k in ("name","property"):
                name=a.get(k)
                if name in {"gta6:cover-kind","gta6:cover-sha256","gta6:infographic-id",
                            "gta6:infographic-revision","og:image:alt"}:
                    self.meta.setdefault(name,[]).append(a.get("content"))
    def matches(self,c,item):
        expected={"gta6:cover-kind":"original_illustration",
                  "gta6:cover-sha256":item["cover_sha256"],
                  "gta6:infographic-id":c["id"],
                  "gta6:infographic-revision":item["infographic_revision"],
                  "og:image:alt":inf.LABEL+": "+c["headline"]+". Non screenshot di gameplay."}
        return self.valid(item["url"]) and all(self.meta.get(k)==[v] for k,v in expected.items())


def live_matches(c,item,session=None):
    """Page and exact JPEG must agree with local reviewed source, not just its meta."""
    try:
        url=item["url"]
        if url!=inf.BASE+c["path"] or item["media_url"]!=cover_for(url):
            return False
        with (session or requests).get(url,timeout=(3,7),stream=True,allow_redirects=False,
                headers={"User-Agent":"GTA6Italia-OriginalDiagram/1.0","Cache-Control":"no-cache"}) as r:
            if r.status_code!=200 or r.url!=url:return False
            data=bytearray()
            for chunk in r.iter_content(16384):
                data.extend(chunk)
                if len(data)>1_500_000:return False
            parser=DiagramCover()
            parser.feed(data.decode("utf-8",errors="strict"))
            if not parser.matches(c,item):return False
        return probe_cover_digest(item["media_url"],item["cover_sha256"],session=session)
    except (requests.RequestException,OSError,ValueError,TypeError,KeyError):
        return False


def eligible(item,state,now):
    """One new card every 20h; a reviewed new angle on an old guide after 7 days.
    Never repeat an ID, byte digest, exact text, or pending same-page reservation.
    """
    from quality_publish_policy_v1 import is_evergreen
    entries=state.get("entries")
    if not isinstance(entries,dict) or item["key"] in entries:return False
    for row in entries.values():
        if not isinstance(row,dict):return False
        if (row.get("infographic_id")==item["infographic_id"]
                or row.get("cover_sha256")==item["cover_sha256"]
                or row.get("text")==item["text"]):return False
        if is_evergreen(item) and is_evergreen(row) and row.get("media_mode")==MODE:
            at=stamp(row.get("reserved_utc"))
            if not at or at>now or now-at<GAP or row.get("status") in PENDING:return False
        if row.get("url")==item["url"]:
            if row.get("status") in PENDING:return False
            at=stamp(row.get("completed_utc") or row.get("reserved_utc"))
            if not at or at>now or now-at<REPEAT_GAP:return False
    return True


def candidate(state,now):
    """At most two live probes. Called only within the existing director slot."""
    try:
        if now.tzinfo is None:return None
        from quality_publish_policy_v1 import local
        if local(now).date()<START:return None
        from patch_social_v1 import candidate as patch_candidate
        patch=patch_candidate(state,now)
        if patch:return patch
        tried=0
        for c in inf.load().values():
            if not in_review(c,now):continue
            item=item_for(c)
            if not eligible(item,state,now):continue
            if tried>=2:break
            tried+=1
            if live_matches(c,item):return item
        return None
    except (OSError,ValueError,TypeError,KeyError) as exc:
        print("INFOGRAPHIC_HOLD",type(exc).__name__)
        return None


def verify_entry(entry,now):
    try:
        if not isinstance(entry,dict) or entry.get("thread") is not None or entry.get("photo_kind"):
            return False
        from patch_social_v1 import ID,verify
        if entry.get('infographic_id')==ID:return verify(entry,now)
        for c in inf.load().values():
            if entry.get("infographic_id")!=c["id"] or not in_review(c,now):continue
            expected=item_for(c)
            if any(entry.get(k)!=expected[k] for k in FIELDS):return False
            return live_matches(c,expected)
        return False
    except (OSError,ValueError,TypeError,KeyError):
        return False


def message_allowed(message,*,now=None):
    """Final Buffer barrier: exact single image, exact current attempted journal.
    All other image posts must still pass photo_rights_v1.
    """
    try:
        if not isinstance(message,dict) or not isinstance(message.get("text"),str):
            return False
        assets=message.get("assets")
        if not isinstance(assets,list) or len(assets)!=1:return False
        asset=assets[0]
        if not isinstance(asset,dict) or set(asset)!={"image"} or not isinstance(asset["image"],dict) or set(asset["image"])!={"url"}:
            return False
        run=os.getenv("GITHUB_RUN_ID")
        if not run:return False
        state=json.loads(STATE.read_text(encoding="utf-8"))
        entries=state["entries"]
        mine=[r for r in entries.values() if isinstance(r,dict)
              and r.get("run_id")==run and r.get("status")=="attempted"]
        if len(mine)!=1:return False
        row=mine[0]
        if row.get("media_mode")!=MODE or row.get("text")!=message["text"] or row.get("media_url")!=asset["image"]["url"]:
            return False
        if entries.get(row.get("key"))!=row:return False
        return verify_entry(row,now or datetime.now(timezone.utc))
    except (OSError,ValueError,TypeError,KeyError):
        return False
