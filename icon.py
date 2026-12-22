"""Generate the app's original, resolution-specific Windows icon resource."""
import math,io,struct
from PIL import Image,ImageDraw
def icon(px):
 n=max(192,px*3)
 small=px<=24
 im=Image.new('RGBA',(n,n))
 data=im.load()
 for y in range(n):
  v=(y+.5)/n
  for x in range(n):
   u=(x+.5)/n
   if abs(2*u-1)**4+abs(2*v-1)**4>.934:continue
   t=.32*u+.68*v
   glow=math.exp(-6*((u-.14)**2+(v-.06)**2))
   rim=math.pow(abs(2*u-1)**4+abs(2*v-1)**4,14)
   data[x,y]=(int(255-66*t**3),int(25+110*glow+34*rim),int(55+120*t+30*glow+26*rim),255)
 d=ImageDraw.Draw(im)
 def bar(x,y,w,h,opacity=255):
  d.rounded_rectangle(tuple(round(z*n) for z in (x,y,x+w,y+h)),round(min(w,h)*.5*n),(255,255,255,opacity))
 # Rising voice, two lyric lines. Optical weights for the taskbar.
 k=.079 if small else .066
 for x,h in zip((.23,.365,.5,.635,.77),(.144,.29,.414,.235,.128)):
  bar(x-k/2,.393-h/2,k,h)
 if small:bar(.194,.682,.61,.085)
 else:
  bar(.2,.67,.60,.057)
  bar(.2,.785,.386,.051)
 buf=io.BytesIO()
 im.resize((px,px),Image.Resampling.LANCZOS).save(buf,'PNG',optimize=True)
 return buf.getvalue()
sizes=[16,20,24,32,40,48,64,128,256]
with open('verseglide.ico','wb') as dst:
 dst.write(struct.pack('<HHH',0,1,len(sizes)))
 pos=6+len(sizes)*16;frames=[]
 for n in sizes:
  frame=icon(n);frames.append(frame)
  dst.write(struct.pack('<BBBBHHII',n%256,n%256,0,0,1,32,len(frame),pos));pos+=len(frame)
 dst.write(b''.join(frames))
