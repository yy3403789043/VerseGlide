import hashlib,threading,sys,os,re,struct,asyncio,math,mmap,time,statistics,unicodedata,xml.etree.ElementTree as ET,ctypes,traceback
from functools import lru_cache
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'lib'))
sys.path.insert(0,str(HERE))
from ticker import PlaybackClock
def panel(*args):
 from control import panel as draw_panel
 return draw_panel(*args)
from session import Manager,Session
import apple_load
import fallback,sources,translation
STATE=sources.FOLDER.parent
ROOT=sources.FOLDER
ROOT.mkdir(exist_ok=True,parents=True)
def tm(s):
 s=s.strip()
 if s.endswith('ms'):return round(float(s[:-2]))
 n=0.
 for z in s.rstrip('s').split(':'):n=n*60+float(z)
 return round(n*1000)
def role(e):return next((v for k,v in e.attrib.items() if k.endswith('}role') or k=='role'),'')
def parts(node):
 # Styling and grouping spans can surround the actual timed syllables.
 # Keep punctuation and tails. Never turn translation or backing vocals
 # into lead lyrics, and never invent timings for untimed text.
 if node.text:yield node.text,None,None
 for child in node:
  if role(child) not in ('x-bg','x-translation','x-roman'):
   if len(child):
    inner=list(parts(child))
    if any(a is not None for _,a,_ in inner):
     yield from inner
     if child.tail:yield child.tail,None,None
     continue
    raw=''.join(v for v,_,_ in inner)
   else:raw=child.text or ''
   a=z=None
   if raw.strip() and child.get('begin') and child.get('end'):
    try:
     start,end=tm(child.get('begin')),tm(child.get('end'))
     if end>start:a,z=start,end
    except (ValueError,OverflowError):pass
   if raw:yield raw,a,z
  if child.tail:yield child.tail,None,None
def parse(txt):
 root=ET.fromstring(txt)
 lines=[]
 for p in root.findall('.//{*}body//{*}p'):
  if role(p) in ('x-bg','x-translation','x-roman'):continue
  pieces=[];pending=''
  for raw,a,b in parts(p):
   if a is None:pending+=raw
   else:
    pieces.append((pending+raw,a,b));pending=''
  if not pieces and (not p.get('begin') or not p.get('end')):continue
  begin=tm(p.get('begin')) if p.get('begin') else pieces[0][1]
  end=tm(p.get('end')) if p.get('end') else pieces[-1][2]
  if begin>=end:continue
  if not pieces:
   if not pending.strip():continue
   pieces=[(pending,begin,end)];word=False
  else:
   if pending.strip():
    st,a,b=pieces[-1];pieces[-1]=(st+pending,a,b)
   word=True
  notes=[]
  for i,(w,a,b) in enumerate(pieces):
   w=re.sub(r'\s+',' ',w)
   if i==0:w=w.lstrip()
   if i==len(pieces)-1:w=w.rstrip()
   if not w:continue
   nearby=[e-s for _,s,e in pieces[max(0,i-4):i+5] if 60<e-s<1800]
   med=min(430,statistics.median(nearby or [295]))
   length=b-a
   # Only the sung duration counts; a following rest cannot turn a short note into a hold.
   contrast=max(0,min(1,(length/max(140,med)-1.16)/1.1))
   duration=max(0,min(1,(length-370)/440))
   strength=min(1,.83*duration+.38*contrast)
   if length>=500 and i+1<len(pieces) and not w.endswith(' ') and not pieces[i+1][0].startswith(' '):strength=max(strength,.86)
   if not word:strength=0
   notes.append((w,a,b,strength))
  if notes:lines.append((begin,end,word,notes))
 lines.sort(key=lambda l:l[0])
 out=[]
 for line in lines:
  if out and line[0]==out[-1][0]:continue
  out.append(line)
 return out
def family(name,size=80):
 from PIL import ImageFont
 for face in dict.fromkeys((name,'msyhbd.ttc','msyh.ttc','simsun.ttc','segoeuib.ttf','arial.ttf')):
  try:return ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts'/face),size)
  except OSError:pass
 raise OSError('Windows fonts unavailable')
def font(name,size,axes):
 from PIL import ImageFont
 try:
  f=ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts'/name),size)
  f.set_variation_by_axes(axes);return f
 except (OSError,ValueError):
  return family('segoeuib.ttf' if name=='SegUIVar.ttf' else 'msyhbd.ttc',size)
# Avoid loading rasterizers and system fonts just to sit in the tray.
en=cn=sub_cn=sub_en=None
def ensure_fonts():
 global Image,ImageFont,ImageDraw,ImageFilter,en,cn,sub_cn,sub_en
 if en is not None:return
 from PIL import Image,ImageFont,ImageDraw,ImageFilter
 primary=font('SegUIVar.ttf',80,[700,36])
 cn=sub_cn=family('msyhbd.ttc')
 sub_en=font('SegUIVar.ttf',80,[650,28])
 en=primary
@lru_cache(2048)
def metrics(c):
 if en is None:ensure_fonts()
 asian=ord(c)>0x2fff or 'CJK' in unicodedata.name(c,'')
 f=cn if asian else en
 if 0xac00<=ord(c)<=0xd7af:f=language_font('malgunbd.ttf') or f
 elif 0x3040<=ord(c)<=0x30ff:f=language_font('YuGothB.ttc') or f
 w=f.getlength(c)/80
 return f,asian,max(.12,w-(.003 if asian else .01))
