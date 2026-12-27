"""Bounded WinHTTP transport tests. No real network or player access."""
import ctypes as c
import gzip
import os
import urllib.error
from unittest.mock import patch

import transport as t


class Server:
    def __init__(self, body=b'ok', responses=None):
        self.raw=body
        self.responses=list(responses or [(200, '')])
        self.closed=[]
        self.paths=[]
        self.options=[]

    def WinHttpOpen(self, agent, mode, proxy, bypass, flags):
        assert mode==1 and not proxy and not bypass and not flags
        assert agent=='unit'
        return 1

    def WinHttpSetTimeouts(self, handle, *args):
        assert handle in (1,3) and len(args)==4 and all(0<x<=4000 for x in args)
        return 1

    def WinHttpConnect(self, session, name, port, flags):
        assert session==1 and name=='demo.invalid' and port==443
        return 2

    def WinHttpOpenRequest(self, handle, method, path, *args):
        assert handle==2 and method=='GET' and args[-1]==t.SECURE
        self.paths.append(path)
        self.status,self.location=self.responses.pop(0)
        return 3

    def WinHttpSetOption(self, handle, key, value, size):
        assert handle==3 and size==4
        self.options.append((key,value._obj.value))
        return 1

    def WinHttpSendRequest(self, handle, headers, size, data, *args):
        assert self.options[-2:]==[(63,3),(77,2)]
        assert not data and headers=='Accept-Encoding: gzip\r\n' and size==len(headers)
        return 1

    def WinHttpReceiveResponse(self, handle, arg):
        return 1

    def WinHttpQueryHeaders(self, handle, kind, key, out, size, idx):
        if kind==t.STATUS_NUMBER:
            out._obj.value=self.status
        elif kind==t.LOCATION:
            out._obj.value=self.location
        elif kind==t.ENCODING and self.raw[:2]==b'\x1f\x8b':
            out._obj.value='GZip'
        else:
            c.set_last_error(t.HEADER_NOT_FOUND)
            return 0
        return 1

    def WinHttpReadData(self, handle, buf, size, got):
        chunk=self.raw[:min(3,size)]
        self.raw=self.raw[len(chunk):]
        c.memmove(buf,chunk,len(chunk))
        got._obj.value=len(chunk)
        return 1

    def WinHttpCloseHandle(self, handle):
        self.closed.append(handle)
        return 1


def fetch(server, size=1024, active=None):
    req=t.request('https://demo.invalid/a?k=%26',{'User-Agent':'unit','Accept-Encoding':'gzip'},limit=size,active=active)
    with patch.object(t,'api',return_value=server),patch.object(t,'proxy_for',return_value=(1,None)):
        try:
            return t.urlopen(req,timeout=4)
        finally:
            assert server.closed==[3]*len(server.paths)+[2,1],server.closed


def must_raise(exc, fn, *args):
    try:
        fn(*args)
    except exc as e:
        return e
    raise AssertionError(str(exc))


def run():
    for url in ('http://demo.invalid/','https://x@y/','https://x:81','https://x/#abc',
                'https://x\\test','https://x/\r\nabc','file:///hello','https://'):
        must_raise(ValueError,t.endpoint,url)
    with patch.dict(os.environ,{'https_proxy':'http://localhost:8181','no_proxy':'demo.invalid'},clear=True):
        assert t.proxy_for('demo.invalid')==(1,None)
        assert t.proxy_for('test.invalid')==(3,'localhost:8181')
        os.environ['https_proxy']='http://user:pwd@localhost:8181'
        must_raise(OSError,t.proxy_for,'test.invalid')
    with patch.dict(os.environ,{},clear=True):
        assert t.proxy_for('test.invalid')==(4,None)
    assert t.api().WinHttpOpen
    assert fetch(Server(b'abc'),3).read()==b'abc'
    assert fetch(Server(b'')).read()==b''
    canceled=Server(b'abcdef')
    must_raise(InterruptedError,fetch,canceled,1024,lambda:False)
    assert canceled.paths==[]
    canceled=Server(b'abcdef')
    must_raise(InterruptedError,fetch,canceled,1024,lambda:len(canceled.raw)>3)
    assert canceled.raw==b'def'
    must_raise(ValueError,fetch,Server(b'1234'),3)
    server=Server(gzip.compress(b'example'),[(302,'/b'),(200,'')])
    with fetch(server) as response:
        assert response.headers['Content-Encoding']=='gzip'
        assert gzip.decompress(response.read())==b'example'
    assert server.paths==['/a?k=%26','/b']
    for url in ('https://external.invalid/a','http://demo.invalid','//else.invalid',''):
        must_raise(ValueError,fetch,Server(responses=[(302,url)]))
    must_raise(OSError,fetch,Server(responses=[(301,'/a')]*3))
    for status in (404,429,500):
        assert must_raise(urllib.error.HTTPError,fetch,Server(responses=[(status,'')])).code==status
    with patch.object(t.time,'monotonic',side_effect=[0,5]):
        must_raise(TimeoutError,fetch,Server())
    with patch.object(Server,'WinHttpReceiveResponse',return_value=0):
        must_raise(OSError,fetch,Server())
    print('WinHTTP limits, short reads, redirects, timeouts, proxies and handle cleanup OK')


if __name__=='__main__':
    run()
