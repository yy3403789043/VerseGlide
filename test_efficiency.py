"""Offline rendering, bounded memory and session turnover tests."""
from pathlib import Path
import asyncio
from datetime import datetime, timedelta, timezone
import gzip
import json
import os
import struct
import tempfile
import threading
from types import SimpleNamespace as Obj
from unittest.mock import AsyncMock, patch

import bridge as b
import session
import sources


def atlas():
    from PIL import Image
    original='A测試あ'+'한글É123'
    translation='中文示例'
    lines=[(500,3600,True,[(original,500,3600,.7)])]
    for face in range(4):
        b.configure((face<<8)+1)
        packet=b.layout(lines,{500:translation})
        rows,glyphs,size,layout=struct.unpack_from('<IIII',packet)
        assert rows==1 and glyphs==len(original+translation)
        offset=16+glyphs*12+layout
        ref=Image.new('RGBA',(size,size))
        for i,ch in enumerate(original+translation):
            w,sprite=(b.sprite if i<len(original) else b.sub_sprite)(ch)
            assert abs(struct.unpack_from('<f',packet,16+i*12)[0]-w)<1e-5
            ref.paste(sprite,((i%(size//128))*128,(i//(size//128))*128))
        assert packet[offset:]==ref.tobytes()
    b.configure(0)
    state=iter([True,True,False])
    assert b.layout(lines,active=lambda:next(state)) is None
    link=b.Link(os.getpid())
    link.publish(packet,'demo')
    score=link.score
    assert score[:] == packet
    stale=link.reserve()
    current=b.layout(lines,{500:translation},allocate=link.reserve())
    assert isinstance(current,b.Score)
    packet_reference=current[:]
    link.publish(current,'live')
    assert score.closed and link.score is current
    stale_packet=stale(100)
    link.publish(stale_packet,'discard')
    assert stale_packet.closed and link.score is current and link.msg=='live'
    struct.pack_into('<I',link.mem,92,link.rev)
    assert link.alive() and current.closed and link.score is None
    link.close()
    link.close()
    assert score.closed and link.mem.closed and not link.parent
    assert b.release_idle_caches()
    assert b.sprite.cache_info().currsize==0 and b.sub_sprite.cache_info().currsize==0
    assert b.layout(lines,{500:translation})==packet_reference
    print('Four fonts, bilingual atlas pixel parity, canceled layout and shared-memory release OK')


def title_index():
    sample={'w':[1], '中"文':[2], 'with\nbreak':[3], 'suffix':[4], 'fix':[5]}
    def pack(k):
        return json.dumps(k,ensure_ascii=False,separators=(',',':')).encode('utf8')
    compact=b'{\n'+b',\n'.join(pack(k)+b':'+pack(v) for k,v in sample.items())+b'\n}'
    with tempfile.TemporaryDirectory() as d,patch.object(sources,'INDEX',Path(d)/'sample.gz'):
        try:
            for raw in (pack(sample),compact,b'bad json'):
                sources.INDEX.write_bytes(gzip.compress(raw))
                sources.index.cache_clear()
                db=sources.index()
                assert db.get('x') is None
                for k in sample:
                    assert db.get(k,[]) == (sample[k] if raw!=b'bad json' else [])
        finally:
            sources.index.cache_clear()
    print('Legacy and compact AMLL indexes, escaped keys, misses and invalid input OK')



def cancellation():
    import fallback as f
    song=('Example','Artist','Album',180000)
    live=[True]
    def active():
        return live[0]
    def late_error(*args,**kwargs):
        live[0]=False
        raise TimeoutError('previous track')
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        with patch.multiple(f,ROOT=root,OFF=root/'off',DISABLE=root/'disable',hold={},pause=0), \
             patch.multiple(sources,NCM=root/'no-ncm',cooldown={},hold={}), \
             patch.object(f.transport,'urlopen',side_effect=late_error) as send:
            assert not sources.fetch(song,'ncm',active,ncm_id='42')
            assert send.call_count==1 and not sources.cooldown and not sources.hold
            live[0]=True
            assert not f.fetch(song,active)
            assert send.call_count==2 and not f.pause and not f.hold
            live[0]=True
            send.side_effect=TimeoutError('current')
            assert not sources.fetch(song,'ncm',active,ncm_id='42') and sources.cooldown['ncm']>0
            assert not f.fetch(song,active) and f.pause>0
            target=f.name(song,'lrc')
            target.write_bytes(b'['*2000+b']'*2000)
            assert f.read(song,'lrc') is None
            target.write_bytes(b'X'*1048577)
            assert f.read(song,'lrc') is None
            f.save(song,'lrc','42','[00:02]Test')
            assert f.read(song,'lrc')==['42','[00:02]Test']
    print('Ignore stale timeouts, throttle real failures and recover invalid cache OK')


async def events():
    manager=session.Manager()
    manager.reader=Obj(done=lambda:False)
    manager.ready.set()
    task=asyncio.create_task(manager.wait_for_session())
    await asyncio.sleep(0)
    assert not manager.ready.is_set() and not task.done()
    manager.session=object()
    manager.ready.set()
    await asyncio.wait_for(task,1)
    print('New media wakes the idle bridge OK')


async def absence():
    # Stop a slow lookup between tracks; the old result must never be published.
    started=threading.Event()
    finished=threading.Event()
    stopped=threading.Event()
    counts=[]
    class Player:
        source_app_user_model_id='Spotify.exe'
        serial=1
        async def try_get_media_properties_async(self):
            return Obj(title='Demo',artist='QA',album_title='Album')
        def get_timeline_properties(self):
            return Obj(position=timedelta(seconds=2),end_time=timedelta(seconds=180),
                       last_updated_time=datetime.now(timezone.utc))
        def get_playback_info(self):
            return Obj(playback_status=4)

    class Manager:
        session=Player()
        def get_sessions(self):return [self.session] if self.session else []
    class Display:
        def alive(self):return not stopped.is_set()
        def publish(self,packet,status):
            assert packet is None
            if status.startswith('重新'):raise AssertionError('unexpected bridge recovery')
        def clock(self,*args):pass
        def media(self,track):
            counts.append(track is not None)
            if track is None:stopped.set()

    mgr=Manager()
    # The worker must already be scheduled when control texture rendering
    # begins. The result then wakes the bridge without a polling timeout.
    ready=threading.Event()
    rendered=threading.Event()
    class ReadyDisplay(Display):
        def alive(self):return not rendered.is_set()
        def media(self,track):
            assert track and ready.wait(2)
        def publish(self,packet,status):
            if packet==b'complete':rendered.set()
            elif status.startswith('重新'):raise AssertionError('unexpected bridge recovery')
    def quick(*args):
        ready.set()
        return ('demo','word',1,b'complete','AMLL',(1,1))
    async def on_completion(signals,delay=.055):
        if rendered.is_set():return
        await asyncio.wait_for(signals.wake.wait(),2)
        signals.notified=True
        signals.wake.clear()
    with patch.object(b,'Manager',Obj(request_async=AsyncMock(return_value=mgr))),patch.object(b,'load',side_effect=quick),patch.object(b.SessionSignals,'wait',on_completion):
        await asyncio.wait_for(b.run(ReadyDisplay()),5)
        assert rendered.is_set()
    print('Concurrent control drawing and immediate result notification OK')

    def slow(*args):
        started.set()
        stopped.wait(5)
        finished.set()
        return None

    with patch.object(b,'Manager',Obj(request_async=AsyncMock(return_value=mgr))),patch.object(b,'load',side_effect=slow):
        task=asyncio.create_task(b.run(Display()))
        try:
            await asyncio.wait_for(asyncio.to_thread(started.wait,3),4)
            assert started.is_set()
            mgr.session=None
            await asyncio.wait_for(task,3)
            assert counts==[True,False]
        finally:
            stopped.set()
            if not task.done():task.cancel()
        assert await asyncio.to_thread(finished.wait,2)
    print('No stale publication after a player closes mid-load OK')


if __name__=='__main__':
    atlas()
    title_index()
    cancellation()
    asyncio.run(events())
    asyncio.run(absence())
