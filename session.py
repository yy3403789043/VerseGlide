"""Local line protocol. Child owns SMTC lifetimes and exits when stdin closes."""
import asyncio,base64,datetime,subprocess
from pathlib import Path
import os
CONFIG=Path(os.environ['LOCALAPPDATA'])/'VerseGlide'/'player13.txt'
def preferred():
 try:return CONFIG.read_text('utf-16-le').strip().rstrip('\0')
 except (OSError,UnicodeError):return ''
def encode(value):return base64.b64encode(value.encode()).decode('ascii')

from types import SimpleNamespace as Obj

class Session:
 source_app_user_model_id='';serial=0
 def __init__(self,manager):
  self.manager=manager;self.handlers={};self.track=None;self.netease=None
 def accept(self,line):
  pos,length,stamp,state,flags,*fields=line.split('\t')
  title,artist,album,source=[base64.b64decode(x).decode('utf8') for x in fields[:4]]
  self.source_app_user_model_id=source;self.serial=int(fields[4])
  song=(title,artist,album);changed=self.track!=song
  self.track=song;f=int(flags)
  # An unset WinRT DateTime is 1601-01-01, outside Windows CRT time.
  try:
   if int(stamp)<=0:raise ValueError
   updated=datetime.datetime.fromtimestamp(int(stamp)/1000,datetime.timezone.utc)
  except (OSError,ValueError,OverflowError):
   updated=datetime.datetime.now(datetime.timezone.utc)
  self.timeline=Obj(position=datetime.timedelta(milliseconds=int(pos)),end_time=datetime.timedelta(milliseconds=int(length)),last_updated_time=updated)
  if changed:self.netease=None
  if int(length)<=0:
   from sources import player
   if player(source)[0]=='网易云音乐':
    from netease import Clock
    if not self.netease:
     self.netease=Clock(song,int(state)==4)
     self.native_position=False
    self.native_position|=int(pos)>0
    self.netease.update(int(state)==4)
   else:self.netease=None
  else:self.netease=None
  self.info=Obj(playback_status=int(state),controls=Obj(is_playback_position_enabled=bool(f&1),is_play_enabled=bool(f&2),is_pause_enabled=bool(f&4)))
  for key,fn in tuple(self.handlers.items()):
   if changed or key!='media_properties_changed':fn(self,None)
 def __getattr__(self,name):
  if name.startswith('add_'):
   def add(fn):self.handlers[name[4:]]=fn;return name[4:]
   return add
  if name.startswith('remove_'):return lambda tok:self.handlers.pop(tok,None)
  raise AttributeError(name)
 @property
 def ncm_id(self):return self.netease.key if self.netease else None
 def get_timeline_properties(self):
  if self.netease:
   pos,length=self.netease.update(self.info.playback_status==4)
   if length:
    # Some clients omit only the duration. Preserve native seek reports.
    if self.native_position:
     self.timeline.end_time=datetime.timedelta(milliseconds=length)
     return self.timeline
    if self.manager is not None:
     pos=self.netease.follow_bar(self.handlers.get('timeline_properties_changed'))
    return Obj(position=datetime.timedelta(milliseconds=pos),end_time=datetime.timedelta(milliseconds=length),
               last_updated_time=datetime.datetime.now(datetime.timezone.utc))
  return self.timeline
 def get_playback_info(self):return self.info
 async def try_get_media_properties_async(self):
  t,a,b=self.track;return Obj(title=t,artist=a,album_title=b)
 async def try_skip_previous_async(self):return await self.manager.control(self.serial,1)
 async def try_toggle_play_pause_async(self):return await self.manager.control(self.serial,2)
 async def try_skip_next_async(self):return await self.manager.control(self.serial,3)
 async def try_play_async(self):return await self.manager.control(self.serial,4)
 async def try_pause_async(self):return await self.manager.control(self.serial,5)
 async def try_change_playback_position_async(self,ticks):return await self.manager.control(self.serial,10+ticks//10000)

class Manager:
 def __init__(self):
  self.session=None;self.ack=None;self.ready=asyncio.Event();self.proc=None;self.reader=None
 @classmethod
 async def request_async(cls):
  self=cls()
  self.pref=preferred()
  self.proc=await asyncio.create_subprocess_exec(str(Path(__file__).with_name('SessionHost.exe')),'run',encode(self.pref),
   stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
  self.reader=asyncio.create_task(self.listen())
  try:await asyncio.wait_for(self.ready.wait(),6)
  except BaseException:
   await self.close();raise
  return self
 async def listen(self):
  try:
   while True:
    data=await self.proc.stdout.readline()
    if not data:break
    line=data.decode('ascii').rstrip('\r\n')
    if line in ('ok','failed'):
     if self.ack and not self.ack.done():self.ack.set_result(line=='ok')
     continue
    if line=='-':self.session=None
    else:
     if self.session is None or self.session.serial!=int(line.rsplit("\t",1)[1]):self.session=Session(self)
     self.session.accept(line)
    self.ready.set()
  finally:
   self.ready.set()
   if self.ack and not self.ack.done():self.ack.set_result(False)
 def refresh(self):
  value=preferred()
  if value!=self.pref:
   self.pref=value
   self.proc.stdin.write(('@'+encode(value)+'\n').encode())
 async def control(self,serial,key):
  if self.reader.done() or self.session is None or self.session.serial!=serial:return False
  self.ack=asyncio.get_running_loop().create_future()
  self.proc.stdin.write(('%d:%d\n'%(serial,key)).encode())
  try:return await asyncio.wait_for(self.ack,4)
  except asyncio.TimeoutError:
   self.proc.terminate();return False
 async def wait_for_session(self):
  # listen() is the sole event-loop writer. A new session can wake the
  # idle bridge immediately, with a timeout for preferences and shutdown.
  if self.session is not None or self.reader.done():return
  self.ready.clear()
  try:await asyncio.wait_for(self.ready.wait(),.4)
  except asyncio.TimeoutError:pass
 def get_sessions(self):
  if self.reader.done():raise ConnectionError('Windows session host disconnected')
  return [self.session] if self.session else []
 async def close(self):
  if self.proc:
   self.proc.stdin.close()
   try:await asyncio.wait_for(self.proc.wait(),1)
   except asyncio.TimeoutError:
    self.proc.terminate();await self.proc.wait()
   if self.reader:await asyncio.gather(self.reader,return_exceptions=True)
