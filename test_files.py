"""Original fixtures only. Do not read a user's music or contact providers."""
from pathlib import Path
from unittest.mock import patch
import tempfile
import bridge
import sources

def run():
    song = ("Window", "Lantern", "", 15000)
    with tempfile.TemporaryDirectory() as temp, patch.object(sources, "FOLDER", Path(temp)), patch.object(bridge.fallback, "ROOT", Path(temp)/"cache"):
        folder = Path(temp)
        assert bridge.load(song) is None
        for p in Path("examples").glob("*.lrc"):
            (folder / p.name).write_bytes(p.read_bytes())
        full = bridge.load(song)
        mono = bridge.load(song, 1 << 24)
        assert full[1:3] == ("逐字", 2)
        assert full[4] == "本地文件" and len(full[3]) > len(mono[3])
        assert bridge.load(song, active=lambda: False) is None
        assert bridge.load(("../Window", "", "", 15000)) is None
        p = folder / "Lantern - Window.lrc"
        p.write_text("[00:01.00]A single line", encoding="utf8")
        assert bridge.load(song)[1] == "逐行"
        p.with_suffix(".yrc").write_text("[100,3000](100,3000,0)Y", encoding="utf8")
        assert bridge.load(song)[1] == "逐字"
        p.with_suffix(".yrc").unlink()
        p.with_suffix(".ttml").write_text('<tt><body><p begin="1" end="3">Demo</p></body></tt>', encoding="utf8")
        assert bridge.load(song)[1] == "逐行"
        p.with_suffix(".ttml").write_text('<!DOCTYPE tt><tt/>', encoding="utf8")
        assert bridge.load(song)[1] == "逐行"
    print("Local matching, timing, sidecar, malformed files and cancellation OK")

if __name__ == "__main__":
    run()
