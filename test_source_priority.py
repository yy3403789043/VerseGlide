"""Offline regression tests using fictional track metadata and original cues."""
import asyncio
from pathlib import Path
import tempfile
from unittest.mock import patch

import bridge as b
import fallback as f
import sources as src
from test_providers import automatic, SONG, TTML

LINES = ('<tt xml:lang="zh-Hant"><body>'
         '<p begin="0.2" end="2">窗邊</p><p begin="6.25" end="8">La la</p>'
         '<p begin="11.21" end="14">雨聲</p></body></tt>')
BAD = '[200,14300](200,50,0)窗(250,4950,0)边(5200,8100,0)的(13300,600,0)雨(13900,600,0)声'

def run():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        folder = root/'lyrics'
        apple = folder/'Apple Music'
        apple.mkdir(parents=True)
        (root/'network-choice.flag').touch()
        with patch.multiple(b,STATE=root,ROOT=folder), \
             patch.multiple(f,ROOT=root/'songs',OFF=root/'off',DISABLE=root/'no-lrc'), \
             patch.multiple(src,FOLDER=folder,NCM=root/'no-ncm',AMLL=root/'no-amll'), \
             patch.object(src.transport,'urlopen',side_effect=AssertionError('unexpected network')):
            f.save(SONG,'amll',333,TTML)
            f.save(SONG,'ncm',222,BAD)
            assert not src.player_folder('../unknown')
            assert b.load(SONG,player='Spotify')[:2]==('333','逐字')
            path = apple/'Lantern - Window.ttml'
            path.write_text(LINES,'utf8')
            with patch.object(f,'read',side_effect=AssertionError('foreign lookup')):
                result=b.load(SONG,network=True,player='Apple Music',prior=('333','逐字','AMLL'))
                assert result[1:3]==('逐行',3) and result[4]=='Apple Music 本地文件'
                assert result[3]==b.layout(b.parse(LINES),{})
                assert 'Apple Music 本地文件 · 逐行' in asyncio.run(automatic('AppleInc.AppleMusicWin_test!App'))
            rests=[(a,z) for a,z,_,notes,*_ in b.display_rows(b.parse(LINES)) if not notes]
            assert rests==[(2450,6250),(8450,11210)],rests
            assert 'AMLL · 逐字' in asyncio.run(automatic('Spotify.exe'))
            assert '网易云音乐 · 逐行' in asyncio.run(automatic('cloudmusic.exe'))
            bad=b.parse(src.timed(BAD,SONG[3]))[0]
            repaired=b.validate_holds(bad)
            assert not repaired[2] and repaired[3]==[('窗边的雨声',200,14500,0.)]
            normal=(0,12000,True,[('a',0,6500,1),('b',6500,9000,1)])
            assert b.validate_holds(normal)==normal
            f.name(SONG,'ncm').unlink()
            with patch.object(src,'fetch',return_value=('444','[00:01.00]窗边')) as fetch:
                assert '网易云音乐 · 逐行' in asyncio.run(automatic('cloudmusic.exe'))
                assert fetch.call_count==1 and fetch.call_args.args[1]=='ncm'
            path.write_text('<tt/>','utf8')
            assert b.load(SONG,player='Apple Music')[4]=='AMLL'
            (folder/path.name).write_text(LINES,'utf8')
            assert b.load(SONG,player='Apple Music',network=True)[1:3]==('逐行',3)
            path.write_text(TTML,'utf8')
            assert b.load(SONG,player='Apple Music')[1:3]==('逐字',1)
            assert b.load(SONG,player='Spotify')[1:3]==('逐行',3)
            f.save(SONG,'ncmzh',222,'{"2000":["bluesky","蓝天"]}')
            lines=b.parse(TTML)
            assert not b.translations('333',TTML,lines,0,SONG,'网易云音乐')[0]
            assert not b.translations('222',TTML,lines,0,SONG,'本地文件')[0]
            assert b.translations('222',TTML,lines,0,SONG,'网易云音乐')[0]=={2000:'蓝天'}
    print('Player isolation, original script, short rests, malformed holds, same-source translations OK')


