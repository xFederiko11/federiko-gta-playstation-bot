"""Reviewed original editorial diagrams, no game images or external assets.

The identical manifest and renderer live in both Bot X repositories. The
publisher independently regenerates the exact JPEG and checks its SHA-256.
"""
from functools import lru_cache
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re

MANIFEST=Path(__file__).with_name("infographic-review-v1.json")
BASE="https://xfederiko11.github.io/gta-6/"
LABEL="Infografica originale GTA VI Italia"
RENDERER="botx-diagram-v2"
SCHEMA="botx-original-infographics-v1"
FIELDS={"id","guide_id","path","headline","subtitle","rows","footer","copy",
        "reviewed_on","valid_through","basis"}
BASIS_FIELDS={"id","source_url","summary","steps","benefit","caution","extra_sources"}


def load(path=MANIFEST):
    data=json.loads(Path(path).read_text(encoding="utf-8"))
    if set(data)!={"schema","cards"} or data["schema"]!=SCHEMA or not isinstance(data["cards"],list) or len(data["cards"])>30:
        raise ValueError("Invalid infographic review manifest")
    cards={}
    ids=set()
    for c in data["cards"]:
        if not isinstance(c,dict) or set(c)!=FIELDS:
            raise ValueError("Invalid infographic fields")
        if (not re.fullmatch(r"[a-z0-9-]+",c["id"]) or c["id"] in ids
                or not re.fullmatch(r"[a-z0-9-]+",c["guide_id"])
                or c["path"]!="guide-e-tutorial/"+c["guide_id"]+"/"
                or c["path"] in cards or set(c["basis"])!=BASIS_FIELDS
                or c["basis"]["id"]!=c["guide_id"]
                or not c["basis"]["source_url"].startswith("https://www.powerpyx.com/gta-6-")
                or not isinstance(c["rows"],list) or len(c["rows"])!=3
                or any(not isinstance(row,list) or len(row)!=2 for row in c["rows"])):
            raise ValueError("Invalid or duplicate infographic")
        from datetime import date
        if not date.fromisoformat(c["reviewed_on"])<=date.fromisoformat(c["valid_through"]):
            raise ValueError("Invalid review window")
        strings=[c[k] for k in ("headline","subtitle","footer","copy")]+[x for row in c["rows"] for x in row]
        if any(not isinstance(x,str) or not x.strip() or len(x)>235 or any(y in x for y in ("http:","https:","<",">","\n","@")) for x in strings):
            raise ValueError("Invalid original copy")
        cards[c["path"]]=c
        ids.add(c["id"])
    return cards


def revision(c):
    content=json.dumps(c,ensure_ascii=False,sort_keys=True,separators=(",",":"))
    return hashlib.sha256((RENDERER+"\n"+content).encode("utf-8")).hexdigest()


def reviewed_guide(c,guides):
    """Any change to reviewed guide facts withdraws the infographic marker."""
    matches=[g for g in guides if g.get("id")==c["guide_id"]]
    return len(matches)==1 and {k:matches[0].get(k) for k in BASIS_FIELDS}==c["basis"]


def _font(size,bold=False):
    from PIL import ImageFont
    # Explicit, open DejaVu font from the runner; never silently substitute.
    family="DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/"+family,size)


def render(c):
    from PIL import Image,ImageDraw
    im=Image.new("RGB",(1200,630),"#101526")
    d=ImageDraw.Draw(im)
    for y in range(630):
        d.line((0,y,1200,y),fill=(15+y//45,19+y//60,35+y//26))
    d.rounded_rectangle((24,24,1176,606),radius=28,fill="#151b2d",outline="#36415e",width=2)
    d.rectangle((48,49,56,145),fill="#fa9ec5")
    def put(x,y,text,size,limit,bold=False,fill="#f6f7ff",minimum=22):
        for n in range(size,min(size,minimum)-1,-1):
            f=_font(n,bold)
            if d.textlength(text,font=f)<=limit:
                d.text((x,y),text,font=f,fill=fill)
                return
        raise ValueError("Infographic text does not fit: "+text)
    put(73,45,"GTA VI ITALIA  /  GUIDA RAPIDA",22,1040,True,"#fa9ec5")
    put(73,79,c["headline"],49,1060,True,minimum=35)
    put(73,140,c["subtitle"],27,1050,False,"#b8c5e1")
    for i,(label,detail) in enumerate(c["rows"]):
        y=193+i*103
        d.rounded_rectangle((48,y,1152,y+88),radius=14,fill="#202942")
        d.rounded_rectangle((64,y+12,351,y+76),radius=9,fill="#2c3c53")
        put(81,y+25,label,30,254,True,"#85e3d4",24)
        put(376,y+25,detail,32,755,False,"#f6f7ff",23)
    put(49,510,c["footer"],28,1100,True,"#ffc8a1",22)
    d.line((48,551,1152,551),fill="#3a4664",width=2)
    put(49,566,"SCHEMA ORIGINALE • NON GAMEPLAY",21,610,True,"#fa9ec5")
    put(698,566,"Fonte e dettagli nella guida",21,450,False,"#c0c9df")
    return im


def jpeg(c):
    out=BytesIO()
    render(c).save(out,"JPEG",quality=83,optimize=True,progressive=True,subsampling=0)
    return out.getvalue()


def jpeg_digest(c):
    return hashlib.sha256(jpeg(c)).hexdigest()
