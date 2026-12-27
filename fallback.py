"""Bounded local cache and opt-out synchronized lyrics fallback."""
from pathlib import Path
import ctypes,functools
import transport,urllib.parse,urllib.error,os,re,time,hashlib,json,unicodedata,threading
STATE=Path(os.environ['LOCALAPPDATA'])/'VerseGlide'
ROOT=STATE/'songs'
OFF=STATE/'offline.flag'
DISABLE=STATE/'no-lrclib.flag'
lock=threading.Lock()
hold={}
pause=0.
requests=received=0

@functools.lru_cache(768)
def han(s,traditional=False):
 if not re.search('[\u3400-\u9fff]',s):return s
 buf=ctypes.create_unicode_buffer(len(s)*3+8)
 return buf.value if ctypes.windll.kernel32.LCMapStringW(0x804,0x4000000 if traditional else 0x2000000,s,-1,buf,len(buf)) else s
def fold(s):return han(norm(s))
def norm(s):
 return ''.join(c for c in unicodedata.normalize('NFKC',s).casefold() if c.isalnum())
def name(song,source):
 key=[norm(x) for x in song[:3]]+[round(song[3]/1000)]
 return ROOT/(hashlib.sha256(json.dumps(key).encode()).hexdigest()+'.'+source)
def read(song,source):
 try:
  p=name(song,source)
  if p.stat().st_size>1024*1024:return None
  result=json.loads(p.read_text('utf8'))
  if not isinstance(result,list) or len(result)!=2 or not all(isinstance(z,str) for z in result):return None
  return result
 except (OSError,ValueError,RecursionError):return None
def save(song,source,key,body):
 try:
  ROOT.mkdir(exist_ok=True,parents=True)
  p=name(song,source)
  data=json.dumps([str(key),body],ensure_ascii=False).encode()
  if len(data)>1024*1024:return
  if p.exists() and p.stat().st_size==len(data) and p.read_bytes()==data:return
  tmp=p.with_suffix(p.suffix+'.tmp'+str(os.getpid())+'.'+str(threading.get_ident()))
  tmp.write_bytes(data);tmp.replace(p)
  total=0
  for j,f in enumerate(sorted((q for q in ROOT.iterdir() if q.suffix in ('.ttml','.lrc','.ncm','.amll','.ncmzh') and re.fullmatch('[0-9a-f]{64}',q.stem)),key=lambda q:q.stat().st_mtime,reverse=True)):
   total+=f.stat().st_size
   if j>=200 or total>8*1024*1024:f.unlink()
 except OSError:pass

def parse(body,length):
 stamps={}
 pattern=r'\[(\d{1,3}):(\d\d)(?:[.:](\d{1,3}))?\]'
 for row in body.splitlines():
  if len(row)>4096:continue
  text=re.sub(pattern,'',row).strip()
  if not text:continue
  for mm,ss,ff in re.findall(pattern,row):
   start=(int(mm)*60+int(ss))*1000+int(ff.ljust(3,'0'))
   if start<length:stamps.setdefault(start,text[:450])
 if len(stamps)>1500:return []
 keys=sorted(stamps)
 out=[]
 for j,start in enumerate(keys):
  end=keys[j+1] if j+1<len(keys) else length
  out.append((start,end,False,[(stamps[start],start,end,0.)]))
 return out

def title(s):return fold(re.sub(r'[\[(]\s*(?:feat\.?|ft\.?|featuring)\s+[^)\]]+[)\]]','',s,flags=re.I))
def artists(s):return set(fold(a) for a in re.split(r'\s+(?:&|feat\.?|ft\.?|featuring|x|and)\s+|[,、;]',s,flags=re.I) if norm(a))
def same_artist(a,b):
 return bool(fold(a) and fold(b)) and (fold(a)==fold(b) or (bool(artists(a)) and artists(a).issubset(artists(b))))
def safe(song):
 return bool(norm(song[0]) and norm(song[1])) and 5000<=song[3]<=3600000 and all(len(v)<255 and not re.search(r'(?:[A-Za-z]:[\\/]|\\\\|://|^/|\x00)',v) for v in song[:3])
def select(song,records):
 t,a,album,d=song
 best=None
 for item in records:
  try:
   diff=abs(float(item['duration'])*1000-d)
   track,artist=item['trackName'],item['artistName']
   body=item.get('syncedLyrics')
   if not isinstance(body,str) or not body or not 0<=diff<=2200 or title(track)!=title(t):continue
   if not same_artist(a,artist):continue
   if not parse(body,d):continue
   value=(fold(item.get('albumName',''))==fold(album),norm(track)==norm(t),norm(artist)==norm(a),-diff)
   if not best or value>best[0]:best=value,str(item['id']),body
  except (TypeError,KeyError,ValueError,AttributeError):continue
 return best[1:] if best else None

def allowed():return not DISABLE.exists() and not OFF.exists()
def fetch(song,active=lambda:True):
 global requests,received,pause
 t,a,album,d=song
 if not safe(song) or DISABLE.exists():return None
 saved=read(song,'lrc')
 if saved:return saved
 if not allowed():return None
 with lock:
  now=time.monotonic()
  if not active():return None
  saved=read(song,"lrc")
  if saved and not DISABLE.exists():return saved
  if pause>now or hold.get(song,0)>now:return None
  if len(hold)>300:hold.pop(next(iter(hold)))
  short=re.sub(r'\s*[\[(](?:feat\.?|ft\.?|featuring)\s+.*?[)\]]','',t,flags=re.I)
  queries=[('get',dict(track_name=t,artist_name=a,album_name=album,duration=round(d/1000))),
           ('search',dict(track_name=short,artist_name=re.split(r' & | feat\. |, ',a,flags=re.I)[0]))]
  for traditional in (True,False):
   variant=han(short,traditional)
   if variant!=short:queries.append(('search',dict(track_name=variant,artist_name=han(a,traditional))))
  for endpoint,args in queries:
   if not allowed() or not active():return None
   try:
    url='https://lrclib.net/api/'+endpoint+'?'+urllib.parse.urlencode(args)
    req=transport.request(url,headers={'User-Agent':'VerseGlide/0.1 (local desktop player)'},active=active)
    requests+=1
    with transport.urlopen(req,timeout=4) as r:
     raw=r.read(768*1024);received+=len(raw);data=json.loads(raw)
    found=select(song,data if isinstance(data,list) else [data])
    if found and active() and allowed():
     save(song,'lrc',*found)
     return found
   except urllib.error.HTTPError as e:
    if e.code!=429 and (not active() or not allowed()):return None
    if e.code==404:continue
    pause=now+(180 if e.code==429 else 45);return None
   except Exception:
    if active() and allowed():pause=now+40
    return None
  if active() and allowed():hold[song]=now+3600
 return None