def nested_timing():
    grouped = ('<tt><body><p begin="1" end="4">('
               '<span><span begin="1100ms" end="2">One</span> '
               '<span begin="2" end="3"><span>two</span></span></span>'
               '<span role="x-bg">ignore</span>)</p>'
               '<p><span begin="5" end="6">三</span></p>'
               '<p begin="7" end="8"><span>Plain</span></p></body></tt>')
    lines = b.parse(grouped)
    assert [row[2] for row in lines] == [True, True, False]
    assert [(n[0], n[1], n[2]) for n in lines[0][3]] == [('(One',1100,2000),(' two)',2000,3000)]
    assert lines[1][:2] == (5000,6000)
    print('Nested styles, syllable timestamps, explicit millisecond units, line-only preservation OK')


def cancelled_lookup():
    import json
    import sources as src
    import fallback
    sample=('Track','Composer','Album',15000)
    calls=[]
    def reply(*args):
        calls.append(True)
        if len(calls)==1:return None
        if len(calls)==2:
            return json.dumps({'code':200,'result':{'songs':[dict(id=42,name='Track',artists=[dict(name='Composer')],album=dict(name='Album'),duration=15000)]}})
        return json.dumps({'lrc':{'lyric':'[00:02.00]Blue sky'}})
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        with patch.multiple(fallback,ROOT=root/'songs',OFF=root/'offline'),patch.multiple(src,NCM=root/'off',hold={},cooldown={},get=reply):
            assert not src.fetch(sample,'ncm',lambda:not calls)
            assert not src.hold
            assert src.fetch(sample,'ncm',lambda:True)[0]=='42'
            assert len(calls)==3
    print('Cancelled search does not suppress the next playback OK')

async def late_file():
    import threading
    import time
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from test_providers import Player
    class Demo(Player):
        def publish(self,packet,status):
            if packet:self.status=status
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);folder=root/'lyrics';folder.mkdir()
        (root/'network-choice.flag').touch()
        player=Demo('AppleInc.AppleMusicWin_test!App')
        manager=SimpleNamespace(request_async=AsyncMock(return_value=player))
        started=threading.Event();done=threading.Event()
        def slow(*args):
            started.set()
            done.wait(4)
        with patch.multiple(b,Manager=manager,ROOT=folder,STATE=root),patch.multiple(f,ROOT=root/'songs',OFF=root/'off'),patch.multiple(src,FOLDER=folder,fetch=slow):
            task=asyncio.create_task(b.run(player))
            try:
                assert await asyncio.to_thread(started.wait,3)
                start=time.monotonic()
                dest=folder/'Apple Music';dest.mkdir()
                (dest/'Lantern - Window.ttml').write_text(TTML,'utf8')
                await asyncio.wait_for(task,2)
                assert 'Apple Music 本地文件 · 逐字' in player.status
                print('Local timing preempts delayed fallback in',round(1000*(time.monotonic()-start)),'ms')
            finally:
                done.set()
                if not task.done():task.cancel()

async def noisy_folder():
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from test_providers import Player
    class Changed:
        handle=True
        def changed(self):return True
        def close(self):pass
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);folder=root/'lyrics';folder.mkdir()
        (root/'network-choice.flag').touch()
        player=Player('AppleInc.AppleMusicWin_test!App')
        manager=SimpleNamespace(request_async=AsyncMock(return_value=player))
        calls=[]
        def prepare(song,style,active,network,*args):
            calls.append(network)
            if network:return 'sample','逐行',2,b'ok','LRCLIB',(1,1)
        with patch.multiple(b,Manager=manager,ROOT=folder,STATE=root,CacheWatch=Changed,load=prepare),patch.object(src,'FOLDER',folder):
            old=src.local_stamp(SONG,'Apple Music')
            (folder/'unrelated.lrc').write_text('test','utf8')
            assert src.local_stamp(SONG,'Apple Music')==old
            await asyncio.wait_for(b.run(player),3)
            assert calls==[False,True] and 'LRCLIB' in player.status
    print('Unrelated directory writes cannot starve a missing song lookup OK')

if __name__=='__main__':
    nested_timing()
    cancelled_lookup()
    asyncio.run(late_file())
    asyncio.run(noisy_folder())
    run()
