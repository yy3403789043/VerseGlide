"""Provider selection. Query only by public metadata, never send file locations or audio."""
import io,gzip,json,os,re,time,threading,functools,transport,urllib.parse,urllib.error
from pathlib import Path
import xml.etree.ElementTree as ET
import fallback as f
from fallback import fold,title,artists
NCM=f.STATE/'no-netease.flag'
AMLL=f.STATE/'no-amll.flag'
FOLDER=f.STATE/'歌词'
INDEX=Path(__file__).with_name('amll.json.gz')
requests=received=0
cooldown={}
hold={}
access=threading.Lock()
PLAYERS=[
 ('appleinc.applemusicwin_', 'Apple Music','AppleMusic.exe'),
 ('cloudmusic','网易云音乐','cloudmusic.exe'),('netease.cloudmusic','网易云音乐','cloudmusic.exe'),
 ('qqmusic','QQ 音乐','QQMusic.exe'),('spotify','Spotify','Spotify.exe'),
 ('sodamusic','汽水音乐','SodaMusic.exe'),('kugou','酷狗音乐','KuGou.exe'),
 ('kuwo','酷我音乐','KwMusic.exe'),('zunemusic','媒体播放器','Microsoft.Media.Player.exe'),
 ('foobar2000','foobar2000','foobar2000.exe'),('musicbee','MusicBee','MusicBee.exe'),
 ('aimp','AIMP','AIMP.exe'),('itunes','iTunes','iTunes.exe'),('tidal','TIDAL','TIDAL.exe'),
 ('lx-music','洛雪音乐','lx-music-desktop.exe'),('listen1','Listen 1','Listen1.exe'),
 ('yesplaymusic','YesPlayMusic','YesPlayMusic.exe'),('musicplayer2','MusicPlayer2','MusicPlayer2.exe'),
 ('amazonmusic','Amazon Music','Amazon Music.exe'),
 ('qobuz','Qobuz','Qobuz.exe'),('deezer','Deezer','Deezer.exe'),('wmplayer','Windows Media Player','wmplayer.exe'),
 ('vlc','VLC','vlc.exe'),('potplayer','PotPlayer','PotPlayerMini64.exe')]
def player(source):
 raw=source.strip().lower()
 browser=any(k in raw for k in ('chrome','msedge','firefox','opera','brave','browser','vivaldi','360se','arc.exe','webview','chromium','safari','edge_','waterfox','librewolf','yandex','duckduckgo','zen.exe','iexplore','360chrome'))
 if browser:return ('浏览器','',False)
 packages={
  'zunemusic':('microsoft.zunemusic_',),
  'spotify':('spotifyab.spotifymusic_',),
  'amazonmusic':('amazonmobilellc.amazonmusic_',),
  'tidal':('tidalmusicas.tidal_',),
  'deezer':('deezer.deezermusic_',),
  'qqmusic':('tencent.qqmusic_',),
  'cloudmusic':('netease.cloudmusic_',),
 }
 raw=re.split(r'[\\/]',raw)[-1]
 for part,label,exe in PLAYERS:
  aliases=(part,exe.lower(),exe.lower().removesuffix('.exe'))
  prefixes=packages.get(part,())+(part.rstrip('_')+'_',)
  if raw in aliases or raw.startswith(prefixes):return label,exe,True
 name=re.split(r'[\\/!]',source)[-1][:66]
 exe=name if re.fullmatch(r'[\w .()-]{1,70}\.exe',name,re.I) else ''
 return name or '系统媒体',exe,False

def read_file(p):
 if p.stat().st_size>1024*1024:return ''
 data=p.read_bytes()
 if data.startswith((b'\xff\xfe',b'\xfe\xff')):return data.decode('utf16')
 try:return data.decode('utf-8-sig')
 except UnicodeDecodeError:return data.decode('gb18030')
def player_folder(label):
 # Use only labels defined above, never an untrusted session or executable path.
 if label and any(label==name for _,name,_ in PLAYERS):return FOLDER/label

def local_paths(song,folder_override=None):
 t,a,album,d=song
 names=[a+' - '+t,t+' - '+a]
 if not a:names=[t]
 folders=(folder_override,) if folder_override else (FOLDER,Path.home()/'Music'/'Lyrics',Path.home()/'Music'/'歌词')
 for folder in folders:
  if not folder.is_dir():continue
  for name in names:
   if len(name)>200 or re.search(r'[\\/:*?"<>|\x00]',name):continue
   for ext in ('ttml','yrc','lrc'):
    path=folder/(name+'.'+ext)
    yield ext,path