@lru_cache(80)
def sprite(c):
 f,asian,w=metrics(c)
 img=Image.new('L',(128,128))
 ImageDraw.Draw(img).text((64,92 if asian else 91),c,font=f,anchor='ms',fill=255)
 return w,Image.merge('RGBA',(img,img.filter(ImageFilter.GaussianBlur(2.45)),img.filter(ImageFilter.GaussianBlur(4.6)),img.filter(ImageFilter.GaussianBlur(9.3))))
# Keep timing in the original continuous coordinate system. Only the drawing
# position wraps, so a syllable on the second baseline keeps its original cue.
COLUMN=18.05
def pages(begin,end,word,notes):
 chars=[]
 for k,(text,a,b,stress) in enumerate(notes):
  for c in text:
   chars.append((c,.237 if c.isspace() else metrics(c)[2],k))
 physical=[];i=0
 while i<len(chars):
  while i<len(chars) and chars[i][0].isspace():i+=1
  if i==len(chars):break
  width=0;opportunity=None;j=i
  while j<len(chars) and j-i<96:
   c,w,_=chars[j]
   if j>i and (c.isspace() or (ord(c)>=0x3000 and c not in '，。？！、：；）》」』…')):opportunity=j
   if width+w>COLUMN:break
   width+=w;j+=1
  if j<len(chars) and opportunity is not None:j=opportunity
  stop=j
  while stop>i and chars[stop-1][0].isspace():stop-=1
  physical.append((i,stop,sum(t[1] for t in chars[i:stop])))
  i=j
 # Avoid leaving a single short trailing word on a line.
 if len(physical)>1:
  a,b,w=physical[-2];c,d,z=physical[-1]
  if z<3.8:
   cut=next((k for k in range(b-1,a,-1) if chars[k-1][0].isspace()),None)
   if cut and sum(t[1] for t in chars[cut:d])<=COLUMN:
    physical[-2:]=[(a,cut-1,sum(t[1] for t in chars[a:cut-1])),(cut,d,sum(t[1] for t in chars[cut:d]))]
 def cue(i):
  if not i:return begin
  k=chars[i][2];_,a,b,_=notes[k]
  if word and a>begin and chars[i-1][2]!=k:return min(a,end)
  if word:
   part=[j for j,v in enumerate(chars) if v[2]==k]
   return a+round((b-a)*(i-part[0])/len(part))
  return begin+round((end-begin)*i/len(chars))
 for r in range(0,len(physical),2):
  block=physical[r:r+2];i=block[0][0];j=block[-1][1]
  cut=sum(not t[0].isspace() for t in chars[i:block[1][0]]) if len(block)>1 else 0
  part=[];prev=-1
  for c,_,k in chars[i:j]:
   if prev!=k:
    _,a,b,stress=notes[k];part.append(['',a,b,stress]);prev=k
   part[-1][0]+=c
  first=cue(i) if r else begin
  last=cue(physical[r+2][0]) if r+2<len(physical) else end
  if r:part[0][1]=max(first,part[0][1])
  if r+2<len(physical):part[-1][2]=min(last,part[-1][2])
  if last>first:yield first,last,word,part,max(v[2] for v in block),cut
def display_rows(lines):
 previous=None
 for line in lines:
  if previous is not None and line[0]-previous>=3000:
   hold=950 if line[0]-previous>=6000 else 450
   yield previous+hold,line[0],False,[],2.,0
  yield from pages(*line)
  previous=line[1]
def translations(key,txt,lines,target_id=0,song=None,provider=None,folder=None):
 return translation.select(key,txt,lines,target_id,song,tm,role,pages,provider,folder)

@lru_cache(2)
def language_font(name):
 from PIL import ImageFont
 try:return ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts'/name),80)
 except OSError:return None
def sub_font(c):
 if sub_cn is None:ensure_fonts()
 f=sub_cn if ord(c)>0x2fff else sub_en
 if 0xac00<=ord(c)<=0xd7af:f=language_font('malgunbd.ttf') or f
 elif (0x3040<=ord(c)<=0x30ff or (translation.index(layout_style)==3 and 0x3400<=ord(c)<=0x9fff)):
  f=language_font('YuGothB.ttc') or f
 return f
@lru_cache(16)
def sub_sprite(c):
 f=sub_font(c)
 img=Image.new('L',(128,128))
 ImageDraw.Draw(img).text((64,92),c,font=f,anchor='ms',fill=255)
 return f.getlength(c)/80,Image.merge('RGBA',(img,img.filter(ImageFilter.GaussianBlur(2.45)),img.filter(ImageFilter.GaussianBlur(4.6)),img.filter(ImageFilter.GaussianBlur(9.3))))
def subtitle_run(text,glyphs):
 data=[];x=0.;cut=0;maxw=0.
 for c in text:
  if c.isspace():x+=.32;continue
  if len(data)>=96:break
  i,w=glyphs[c]
  if not cut and x+w>COLUMN/.535-.1:cut=len(data);maxw=x;x=0.
  data.append(struct.pack('<if',i,x+.5*w));x+=w
 return len(data),cut,max(x,maxw),b''.join(data)
