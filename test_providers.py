"""Deterministic player, routing and network tests. No music service is contacted."""
import asyncio
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import bridge as b
import sources as src
import fallback as f

SONG = ('Window','Lantern','Studio',15000)
INDEX = {'window': [['sample.ttml',['lantern'],['studio'],[],[]]]}
TTML = '<tt><body><p begin="2" end="14"><span begin="2" end="6">Blue</span><span begin="7" end="14"> sky</span></p></body></tt>'
YRC = '[2000,4000](2000,2000,0)Blue(4000,2000,0) sky'

def response(data):
    r = io.BytesIO((data if isinstance(data,str) else json.dumps(data)).encode())
    r.headers = {}
    return r

def api(req,timeout):
    url = req.full_url
    if 'githubusercontent.com' in url:
        return response(TTML)
    if 'search/get' in url:
        return response({'code':200,'result':{'songs':[dict(id=42, name='Window',
            artists=[dict(name='Lantern')], album=dict(name='Studio'), duration=15000)]}})
    if 'song/lyric' in url:
        return response({'yrc':{'lyric':YRC}})
    if 'lrclib.net/api/' in url:
        return response(dict(id=19,trackName='Window',artistName='Lantern',
            albumName='Studio',duration=15,syncedLyrics='[00:02.00]Blue sky'))
    raise AssertionError('Unexpected URL')

class Player:
    def __init__(self, source):
        self.source_app_user_model_id = source
        self.status = ''
    def get_sessions(self):return [self]
    def alive(self):return not self.status
    def clock(self,*args):pass
    def publish(self,packet,status):
        if packet or status.startswith('暂无'):self.status=status
    def get_timeline_properties(self):
        return SimpleNamespace(position=timedelta(seconds=3),end_time=timedelta(seconds=15),
                               last_updated_time=datetime.now(timezone.utc))
    def get_playback_info(self):return SimpleNamespace(playback_status=4)
    async def try_get_media_properties_async(self):
        return SimpleNamespace(title=SONG[0],artist=SONG[1],album_title=SONG[2])

async def automatic(source):
    player=Player(source)
    manager=SimpleNamespace(request_async=AsyncMock(return_value=player))
    with patch.object(b,'Manager',manager):
        await asyncio.wait_for(b.run(player),4)
    return player.status

def run():
    for player in ('Spotify.exe','SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify',
                   'AppleInc.AppleMusicWin_test!App','cloudmusic.exe','QQMusic.exe',
                   'TIDAL.exe','Deezer.exe','Amazon Music.exe','Qobuz.exe','foobar2000.exe',
                   'MusicBee.exe','iTunes.exe','KuGou.exe','SodaMusic.exe','AIMP.exe','VLC.exe'):
        assert src.player(player)[2],player
    for player in ('chrome.exe','msedge.exe','spotify-helper.exe','unknown.exe','Spotify - chrome.exe'):
        assert not src.player(player)[2],player
    assert not f.safe((r'C:\Music\demo.mp3','Band','Album',10000))
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        with patch.multiple(b,STATE=root,ROOT=root), \
             patch.multiple(f,ROOT=root/'songs',OFF=root/'off',DISABLE=root/'no-lrc',pause=0,hold={}), \
             patch.multiple(src,FOLDER=root/'lyrics',NCM=root/'no-ncm',AMLL=root/'no-amll',hold={},cooldown={}), \
             patch.object(src,'index',return_value=INDEX), \
             patch.object(src.urllib.request,'urlopen',side_effect=api) as http:
            assert not src.file_for(('Window','Other','Studio',15000),alternate=True)
            assert not src.file_for(('Window','Lantern','Live',15000),alternate=True)
            assert not src.file_for(('Window (Live)','Lantern','Studio',15000),alternate=True)
            assert '暂无' in asyncio.run(automatic('Spotify.exe'))
            (root/'network-choice.flag').touch()
            assert '暂无' in asyncio.run(automatic('chrome.exe'))
            f.OFF.touch()
            assert not b.load(SONG,network=True)
            http.assert_not_called()
            f.OFF.unlink()
            assert 'AMLL · 逐字' in asyncio.run(automatic('SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify'))
            assert http.call_count==1
            assert b.load(SONG)[1]=='逐字' and http.call_count==1
            src.AMLL.touch()
            assert '网易云音乐 · 逐字' in asyncio.run(automatic('QQMusic.exe'))
            assert http.call_count==3
            src.NCM.touch()
            assert 'LRCLIB · 逐行' in asyncio.run(automatic('TIDAL.exe'))
            assert http.call_count==4
            f.DISABLE.touch()
            assert not b.load(SONG,network=True)
            assert http.call_count==4
    print('Player IDs, opt-in, automatic lookup, provider fallback, cache, version filters OK')

if __name__=='__main__':run()
