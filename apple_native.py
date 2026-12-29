"""Match local Apple Music for Windows TTML to the active media session.

The bridge imports this module only for an opted-in Apple session. No account
credentials, playback keys or media data are required. Catalog validation
is limited to a small set of the latest lyric IDs, never a library export.
"""
import gzip, io, json, os, re, sys, threading, time, unicodedata
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path
import apple_load, fallback, transport

ROOT=Path(os.environ['LOCALAPPDATA'])/'Packages/AppleInc.AppleMusicWin_nzyj5cx40ttqa/AC/INetCache'
STATE=fallback.STATE
META=STATE/'apple-catalog.json'
try: catalog=json.loads(META.read_text('utf8')) if META.stat().st_size<=1024*1024 else {}
except Exception: catalog={}
if not isinstance(catalog,dict):catalog={}
catalog={k:v for k,v in catalog.items() if re.fullmatch('[0-9]{1,20}',k) and isinstance(v,list) and len(v)==4 and
         all(isinstance(x,str) for x in v[:3]) and isinstance(v[3],int) and v[3]>0}
def clean(s):return ''.join(c for c in unicodedata.normalize('NFKC',s).casefold() if c.isalnum())
lookup_lock=threading.Lock()
retry_after={}
blocked_until=0.
failures=0
requests=body_bytes=0
def lookup(ids,active=lambda:True):
 # Several track changes can leave worker threads in flight. Recheck inside the lock.
 global requests,body_bytes,blocked_until,failures
 with lookup_lock:
  now=time.monotonic()
  if now<blocked_until or not apple_load.online(STATE) or not active():return
  left=[i for i in list(dict.fromkeys(ids))[:4] if i not in catalog and i.isascii() and i.isdigit() and len(i)<=20 and retry_after.get(i,0)<=now]
  if not left:return
  updated=False
  for region in ('cn','us','hk'):
   if not apple_load.online(STATE) or not active():break
   if not left:failures=0;break
   try:
    req=transport.request('https://itunes.apple.com/lookup?id='+','.join(left)+'&country='+region,headers={'Accept-Encoding':'gzip'},limit=256*1024,active=active)
    requests+=1
    with transport.urlopen(req,timeout=4) as f:
     data=f.read(256*1024+1)
     body_bytes+=len(data)
     if len(data)>256*1024:raise ValueError('response size')
     if f.headers.get('Content-Encoding','').lower()=='gzip':
      with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:data=stream.read(1024*1024)
     result=json.loads(data)
    if not active() or not apple_load.online(STATE):break
    for a in result['results']:
     key=str(a.get('trackId'))
     if (key in left and isinstance(a.get('trackTimeMillis'),int) and a['trackTimeMillis']>0
          and isinstance(a.get('collectionName') or '',str)
          and all(isinstance(a.get(field),str) and a[field] for field in ('trackName','artistName'))):
      catalog[key]=[a['trackName'],a['artistName'],a.get('collectionName') or '',a['trackTimeMillis']]
      left.remove(key);updated=True
   except Exception:
    if not active() or not apple_load.online(STATE):break
    # No storefront fan-out when the network is down.
    failures=min(6,failures+1)
    blocked_until=time.monotonic()+min(120,2**failures*2)
    break
  else:
   failures=0
   # An unresolved ID cannot benefit from repeated queries during playback.
   retry_after.update(dict.fromkeys(left,time.monotonic()+6*3600))
   if len(retry_after)>1024:
    for k in list(retry_after)[:-1024]:del retry_after[k]
  if updated and active() and apple_load.online(STATE):
   for key in list(catalog)[:-1024]:del catalog[key]
   tmp=META.with_suffix('.'+str(os.getpid())+'.tmp')
   try:
    tmp.write_text(json.dumps(catalog,ensure_ascii=False),'utf8');tmp.replace(META)
   except OSError:pass
# Discover records by their envelope and timed content, independent of the
# WinINet naming scheme. Never follow links out of the app's cache.
def files():
 if ROOT.is_symlink() or ROOT.is_junction():return []
 paths=[]
 todo=[ROOT]
 while todo:
  try:
   with os.scandir(todo.pop()) as entries:
    for e in entries:
     try:
      st=e.stat(follow_symlinks=False)
      if getattr(st,'st_file_attributes',0)&0x400:continue
      if e.is_dir(follow_symlinks=False):todo.append(e.path);continue
      if not e.is_file(follow_symlinks=False) or not 0<st.st_size<=8*1024*1024:continue
      if e.name.lower().endswith(('.tmp','.partial','.part','.jpg','.png','.gif','.webp','.mp4','.m4a')):continue
      paths.append(((st.st_mtime_ns,st.st_size,st.st_ctime_ns),Path(e.path)))
     except OSError:pass
  except OSError:pass
 return sorted(paths,reverse=True)

