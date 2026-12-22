"""Offline regression tests for language selection and same-language suppression."""
import tempfile
from pathlib import Path
from unittest.mock import patch
import bridge as b
import sources
from translation import CODES

def run():
 doc='''<tt xmlns="http://www.w3.org/ns/ttml" xmlns:i="urn:test" xml:lang="zh-Hant">
 <head><translations>
 <translation xml:lang="zh-Hans"><text for="A">简体对照</text><text for="B">天空</text></translation>
 <translation xml:lang="zh-TW"><text for="B">藍天</text></translation>
 <translation xml:lang="en-US"><text for="B">Sky</text><text for="A">Test lyric</text></translation>
 </translations></head><body>
 <p begin="1" end="2" i:key="A">測試歌詞<span i:role="x-translation" xml:lang="ja">テスト</span></p>
 <p begin="3" end="4" i:key="B" xml:lang="en">Sky</p>
 </body></tt>'''
 lines=b.parse(doc)
 assert b.translations('0',doc,lines,0)[0]=={3000:'天空'}
 assert b.translations('0',doc,lines,1)[0]=={3000:'藍天'}
 assert b.translations('0',doc,lines,2)[0]=={1000:'Test lyric'}
 assert b.translations('0',doc,lines,3)[0]=={1000:'テスト'}
 assert not b.translations('0',doc,lines,4)[0]
 assert not b.translations('0',doc.replace('zh-Hant','zh-Hans'),lines,0)[0].get(1000)
 assert not b.translations('0',doc.replace(' xml:lang="zh-Hant"','').replace('简体对照','测试，歌词！'),lines,0)[0].get(1000)
 assert b.translations('0',doc.replace('zh-Hant','ja'),lines,0)[0][1000]=='简体对照'
 assert ''.join(n[0] for n in lines[0][3])=='測試歌詞'
 with tempfile.TemporaryDirectory() as td,patch.object(sources,'FOLDER',Path(td)):
  song=('Demo','Band','Album',8000)
  file=Path(td)/'Band - Demo.en.lrc'
  file.write_text('[00:01.000]A local translation\n[00:02.500]Unmatched','utf8')
  assert b.translations('0',None,lines,2,song)[0]=={1000:'A local translation'}
  assert not b.translations('0',None,lines,0,song)[0]
  assert b.translations('0',doc,lines,2,song)[0]=={1000:'Test lyric'}
  for idx,code in enumerate(CODES):
   b.configure((idx<<16)+1)
   assert b.COLUMN==14.4
   content='번역' if code=='ko' else 'テスト' if code=='ja' else 'Target'
   assert b.layout(lines,{1000:content})
  b.configure(0)
 print('12 targets / region tags / mixed language / TTML keys / exact local timestamps OK')
if __name__=='__main__':run()
