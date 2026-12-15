from PIL import Image,ImageDraw,ImageFont,ImageChops
from pathlib import Path
w,h=1200,630
base=Image.new("RGB",(w,h))
pct=base.load()
for y in range(h):
 for x in range(w):
  t=max(0,1-((x-1025)/850)**2-((y-280)/530)**2)
  u=max(0,1-((x-800)/850)**2-((y-610)/485)**2)
  pct[x,y]=(round(12+35*t+11*u),round(15+9*t+8*u),round(29+29*t+13*u))
d=ImageDraw.Draw(base)
# Thin datalines and angular frame, outside the legibility area.
for x in range(650,1200,46):
 d.line((x,40,x,590),fill=(43,42,66),width=1)
for y in range(52,600,46):
 d.line((655,y,1160,y),fill=(43,42,66),width=1)
for n in range(10):
 x=860+n*22
 d.line((x,509,x+101,408),fill=(52+n,45,73+n),width=2)
d.rounded_rectangle((36,35,1163,595),radius=26,outline=(91,66,100),width=2)
d.rounded_rectangle((54,51,1145,579),radius=19,outline=(48,47,68),width=1)
d.rounded_rectangle((81,79,378,126),radius=23,fill=(32,26,47),outline=(111,76,108),width=1)
F=Path("/usr/share/fonts/truetype/dejavu")
def f(name,size):return ImageFont.truetype(str(F/name),size)
mono="DejaVuSansMono-Bold.ttf";bold="DejaVuSansCondensed-Bold.ttf"
def tracking(pos,s,font,fill,gap=2):
 x,y=pos
 for ch in s:
  d.text((x,y),ch,font=font,fill=fill,anchor="lt")
  x+=d.textlength(ch,font=font)+gap
d.ellipse((101,99,110,108),fill=(92,237,226))
tracking((123,94),"GTA VI ITALIA",f(mono,22),(242,230,248),2.6)
# Original typographic game mark, not a tracing of an official mark.
mask=Image.new("L",(w,h));md=ImageDraw.Draw(mask)
md.text((75,163),"GTA 6",font=f(bold,147),fill=255,anchor="lt")
gradation=Image.new("RGB",(w,h));gg=ImageDraw.Draw(gradation)
for y in range(h):
 a=max(0,min(1,(y-165)/120))
 gg.line((0,y,w,y),fill=(255,round(244-75*a),round(249-34*a)),width=1)
base.paste(gradation,(0,0),mask)
d=ImageDraw.Draw(base)
d.text((79,328),"GAME UPDATE",font=f(bold,92),fill=(247,244,251),anchor="lt")
d.rounded_rectangle((84,455,347,461),radius=3,fill=(255,155,202))
d.rounded_rectangle((84,455,140,461),radius=3,fill=(85,239,225))
tracking((85,495),"NOTIZIE E NOTE PATCH",f(mono,21),(191,194,214),2)
# High-contrast non-logo download motif on the right.
d.rounded_rectangle((842,164,1086,430),radius=35,fill=(28,27,46),outline=(134,75,126),width=2)
d.rounded_rectangle((862,184,1066,410),radius=25,outline=(61,52,79),width=2)
d.line((964,231,964,322),fill=(108,245,233),width=15)
d.line((929,291,964,326,999,291),fill=(108,245,233),width=15,joint="curve")
d.line((906,342,906,370,1022,370,1022,342),fill=(255,166,209),width=10,joint="curve")
tracking((919,469),"PATCH",f(mono,21),(228,197,225),3.7)
out=Path(__file__).with_name("GTA-6-Game-Update.jpg")
base.save(out,quality=94,optimize=True,progressive=True,subsampling=0)
assert Image.open(out).size==(1200,630)
print(out)
