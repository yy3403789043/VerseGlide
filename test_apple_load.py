"""Synthetic player and panel. No real window, player, account, or network calls."""
import asyncio
from pathlib import Path
from types import SimpleNamespace as Obj
from unittest.mock import patch,AsyncMock
from datetime import datetime,timedelta,timezone
import bridge as b, apple_load as a, apple_native as native
import fallback
from test_providers import SONG,TTML
from test_apple_native import sandbox,put

async def once(root):
    x=a.AutoLoad()
    ev=asyncio.Event()
    sent=[]
    state=[True]
    async def send(path,current):
        if current():sent.append(1)
    with patch.object(a,'request',side_effect=send),patch.object(a,'HELPER',Path(__file__)):
        def start(label=a.APP):
            x.start(root,label,('Test','Artist','',90000),lambda:state[0],ev)
        start('Spotify.exe');assert not x.task
        for name in ('network-choice.flag','apple-native.flag'):
            x.next_allowed=0;f=root/name;f.unlink();start();assert not x.task;f.touch()
        f=root/'offline.flag';x.next_allowed=0;f.touch();start();assert not x.task;f.unlink()
        x.next_allowed=0;start();x.reset();await x.task;assert not sent
        x.last_until=x.next_allowed=0
        start();start();await x.task;start();assert sent==[1]
        await x.close()
    print('One attempt, stale request cancelled, offline/opt-out and other players OK')


class Session:
    serial=1
    source_app_user_model_id=a.APP
    def __init__(self,playing):
        self.info=Obj(playback_status=4 if playing else 5,controls=Obj(is_playback_position_enabled=True))
    async def try_get_media_properties_async(self):
        return Obj(title=SONG[0],artist=SONG[1],album_title=SONG[2])
    def get_playback_info(self):return self.info
    def get_timeline_properties(self):
        return Obj(position=timedelta(seconds=3),end_time=timedelta(seconds=15),
                   last_updated_time=datetime.now(timezone.utc))


async def follow(case):
    with sandbox() as root:
        results=[];attempts=[];files=[]
        user=Session(case!='paused')
        mgr=Obj(session=user,get_sessions=lambda:[user])
        native.catalog['101']=list(SONG)
        path=native.ROOT/'client.bin'
        if case=='cached':put(path)
        if case=='disabled':(root/'apple-native.flag').unlink()
        if case=='offline':fallback.OFF.touch()
        if case=='other':user.source_app_user_model_id='Spotify.exe'
        if case=='wrong_package':user.source_app_user_model_id='AppleInc.AppleMusicWin_example!App'
        fallback.save(SONG,'amll','404',TTML)
        count=2 if case in ('late','revised','revoke','enable') else 1
        if case=='revoke':put(path)
        if case=='enable':
            (root/'apple-native.flag').unlink()
            put(path)

        class Display:
            mem=bytearray(512)
            def alive(self):return len(results)<count
            def publish(self,packet,status):
                assert '重新连接' not in status,status
                if not packet:return
                results.append(status.split(' · ')[0])
                if len(results)==1:
                    if case=='late':put(path)
                    if case=='revised':put(path,TTML.replace('begin="7"','begin="8"'))
                    if case=='revoke':
                        (root/'apple-native.flag').unlink()
                        self.mem[108]+=1
                    if case=='enable':
                        (root/'apple-native.flag').touch()
                        self.mem[108]+=1
            def media(self,song):pass
            def reserve(self):return bytearray
            def clock(self,*args):pass
            def close(self):pass

        async def trigger(path_root,active):
            assert active() and path_root==root
            attempts.append(1)
            await asyncio.sleep(.04)
            if case in ('arrive','revised','churn'):
                put(path)
            if case=='switch':
                user.source_app_user_model_id='Spotify.exe'
                user.serial+=1
                assert not active()
                put(path)
            if case=='churn':
                for i in range(10):
                    (native.ROOT/'artwork.jpg').write_bytes(bytes(i))
                    await asyncio.sleep(.025)

        scan=native.candidates
        def scanning(active):
            files.append(1)
            return scan(active)
        with patch.multiple(b,Session=Session,Link=Display,Manager=Obj(request_async=AsyncMock(return_value=mgr))), \
             patch.multiple(a,HELPER=Path(__file__),request=trigger), \
             patch.object(native,'candidates',side_effect=scanning):
            await asyncio.wait_for(b.run(Display()),5)
        expected={'late':['AMLL','Apple Music'],'revised':['Apple Music','Apple Music'],
                  'revoke':['Apple Music','AMLL'],'enable':['AMLL','Apple Music']}
        assert results==expected.get(case,['Apple Music' if case in ('cached','arrive','churn') else 'AMLL']),(case,results)
        assert len(attempts)==int(case in ('arrive','revised','churn','missing','late','switch')),(case,attempts)
        if case in ('other','wrong_package','disabled'):assert not files
        print(case,results,'panel attempts',len(attempts),'OK')


async def main():
    with sandbox() as root:await once(root)
    for case in ('cached','arrive','missing','other','wrong_package','disabled','offline',
                 'paused','late','revised','churn','switch','revoke','enable'):
        await follow(case)


if __name__=='__main__':asyncio.run(main())