def local(song,folder_override=None):
 for ext,path in local_paths(song,folder_override):
  try:
   if path.is_file():yield ext,read_file(path)
  except (OSError,UnicodeError):pass

def local_stamp(song,label):
 # A cover download or a file for a different track does not invalidate
 # an in-flight request. Check only candidate paths inside the watched tree.
 info=[]
 for folder in (player_folder(label),FOLDER):
  if folder is None:continue
  for _,path in local_paths(song,folder):
   try:st=path.stat()
   except OSError:continue
   info.append((path,st.st_size,st.st_mtime_ns,st.st_ctime_ns))
 return tuple(info)

def timed(body,d):
 # Keep plain lines in mixed files. A broken syllable must not erase text.
 root=ET.Element('tt');parent=ET.SubElement(root,'body')
 def stamp(t):return f'{t/1000:.3f}'
 def emit(start,end,notes,text):
  if not text.strip() or not 0<=start<d or end<=start or end>d+3000:return
  row=ET.SubElement(parent,'p',begin=stamp(start),end=stamp(min(d,end)))
  if not notes or any(not 0<=x<y<=d+3000 or x>=d for x,y,w in notes if w.strip()):
   row.text=text
   return
  for x,y,word in notes:
   if word.strip():ET.SubElement(row,'span',begin=stamp(x),end=stamp(min(y,d))).text=word
 def ms(a,b,c):return (int(a)*60+int(b))*1000+int((c or '').ljust(3,'0'))
 line_tag=re.compile(r'\[(\d{1,3}):(\d\d)(?:[.:](\d{1,3}))?\]')
 word_tag=re.compile(r'<(\d{1,3}):(\d\d)(?:[.:](\d{1,3}))?>')
 ytag=re.compile(r'\((\d{1,9}),(\d{1,9}),-?\d+\)')
 elrc={};enhanced=False
 for raw in body.splitlines()[:2500]:
  if len(raw)>4096:continue
  m=re.match(r'^\[(\d{1,9}),(\d{1,9})\]',raw)
  if m:
   start,length=map(int,m.groups())
   payload=raw[m.end():];marks=list(ytag.finditer(payload))
   if not marks:continue
   notes=[(int(k[1]),int(k[1])+int(k[2]),payload[k.end():marks[j+1].start() if j+1<len(marks) else None]) for j,k in enumerate(marks)]
   if payload[:marks[0].start()].strip():notes=[]
   emit(start,start+length,notes,ytag.sub('',payload))
   continue
  if not line_tag.match(raw):continue
  payload=line_tag.sub('',raw)
  if not payload.strip():continue
  marks=list(word_tag.finditer(payload))
  text=word_tag.sub('',payload)
  if not text.strip():continue
  enhanced|=bool(marks)
  for index,tag in enumerate(line_tag.finditer(raw)):
   if index>=32:break
   start=ms(*tag.groups())
   if start>=d:continue
   notes=[]
   if index:elrc.setdefault(start,([],text));continue
   if marks and payload[:marks[0].start()].strip():notes.append((start,payload[:marks[0].start()]))
   for j,k in enumerate(marks):
    notes.append((ms(*k.groups()),payload[k.end():marks[j+1].start() if j+1<len(marks) else None]))
   elrc.setdefault(start,(notes,text))
   if len(elrc)>1500:return
 if enhanced:
  starts=sorted(elrc)
  for i,start in enumerate(starts):
   notes,text=elrc[start]
   end=starts[i+1] if i+1<len(starts) else d
   if notes and not notes[-1][1].strip() and notes[-1][0]>start:end=min(end,notes[-1][0])
   spans=[(x,notes[j+1][0] if j+1<len(notes) else min(end,x+600),w) for j,(x,w) in enumerate(notes)]
   emit(start,end,spans,text)
 if len(parent):return ET.tostring(root,encoding='unicode')

class TitleIndex:
 # Each top-level key starts on a new line. Keep the UTF-8 bytes, parse
 # only the matching postings, and never retain thousands of Python lists.
 def __init__(self,raw):self.raw=raw
 def get(self,key,default=None):
  prefix=b'\n'+json.dumps(key,ensure_ascii=False).encode()+b':'
  start=self.raw.find(prefix)
  if start<0:return default
  start+=len(prefix)
  end=self.raw.find(b'\n',start)
  if end<0:return default
  try:
   values=json.loads(self.raw[start:end].removesuffix(b','))
   return values if isinstance(values,list) else default
  except (ValueError,RecursionError):return default