def layout(lines,translations=None,active=None,allocate=bytearray):
 translations=translations or {}
 chars=list(dict.fromkeys(c for _,_,_,notes in lines for st,*_ in notes for c in st if not c.isspace()))
 if not 0<len(chars)<=1024:raise ValueError('glyph count')
 subs=list(dict.fromkeys(c for text in translations.values() for c in text if not c.isspace()))
 if len(chars)+len(subs)>1024:subs=[];translations={}
 total=len(chars)+len(subs)
 cols=math.ceil(math.sqrt(total));dim=cols*128
 glyphs={};G=bytearray();R=bytearray()
 for i,c in enumerate(chars):
  w=metrics(c)[2];x=i%cols;y=i//cols;glyphs[c]=(i,w)
  G+=struct.pack('<fff',w,(x+.5)/cols,(y+.5)/cols)
 subtitles={}
 for i,c in enumerate(subs,len(chars)):
  w=sub_font(c).getlength(c)/80;x=i%cols;y=i//cols;subtitles[c]=(i,w)
  G+=struct.pack('<fff',w,(x+.5)/cols,(y+.5)/cols)
 count=0
 for begin,end,word,notes,widthOnScreen,cut in display_rows(lines):
  if count>=1500:break
  letters=[];x=0
  for raw,a,b,stress in notes:
   start=x;group=[]
   for ch in raw:
    if ch.isspace():x+=.237;continue
    i,w=glyphs[ch]
    if not group:start=x
    group.append((i,x,w));x+=w
   width=x-start
   for j,(i,left,w) in enumerate(group):
    letters.append(struct.pack('<i8f2i',i,left,w,start,width,a-begin,max(1,b-a),stress,(left-start+.5*w)/width,j,len(group)))
  if len(letters)>192:raise ValueError('row overflow')
  length,subcut,subwidth,data=subtitle_run(translations.get(begin,'') if letters else '',subtitles)
  R+=struct.pack('<iiiifiiif',begin,end,int(word),len(letters),widthOnScreen,cut,length,subcut,subwidth)+b''.join(letters)+data
  count+=1
 if not count:raise ValueError('empty score')
 # Write one strip at a time. A 4096x4096 atlas is 64 MiB; avoid a
 # second full Pillow surface and an extra copy of its raw bytes.
 if active and not active():return None
 start=16+len(G)+len(R)
 packet=allocate(start+dim*dim*4)
 struct.pack_into('<IIII',packet,0,count,total,dim,len(R))
 packet[16:16+len(G)]=G;packet[16+len(G):start]=R
 keys=chars+subs
 stride=dim*128*4
 view=memoryview(packet)
 for row in range(cols):
  if active and not active():return None
  strip=Image.new('RGBA',(dim,128))
  for i in range(row*cols,min(total,(row+1)*cols)):
   raster=sprite if i<len(chars) else sub_sprite
   strip.paste(raster(keys[i])[1],((i%cols)*128,0))
  view[start:start+stride]=strip.tobytes()
  start+=stride
 return packet
