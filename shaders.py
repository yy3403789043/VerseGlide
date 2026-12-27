"""Compile the same SM4 HLSL used in the GPU tests once per build."""
from pathlib import Path
import ctypes as c
def compile_shaders():
 source=Path('live.cpp').read_text('utf8').split('const char* shader=R"(',1)[1].split(')";',1)[0].encode()
 compile=c.WinDLL('d3dcompiler_47.dll').D3DCompile
 p=c.c_void_p
 def access(blob,index,kind):
  addr=c.cast(blob,c.POINTER(c.POINTER(p)))[0][index]
  return c.WINFUNCTYPE(kind,p)(addr)(blob)
 def extract(blob):
  if not blob:return b''
  data=c.string_at(access(blob,3,p),access(blob,4,c.c_size_t))
  access(blob,2,c.c_ulong)
  return data
 for name in (b'vs',b'ps'):
  code,err=p(),p()
  hr=compile(source,c.c_size_t(len(source)),None,None,None,name,name+b'_4_0',1<<15,0,c.byref(code),c.byref(err))
  errors=extract(err)
  if hr:raise RuntimeError(errors)
  data=extract(code)
  assert data.startswith(b'DXBC')
  Path(name.decode()+'.cso').write_bytes(data)
if __name__=='__main__':compile_shaders()
