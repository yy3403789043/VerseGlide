"""Progress strip and playback clock regressions. Synthetic pixels, no live player."""
import time
from unittest.mock import patch

import netease as nc
import netease_bar as bar

def rail(frac, scale=1.5, dark=False, hover=False, marker=True):
    w = round(1057 * scale)
    margin = round(12 * scale)
    pos = round(w * frac)
    bg = 0x252a2c if dark else 0xf7f9fc
    empty = 0x2c3133 if dark else 0xe7e9ea
    band = [bg] * (w * (margin * 2 + 1))
    for y in range(-margin, margin+1):
        start = (margin+y) * w
        if abs(y) <= (4 if hover else 1) * scale:
            for x in range(w):
                t = x / max(1, pos)
                color = 0x373c3f + 0x010101 * round(t*108) if dark else 0xf66f86-round(t*11)
                band[start+x] = color if x < pos else empty
                if marker and abs(x-round(w*.81)) <= (4 if hover else 1.4) * scale:
                    band[start+x] = 0xffffff
        if hover and abs(y) <= 8*scale:
            radius = round(((8*scale)**2-y**2)**.5)
            for x in range(max(0,pos-radius),min(w,pos+radius)):
                band[start+x]=0xffffff
    return band,w

def check_pixels():
    for scale in (1, 1.25, 1.5, 1.75, 2, 2.5):
        for dark in (False, True):
            for hover in (False, True):
                for pos in (0, .001, .005, .015, .025, .15, .3, .51, .67, .798, .808, .81, .812, .82, .97, .995, .999):
                    band,w=rail(pos,scale,dark,hover)
                    found=bar.locate(band,w,scale)
                    assert found is not None and abs(found-pos)*w<=2*scale,(scale,dark,hover,pos,found)
    band,w=rail(0)
    assert bar.locate(band,w,1.5) == 0
    dark,_=rail(0,dark=True)
    assert bar.locate(dark,w,1.5) == 0
    assert bar.locate([0]*len(band),w,1.5) is None
    split=([0xcc3344]*400+[0x777777]*(w-400))*(len(band)//w)
    assert bar.locate(split,w,1.5) is None
    flat = [0x303030]*len(band)
    mid = len(flat)//2
    for y in range(-12,13):
        r = round((144-y*y)**.5)
        x = mid + y*w
        flat[x-r:x+r] = [0xffffff]*(2*r)
    assert bar.locate(flat,w,1.5) is None
    print('Light/dark, hover, cue marks, 100–250% scale, blank and divided windows OK')

def check_artists():
    record=dict(name='Title',artists=[dict(name='First'),dict(name='Second')],
                duration=180000,id=21)
    with patch.object(nc, 'latest', return_value=(1250,21,record)):
        for display in ('First', 'First / Second'):
            clock = nc.Clock(('Title',display,''), True)
            clock.update(True)
            assert clock.titles=={'titlefirst','titlefirstsecond'}
            assert bar.norm('Title - First/Second') in clock.titles
            assert bar.norm('Title - First/Someone Else') not in clock.titles
        assert not nc.match(('Title','First/Other',''))
        assert not nc.match(('Title (Live)','First',''))
    print('First artist in SMTC, full credits in the title, wrong versions excluded OK')

def check_worker():
    # Drive the real polling loop on a virtual clock. Simulate a minimized
    # player, restoring it, and a song change during a blocking window read.
    from types import SimpleNamespace as Obj
    now = 10.0
    def advance(dt):
        nonlocal now
        now += dt
    timer = Obj(monotonic=lambda: now, sleep=advance)
    first, second = Obj(confirm=False), Obj(confirm=False)
    seen, calls = [], []
    def request(token):
        return token, {'titleartist'}, False, 240000, lambda *_: seen.append(token), now
    def read(hwnd, dims):
        assert now >= 10.31
        calls.append(now)
        if len(calls) == 1:
            bar._request = request(second)
            return .98
        return .25
    def window(titles):
        assert titles == {'titleartist'}
        return bar.P(1) if now >= 10.31 else None
    ui = Obj(SetThreadDpiAwarenessContext=lambda _:None, GetForegroundWindow=lambda:2)
    geom = lambda hwnd:(1200,800,1) if hwnd else None
    with patch.multiple(bar,u=ui, time=timer, _request=request(first),
                        _result=None, _worker=None, player_window=window,
                        geometry=geom, read_bar=read):
        bar._run()
        assert len(calls) > 2
        assert seen and all(t is second for t in seen)
        assert bar._worker is bar._request is bar._result is None
        assert all(b-a >= .109 for a,b in zip(calls,calls[1:]))
    print('Hidden player, restore, sample rate, stale track callbacks and worker exit OK')


def check_session():
    from test_netease import sample
    import session
    s = session.Session(object())
    stamp = 40.0
    record = (999000, '12', 180000, frozenset(('testartist',)))
    with (patch.object(nc,'match',return_value=record),
          patch.object(time,'time',return_value=1000),
          patch.object(time,'monotonic',side_effect=lambda:stamp),
          patch.object(bar,'sample') as observe):
        s.accept(sample(5))
        def position():
            return round(s.get_timeline_properties().position.total_seconds()*1000)
        observe.return_value = (stamp,.75,1057)
        assert position()==1000 and s.netease.token.confirm
        previous = s.netease.token
        stamp += .18
        observe.return_value = (stamp,.75,1057)
        assert position()==135000 and not previous.confirm
        s.accept(sample(4))
        assert s.netease.token is not previous
        observe.reset_mock()
        s.accept(sample(pos=2345))
        assert position()==2345
        s.accept(sample(pos=0))
        assert position()==0
        s.accept(sample(pos=6850,duration=180000))
        assert position()==6850
        s.accept(sample(source='Spotify.exe',pos=32568,duration=170000))
        assert position()==32568
        observe.assert_not_called()
    print('Session integration, pause seek, native timeline and zero seek precedence OK')


def check_clock():
    clock=nc.Clock(('Example','Artist',''),True)
    clock.start=10;clock.duration=300000;clock.position=21000.;clock.checked=clock.at
    sec=clock.at
    def step(dt,pos,play=True):
        nonlocal sec
        sec+=dt
        clock.checked=sec
        with patch.object(time,'monotonic',return_value=sec):
            clock.update(play)
            if pos is not None:clock.calibrate((sec,pos/clock.duration,1057),sec)
        return clock.position
    assert abs(step(.2,21000)-21200)<.01
    assert abs(step(.15,178000)-21350)<.01
    assert abs(step(.17,178000)-178170)<1
    assert abs(step(.15,178000)-178320)<1
    # A noisy sample must not cause a seek.
    assert abs(step(.1,63000)-178420)<1
    assert abs(step(.15,178000)-178570)<1
    step(.15,36000)
    assert abs(step(.15,36000)-36150)<1
    assert abs(step(.2,None)-36350)<1
    step(.3,None,False);step(.14,102000,False)
    assert abs(step(.15,102000,False)-102000)<.01
    assert abs(step(3,None,False)-102000)<.01
    step(.05,None,True)
    assert abs(step(.5,None)-102500)<1
    # A frozen rail is not a series of backwards seeks.
    for _ in range(20):step(.2,102500)
    assert abs(clock.position-106500)<1
    old=clock.position
    clock.calibrate((sec-4,.93,1057),sec)
    assert clock.position==old
    # A full rewind to time zero, a stop/resume, and a near-end seek.
    step(.1,0,False)
    assert step(.18,0,False)==0
    assert step(3,None,False)==0
    step(.1,None)
    assert abs(step(.5,None)-500)<1
    step(.1,299000)
    assert abs(step(.15,299000)-299150)<1
    # Adjacent tracks cannot reuse the previous worker's late samples.
    old_stamp=sec
    step(.3,None,False)
    clock.calibrate((old_stamp,0,1057),sec)
    assert not clock.pending and clock.position>299000
    clock.duration=300890
    clock.calibrate((sec,.5,1057),sec)
    clock.calibrate((sec+.16,.5,1057),sec+.16)
    assert clock.position==150000
    with patch.object(bar, 'sample', side_effect=OSError('unavailable')):
        assert clock.follow_bar(None)==150000
    print('Forward, rewind, outlier, pause seek, resume, stale reports and frozen rail OK')

if __name__=='__main__':
    check_pixels()
    check_artists()
    check_worker()
    check_session()
    check_clock()