@functools.lru_cache(1)
def index():
 try:
  with gzip.open(INDEX,'rb') as f:raw=f.read(24*1024*1024+1)
  if len(raw)>24*1024*1024:return {}
  if raw.startswith(b'{\n"') and raw.endswith(b'\n}'):return TitleIndex(raw)
  data=json.loads(raw)  # Older builds / source checkouts
  return data if isinstance(data,dict) else {}
 except (ValueError,OSError,EOFError,RecursionError):return {}
def file_for(song,apple_id=None,ncm_id=None,alternate=False):
 t,a,album,d=song
 if not a:return
 options=[];unique=[]
 for filename,artist,albums,ids,nids in index().get(title(t),[]):
  if not re.fullmatch(r'[\w-]+\.ttml',filename,re.ASCII):continue
  if (apple_id and apple_id in ids) or (ncm_id and ncm_id in nids):return filename
  matches=fold(a) in artist or artists(a)==set(artist) or fold(a)==''.join(artist)
  if matches and fold(album) and fold(album) in albums:options.append(filename)
  if matches and (len(artist)==1 or artists(a)==set(artist) or fold(a)==''.join(artist)):
   if not re.search(r'live|remix|现场|伴奏|翻唱|演唱会|acoustic|instrumental|karaoke|remaster|spedup|slowed',fold(album)+''.join(albums)):
    unique.append(filename)
 if not options and alternate and len(set(unique))==1:return unique[0]
 if len(set(options))==1:return options[0]
def choose(song,records):
 t,a,album,d=song;result=[]
 for r in records:
  try:
   diff=abs(int(r['duration'])-d);key=str(r['id'])
   if not key.isdigit() or diff>1800 or title(r['name'])!=title(t):continue
   artist=' & '.join(z['name'] for z in r['artists'])
   if not f.same_artist(a,artist):continue
   name=r.get('album',{}).get('name','')
   exact=bool(album and fold(album)==fold(name))
   if not exact and (diff>1050 or re.search(r'\blive\b|伴奏|演唱会|现场|翻唱|remix',name,re.I)):continue
   result.append(((exact,fold(a)==fold(artist),-diff),key))
  except (KeyError,ValueError,TypeError,AttributeError):pass
 result.sort(reverse=True)
 if result and (len(result)==1 or result[0][0]!=result[1][0]):return result[0][1]

def existing_zh(lyrics,d,word_timing):
 # Use translations only when the response pairs them with an original cue.
 # Never infer alignment from the order of the lines.
 def text(name):
  part=lyrics.get(name)
  value=part.get('lyric') if isinstance(part,dict) else None
  return value if isinstance(value,str) else ''
 def times(name):
  return {row[0]:row[3][0][0] for row in f.parse(text(name),d)}
 paired={}
 if word_timing and text('ytlrc'):
  paired=times('ytlrc')
 normal=times('tlyric')
 if not paired and not normal:return {}
 result={}
 def add(start,original,value):
  normalized=fold(original)
  if normalized and value and len(value)<=96 and re.search('[\u3400-\u9fff]',value) and not re.search('[\u3040-\u30ff\uac00-\ud7af]',value):
   result.setdefault(str(start),[normalized,value])
 if paired:
  for raw in text('yrc').splitlines()[:2500]:
   m=re.match(r'^\[(\d{1,9}),(\d{1,9})\]',raw)
   if m and len(raw)<4096:
    t=int(m[1])
    add(t,re.sub(r'\(\d+,\d+,-?\d+\)','',raw[m.end():]),paired.get(t))
 if normal:
  for t,original in times('lrc').items():add(t,original,normal.get(t))
 return result

def enabled(provider):return not (AMLL if provider=='amll' else NCM).exists()
def get(provider,url,active):
 global requests,received
 if f.OFF.exists() or not enabled(provider) or not active():return
 req=transport.request(url,headers={'User-Agent':'VerseGlide/0.1 (desktop player)','Accept-Encoding':'gzip'},active=active)
 requests+=1
 with transport.urlopen(req,timeout=3.5) as r:
  data=r.read(768*1024+1);received+=len(data)
  if len(data)>768*1024:raise ValueError('size')
  if r.headers.get('Content-Encoding','')=='gzip':
   with gzip.GzipFile(fileobj=io.BytesIO(data)) as src:data=src.read(1024*1024+1)
  if len(data)>1024*1024:raise ValueError('size')
  if not active() or f.OFF.exists() or not enabled(provider):return
  return data.decode('utf-8-sig')
