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
  # SMTC may list only the first artist while the main window credits
  # all performers. Accept only the two variants verified by this record.
  titles=frozenset((title+names[0],title+''.join(names)))
  return start,str(key),duration,titles
 except (OSError,AttributeError,ValueError,KeyError,TypeError,OverflowError,RecursionError):
  return

class Clock:
 def __init__(self,track,playing):
  self.track=track;self.playing=playing;self.checked=-100
  self.start=self.key=None;self.duration=self.position=0;self.titles=frozenset()
  self.at=time.monotonic()
  self.reset_bar()
 def reset_bar(self):
  from types import SimpleNamespace
  self.token=SimpleNamespace(confirm=False);self.reading=self.pending=None;self.changed=self.at
 def update(self,playing):
  now=time.monotonic()
  if self.playing:self.position+=(now-self.at)*1000
  self.at=now
  if self.playing!=playing:self.reset_bar()
  self.playing=playing
  # Retry briefly while the client is committing a track change. Recheck on
  # repeat even when identical SMTC properties produce no new notification.
  if now-self.checked>=(3 if self.start else .6):
   self.checked=now
   row=match(self.track)
   if row and row[0]!=self.start:
    self.reset_bar()
    self.start,self.key,self.duration,self.titles=row
    elapsed=time.time()*1000-self.start
    if elapsed<=self.duration:self.position=max(0,elapsed)
    elif self.position>=self.duration:self.position=0
  return min(self.position,self.duration),self.duration
 def calibrate(self,report,now):
  """Re-anchor on a verified jump, not on every one-second progress step."""
  if not report:return
  stamp,ratio,width=report
  last=self.reading
  if (not 0<=ratio<=1 or width<300 or not 0<=now-stamp<1 or
      stamp<self.changed or (last and stamp<=last[0])):return
  # The UI uses the whole seconds shown by its mm:ss duration, not the
  # subsecond tail in the catalog. Keeping that tail produces growing drift.
  raw=ratio*(self.duration//1000*1000)
  age=1000*(now-stamp) if self.playing else 0
  pixel=self.duration/width
  delta=raw+age-self.position
  self.reading=(stamp,raw)
  if last and abs(raw-last[1])<.45*pixel:
   # Re-reading a frozen frame must not rewind the clock repeatedly.
   if not self.pending:return
  # At rest the visible position is authoritative. During playback the
  # rail may legitimately lag the audio by one whole display update.
  tolerance=max(360,1.3*pixel)
  if delta>tolerance or delta < -tolerance-(1050 if self.playing else 0):
   if self.pending:
    when,seen=self.pending
    diff=raw-seen
    if stamp-when<1.1 and -tolerance<=diff<=1250+tolerance:
     self.position=raw+age
     if abs(diff)<tolerance and self.playing:self.position+=(stamp-when)*1000
     self.pending=None
     return
   self.pending=(stamp,raw)
   return
  self.pending=None
  if self.playing and last:
   gap=stamp-last[0]
   # Observe the edge between successive rail ticks. Midpoint interpolation
   # removes most of the display delay without snapping short syllables.
   if 0<gap<.42 and 550<raw-last[1]<1460:
    error=delta+500*gap
    if abs(error)>max(105,.52*pixel):
     self.position+=max(-155,min(155,error*.52))

 def follow_bar(self,notify):
  if not self.start:return
  try:
   from netease_bar import sample
   report=sample(self.token,self.titles,self.playing,self.duration,notify)
  except (OSError,ImportError,RuntimeError,AttributeError):
   report=None
  self.calibrate(report,self.at)
  self.token.confirm=self.pending is not None and self.at-self.pending[0]<.7
  self.position=min(self.duration,max(0.,self.position))
  return self.position
