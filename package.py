"""Generate the Windows Compression API payload and integrity manifest for live.cpp."""
from pathlib import Path
import ctypes as c,sys,io,zipfile,hashlib,struct,PIL
here=Path(__file__).resolve().parent
prefix=Path(sys.base_prefix)
assert sys.version_info[:2]==(3,13) and sys.maxsize>2**32
files={}
for n in ('SessionHost.exe','bridge.py','session.py','netease.py','netease_bar.py','fallback.py','sources.py','translation.py','amll.json.gz','ticker.py','control.py'):
 if n=='amll.json.gz' and not (here/n).exists():continue
 files[n]=(here/n).read_bytes()
for n in ('pythonw.exe','python313.dll','python3.dll','vcruntime140.dll','vcruntime140_1.dll','LICENSE.txt'):
 files[n]=(prefix/n).read_bytes()
for n in ('_asyncio','_bz2','_ctypes','_decimal','_elementtree','_hashlib','_lzma','_overlapped','_queue','_socket','_ssl','pyexpat','select','unicodedata'):
 files[n+'.pyd']=(prefix/'DLLs'/(n+'.pyd')).read_bytes()
for n in ('libcrypto-3.dll','libssl-3.dll','libffi-8.dll','zlib1.dll'):
 files[n]=(prefix/'DLLs'/n).read_bytes()
files['python313._pth']=b'python313.zip\n.\n'
data=io.BytesIO()
keep=set('sysconfig asyncio collections concurrent ctypes email encodings html http importlib json logging pathlib re urllib xml zipfile zoneinfo'.split())
omit=set('pydoc pdb antigravity turtle doctest idlelib this webbrowser zipapp smtpd tabnanny trace trace_modules imaplib ftplib poplib mailbox mailcap difflib dis cProfile wsgiref dbm profile'.split())-{'dis','difflib'}
with zipfile.ZipFile(data,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in sorted((prefix/'Lib').iterdir()):
  if p.is_dir() and p.name not in keep:continue
  if p.stem in omit:continue
  for q in sorted(p.rglob('*.py')) if p.is_dir() else (p,):
   if q.suffix=='.py' and 'tests' not in q.parts:
    z.writestr(zipfile.ZipInfo(q.relative_to(prefix/'Lib').as_posix()),q.read_bytes(),zipfile.ZIP_DEFLATED,9)
files['python313.zip']=data.getvalue()
src=Path(PIL.__file__).parent
for n in '__init__ _version ExifTags ImageMode TiffTags _binary _deprecate _util Image ImageColor ImageFont ImageText ImageDraw ImageFilter ImageFile ImagePalette ImageOps ImageChops ImagePath'.split():
 files['PIL/'+n+'.py']=(src/(n+'.py')).read_bytes()
for n in ('_imaging','_imagingft'):
 q=next(src.glob(n+'.*.pyd'));files['PIL/'+q.name]=q.read_bytes()
files['Pillow-LICENSE.txt']=next(src.parent.glob('pillow-*.dist-info/licenses/LICENSE')).read_bytes()
for name in ('NOTICE.md','PRIVACY.md','README.md','README.en.md','LICENSE','CONTRIBUTING.md'):
 files[name]=(here/name).read_bytes()
files['Components.txt']=(
 f'VerseGlide 0.1.6\nCPython {sys.version.split()[0]} (selected standard library modules, LICENSE.txt)\n'
 f'Pillow {PIL.__version__} (selected modules and native components, Pillow-LICENSE.txt)\n'
 'AMLL metadata (CC0) https://github.com/amll-dev/amll-ttml-db\n'
 'See NOTICE.md for dependencies and LICENSE for VerseGlide.\n').encode()
payload=b''.join(files.values())
manifest=struct.pack('<II',len(files),len(payload))
for name,body in files.items():
 assert len(name)<64 and '..' not in name
 manifest+=struct.pack('<64sI32s',name.encode('ascii'),len(body),hashlib.sha256(body).digest())
tag=hashlib.sha256(manifest).hexdigest()[:16]
cab=c.WinDLL('cabinet',use_last_error=True)
handle=c.c_void_p()
if not cab.CreateCompressor(5,None,c.byref(handle)):raise c.WinError(c.get_last_error())
try:
 dest=c.create_string_buffer(len(payload)+65536)
 used=c.c_size_t()
 if not cab.Compress(handle,payload,c.c_size_t(len(payload)),dest,c.c_size_t(len(dest)),c.byref(used)):raise c.WinError(c.get_last_error())
 (here/'runtime.bin').write_bytes(tag.encode()+manifest+dest.raw[:used.value])
finally:cab.CloseCompressor(handle)
print('runtime',tag,len(files),'files',len(payload),'compressed',used.value)
