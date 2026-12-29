"""Integration test with an isolated, silent Windows media session. Build with -Tests."""
import os
import sys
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
        exe = Path('VerseGlide.exe').resolve()
        env = dict(os.environ,LOCALAPPDATA=temp)
        bundled = '--bundle' in sys.argv
        if bundled:
            exe = Path(shutil.copyfile(exe,root / '独立版.exe'))
            env['PATH'] = os.path.join(os.environ['SystemRoot'],'System32')
        fake = subprocess.Popen([str(Path('TrialPlayer.exe').resolve())],creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            time.sleep(.7)
            subprocess.run([str(exe),'--audit'],env=env,
                           cwd=temp,check=True,timeout=15)
            log = (root/'live.log').read_text('utf8')
            assert '本地文件 · 逐字' in log and 'active 2/2' in log
            if bundled:
                runtime, = state.glob('runtime-*')
                for f in ('pythonw.exe','SessionHost.exe','ApplePanel.exe','apple_load.py','apple_native.py','Pillow-LICENSE.txt','LICENSE.txt','LICENSE','ticker.py','netease.py','netease_bar.py','transport.py'):
                    assert (runtime/f).stat().st_size
                assert not (runtime/'local-zh.json').exists()
                assert not list(runtime.glob('libcrypto*'))
                assert not list(runtime.glob('libssl*'))
                assert not any(runtime.rglob('*.ttf')) and not any(runtime.rglob('*.ttc'))
                # Catch missing dependencies in the standalone build.
                code = """import netease_bar as nb, transport, hashlib, gzip, json, sources
import apple_native, apple_load
assert apple_load.HELPER.is_file()
assert not apple_load.enabled(apple_native.STATE)
assert not list(apple_native.resolve(('Demo','Solo','Album',15000),lambda:True,True))
assert transport.api() and hashlib.sha256()
assert transport.request('https://demo.invalid',{}).full_url=='https://demo.invalid'
assert nb.locate([0]*10000, 400, 1) is None
if sources.INDEX.exists():
    expected=json.loads(gzip.decompress(sources.INDEX.read_bytes()))
    db=sources.index()
    assert expected and all(db.get(k)==v for k,v in expected.items())
"""
                subprocess.run([str(runtime/'pythonw.exe'),'-I','-B','-c',code],
                               cwd=temp,env=env,timeout=10,check=True)
            print('Windows session, native renderer, last line OK')
        finally:
            if fake.poll() is None:fake.terminate()
            fake.wait()
            time.sleep(1)

if __name__=='__main__':run()