def cadence(lines):
 # Look for a common pulse in the *whole* song, including line-only cues.
 # The opening rest itself says nothing about tempo.
 events=[n[1] for row in lines for n in row[3]]
 if len(events)<8:return 730.,0.
 if len(events)>256:events=[events[i*len(events)//256] for i in range(256)]
 def score(bpm):
  w=math.tau*bpm/60000
  x=sum(math.cos(w*t) for t in events);y=sum(math.sin(w*t) for t in events)
  return math.hypot(x,y)/len(events),bpm,math.atan2(y,x)/w
 coarse=max(score(i*.2) for i in range(350,771))
 power,bpm,phase=max(score(coarse[1]+k*.02) for k in range(-5,6))
 if power<.09:return 730.,0.
 # Fast subdivisions look frantic in a desktop overlay. Use half-time.
 return 60000/bpm*(2 if bpm>120 else 1),phase

# Keep typography changes and atlas construction on the same worker lock.
# A stale task may finish after a rapid setting change, but cannot mix fonts.
render_lock=threading.Lock()
layout_style=0
def configure(style):
 global layout_style,en,cn,sub_cn,sub_en,COLUMN
 ensure_fonts()
 if style==layout_style:return
 width,face=style&255,(style>>8)&255
 if translation.index(layout_style)!=translation.index(style):sub_sprite.cache_clear()
 COLUMN={1:14.4,2:11.6}.get(width,18.05)
 if ((layout_style>>8)&255)!=face:
  try:
   if face==1:
    en=font('SegUIVar.ttf',80,[510,32]);cn=family('msyh.ttc')
   elif face==2:
    en=family('georgiab.ttf');cn=font('NotoSerifSC-VF.ttf',80,[700])
   elif face==3:
    en=family('arialbd.ttf');cn=font('NotoSansSC-VF.ttf',80,[800])
   else:
    en=font('SegUIVar.ttf',80,[700,36]);cn=family('msyhbd.ttc')
  except (OSError,ValueError):
   en=font('SegUIVar.ttf',80,[700,36]);cn=family('msyhbd.ttc')
  sub_cn=cn;sub_en=font('SegUIVar.ttf',80,[650,28]) if not face else en
  metrics.cache_clear();sprite.cache_clear();sub_sprite.cache_clear()
 layout_style=style
def validate_holds(row):
 # Some YRC files attach a missing instrumental section to consecutive
 # syllables. Keep the line, but do not animate those corrupt timings.
 begin,end,word,notes=row
 if not word or end-begin<9000 or len(notes)<5:return row
 def extended(n):
  return n[2]-n[1]>=4000 and len(n[0].strip())==1
 if any(extended(a) and extended(b) for a,b in zip(notes,notes[1:])):
  return begin,end,False,[("".join(n[0] for n in notes),begin,end,0.)]
 return row

def load(song,style=0,active=lambda:True,network=False,prior=None,player='',ncm_id=None,allocate=bytearray,native_phase=None):
 import sources as src
 if song[3]<=1 or not active():return
 best=None
 def offer(key,body,provider,kind):
  nonlocal best
  if not active() or not body:return False
  try:
   xml=body if kind=='ttml' else src.timed(body,song[3]) if kind in ('yrc','lrc') else None
   if xml and '<!DOCTYPE' in xml.upper():return False
   lines=parse(xml) if xml else fallback.parse(body,song[3])
   if not lines or not 0<=lines[0][0]<song[3] or len(lines)>1500 or lines[-1][0]>song[3]+1000:return False
   if any(not 0<=row[0]<row[1]<86400000 for row in lines):return False
   if kind=='yrc':lines=[validate_holds(row) for row in lines]
   mode='逐字' if any(row[2] for row in lines) else '逐行'
   best=str(key),mode,provider,lines,xml
   return True
  except (ET.ParseError,ValueError,OverflowError,KeyError,IndexError,TypeError,RecursionError):return False

 def local(folder=None):
  for ext,body in src.local(song,folder):
   label=player+' 本地文件' if folder else '本地文件'
   if offer(hashlib.sha256(body.encode()).hexdigest()[:8],body,label,ext):return True
  return False

 def provided(name,online):
  if not active() or not src.enabled(name):return
  data=fallback.read(song,name)
  if name=='ncm' and ncm_id and data and data[0]!=ncm_id:data=None
  if not data and online:
   if name=='ncm' and ncm_id:data=src.fetch(song,name,active,ncm_id=ncm_id)
   else:data=src.fetch(song,name,active)
  if data:
   if name=='ncm':offer(*data,'网易云音乐','yrc')
   else:offer(*data,'AMLL','ttml')

 # Choose the first usable score, never rank another source above it by granularity.
 folder=src.player_folder(player)
 if folder and not local(folder):folder=None
 if not best and native_phase and player=='Apple Music':
  import apple_native
  for key,body,changed in apple_native.resolve(song,active,native_phase in ('verify','fallback') and network):
   if offer(key,body,'Apple Music','ttml'):
    if changed and active() and apple_load.enabled(STATE):
     fallback.save(song,'ttml',key,body)
    break
  if not best and native_phase in ('preflight','verify'):return None
 netease=player=='网易云音乐'
 if not best and netease:provided('ncm',network)
 if not best:local()
 names=('amll',) if netease else ('amll','ncm')
 for name in names:
  if not best:provided(name,False)
 if not best and not fallback.DISABLE.exists():
  hit=fallback.read(song,'lrc')
  if hit:offer(*hit,'LRCLIB','lrc')
 if not best and network:
  for name in names:
   if not best:provided(name,True)
  if not best and active() and not fallback.DISABLE.exists():
   hit=fallback.fetch(song,active)
   if hit and not fallback.DISABLE.exists():offer(*hit,'LRCLIB','lrc')
 if not best or not active():return None
 key,mode,provider,lines,xml=best
 # A same-ID update can supply revised timings or newly arrived translations.
 revision=(hashlib.sha256(xml.encode()).digest(),) if provider=='Apple Music' else ()
 if prior==(key,mode,provider,*revision):return None
 with render_lock:
  if not active():return None
  configure(style)
  try:
   lang=translation.index(style)
   translated=not (style & (1<<24))
   subs=translations(key,xml,lines,lang,song,provider,folder)[0] if translated else {}
   packet=layout(lines,subs,active,allocate)
   if packet is None:return None
  except (ValueError,OverflowError,struct.error,KeyError,IndexError,ZeroDivisionError,ET.ParseError,RecursionError):return None
 return key,mode,len(lines),packet,provider,cadence(lines),*revision
class Score(mmap.mmap):
 # Render directly into a single, revision-specific mapping. Only publish
 # the revision after the last pixel is ready, on the event-loop thread.
 def __new__(cls,pid,revision,size):
  obj=super().__new__(cls,-1,size,tagname=f'Local\\VerseGlideScore{pid}_{revision}')
  obj.revision=revision
  return obj

class Link:
 def __init__(self,pid):
  self.mem=mmap.mmap(-1,4096+2*1024*1024,tagname='Local\\VerseGlideLive'+str(pid))
  self.pid=pid;self.score=None
  self.rev=self.reserved=0;self.ui=0;self.seq=0;self.msg='';self.song_name=None;self.song_no=0
  open_process=ctypes.windll.kernel32.OpenProcess
  open_process.argtypes=(ctypes.c_uint32,ctypes.c_int,ctypes.c_uint32)
  open_process.restype=ctypes.c_void_p
  self.traffic=struct.unpack_from("<IQ",self.mem,72)
  self.parent=ctypes.c_void_p(open_process(0x100000,False,pid))
  event=ctypes.windll.kernel32.OpenEventW
  event.argtypes=(ctypes.c_uint32,ctypes.c_int,ctypes.c_wchar_p)
  event.restype=ctypes.c_void_p
  self.notice=ctypes.c_void_p(event(2,False,'Local\\VerseGlideChange'+str(pid)))
 def wake(self):
  if self.notice:ctypes.windll.kernel32.SetEvent(self.notice)
 def close(self):
  if self.notice:ctypes.windll.kernel32.CloseHandle(self.notice);self.notice=None
  if self.score is not None:self.score.close();self.score=None
  if self.parent:ctypes.windll.kernel32.CloseHandle(self.parent);self.parent=None
  self.mem.close()
 def alive(self):
  if self.mem[84]:return False
  if self.score is not None and struct.unpack_from('<I',self.mem,92)[0]==self.rev:
   self.score.close();self.score=None
  native=sys.modules.get('apple_native')
  totals=(self.traffic[0]+fallback.requests+sources.requests+getattr(native,'requests',0),
          self.traffic[1]+fallback.received+sources.received+getattr(native,'body_bytes',0))
  if getattr(self,'last_net',None)!=totals:
   struct.pack_into('<IQ',self.mem,72,*totals);self.last_net=totals
  return self.parent and ctypes.windll.kernel32.WaitForSingleObject(self.parent,0)==258
 def media(self,song):
  m=self.mem;self.ui+=2
  # Start GPU initialization concurrently with the first control texture.
  if song:
   struct.pack_into('<I',m,60,1);self.wake()
  try:texture=panel(*song[:3]) if song else None
  finally:struct.pack_into('<I',m,60,0)
  struct.pack_into('<I',m,32,self.ui-1)
  if texture:m[4096:]=texture
  else:struct.pack_into('<I',m,40,0)
  source=getattr(self,'source','') if song else ''
  label,exe,_=sources.player(source)
  for field,i,j in ((source,1152,1664),(label,1664,1824),(exe,1824,2048)):
   m[i:j]=field.encode('utf-16-le')[:j-i-2].ljust(j-i,b'\0')
  struct.pack_into('<I',m,112,getattr(self,'token',0) if song else 0)
  if song and self.song_name!=song[:3]:
   self.song_no+=1;self.song_name=song[:3]
  struct.pack_into('<I',m,56,self.song_no)
  struct.pack_into('<I',m,36,song[3] if song else 0)
  struct.pack_into('<I',m,32,self.ui)
  self.wake()
 async def command(self,s):
  m=self.mem
  code=struct.unpack_from('<I',m,40)[0]
  if not code:return False
  struct.pack_into('<I',m,40,0)
  if len(m)>=120 and hasattr(s,'serial') and struct.unpack_from('<I',m,116)[0]!=s.serial:
   struct.pack_into('<I',m,52,2);return False
  actions={1:'try_skip_previous_async',2:'try_toggle_play_pause_async',3:'try_skip_next_async'}
  try:
   if code==2:
    info=s.get_playback_info()
    if int(info.playback_status)==4 and getattr(info.controls,'is_pause_enabled',False):
     success=await s.try_pause_async()
    elif int(info.playback_status)!=4 and getattr(info.controls,'is_play_enabled',False):
     success=await s.try_play_async()
    else:success=await s.try_toggle_play_pause_async()
   elif code in actions:success=await getattr(s,actions[code])()
   elif code==4 and s.get_playback_info().controls.is_playback_position_enabled:
    success=await s.try_change_playback_position_async(struct.unpack_from('<I',m,44)[0]*10000)
   else:success=False
  except Exception:success=False
  struct.pack_into('<I',m,52,1 if success else 2)
  return success
 def reserve(self):
  # Canceled workers must not write into the next worker's mapping.
  self.reserved+=2
  pid,revision=self.pid,self.reserved
  return lambda n:Score(pid,revision,n)
 def publish(self,packet,message):
  m=self.mem
  # Each upload lives until the renderer has copied this exact revision.
  score=None
  if isinstance(packet,Score):
   if packet.revision<=self.rev:
    if packet is not self.score:packet.close()
    return
   score=packet;self.rev=packet.revision
  else:
   if packet:
    score=self.reserve()(len(packet))
    score[:]=packet
   else:self.reserved+=2
   self.rev=self.reserved
  struct.pack_into('<I',m,0,self.rev-1)
  text=message.encode('utf-16-le')[:990]
  m[128:1152]=text.ljust(1024,b'\0')
  old=self.score;self.score=score
  if old is not None:old.close()
  m[2048:2064]=packet[:16] if packet else bytes(16)
  struct.pack_into('<I',m,88,len(packet) if packet else 0)
  struct.pack_into('<I',m,0,self.rev)
  self.msg=message
  self.wake()
 def clock(self,now,position,speed):
  self.seq+=2
  struct.pack_into('<I',self.mem,4,self.seq-1)
  struct.pack_into('<ddd',self.mem,8,now,position,speed)
  struct.pack_into('<I',self.mem,4,self.seq)
  self.wake()
class CacheWatch:
 # Detect replacements and late arrivals during playback. No file contents leave
 # this machine. A periodic scan remains available if the directory moves.
 def __init__(self,root=None):
  k=ctypes.windll.kernel32
  first=k.FindFirstChangeNotificationW
  first.argtypes=(ctypes.c_wchar_p,ctypes.c_int,ctypes.c_uint32)
  first.restype=ctypes.c_void_p
  handle=first(str(root or ROOT),True,1|2|8|16)
  self.handle=ctypes.c_void_p(handle) if handle and handle!=ctypes.c_void_p(-1).value else None
 def changed(self):
  if not self.handle:return False
  k=ctypes.windll.kernel32
  if k.WaitForSingleObject(self.handle,0)!=0:return False
  if not k.FindNextChangeNotification(self.handle):self.close()
  return True
 def close(self):
  if self.handle:
   ctypes.windll.kernel32.FindCloseChangeNotification(self.handle)
   self.handle=None

class SessionSignals:
 # WinRT raises callbacks from outside the asyncio loop. Only wake the loop
 # here. Read metadata and the timeline together inside the single writer.
 def __init__(self):
  self.loop=asyncio.get_running_loop();self.wake=asyncio.Event()
  self.session=None;self.tokens=[];self.metadata=False;self.watch=None
  self.apple_watch=None;self.panel=apple_load.AutoLoad()
 def stop_apple(self):
  self.panel.reset()
  if self.apple_watch:
   self.apple_watch.close();self.apple_watch=None
 def watch_apple(self):
  import apple_native
  if self.apple_watch is None or not self.apple_watch.handle:
   self.apple_watch=CacheWatch(apple_native.ROOT)
 def watch_cache(self,enabled):
  if enabled and self.watch is None:self.watch=CacheWatch()
  if not enabled and self.watch is not None:
   self.watch.close();self.watch=None
 def changed(self,media):
  self.metadata|=media;self.wake.set()
 def bind(self,session):
  if self.session is session:return
  for name,token in self.tokens:
   try:getattr(self.session,'remove_'+name)(token)
   except Exception:pass
  self.tokens=[];self.session=session
  if session is None:return
  def handler(media):
   def notify(sender,args):
    if self.session is session and not self.loop.is_closed():
     try:self.loop.call_soon_threadsafe(self.changed,media)
     except RuntimeError:pass
   return notify
  for name in ('timeline_properties_changed','playback_info_changed','media_properties_changed'):
   try:
    token=getattr(session,'add_'+name)(handler(name=='media_properties_changed'))
    self.tokens.append((name,token))
   except Exception:pass
 async def wait(self,delay=.055):
  try:await asyncio.wait_for(self.wake.wait(),delay)
  except asyncio.TimeoutError:pass
  self.notified=self.wake.is_set();self.wake.clear()
async def run(link):
 signals=SessionSignals()
 try:await follow(link,signals)
 finally:
  signals.bind(None);signals.watch_cache(False);signals.stop_apple()
  try:
   await signals.panel.close()
   if hasattr(signals,'manager') and hasattr(signals.manager,'close'):await signals.manager.close()
  finally:
   if isinstance(link,Link):link.close()
def release_idle_caches():
 # Keep the selected style and on-disk caches. Never block the event loop
 # waiting for a canceled lookup or an atlas which is still being painted.
 if not render_lock.acquire(blocking=False):return False
 try:
  sprite.cache_clear();sub_sprite.cache_clear()
  metrics.cache_clear();language_font.cache_clear()
  sources.index.cache_clear()
  if 'apple_native' in sys.modules:sys.modules['apple_native'].release()
  ui=sys.modules.get('control')
  if ui:ui.face.cache_clear();ui.secondary_tiles.cache_clear()
 finally:render_lock.release()
 return True

async def follow(link,signals):
 trim_at=0
 lastRefresh=lastApple=-10.
 native=auto_load=apple_miss=apple_dirty=panel_busy=reported=False
 manager=None;session=None;track=None;valid=False;pending=None;nextCheck=nextMeta=nextRetry=0;tries=0
 source='';token=-1;generation=0;network=True;apple=True
 style=0;pref=0;previous=None;lastPos=0;timer=PlaybackClock();missingSince=None
 link.publish(None,'等待播放器')
 while link.alive():
  try:
   now=time.perf_counter()
   if manager is None:manager=signals.manager=await Manager.request_async()
   currentPref=link.mem[108] if hasattr(link,'mem') and len(link.mem)>=112 else 0
   if currentPref!=pref and hasattr(manager,'refresh'):manager.refresh()
   if now>=nextCheck or getattr(manager,'session',session) is not session:
    fresh=next(iter(manager.get_sessions()),None)
    if fresh is None or session is None or fresh!=session:
     session=fresh;signals.bind(session);nextMeta=0
    nextCheck=now+.4
   if signals.metadata:nextMeta=0;signals.metadata=False
   if session is None:
    pref=currentPref
    signals.watch_cache(False)
    if track is not None:
     signals.stop_apple()
     trim_at=now+15
     link.publish(None,'等待播放器');link.media(None);link.clock(now*1000,0,0)
    if trim_at and now>=trim_at:
     trim_at=0 if release_idle_caches() else now+1
    if pending is not None:
     generation+=1;pending.cancel();pending=None
    track=None;valid=False;previous=prior=missingSince=None;nextMeta=0
    if hasattr(manager,'wait_for_session'):await manager.wait_for_session()
    else:await asyncio.sleep(.3)
    continue
   trim_at=0
   newsource=session.source_app_user_model_id
   newtoken=getattr(session,'serial',0)
   boundary=source!=newsource or token!=newtoken
   if boundary:nextMeta=0
   player,_,known=sources.player(newsource)
   apple=player=='Apple Music'
   if hasattr(link,'command') and await link.command(session):nextMeta=0
   newPanel=False
   q=session.get_timeline_properties()
   info=session.get_playback_info()
   if q is None or info is None:
    # An empty report is common at the song boundary. Keep the connection
    # and give it one short grace period instead of rebuilding the session.
    if missingSince is None:missingSince=now
    if track and now-missingSince>.4:
     signals.stop_apple()
     link.publish(None,'等待新曲目')
     if hasattr(link,'media'):link.media(None)
     link.clock(now*1000,0,0)
     if pending is not None:generation+=1;pending.cancel()
     track=pending=previous=prior=None;valid=False
    nextCheck=nextMeta=0
    await signals.wait();continue
   missingSince=None
   pos=max(0.,q.position.total_seconds()*1000);length=round(q.end_time.total_seconds()*1000)
   if not 0<length<86400000:length=0
   playing=int(info.playback_status)==4
   if hasattr(link,'mem'):struct.pack_into('<I',link.mem,48,int(info.controls.is_playback_position_enabled))
   stamp=q.last_updated_time.timestamp()
   if pos+1800<lastPos or not track or track[3]!=length:nextMeta=0
   if now>=nextMeta:
    p=await session.try_get_media_properties_async()
    if p is None:
     nextCheck=nextMeta=0;await signals.wait();continue
    artist,_,album=(p.artist or '').partition(' — ') if apple else (p.artist or '','','')
    title=(p.title or '').strip()
    song=(title,artist.strip(),p.album_title or album,length)
    if not apple and title and not length:song=(title,artist.strip(),p.album_title or album,1);length=1
    nextMeta=now+1.2
    if (track!=song or boundary) and song[0] and length:
     generation+=1;source=newsource;token=newtoken
     stamp_local=sources.local_stamp(song,player)
     network=known and fallback.safe(song) and (STATE/"network-choice.flag").exists()
     prior=None
     if hasattr(link,'media'):link.source=source;link.token=token
     timer=PlaybackClock(apple)
     if pending:pending.cancel()
     track=song;valid=False;previous=None;nextRetry=0;tries=0;pending=None
     link.publish(None,'核对本机歌词 · '+song[0])
     newPanel=True
   if not apple and not length and song[0]:length=1
   if not length or not song[0]:
    signals.watch_cache(False)
    if track is not None:
     signals.stop_apple()
     link.publish(None,'等待新曲目')
     if hasattr(link,'media'):link.media(None)
     link.clock(now*1000,0,0)
    if pending is not None:generation+=1;pending.cancel()
    track=pending=previous=prior=None;valid=False;nextMeta=0
    await asyncio.sleep(.1);continue
   if not track:await asyncio.sleep(.1);continue
   requested=struct.unpack_from('<I',link.mem,100)[0] if hasattr(link,'mem') and len(link.mem)>=104 else 0
   newpref=link.mem[108] if hasattr(link,'mem') and len(link.mem)>=112 else 0
   source_change=newPanel or pref!=newpref
   if requested!=style or pref!=newpref:
    generation+=1
    if pref!=newpref:link.publish(None,'核对本机歌词 · '+track[0])
    prior=None;pref=newpref
    if pending is not None:pending.cancel()
    style=requested;valid=False;pending=None;nextRetry=0;tries=0
   if source_change:
    signals.stop_apple()
    apple_miss=apple_dirty=panel_busy=reported=False
    was_native=native
    native=(apple and source.casefold()==apple_load.APP and isinstance(session,Session) and
            isinstance(link,Link) and apple_load.enabled(STATE))
    auto_load=native and network and apple_load.online(STATE)
    native_until=now+1.8
    if native:signals.watch_apple()
    elif was_native:sys.modules['apple_native'].release()
   if not valid:signals.watch_cache(True)
   if signals.watch and not signals.watch.handle and pending is None and now>=nextRetry:
    signals.watch_cache(False);signals.watch_cache(True)
   if signals.watch and now-lastRefresh>=.14 and signals.watch.changed():
    lastRefresh=now
    if not signals.watch.handle:signals.watch_cache(False)
    current_local=sources.local_stamp(track,player)
    if current_local!=stamp_local:
     stamp_local=current_local
     if pending is not None:
      generation+=1;pending.cancel();pending=None
     nextRetry=now+.07
     valid=False;prior=None
   # Artwork and other cache writes must not cancel or starve a pending
   # match. Coalesce notifications and scan once after the worker returns.
   if native and now-lastApple>=.20 and signals.apple_watch.changed():
    lastApple=now;apple_dirty=True
   if pending is not None and pending.done():
    result=pending.result();pending=None
    if result:
     key,mode,number,packet,originName,rhythm,*revision=result
     if hasattr(link,"mem"):struct.pack_into("<ff",link.mem,64,*rhythm)
     if hasattr(link,"mem"):struct.pack_into('<I',link.mem,104,style)
     prior=(key,mode,originName,*revision)
     origin=f'{originName} · {mode}'
     link.publish(packet,f'{origin} · {number} 行 · ID {key} | {track[0]} · {track[1]}')
     del result,packet
     # A temporary fallback must not pin the track after an outage.
     retry_native=player=='网易云音乐' and not originName.startswith(player) and network and sources.enabled('ncm')
     valid=bool(signals.watch and signals.watch.handle) and not retry_native
     if native and originName!='Apple Music 本地文件':
      valid=valid and bool(signals.apple_watch.handle) and originName=='Apple Music'
     nextRetry=now+(15 if native else 45)
    else:
     if not prior and not reported and (tries>=2 or not network) and phase not in ('preflight','verify'):
      reported=True
      link.publish(None,'暂无匹配的同步歌词 | '+track[0])
     if native:
      if prior and prior[2]=='Apple Music' and signals.apple_watch.handle and signals.watch.handle:valid=True
      nextRetry=now+(.23 if phase in ('preflight','verify') else 1 if tries<6 else 15)
     else:nextRetry=now+(.18 if tries==1 and network else 45)
    apple_miss=native and (not prior or prior[2] not in ('Apple Music','Apple Music 本地文件'))
   if auto_load and playing and apple_miss:
    def still_missing(owner=session,sid=token,song=track,pref_id=pref):
     return (session is owner and manager is not None and manager.session is owner and
             owner.serial==sid and track==song and int(owner.info.playback_status)==4 and
             not link.mem[84] and link.mem[108]==pref_id and apple_miss)
    signals.panel.start(STATE,source,track,still_missing,signals.wake)
    if signals.panel.task and not signals.panel.task.done():panel_busy=True
   if panel_busy and signals.panel.task.done():
    panel_busy=False
    if apple_miss:apple_dirty=True
   if apple_dirty and pending is None:
    valid=False;apple_dirty=False;nextRetry=min(nextRetry,now+.07)
   if not valid and pending is None and now>=nextRetry:
    tries+=1
    phase=None
    if native:
     if not signals.apple_watch.handle:signals.watch_apple()
     if not auto_load:phase='offline'
     elif tries==1:phase='preflight'
     elif not prior and now<native_until and (panel_busy or tries==2):phase='verify'
     else:phase='fallback'
    def active(g=generation,t=track,src=session,sid=token):
     if getattr(src,'serial',0)!=sid or g!=generation or track!=t or session is not src or getattr(manager,'session',src) is not src:return False
     mem=getattr(link,'mem',None)
     if mem is None:return True
     try:return not (len(mem)>84 and mem[84]) and (len(mem)<=108 or mem[108]==pref)
     except ValueError:return False  # Mapping closed while the worker was waiting.
    online=network and (tries>1 or player=='网易云音乐') and phase!='offline'
    allocate=link.reserve() if isinstance(link,Link) else bytearray
    # Start matching before the main thread draws the controls. Notify the
    # event loop as soon as the result is ready, including during a pause.
    pending=asyncio.get_running_loop().run_in_executor(None,load,track,style,active,online,prior,player if known else '',getattr(session,'ncm_id',None),allocate,phase)
    pending.add_done_callback(lambda job:signals.wake.set())
   tick=time.perf_counter()*1000
   age=(time.time()-stamp)*1000
   state=(pos,playing,stamp)
   if state!=previous:
    anchor=timer.observe(tick,pos,playing,tick-max(0.,age))
    lastPos=pos;previous=state
    link.clock(tick,anchor,int(playing))
   if newPanel and hasattr(link,'media'):link.media(track)
   # Poll the tiny command slot frequently, but leave WinRT alone until
   # an event or the fallback deadline. Commands stay responsive.
   deadline=time.perf_counter()+(.18 if playing else .45)
   while True:
    await signals.wait(.055 if playing or pending is not None or not signals.tokens else .13)
    if getattr(manager,'session',session) is not session or pending is not None or not signals.tokens or signals.metadata or time.perf_counter()>=deadline:break
    if hasattr(link,'mem') and (link.mem[40] or struct.unpack_from('<I',link.mem,100)[0]!=style or (len(link.mem)>108 and link.mem[108]!=pref)):break
    if signals.notified:break
  except Exception:
   try:(STATE/'bridge-error.txt').write_text(traceback.format_exc(limit=4),'utf8')
   except OSError:pass
   link.publish(None,'重新连接播放器')
   if hasattr(link,'media'):link.media(None)
   if hasattr(manager,'close'):await manager.close()
   signals.manager=None
   if pending is not None:generation+=1;pending.cancel()
   signals.bind(None);signals.watch_cache(False);signals.stop_apple();manager=session=track=pending=None;previous=prior=missingSince=None;nextCheck=nextMeta=0
   await asyncio.sleep(.8)
if __name__=='__main__':
 sys.modules.setdefault('bridge',sys.modules[__name__])
 asyncio.run(run(Link(int(sys.argv[1]))))
