"""No account, playback controls, user database or network required."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json,sqlite3
import netease as nc, session, sources as src, fallback as f

def sample(state=4,title='月光',source='cloudmusic.exe',pos=0,duration=0,stamp=-11644473600000):
 return '\t'.join([str(pos),str(duration),str(stamp),str(state),'4',
   *map(session.encode,(title,'歌手','',source)),'1'])

def run(root):
 path=root/'播放记录.dat'
 song=('月光','歌手','',180000)
 record=dict(name=song[0],artists=[dict(name=song[1])],id=123,duration=song[3])
 with sqlite3.connect(path) as db:
  db.execute('create table historyTracks(playtime integer,id integer,jsonStr text)')
  db.execute('insert into historyTracks values(980000,123,?)',(json.dumps(record),))
 db.close()
 raw=path.read_bytes()
 with patch.object(nc,'DB',path),patch.object(nc.time,'time',return_value=1000) as wall,patch.object(nc.time,'monotonic',return_value=100) as mono:
  assert not nc.match(('月光','别人',''))
  s=session.Session(None)
  s.accept(sample())
  def current():
   q=s.get_timeline_properties()
   return round(q.position.total_seconds()*1000),round(q.end_time.total_seconds()*1000)
  assert s.ncm_id=='123' and current()==(20000,180000)
  mono.return_value=101
  s.accept(sample(5))
  mono.return_value=111
  assert current()==(21000,180000)
  s.accept(sample())
  mono.return_value=112
  assert current()==(22000,180000)
  assert raw==path.read_bytes()
  with sqlite3.connect(path) as db:db.execute('update historyTracks set playtime=1014000')
  db.close()
  wall.return_value=1015;mono.return_value=115
  assert current()==(1000,180000)
  s.accept(sample(title='新歌'))
  assert not s.ncm_id and current()==(0,0)
  with patch.object(nc,'latest',side_effect=AssertionError):
   s.accept(sample(pos=3456,duration=180000))
   assert current()==(3456,180000) and not s.ncm_id
   s.accept(sample(source='Spotify.exe',stamp=10**27))
   assert current()==(0,0) and not s.ncm_id
  s.accept(sample(pos=4521,duration=0))
  assert current()==(4521,180000) and s.ncm_id=='123'
  s.accept(sample(pos=0,duration=0))
  assert current()==(0,180000)
  s.accept(sample(source='Spotify.exe'))
  path.write_bytes(b'invalid')
  s.accept(sample())
  assert not s.ncm_id and current()==(0,0)
 with patch.multiple(f,ROOT=root/'songs',OFF=root/'offline'),patch.multiple(src,NCM=root/'disabled',hold={},cooldown={}),patch.object(src,'get') as get:
  f.save(song,'ncm','456','[00:01.00]old')
  f.OFF.touch()
  assert not src.fetch(song,'ncm',lambda:True,ncm_id='123')
  get.assert_not_called()
  f.OFF.unlink()
  get.return_value=json.dumps(dict(lrc=dict(lyric='[00:01.00]a\n[00:03.00]b')))
  assert src.fetch(song,'ncm',lambda:True,ncm_id='123')[0]=='123'
  assert get.call_count==1 and '/lyric/v1?id=123&' in get.call_args.args[1]
  get.return_value=json.dumps(dict(code=503))
  assert not src.fetch(song,'ncm',lambda:True,ncm_id='888')
  get.return_value=json.dumps(dict(lrc=dict(lyric='[00:01.00]line'),yrc=dict(lyric='[1000,1500](1000,0,0)bad')))
  with patch.object(src.time,'monotonic',return_value=src.time.monotonic()+50):
   assert src.fetch(song,'ncm',lambda:True,ncm_id='888')==('888','[00:01.00]line')
 print('NetEase missing timeline, pause, repeat, track change, valid SMTC, invalid DB, exact ID and offline OK')


def malformed():
 import bridge
 def decode(line):
  return [(r[2],''.join(z[0] for z in r[3])) for r in bridge.parse(src.timed(line,10000))]
 assert decode('[1000,1500](1000,400,0)first(1400,0,0)second')==[(False,'firstsecond')]
 assert decode('[1000,1500](12000,300,0)text')==[(False,'text')]
 assert decode('[00:01.00]One <00:01.50>two <00:02.00>three\n[00:04.50]Four')==[(True,'One two three'),(False,'Four')]
 assert decode('[00:01.00]a\n[00:02.00]b<00:02.60>c<00:03.00>')==[(False,'a'),(True,'bc')]
 print('Missing syllable durations, mixed LRC and untagged starting words OK')

if __name__=='__main__':
 malformed()
 with TemporaryDirectory() as tmp:run(Path(tmp))