def texts(value):
 if isinstance(value,str):
  if len(value)<=1024*1024 and re.search(r'<(?:[\w.-]+:)?tt(?:\s|>)',value) and '<!DOCTYPE' not in value.upper():yield value
 elif isinstance(value,dict):
  for v in value.values():yield from texts(v)
 elif isinstance(value,list):
  for v in value:yield from texts(v)

def records(path):
 with path.open('rb') as f:
  prefix=f.read(512)
  if not prefix.lstrip(b'\xef\xbb\xbf \r\n\t').startswith(b'{'):return ()
  size=8*1024*1024
  raw=prefix+f.read(max(0,min(size+1,os.fstat(f.fileno()).st_size+1)-len(prefix)))
 if len(raw)>size:return ()
 envelope=json.loads(raw)
 result=[]
 for d in envelope.get('data',[]):
  if not isinstance(d,dict):continue
  a=d.get('attributes')
  if not isinstance(a,dict):continue
  params=a.get('playParams')
  key=str((params.get('catalogId') if isinstance(params,dict) else None) or d.get('id',''))
  if not re.fullmatch('[0-9]{1,20}',key):continue
  for field in ('ttmlLocalizations','ttml'):
   for text in texts(a.get(field)):
    if (key,text) not in result:result.append((key,text))
 return tuple(result)

# Only the latest file version stays resident. A corrupt/incomplete write
# cannot hide a different record or poison a later replacement.
record_lock=threading.Lock()
record_index={}
@lru_cache(16)
def timing_quality(xml):
 from bridge import parse
 try:
  if '<!DOCTYPE' in xml.upper():return -1
  lines=parse(xml)
  return int(any(r[2] for r in lines)) if lines else -1
 except (ET.ParseError,ValueError,OverflowError,TypeError,RecursionError,KeyError,IndexError):return -1

def candidates(active=lambda:True):
 with record_lock:
  result={};fresh={};budget=16*1024*1024
  for stamp,path in files():
   if not active():return {}
   try:
    prev=record_index.get(path)
    entries=prev[1] if prev and prev[0]==stamp else records(path)
    cost=sum(sys.getsizeof(x) for _,x in entries)
    if cost>budget:continue
    budget-=cost
    if len(fresh)<4096:fresh[path]=(stamp,entries)
    for key,text in entries:
     if key not in result or timing_quality(text)>timing_quality(result[key]):result[key]=text
   except (OSError,ValueError,KeyError,IndexError,TypeError,AttributeError,RecursionError):pass
  record_index.clear();record_index.update(fresh)
  return result

DOWNLOADS=Path.home()/'Music'/'Apple Music'/'Media'/'Apple Music'
@lru_cache(256)
def package_info(package,stamp):
 # Read just the catalog tag and segment durations in local playlist metadata.
 # No media fragments, network URLs or playback keys are used or stored.
 ids=set();durations=[]
 for f in package.glob('*/*.m3u8'):
  if f.is_symlink() or f.parent.is_symlink() or f.parent.is_junction() or f.stat().st_size>512*1024:continue
  total=0.
  with f.open('rb') as stream:
   for line in stream:
    if line.startswith(b'#P'):
     m=re.match(rb'#P\d+ A([0-9]{1,20}) audio ',line)
     if m:ids.add(m[1].decode('ascii'))
    elif line.startswith(b'#EXTINF:'):total+=float(line[8:].split(b',')[0])
  if total>0:durations.append(round(total*1000))
 if len(ids)==1 and durations:return ids.pop(),tuple(durations)

