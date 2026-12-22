"""Integration test with an isolated, silent Windows media session. Build with -Tests."""
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

def run():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        state = root / 'VerseGlide'
        folder = state / '歌词'
        folder.mkdir(parents=True)
        (state / 'offline.flag').touch()
        (state / 'player13.txt').write_text('=TrialPlayer.exe','utf-16-le')
        shutil.copyfile('examples/Lantern - Window.lrc',folder / 'Test Performer - Test Track.lrc')
        fake = subprocess.Popen([str(Path('TrialPlayer.exe').resolve())],creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            time.sleep(.7)
            subprocess.run([str(Path('VerseGlide.exe').resolve()),'--audit'],env=dict(os.environ,LOCALAPPDATA=temp),
                           cwd=temp,check=True,timeout=15)
            log = (root/'live.log').read_text('utf8')
            assert '本地文件 · 逐字' in log and 'active 2/2' in log
            print('Windows session, native renderer, last line OK')
        finally:
            if fake.poll() is None:fake.terminate()
            fake.wait()
            time.sleep(1)

if __name__=='__main__':run()
