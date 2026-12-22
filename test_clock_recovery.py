"""Transport timestamps only. No song data or live player is required."""
from ticker import PlaybackClock

def report(i):
    return 2350 + 1012*i, 1000*(i+1)

def replay(offsets, delay=0):
    c = PlaybackClock()
    c.observe(0,0,True,0)
    errors = []
    for i,delta in enumerate(offsets):
        t,p = report(i)
        now = t+delay
        got = c.observe(now,p+delta,True,t)
        errors.append(round(got-now))
    return errors

def run():
    clean = [0]*10
    for delay in (0, 66, 300):
        for i in (2,3,5):
            for jump in (-1000,1000):
                anomaly = clean.copy()
                anomaly[i] = jump
                errors = replay(anomaly,delay)
                assert max(map(abs,errors)) < 25,errors
        shifted = replay([0]*3+[-1000]*7,delay)
        assert abs(shifted[3])<25 and max(abs(e+1000) for e in shifted[4:])<100,shifted
        forward = replay([0]*3+[1000]*7,delay)
        assert abs(forward[3])<25 and max(abs(e-1000) for e in forward[4:])<100,forward
    for interval in (1000,1012):
        for sign in (-1,1):
            joined=PlaybackClock()
            offsets=[]
            for i in range(10):
                t=i*interval
                raw=10000+(i+sign*(i==3))*1000
                offsets.append(joined.observe(t,raw,True,t)-t)
            assert max(offsets)-min(offsets)<25, offsets
    clock = PlaybackClock()
    clock.observe(0,0,True,0)
    for i in range(3):
        t,p = report(i)
        clock.observe(t,p,True,t)
    assert clock.observe(5386,3000,True,5386)==5386
    assert clock.observe(5400,3000,True,5386)==5400
    assert clock.observe(5430,4000,True,5430)==5430
    assert clock.observe(5500,2000,True,3362)==5500
    assert clock.observe(5580,71000,True,5560)>71000
    assert clock.observe(5650,0,True,5640)==10
    precise=PlaybackClock(False)
    precise.observe(0,23456,False,0)
    assert precise.observe(5000,25123,True,5000)==25123
    assert precise.observe(5200,25300,True,5177)==25323
    assert precise.observe(5300,25300,False,5300)==25300
    assert precise.observe(15000,25300,True,5300)==25300
    print("Clock OK: isolated stale value, early value, persistent phase shifts, burst, seek, pause/resume")
    print("single repeat:",replay([0]*3+[-1000]+[0]*4))
    print("one-second stall:",replay([0]*3+[-1000]*5))

if __name__=='__main__':
    run()