def fetch(song,provider,active,apple_id=None,ncm_id=None):
 if not f.safe(song) or not enabled(provider) or not active():return
 saved=f.read(song,provider)
 if saved and (provider!='ncm' or not ncm_id or saved[0]==ncm_id):return saved
 if f.OFF.exists():return
 name=file_for(song,apple_id,ncm_id) if provider=='amll' else ''
 verify_tail=False
 if provider=='amll' and not name:
  name=file_for(song,apple_id,ncm_id,alternate=True)
  if not name:return
  verify_tail=True
 with access:
  now=time.monotonic();key=(song,provider,name,ncm_id)
  if not active() or cooldown.get(provider,0)>now or hold.get(key,0)>now:return
  if len(hold)>256:hold.pop(next(iter(hold)))
  hold[key]=now+3600
  try:
   if provider=='amll':
    body=get(provider,'https://raw.githubusercontent.com/amll-dev/amll-ttml-db/main/raw-lyrics/'+name,active)
    if not body or not re.search(r'<tt(?:\s|>)',body) or '<!DOCTYPE' in body.upper():return
    doc=ET.fromstring(body)
    ends=[node.get('end') for node in doc.findall('.//{*}body//{*}p') if node.get('end')]
    if not ends:ends=[node.get('end') for node in doc.findall('.//{*}body//{*}span') if node.get('end')]
    def seconds(value):
     if value.strip().endswith("ms"):return float(value.strip()[:-2])/1000
     result=0.
     for chunk in value.rstrip('s').split(':'):result=result*60+float(chunk)
     return result
    if not ends:return
    gap=song[3]-max(seconds(t) for t in ends)*1000
    if not gap>=-1000 or (verify_tail and gap>min(5000,song[3]*.04)):return
    result=(name.split('-')[0],body)
   else:
    t,a,_,d=song
    track=ncm_id
    if not track or not re.fullmatch(r'[1-9][0-9]{0,18}',str(track)):
     clean=re.sub(r'\s*[\[(](?:feat\.?|ft\.?|featuring)\s+.*?[)\]]','',t,flags=re.I)
     args=dict(s=f.han(clean+' '+a),type=1,limit=12,offset=0)
     raw=get(provider,'https://music.163.com/api/search/get/web?'+urllib.parse.urlencode(args),active)
     if not raw:return
     data=json.loads(raw)
     if data.get('code')!=200:raise ValueError('catalog')
     track=choose(song,data.get('result',{}).get('songs',[]))
     if not track:return
    track=str(track)
    raw=get(provider,'https://music.163.com/api/song/lyric/v1?id='+track+'&lv=-1&kv=-1&tv=-1&yv=-1&rv=-1&ytv=-1&yrv=-1',active)
    if not raw:return
    lyrics=json.loads(raw)
    if lyrics.get('code',200)!=200:raise ValueError('lyrics temporarily unavailable')
    def lyric_text(name):
     value=lyrics.get(name)
     text=value.get('lyric') if isinstance(value,dict) else None
     return text if isinstance(text,str) else ''
    yrc,lrc=lyric_text('yrc'),lyric_text('lrc')
    score=timed(yrc,d) if yrc else None
    body=yrc if score and ('<span ' in score or not f.parse(lrc,d)) else lrc
    if not body or (body==lrc and not f.parse(body,d)):return
    result=(track,body)
    if enabled(provider) and active() and not f.OFF.exists():
     pairs=existing_zh(lyrics,d,body==yrc)
     if pairs:f.save(song,'ncmzh',track,json.dumps(pairs,ensure_ascii=False,separators=(',',':')))
   if active() and enabled(provider) and not f.OFF.exists():
    f.save(song,provider,*result)
    return result
  except (OSError,ValueError,KeyError,TypeError,AttributeError,ET.ParseError,EOFError,RecursionError) as e:
   if getattr(e,'code',0)!=429 and (not active() or f.OFF.exists() or not enabled(provider)):return
   cooldown[provider]=now+(180 if getattr(e,'code',0)==429 else 45)
   hold[key]=cooldown[provider]
  finally:
   # A canceled download is not a negative search result. A quick switch
   # back to the same song must be able to retry immediately.
   if not active() or f.OFF.exists() or not enabled(provider):hold.pop(key,None)
