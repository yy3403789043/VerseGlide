"""Select translated lyrics without changing the original content or its timestamps."""
from pathlib import Path
import hashlib,json,re
import xml.etree.ElementTree as ET
import fallback,sources

# Index follows languages[] in options.h. Do not reorder saved IDs.
CODES=('zh-Hans','zh-Hant','en','ja','ko','fr','de','es','pt','it','ru','vi')
NAMES=('简体中文','繁体中文','英语','日语','韩语','法语','德语','西班牙语','葡萄牙语','意大利语','俄语','越南语')
LANG='{http://www.w3.org/XML/1998/namespace}lang'
HAN=re.compile(r'[\u3400-\u9fff\uf900-\ufaff]')
EAST=re.compile(r'[\u3040-\u30ff\uac00-\ud7af]')
def index(style):
 value=(style>>16)&255
 return value if value<len(CODES) else 0
def tag(value):
 parts=(value or '').casefold().replace('_','-').split('-')
 if parts[0] in ('zh','cmn','yue'):
  if any(p in ('hant','tw','hk','mo') for p in parts):return 'zh-Hant'
  if any(p in ('hans','cn','sg','my') for p in parts):return 'zh-Hans'
  return 'zh'
 return parts[0]
def score(code,target):
 if target==code:return 3
 if target.startswith('zh') and code.startswith('zh'):return 2 if code=='zh' else 1
 return 0
def skip(raw,original,target):
 if target.startswith('zh'):
  if not HAN.search(raw) or EAST.search(raw):return False
  if original.startswith('zh'):return True
  if original in ('ja','ko'):return False
  han=len(HAN.findall(raw))
  return han>=sum(c.isalpha() and not HAN.match(c) for c in raw)
 return original==target
def filtered(raw,text,original,target,track):
 if not isinstance(text,str):return ''
 text=' '.join(text.split())
 if not text or skip(raw,original,target) or fallback.fold(text)==fallback.fold(raw):return ''
 if target.startswith('zh') and target!=track:text=fallback.han(text,target=='zh-Hant')
 return text if len(text)<=96 else ''
def sidecar(song,target,folder=None):
 if not song:return {}
 title,artist=song[:2]
 name=artist+' - '+title if artist else title
 if len(name)>200 or re.search(r'[\\/:*?"<>|\x00]',name):return {}
 codes=(target,'zh') if target.startswith('zh') else (target,)
 for code in codes:
  path=(folder or sources.FOLDER)/(name+'.'+code+'.lrc')
  try:
   if not path.is_file():continue
   body=sources.read_file(path)
   return {a:(notes[0][0],code) for a,_,_,notes in fallback.parse(body,song[3])}
  except (OSError,UnicodeError,ValueError):continue
 return {}
def matched_zh(song,track_id):
 if not song or not sources.enabled('ncm'):return {}
 cached=fallback.read(song,'ncmzh')
 if not cached or str(cached[0])!=str(track_id):return {}
 try:
  rows=json.loads(cached[1])
  return {int(k):(v[0],v[1]) for k,v in rows.items() if k.isdigit() and isinstance(v,list) and len(v)==2 and all(isinstance(s,str) for s in v)}
 except (AttributeError,ValueError,RecursionError):return {}

def select(key,txt,lines,target_id,song,tm,role,pages,provider=None,folder=None):
 target=CODES[target_id];name=NAMES[target_id]
 by_key={};result={};originals={};language=''
 if txt:
  root=ET.fromstring(txt)
  language=tag(root.get(LANG))
  def visit(node,inherited):
   source=tag(node.get(LANG)) or inherited
   if node.tag.rsplit('}',1)[-1]=='p' and node.get('begin'):
    start=tm(node.get('begin'))
    originals.setdefault(start,source)
    lid=next((v for k,v in node.attrib.items() if k.split('}')[-1]=='key'),None)
    best=by_key.get(lid,(0,'',''))
    for n in node:
     if role(n)!='x-translation':continue
     value=''.join(n.itertext()).strip()
     code=tag(n.get(LANG))
     if not code and HAN.search(value) and not EAST.search(value):code='zh'
     rank=score(code,target)
     if value and rank>best[0]:best=(rank,value,code)
    if best[0]:result.setdefault(start,best[1:])
    return
   for child in node:visit(child,source)
  for group in root.findall('.//{*}translations/{*}translation'):
   code=tag(group.get(LANG));rank=score(code,target)
   if not rank:continue
   for node in group.findall('{*}text'):
    lid=node.get('for')
    if not lid or by_key.get(lid,(0,))[0]>=rank:continue
    val=(node.text or '')+''.join(('' if role(c)=='x-bg' else ''.join(c.itertext()))+(c.tail or '') for c in node)
    if val.strip():by_key[lid]=(rank,val,code)
  for body in root.findall('.//{*}body'):visit(body,language)
 extra=sidecar(song,target,folder)
 saved_zh=matched_zh(song,key) if provider=='网易云音乐' and target.startswith('zh') else {}
 by_time={};used=set();hidden=0
 for line in lines:
  start=line[0];raw=''.join(x[0] for x in line[3])
  original=originals.get(start,language)
  if skip(raw,original,target):hidden+=1;continue
  options=[]
  if start in result:options.append(('内嵌译文 · '+name,*result[start]))
  if start in extra:options.append(('本机译文 · '+name,*extra[start]))
  if start in saved_zh and saved_zh[start][0]==fallback.fold(raw):
   options.append(('网易云译文',saved_zh[start][1],'zh'))
  for label,value,code in options:
   text=filtered(raw,value,original,target,code)
   if not text:continue
   for page in pages(*line):by_time[page[0]]=text
   used.add(label);break
 detail=' + '.join(sorted(used)) if used else ('原词同语种' if hidden and (hidden==len(lines) or (language.startswith('zh') and target.startswith('zh'))) else '暂无'+name+'译文')
 return by_time,detail
