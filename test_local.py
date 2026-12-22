"""Local integration checks. Never send transport commands to the player's real session."""
import asyncio,datetime,types,time,struct
from unittest.mock import patch
import bridge as b
class Sim:
 source_app_user_model_id='AppleInc.AppleMusicWin_example'
 sequence=[(5,4),(6,4),(6,5),(6,5),(6,4),(94,4),(17,4),(17,5)]
 def __init__(self):self.ticks=[];self.i=-1
 def alive(self):return self.i<len(self.sequence)-1
 def get_sessions(self):return [self]
 def get_timeline_properties(self):
  self.i+=1
  return types.SimpleNamespace(position=datetime.timedelta(seconds=self.sequence[self.i][0]),end_time=datetime.timedelta(seconds=200),last_updated_time=datetime.datetime.now(datetime.timezone.utc))
 async def try_get_media_properties_async(self):
  return types.SimpleNamespace(title='sample',artist='test — record',album_title='')
 def get_playback_info(self):return types.SimpleNamespace(playback_status=self.sequence[self.i][1])
 def publish(self,*args):pass
 def clock(self,ts,pos,speed):self.ticks.append((round(pos),speed))
async def playback():
 s=Sim()
 class M:
  @staticmethod
  async def request_async():return s
 with patch.object(b,'Manager',M),patch.object(b,'load',return_value=None):
  await b.run(s)
 print('simulated transport',s.ticks)
 assert [r for _,r in s.ticks]==[1,1,0,0,1,1,1,0]
 assert s.ticks[2]==s.ticks[3] and 95000<s.ticks[5][0]<96000 and 18000<s.ticks[6][0]<19000

async def controls():
 from unittest.mock import AsyncMock
 c=types.SimpleNamespace(is_playback_position_enabled=False,is_play_pause_toggle_enabled=True)
 session=types.SimpleNamespace(get_playback_info=lambda:types.SimpleNamespace(controls=c,playback_status=4))
 names=['try_skip_previous_async','try_toggle_play_pause_async','try_skip_next_async','try_change_playback_position_async']
 for name in names:setattr(session,name,AsyncMock(return_value=True))
 link=types.SimpleNamespace(mem=bytearray(64))
 for code in [1,2,3,4,4]:
  struct.pack_into('<II',link.mem,40,code,33000)
  assert bool(await b.Link.command(link,session))==(code!=4 or c.is_playback_position_enabled)
  assert struct.unpack_from('<I',link.mem,40)==(0,)
  if code==4:c.is_playback_position_enabled=True
 for name in names[:3]:getattr(session,name).assert_awaited_once_with()
 session.try_change_playback_position_async.assert_awaited_once_with(330000000)
 print('transport commands / seek gating OK')

def wrap_regressions():
 for value in ['word '*110,'很長的歌詞。'*50,'q'*500,'s '*160]:
  for timed in (True,False):
   blocks=list(b.pages(0,15000,timed,[(value,0,15000,1)]))
   assert ''.join(value.split())==''.join(''.join(n[0].split())for row in blocks for n in row[3])
   assert all(row[4]<=b.COLUMN+.0001 for row in blocks)
   assert all(x[1]==y[0] for x,y in zip(blocks,blocks[1:]))
def check_clock():
 from ticker import PlaybackClock
 c=PlaybackClock()
 assert c.observe(20,0,True,0)==20
 assert c.observe(2320,1000,True,2300)==2320
 c.observe(3350,2000,True,3320)
 assert c.at(7340)==7340
 assert c.observe(7360,3000,True,7320)==7360 and c.reason=='late'
 assert c.observe(7400,7000,True,7360)==7400 and c.reason=='burst'
 assert abs(c.observe(8300,7000,True,8290)-8300)<20
 paused=c.observe(8500,7000,False,8450)
 assert c.at(28888)==paused
 assert paused==8450
 assert c.observe(29000,7000,True,28960)==paused+40
 assert c.observe(29030,7000,True,29030)==paused+70 and c.reason=='resume-echo'
 assert c.observe(30000,70000,True,29960)>71000 and c.reason=='seek'
 assert c.observe(30100,0,True,30070)==30
 assert c.observe(30500,42065,True,30490)==42075
 d=PlaybackClock()
 data=[]
 for i in range(180):
  stamp=1012*i
  raw=int((stamp+26800)/1000)*1000
  data.append(d.observe(stamp+30,raw,True,stamp)-stamp-30)
 assert max(data)-min(data)>120
 assert abs(data[-1]-27800)<120
 assert d.observe(stamp+90,100,True,stamp-3200)==d.at(stamp+90) and d.reason=='stale'
 e=PlaybackClock()
 e.observe(0,0,True,0);e.observe(2300,1000,True,2300)
 assert e.observe(6500,2000,True,6500)==6500 and e.reason=='late'
 assert e.observe(6850,2000,True,6500)==6850 and e.reason=='late'
 assert e.observe(7000,6000,True,7000)==7000 and e.reason=='burst'
 print('clock / pause / delayed packets / phase recovery OK')
def beat_test():
 for spacing in (500,625,800):
  notes=[('x',i*spacing+75,i*spacing+275,0) for i in range(100)]
  period,phase=b.cadence([(0,100*spacing,True,notes)])
  assert abs(period-spacing)<1 and abs(phase-75)<1,(period,phase)
 assert b.cadence([])[0]==730
 print('tempo and phase OK')
def key_matching():
 doc="""<tt xmlns="http://www.w3.org/ns/ttml" xmlns:i="urn:test">
 <head><translations><translation xml:lang="zh-Hans">
 <text for="L2">乙</text><text for="L1">甲</text></translation></translations></head>
 <body><p i:key="L1" begin="1" end="2">Same</p><p i:key="L2" begin="2" end="3">Same</p></body></tt>"""
 lines=b.parse(doc)
 assert b.translations('0',doc,lines)[0]=={1000:'甲',2000:'乙'}
 assert not b.translations('demo',doc.replace('zh-Hans','fr'),lines)[0]
 print('out-of-order translation keys / missing fallback OK')

async def notifications():
 signals=b.SessionSignals()
 class Session:
  def add_timeline_properties_changed(self,f):self.fn=f;return 3
  def remove_timeline_properties_changed(self,t):assert t==3;self.fn=None
 x=Session();signals.bind(x)
 await asyncio.to_thread(x.fn,None,None)
 await asyncio.wait_for(signals.wake.wait(),.1)
 signals.bind(None);assert x.fn is None
 print('cross-thread timeline event and detach OK')
if __name__=='__main__':
 beat_test();key_matching();asyncio.run(notifications());wrap_regressions();asyncio.run(playback());asyncio.run(controls());check_clock()
