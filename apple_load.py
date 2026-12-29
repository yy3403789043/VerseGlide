"""One short-lived helper on a real Apple session with no usable native score."""
import asyncio, subprocess, time
from pathlib import Path

APP='appleinc.applemusicwin_nzyj5cx40ttqa!app'
HELPER=Path(__file__).with_name('ApplePanel.exe')

def note(root,detail):
    # Bounded diagnostics without song names, artist, account or file paths.
    try:
        log=root/'apple-load.log'
        mode='w' if log.exists() and log.stat().st_size>12288 else 'a'
        with log.open(mode,encoding='utf8') as f:
            f.write(time.strftime('%Y-%m-%d %H:%M:%S ')+detail[:160]+'\n')
    except OSError:
        pass

def enabled(root):
    return (root/'apple-native.flag').is_file() and (root/'network-choice.flag').is_file()

def online(root):
    return enabled(root) and not (root/'offline.flag').exists()

async def request(root,active):
    if not active():return
    proc=None
    try:
        proc=await asyncio.create_subprocess_exec(str(HELPER),'prepare',
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW)
        async def reply(timeout):
            data=await asyncio.wait_for(proc.stdout.readline(),timeout)
            return data.decode('ascii','replace').strip()
        first=await reply(3.0)
        if first!='ready' or not active():
            note(root,first or 'unavailable')
            return
        proc.stdin.write(b'load\n')
        opened=await reply(1.5)
        if opened!='opened':
            note(root,opened or 'not-opened')
            return
        start=time.monotonic()
        # Stop as soon as the verified native packet arrives or the song changes.
        while active() and time.monotonic()-start<2.65:
            await asyncio.sleep(.075)
        proc.stdin.close()
        result=await reply(1.8)
        note(root,'opened %.3fs '%(time.monotonic()-start)+(result or 'no-ack'))
    except (OSError,asyncio.TimeoutError,ValueError,RuntimeError) as ex:
        note(root,type(ex).__name__)
    finally:
        if proc:
            if proc.stdin:proc.stdin.close()
            try:await asyncio.wait_for(proc.wait(),.85)
            except asyncio.TimeoutError:
                if proc.returncode is None:
                    try:proc.kill()
                    except OSError:pass
                await proc.wait()

class AutoLoad:
    def __init__(self):
        self.task=None
        self.attempted=None
        self.next_allowed=0
        self.last_key=None
        self.last_until=0
        self.epoch=0
    def reset(self):
        self.epoch+=1
        self.attempted=None
    def start(self,root,source,track,active,wake):
        if source.casefold()!=APP or self.attempted is not None:return
        if self.task and not self.task.done():return
        now=time.monotonic()
        if now<self.next_allowed or (track==self.last_key and now<self.last_until):return
        epoch=self.epoch
        def current():
            return (epoch==self.epoch and active() and online(root))
        if not HELPER.is_file() or not current():
            self.next_allowed=now+1.0
            return
        self.last_key=self.attempted=track
        self.last_until=now+20
        self.next_allowed=now+1.15
        async def run():
            try:
                await asyncio.sleep(.16)
                if not current():
                    if epoch==self.epoch:
                        self.attempted=None
                        self.last_until=0
                    return
                await request(root,current)
            finally:wake.set()
        self.task=asyncio.create_task(run())
    async def close(self):
        self.reset()
        if self.task and not self.task.done():
            await asyncio.gather(self.task,return_exceptions=True)
