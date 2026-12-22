"""NetEase desktop builds that publish metadata but no SMTC timeline."""
import ctypes as c
import json, os, time
from pathlib import Path
from fallback import norm

DB=Path(os.environ['LOCALAPPDATA'])/'NetEase/CloudMusic/Library/webdb.dat'

def latest(path):
 # Windows' built-in SQLite. Read one record, never hold the player's DB open.
 lib=c.CDLL('winsqlite3.dll',winmode=0x800)
 db=c.c_void_p();stmt=c.c_void_p()
 lib.sqlite3_column_text.restype=c.c_char_p
 lib.sqlite3_column_int64.restype=c.c_int64
 sql=(b'SELECT playtime,id,jsonStr FROM historyTracks '
      b'WHERE rowid=(SELECT rowid FROM historyTracks ORDER BY playtime DESC LIMIT 1) '
      b'AND length(CAST(jsonStr AS BLOB)) BETWEEN 2 AND 262144')
 try:
  if lib.sqlite3_open_v2(str(path).encode(),c.byref(db),1,None):return
  if lib.sqlite3_prepare_v2(db,sql,-1,c.byref(stmt),None):return
  if lib.sqlite3_step(stmt)!=100:return
  return (lib.sqlite3_column_int64(stmt,0),lib.sqlite3_column_int64(stmt,1),
          json.loads(lib.sqlite3_column_text(stmt,2)))
 finally:
  if stmt:lib.sqlite3_finalize(stmt)
  if db:lib.sqlite3_close(db)

def match(track):
 try:
  rec=latest(DB)
  if not rec:return
  start,key,data=rec
  title,artist,album=map(norm,track)
  names=[norm(a['name']) for a in data['artists']]
  duration=int(data['duration'])
  if not title or not artist or not names or not names[0]:return
  if title!=norm(data['name']) or artist not in (names[0],''.join(names)):return
  if album and album!=norm(data['album']['name']):return
  if key<=0 or key!=int(data['id']) or not 5000<=duration<=3600000:return
  if not 0<start<=time.time()*1000+2000:return
  return start,str(key),duration
 except (OSError,AttributeError,ValueError,KeyError,TypeError,OverflowError,RecursionError):
  return

class Clock:
 def __init__(self,track,playing):
  self.track=track;self.playing=playing;self.checked=-100
  self.start=self.key=None;self.duration=self.position=0
  self.at=time.monotonic()
 def update(self,playing):
  now=time.monotonic()
  if self.playing:self.position+=(now-self.at)*1000
  self.at=now;self.playing=playing
  # Retry briefly while the client is committing a track change. Recheck on
  # repeat even when identical SMTC properties produce no new notification.
  if now-self.checked>=(3 if self.start else .6):
   self.checked=now
   row=match(self.track)
   if row and row[0]!=self.start:
    self.start,self.key,self.duration=row
    elapsed=time.time()*1000-self.start
    if elapsed<=self.duration:self.position=max(0,elapsed)
    elif self.position>=self.duration:self.position=0
  return min(self.position,self.duration),self.duration
