"""Estimate continuous playhead from SMTC's sparse integer reports.
Monotonic times and positions are in milliseconds.
"""
from collections import deque
class PlaybackClock:
 def __init__(self,apple=True):
  self.apple=apple
  self.resume_until=-1;self.t=None;self.y=0.;self.raw=None;self.stamp=None;self.active=False
  self.bounds=deque(maxlen=100)
  self.candidate=None
  self.from_zero=False
  self.bad=None;self.quantized=True;self.reason='start';self.latency=0.
 def at(self,t):
  return self.y+(t-self.t if self.active and self.t is not None else 0)
 def observe(self,t,pos,playing,stamp):
  # Ignore reordered packets. Never extrapolate from an earlier seek twice.
  if (playing and self.active and self.stamp is not None and
      stamp<self.stamp-80 and t-self.stamp<5000):
   self.reason='stale';return self.at(t)
  age=max(0.,t-stamp)
  if age>10000 or stamp>t+30:stamp=t;age=0.
  predict=self.at(t);previous=self.raw;old=self.stamp;running=self.active
  if previous is None or pos%1000>0:self.quantized=self.apple and (pos%1000==0)
  self.raw=pos;self.stamp=stamp
  # SMTC from the Windows Apple Music app typically reports the last completed
  # whole second one publishing interval late. A new track at zero gives us
  # a much better anchor. Non-quantized clocks are used directly.
  unit=1000. if self.quantized else 0.
  lower=pos+unit*.86+age;upper=pos+unit*1.95+age
  midpoint=(lower+upper)/2
  if not playing or not running or not self.quantized or pos==0:
   self.candidate=None
   self.from_zero=playing and pos==0
   self.bad=None
  # A repeated integer position can be a publication glitch. Keep the
  # committed clock and its phase bounds untouched until a distinct sample
  # either returns to the old phase or corroborates the new one.
  if (playing and running and self.quantized and pos>0 and previous is not None
      and t>=self.resume_until and self.bad is None):
   error=midpoint-predict
   pending=self.candidate
   if pending and stamp<=pending[0]+1 and pos==pending[1]:
    self.reason='duplicate'
    return predict
   self.candidate=None
   delta=stamp-old
   if pending and 0<stamp-pending[0]<2400 and abs(error-pending[2])<=260:
    if stamp-pending[0]<550:
     self.candidate=pending
     self.reason='confirming'
     return predict
    # On a mid-song join the prior phase is uncertain. A confirmed
    # quantization wrap refines that interval instead of discarding it.
    if pending[5]:
     self.bounds.append((pending[3],pending[4]))
    else:
     self.bounds.clear()
     self.from_zero=False
     self.bounds.append((pending[3],pending[4]))
     self.bounds.append((lower-t,upper-t))
     self.t=t;self.y=max(0.,predict+(error+pending[2])*.5)
     self.latency=self.y-pos-age;self.reason='confirmed'
     return self.y
   if (pending is None and 650<=delta<=1650 and pos>=previous
       and abs((pos-previous)-delta)>620 and 625<abs(error)<1650):
    # Normal integer wrap (a 2s increment between 1s reports) can
    # sharply narrow a coarse join estimate. Preserve that information.
    wrap=bool(not self.from_zero and self.bounds and pos>previous and
        lower-t<=min(v[1] for v in self.bounds)+90 and
        upper-t>=max(v[0] for v in self.bounds)-90)
    self.candidate=(stamp,pos,error,lower-t,upper-t,wrap)
    self.reason='confirming'
    return predict
  if not playing:
   if previous is None or not self.quantized or abs(predict-pos)>2100 or (not running and pos!=previous):out=pos
   elif running and stamp>old and age<300:out=self.at(max(self.t,stamp))
   else:out=predict
   self.bounds.clear();self.reason='pause'
  elif previous is None:
   out=age if pos==0 else midpoint;self.reason='join'
  elif not running:
   # A state transition can arrive before its timeline. Do not add a
   # publishing interval again when resuming from a known paused position.
   self.resume_until=t+1150
   out=predict if self.quantized and abs(predict-pos)<2100 else pos
   if stamp>old and age<300:out+=age
   self.bounds.clear();self.reason='resume'
  elif not self.quantized:
   out=pos+age;self.reason='precise'
  elif t<self.resume_until and pos==previous and abs(predict-pos)<2200:
   self.reason='resume-echo';out=predict
  elif self.bad is not None and stamp<=old+1 and pos==previous:
   self.reason='late';out=predict
  elif self.bad is not None and stamp>old and stamp-old<650 and abs(midpoint-predict)<2000:
   # The burst immediately after a delayed sample can report the latest
   # second instead of the usual trailing one. Keep the running estimate.
   self.bad=None;out=predict;self.reason='burst'
  elif pos==0 and previous>2200:
   out=age;self.bounds.clear();self.bad=None;self.reason='restart'
  elif pos==0 and predict<2500:
   out=predict;self.reason='preroll'
  else:
   error=midpoint-predict
   if abs(error)>1250:
    # A delayed packet following a reporting outage is often superseded
    # within 100 ms. Wait for distinct evidence before a backwards seek.
    if stamp-old>1700 and error<0 and pos>=previous and self.bad is None:
     self.bad=(t,pos);out=predict;self.reason='late'
    else:
     self.bounds.clear();self.bad=None;self.from_zero=False;out=midpoint;self.reason='seek'
   else:
    self.bad=None
    # Late reports after a gap are weak evidence of a phase change.
    if stamp-old>1650 and abs(error)<1100:
     self.t=t;self.y=predict;self.latency=predict-pos-age;self.reason='gap'
     return predict
    self.bounds.append((lower-t,upper-t))
    # Intersect the possible track start ranges. The one-second quantization
    # phase drifts and wraps, while the actual audio advances continuously.
    lo=max(z[0] for z in self.bounds);hi=min(z[1] for z in self.bounds)
    if lo>hi+130:
     self.bounds.clear();self.bounds.append((lower-t,upper-t))
     lo,hi=self.bounds[0]
    target=min(max(predict-t,lo),max(lo,hi))+t
    if hi-lo<310:target=(lo+hi)/2+t
    delta=target-predict
    out=target if abs(delta)>360 else predict+.38*delta
    self.reason='relock' if abs(delta)>360 else 'track'
  self.t=t;self.y=max(0,out);self.active=playing;self.latency=self.y-pos-age
  return self.y
