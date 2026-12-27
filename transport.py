"""Small, synchronous HTTPS reader for public catalog requests on Windows 11.

Use the OS certificate store and proxy settings. No background transfer,
cookies, automatic credentials, HTTP downgrades or cross-host redirects.
"""
import ctypes as c
import functools
import io
import time
import urllib.error
import urllib.parse

P, W, U = c.c_void_p, c.c_wchar_p, c.c_uint32
SECURE = 0x00800000
STATUS_NUMBER = 19 | 0x20000000
ENCODING, LOCATION = 29, 33
HEADER_NOT_FOUND = 12150

@functools.lru_cache(1)
def api():
    lib = c.WinDLL('winhttp.dll', winmode=0x800, use_last_error=True)
    def bind(name, result, *args):
        fn = getattr(lib,'WinHttp'+name)
        fn.argtypes, fn.restype = args, result
    bind('Open', P, W,U,W,W,U)
    bind('Connect', P, P,W,c.c_ushort,U)
    bind('OpenRequest', P, P,W,W,W,W,P,U)
    bind('SetTimeouts', c.c_int, P,c.c_int,c.c_int,c.c_int,c.c_int)
    bind('SetOption', c.c_int, P,U,P,U)
    bind('SendRequest', c.c_int, P,W,U,P,U,U,c.c_size_t)
    bind('ReceiveResponse', c.c_int, P,P)
    bind('QueryHeaders', c.c_int, P,U,W,P,P,P)
    bind('ReadData', c.c_int, P,P,U,P)
    bind('CloseHandle', c.c_int, P)
    return lib

def checked(result):
    if not result:
        raise c.WinError(c.get_last_error())
    return result

def option(handle, key, value):
    v = U(value)
    checked(api().WinHttpSetOption(handle,key,c.byref(v),4))

def header(handle, kind):
    v = U() if kind == STATUS_NUMBER else c.create_unicode_buffer(2048)
    size = U(c.sizeof(v))
    ok = api().WinHttpQueryHeaders(handle,kind,None,c.byref(v),c.byref(size),None)
    if not ok and kind != STATUS_NUMBER and c.get_last_error()==HEADER_NOT_FOUND:
        return ''
    checked(ok)
    return v.value

def body(handle, deadline, limit, active=None):
    # The API may return arbitrarily short chunks even for a single JSON line.
    buf = c.create_string_buffer(32768)
    got = U()
    result = io.BytesIO()
    while True:
        if active is not None and not active():
            raise InterruptedError('track changed')
        if time.monotonic() >= deadline:
            raise TimeoutError('response deadline')
        size = min(len(buf),limit+1-result.tell())
        checked(api().WinHttpReadData(handle,buf,size,c.byref(got)))
        if not got.value:
            result.seek(0)
            return result
        if result.tell()+got.value>limit:
            raise ValueError('response too large')
        result.write(buf[:got.value])

def endpoint(url):
    parts = urllib.parse.urlsplit(url)
    if (parts.scheme!='https' or not parts.hostname or parts.username is not None
        or parts.port not in (None,443) or parts.fragment or '\\' in url
        or any(ord(x)<32 for x in url)):
        raise ValueError('invalid HTTPS endpoint')
    path = (parts.path or '/')+('?' + parts.query if parts.query else '')
    return parts.hostname,path

def request(url,headers,limit=768*1024,active=None):
    from urllib.request import Request
    req=Request(url,headers=headers)
    req.response_limit=limit
    req.active=active
    return req

def proxy_for(host):
    import urllib.request
    # Respect the explicit HTTP proxy for HTTPS when present. Otherwise
    # delegate to Windows including its per-user proxy and PAC configuration.
    env = urllib.request.getproxies_environment()
    if 'https' not in env:
        return 4,None
    if urllib.request.proxy_bypass_environment(host,env):
        return 1,None
    addr = env['https']
    p = urllib.parse.urlsplit(addr if '://' in addr else 'http://'+addr)
    if (not p.hostname or p.scheme!='http' or p.username is not None or p.path not in ('','/')
        or p.query or p.fragment or any(ch.isspace() for ch in addr)):
        raise OSError('unsupported proxy configuration')
    return 3,p.netloc

def urlopen(request,timeout=4):
    url = request.full_url
    active = getattr(request,'active',None)
    host,path = endpoint(url)
    access,proxy = proxy_for(host)
    lib = api()
    deadline = time.monotonic()+timeout
    agent = request.get_header('User-agent') or 'VerseGlide/1.0'
    headers = 'Accept-Encoding: gzip\r\n' if request.get_header('Accept-encoding')=='gzip' else None
    limit = min(768*1024,getattr(request, "response_limit", 768*1024))
    session = checked(lib.WinHttpOpen(agent,access,proxy,None,0))
    try:
        ms = max(1,int(timeout*1000))
        checked(lib.WinHttpSetTimeouts(session,ms,ms,ms,ms))
        conn = checked(lib.WinHttpConnect(session,host,443,0))
        try:
            for _ in range(3):
                if active is not None and not active():
                    raise InterruptedError('track changed')
                if time.monotonic()>=deadline:
                    raise TimeoutError('request deadline')
                handle = checked(lib.WinHttpOpenRequest(conn,'GET',path,None,None,None,SECURE))
                try:
                    option(handle,63,3) # disable cookies and automatic redirects
                    option(handle,77,2) # never use default login credentials
                    checked(lib.WinHttpSendRequest(handle,headers,len(headers or ''),None,0,0,0))
                    checked(lib.WinHttpReceiveResponse(handle,None))
                    status = header(handle,STATUS_NUMBER)
                    if status in (301,302,303,307,308):
                        location = header(handle,LOCATION)
                        url = urllib.parse.urljoin(url,location)
                        target,path = endpoint(url)
                        if not location or target!=host:
                            raise ValueError('redirect outside endpoint')
                        continue
                    if not 200<=status<300:
                        raise urllib.error.HTTPError(url,status,'HTTP response',{},None)
                    encoding = header(handle,ENCODING).lower()
                    result = body(handle,deadline,limit,active)
                    result.headers = {'Content-Encoding':encoding}
                    return result
                finally:
                    lib.WinHttpCloseHandle(handle)
            raise OSError('redirect limit')
        finally:
            lib.WinHttpCloseHandle(conn)
    finally:
        lib.WinHttpCloseHandle(session)
