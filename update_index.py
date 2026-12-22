"""Fetch only AMLL metadata. Never include songs or lyric text in a source release."""
import gzip
import json
from pathlib import Path
import re
import urllib.request
from fallback import title, fold

URL = 'https://raw.githubusercontent.com/amll-dev/amll-ttml-db/main/metadata/raw-lyrics-index.jsonl'
OUT = Path(__file__).with_name('amll.json.gz')

def build(data):
    index = {}
    for line in data.decode('utf-8-sig').splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        meta = dict(item['metadata'])
        filename = item['rawLyricFile']
        if not re.fullmatch(r'[a-zA-Z0-9_-]+\.ttml',filename):
            continue
        for name in meta.get('musicName', []):
            row = [filename, list(map(fold, meta.get('artists',[]))),
                   list(map(fold,meta.get('album',[]))),
                   meta.get('appleMusicId',[]), meta.get('ncmMusicId',[])]
            index.setdefault(title(name), []).append(row)
    if not index:
        raise ValueError("Empty metadata")
    return index

if __name__ == '__main__':
    try:
        with urllib.request.urlopen(URL,timeout=12) as response:
            raw = response.read(16*1024*1024+1)
        if len(raw)>16*1024*1024:
            raise ValueError("Unexpected metadata size")
        index = build(raw)
        temp=OUT.with_suffix('.tmp')
        temp.write_bytes(gzip.compress(json.dumps(index,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))
        temp.replace(OUT)
        print('AMLL metadata records:',sum(map(len,index.values())))
    except (OSError, ValueError, KeyError, TypeError) as error:
        print('AMLL metadata unavailable. Retaining any previous index.',type(error).__name__)
        raise SystemExit(1)
