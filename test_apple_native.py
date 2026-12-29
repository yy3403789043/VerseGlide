"""Isolated Apple Music matching tests. Only fictional, original cues and local fixtures."""
from contextlib import contextmanager
import json
from pathlib import Path
import tempfile
from unittest.mock import patch

import apple_load as auto
import apple_native as native
import bridge as b
import fallback as cache
import sources
from test_providers import SONG, TTML, response
from test_source_priority import LINES


@contextmanager
def sandbox():
    with tempfile.TemporaryDirectory() as name:
        root=Path(name)
        folder=root/'lyrics'
        folder.mkdir()
        records=root/'client'
        records.mkdir()
        (root/'network-choice.flag').touch()
        (root/'apple-native.flag').touch()
        with patch.multiple(native,ROOT=records,STATE=root,META=root/'catalog.json',
                            DOWNLOADS=root/'downloads',catalog={},record_index={},retry_after={},
                            failures=0,blocked_until=0.,requests=0,body_bytes=0), \
             patch.multiple(b,STATE=root,ROOT=folder), \
             patch.multiple(cache,ROOT=root/'songs',OFF=root/'offline.flag',DISABLE=root/'no-lrclib.flag'), \
             patch.multiple(sources,FOLDER=folder,NCM=root/'no-netease.flag',AMLL=root/'no-amll.flag'), \
             patch.object(sources.transport,'urlopen',side_effect=AssertionError('external network')):
            try:yield root
            finally:native.release()


def put(path,text=TTML,key='101'):
    attrs={'playParams':{'catalogId':key},'ttmlLocalizations':{'test':{'ttml':text}}}
    path.write_text(json.dumps({'data':[{'id':'other','attributes':attrs}]}),'utf8')


def load(phase='preflight',**kw):
    return b.load(SONG,player='Apple Music',native_phase=phase,**kw)


def records():
    with sandbox() as root:
        path=native.ROOT/'generated-name.bin'
        put(path,LINES)
        (native.ROOT/'bad.json').write_bytes(b'{"data":[{')
        put(native.ROOT/'broken.tmp',key='500')
        put(native.ROOT/'invalid','<!DOCTYPE tt><tt/>','102')
        put(native.ROOT/'non-numeric',key='bad')
        assert list(native.candidates())==['101']
        cache.save(SONG,'amll','800',TTML)
        assert not load()  # no fallback during preflight, no metadata fan-out
        native.catalog['101']=list(SONG)
        assert load()[1:3]==('逐行',3)
        assert load()[4]=='Apple Music'
        assert ''.join(n[0] for n in b.parse(cache.read(SONG,'ttml')[1])[0][3])=='窗邊'
        assert b.load(SONG,player='Spotify')[4]=='AMLL'
        path.write_bytes(b'{}')
        assert load()[4]=='Apple Music'  # keep the verified local copy
        put(path)
        word=load()
        assert word[1]=='逐字'
        before=word[0],word[1],word[4],word[6]
        assert load(prior=before) is None
        put(path,TTML.replace('begin="7"','begin="8"'))
        after=load(prior=before)
        assert after[6]!=before[3] and after[4]=='Apple Music'
        put(path,'<tt><body><p begin="2" end="14">Blue sky</p></body></tt>')
        assert load()[1]=='逐字'  # retain compatible native word timing
        put(path,LINES)
        assert load()[1]=='逐行'  # an actual new edition wins
        specific=sources.FOLDER/'Apple Music'
        specific.mkdir()
        (specific/'Lantern - Window.ttml').write_text(TTML,'utf8')
        with patch.object(native,'resolve',side_effect=AssertionError('manual override ignored')):
            assert load()[4]=='Apple Music 本地文件'
    print('Apple records, partial writes, original script, revision changes and source isolation OK')


def identity():
    with sandbox() as root:
        native.catalog.update({'1':list(SONG),'2':list(SONG),'3':['Window','Other','Studio',15000],
                               '4':['Window','Lantern','Live',23000]})
        assert not native.match(SONG,['1','2']) and not native.match(SONG,['3','4'])
        assert native.match(SONG,['1','3','4'])=='1'
        assert not native.match(('Window','','Studio',15000),['1'])
        assert not native.match(('Window','Lantern','Studio',0),['1'])
        put(native.ROOT/'1',key='3')
        cache.save(SONG,'ttml','3',TTML)
        cache.save(SONG,'amll','77',TTML)
        assert load('fallback')[4]=='AMLL'
        # Use playlist metadata only. There are no media segments in this fixture.
        pkg=native.DOWNLOADS/'Lantern'/'Studio'/'01 Window.movpkg'/'metadata'
        pkg.mkdir(parents=True)
        playlist=pkg/'data.m3u8'
        playlist.write_bytes(b'#P0 A101 audio fixture\n#EXTINF:7.5,\n#EXTINF:7.5,\n')
        put(native.ROOT/'2')
        cache.save(SONG,'ttml','000','<tt/>')
        assert load()[0]=='101'
        assert not native.downloaded((*SONG[:3],25000),{'101':TTML})
        assert not native.downloaded(('Window','Else','Studio',15000),{'101':TTML})
    print('Reject ambiguous IDs, other artists and wrong durations, verify download metadata OK')


def catalog_queries():
    with sandbox():
        items={str(i):TTML.replace('<body>',f'<body dur="{90+i}">') for i in range(20)}
        items['9']=TTML.replace('<body>','<body dur="0:15.16">')
        assert native.catalog_candidates(items,15000)==['9','0']
        assert native.catalog_candidates(items,30000)==['0']
    with sandbox() as root:
        put(native.ROOT/'fresh')
        def mock(req,timeout):
            assert req.full_url=='https://itunes.apple.com/lookup?id=101&country=cn'
            return response({'results':[dict(trackId=101,trackTimeMillis=15000,
                           trackName='Window',artistName='Lantern',collectionName='Studio')]})
        with patch.object(native.transport,'urlopen',side_effect=mock) as request:
            assert not load()
            assert not request.called
            assert load('verify',network=True)[0]=='101'
            assert request.call_count==1 and native.requests==1 and native.body_bytes>0
            assert '101' in json.loads(native.META.read_text('utf8'))
            assert load('verify',network=True) and request.call_count==1
        cache.OFF.touch()
        native.lookup(['206'])
        assert load('offline')[0]=='101' and not auto.online(root)
        cache.OFF.unlink()
        (root/'apple-native.flag').unlink()
        with patch.object(native,'candidates',side_effect=AssertionError('cache read without consent')):
            assert not load('verify',network=True)
            native.lookup(['207'])
        assert native.requests==1
    with sandbox():
        with patch.object(native.transport,'urlopen',side_effect=TimeoutError) as request:
            native.lookup(['1','2','3','4','5','6','../path'])
            assert 'id=1,2,3,4&' in request.call_args.args[0].full_url
            native.lookup(['1'])
            assert request.call_count==1 and native.blocked_until>0
    print('No access before opt-in, offline reuse, bounded ID lookup and timeout backoff OK')


if __name__=='__main__':
    records()
    identity()
    catalog_queries()
