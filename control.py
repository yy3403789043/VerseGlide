from PIL import Image, ImageDraw, ImageFilter, ImageFont
from pathlib import Path
import os,struct
from functools import lru_cache
base=Path(os.environ['WINDIR'])/'Fonts'
@lru_cache(16)
def face(size,bold,cn):
 try:
  f=ImageFont.truetype(str(base/('NotoSansSC-VF.ttf' if cn else 'SegUIVar.ttf')),int(size*2))
  f.set_variation_by_axes([bold] if cn else [bold,28])
  return f
 except (OSError,ValueError):
  for name in (('msyh.ttc','simsun.ttc') if cn else ())+('segoeui.ttf','arial.ttf'):
   try:return ImageFont.truetype(str(base/name),int(size*2))
   except OSError:pass
  raise OSError('Windows fonts unavailable')
def panel(title,artist,album):
 im=Image.new('L',(2048,512))
 d=ImageDraw.Draw(im)
 def text(x,y,label,pt,weight=400,maxw=930,alpha=255):
  label=label.strip().replace('\n',' ')[:512]
  cn=any(ord(c)>0x2fff for c in label)
  F=face(pt,weight,cn)
  if F.getlength(label)>2*maxw:F=face(max(19,int(pt*2*maxw/F.getlength(label))),weight,cn)
  if F.getlength(label)>2*maxw:
   lo,hi=0,len(label)
   while hi-lo>1:
    mid=(lo+hi)//2
    if F.getlength(label[:mid]+'…')<=2*maxw:lo=mid
    else:hi=mid
   label=label[:lo]+'…'
  d.text((x*2,y*2),label,fill=alpha,font=F,anchor='mm')
 text(512,34,title,32,372)
 text(512,80,artist+(' — '+album if album else ''),31,440,alpha=168)
 for i,ch in enumerate('0123456789:-'):
  text(24+i*48,153,ch,27,415)
 draw_secondary(im)
 return Image.merge('LA',(im,im.filter(ImageFilter.GaussianBlur(5)))).tobytes()

def draw_secondary(im):
 for i,tile in secondary_tiles():im.paste(tile,(i*128,380))

@lru_cache(1)
def secondary_tiles():
 tiles=[]
 # Transport symbols are analytic GPU paths. Use supersampling for the
 # smaller static controls, with rounded terminals on every open stroke.
 import math
 for i in (0,1,2,7,8):
  tile=Image.new('L',(512,512))
  d=ImageDraw.Draw(tile)
  def p(x,y):return (round(255.5+x*8),round(255.5+y*8))
  def dot(x,y,r,color=255):d.ellipse((*p(x-r,y-r),*p(x+r,y+r)),fill=color)
  def stroke(points,width=2.65):
   d.line([p(x,y) for x,y in points],fill=255,width=round(width*8),joint='curve')
   for x,y in points:dot(x,y,width/2)
  if i in (0,1):
   stroke([(-15,-4),(-10,-4),(-4.6,-9.2),(-3.5,-9),(-3.5,9),(-4.6,9.2),(-10,4),(-15,4),(-15,-4)])
   if i==0:
    for radius,height in [(6.1,4.1),(11.2,7.25),(16.25,10.15)]:
     a=math.asin(height/radius)
     stroke([(radius*math.cos(j*a/15)-1,radius*math.sin(j*a/15)) for j in range(-15,16)],2.6)
   else:
    stroke([(4,-4.7),(13.4,4.7)]);stroke([(4,4.7),(13.4,-4.7)])
  if i==2:
   for dx in (-7.2,0,7.2):dot(dx,0,2.06)
  if i in (7,8):
   d.rounded_rectangle((*p(-12.8,-11.3),*p(12.8,7.2)),radius=44,outline=255,width=22)
   d.rectangle((*p(-7.1,4.1),*p(-1.4,8)),fill=0)
   stroke([(-6.9,5.8),(-6.9,11.85),(-.65,5.85)],2.72)
   for dx in (-3.25,3.25):
    dot(dx,-3.3,2.52)
    stroke([(dx+1.55,-3.25),(dx+1.25,-1),(dx+.36,.38),(dx-1,1.35)],1.75)
   if i==8:
    d.line([p(-14,-16),p(16,14)],fill=0,width=45)
    stroke([(-15,-14),(15,16)],2.65)
  tiles.append((i,tile.resize((128,128),Image.Resampling.LANCZOS)))
 return tuple(tiles)