def downloaded(song,items):
 title,artist,album,duration=song
 if not (title and artist and album and duration>1 and items) or DOWNLOADS.is_symlink() or DOWNLOADS.is_junction():return None
 fold=fallback.fold
 matches=set()
 # Enumerate only matching artist/album folders. Do not construct paths from
 # media session strings. Identical titles and versions must remain distinct.
 def folders(parent,name):
  return (p for p in parent.iterdir() if fold(p.name)==fold(name) and not p.is_symlink() and not p.is_junction() and p.is_dir())
 try:
  for artist_dir in folders(DOWNLOADS,artist):
   for album_dir in folders(artist_dir,album):
    for pkg in album_dir.glob('*.movpkg'):
     if pkg.is_symlink() or pkg.is_junction():continue
     name=re.sub(r'^(?:\d+-)?\d+ ','',pkg.stem)
     # A duplicate download can have a numeric filename suffix.
     if fold(name)!=fold(title):
      base=re.sub(r' \d+$','',name)
      if base==name or fold(base)!=fold(title) or not pkg.with_name(pkg.stem[:len(pkg.stem)-len(name)]+base+'.movpkg').is_dir():continue
     try:info=package_info(pkg,pkg.stat().st_mtime_ns)
     except (OSError,ValueError,OverflowError):continue
     if not info:continue
     key,lengths=info
     if key in items and any(abs(length-duration)<=1100 for length in lengths) and (key not in catalog or match(song,{key:items[key]})==key):
      matches.add(key)
 except OSError:pass
 return next(iter(matches)) if len(matches)==1 else None

def match(song,items):
 title,artist,album,duration=song
 options=[]
 for k in tuple(items):
  entry=catalog.get(k)
  if not entry:continue
  t,a,b,d=entry
  if not duration or abs(duration-d)>2200 or fallback.fold(t)!=fallback.fold(title):continue
  if not clean(artist) or fallback.fold(a)!=fallback.fold(artist):continue
  rank=(int(bool(album) and clean(b)==clean(album)),-abs(duration-d))
  options.append((rank,k))
 options.sort(reverse=True)
 if not options:return None
 if len(options)>1 and options[0][0][0]==options[1][0][0] and abs(options[0][0][1]-options[1][0][1])<500:return None
 return options[0][1]

def catalog_candidates(items,length):
 # Older, already-cached streams may not get a fresh write on replay.
 # Use the declared TTML duration to narrow the IDs *before* requesting any
 # metadata. A duration is never enough on its own to identify a track.
 from bridge import tm
 ranked=[]
 for index,(key,text) in enumerate(items.items()):
  if key in catalog:continue
  duration=re.search(r"""<(?:[\w.-]+:)?body\b[^>]*?\bdur\s*=\s*["']([^"']{1,32})["']""",text)
  if duration:
   try:delta=abs(tm(duration[1])-length)
   except (ValueError,OverflowError):continue
   if delta<=2200:ranked.append((delta,index,key))
 # Some scores end at the last cue rather than at the end of the audio.
 # Keep the newest candidate as a hedge, never page through older history.
 return list(dict.fromkeys([x[2] for x in sorted(ranked)[:3]]+list(items)[:1]))

def resolve(song,active,verify=False):
 # This function only yields candidates. The bridge must validate every
 # timeline against the active song before rendering or saving a copy.
 if not apple_load.enabled(STATE) or not active():return
 saved=fallback.read(song,'ttml')
 if saved and (not re.fullmatch('[0-9]{1,20}',saved[0]) or timing_quality(saved[1])<0 or
               (saved[0] in catalog and not match(song,[saved[0]]))):saved=None
 items=candidates(active)
 if not active():return
 key=match(song,items)
 if not key and saved and saved[0] in items:key=saved[0]
 if not key and not saved:key=downloaded(song,items)
 if verify and items and not key and not saved and active() and fallback.safe(song):
  lookup(catalog_candidates(items,song[3]),active)
  key=match(song,items)
 if not active() or not apple_load.enabled(STATE):return
 if key:
  body=items[key]
  # A word-timed copy of the SAME edition is safe to retain only if the
  # original text, line breaks and onsets are still identical.
  if saved and saved[0]==key and timing_quality(body)==0 and timing_quality(saved[1])==1:
   from bridge import parse
   def fingerprint(text):
    return [(r[0],''.join(n[0] for n in r[3])) for r in parse(text)]
   if fingerprint(body)==fingerprint(saved[1]):body=saved[1]
  yield key,body,saved!=[key,body]
 if saved:yield *saved,False

def release():
 if record_lock.acquire(blocking=False):
  try:
   record_index.clear();timing_quality.cache_clear();package_info.cache_clear()
  finally:record_lock.release()
