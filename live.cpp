#define UNICODE
#define _UNICODE
#define NOMINMAX
#include <windows.h>
#include <windowsx.h>
#include <wtsapi32.h>
#include <shellapi.h>
#include <d3d11.h>
#include <dxgi1_3.h>
#include <dcomp.h>
#include <d3dcompiler.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <io.h>
#include <fcntl.h>


struct Glyph{float width,u,v;};
struct Letter{int id;float x,w,start,width,at,dur,stress,center;int j,count;};

bool bilingual=true;
struct SubGlyph{int id;float center;};
struct Row{int begin,end,word,count;float width;int cut,subs,subcut;float subwidth;Letter letters[192];SubGlyph text[96];};
static_assert(sizeof(Letter)==44);
Row* rows=nullptr;int N=0,current=-1,offsetMs=0,atlasSize=1;Glyph glyphs[1024];
BYTE* linkData;HANDLE mapping,helper,mediaNotice,helperJob;DWORD rev=0;
static bool displayOff=false,sessionLocked=false,displayChanged=true;
static bool desktopLocked(HMODULE wts){
 if(!wts)return false;
 auto query=(decltype(&WTSQuerySessionInformationW))GetProcAddress(wts,"WTSQuerySessionInformationW");
 auto dispose=(decltype(&WTSFreeMemory))GetProcAddress(wts,"WTSFreeMemory");
 LPWSTR raw=nullptr;DWORD bytes=0;
 if(!query||!dispose||!query(WTS_CURRENT_SERVER_HANDLE,WTS_CURRENT_SESSION,WTSSessionInfoEx,&raw,&bytes))return false;
 auto info=(WTSINFOEXW*)raw;
 bool lockedNow=info&&bytes>=sizeof(*info)&&info->Level==1&&info->Data.WTSInfoExLevel1.SessionFlags==WTS_SESSIONSTATE_LOCK;
 dispose(raw);return lockedNow;
}
// In an explicit diagnostic run on a locked desktop, sample only the test
// window's own DC. The lock screen hides it from desktop capture.
static bool auditBoardOnly=false;
static PVOID volatile auditBoard=nullptr;
static const GUID sessionDisplay={0x2b84c20e,0xad23,0x4ddf,{0x93,0xdb,0x05,0xff,0xbd,0x7e,0xfc,0xa5}};
static void waitForMedia(DWORD ms){
 MsgWaitForMultipleObjectsEx(mediaNotice?1:0,mediaNotice?&mediaNotice:nullptr,ms,QS_ALLINPUT,MWMO_INPUTAVAILABLE);
}
static double displayInterval(HMONITOR monitor){
 MONITORINFOEXW info={};info.cbSize=sizeof(info);
 DEVMODEW mode={};mode.dmSize=sizeof(mode);
 if(monitor&&GetMonitorInfoW(monitor,&info)&&EnumDisplaySettingsW(info.szDevice,ENUM_CURRENT_SETTINGS,&mode)
   &&mode.dmDisplayFrequency>1)return 1000./fmax(60.,fmin(240.,double(mode.dmDisplayFrequency)));
 return 1000./60;
}
wchar_t statusText[512]=L"正在连接播放器";
double clockAt=0,clockPos=0,rate=0;
double freq; double timeMs(){LARGE_INTEGER t;QueryPerformanceCounter(&t);return t.QuadPart*1000.0/freq;}
float sat(float v){return fminf(1,fmaxf(0,v));}
float S(float v){v=sat(v);return v*v*(3-2*v);}
float soft(float v){v=sat(v);return v*v*v*(10+v*(-15+v*6));}
float gauss(float v){return expf(-v*v*.5f);}
int W,H;float unit=76,black=0;HWND win;bool run=true,paused=false,locked=false,bench=false,exporting=false,drag=false;
#include "ui_language.h"
#include "options.h"
POINT grip;HANDLE stopEvent;volatile LONG light=0,box=800,lum=0;
NOTIFYICONDATA tray={};UINT shellReady=RegisterWindowMessageW(L"TaskbarCreated");FILE* logFile;
static bool launchReplacement(const wchar_t* mode=L"--restart-from");
static ULONGLONG graphicsRetryAfter=0;
void fail(HRESULT hr,const char* reason){
 if(SUCCEEDED(hr))return;
 if(!logFile&&!exporting&&win&&GetTickCount64()>=graphicsRetryAfter&&
    (hr==DXGI_ERROR_DEVICE_REMOVED||hr==DXGI_ERROR_DEVICE_RESET||hr==DXGI_ERROR_DRIVER_INTERNAL_ERROR||hr==DXGI_ERROR_DEVICE_HUNG)){
  // The old textures and their upload handles may be gone. Recover the
  // complete session once, never enter a crash/restart loop on a bad driver.
  if(launchReplacement(L"--recover-display-from")){
   if(tray.hWnd)Shell_NotifyIcon(NIM_DELETE,&tray);
   ExitProcess(0);
  }
 }
 char msg[1024];snprintf(msg,sizeof(msg),"%s (0x%08lx)",reason,(long)hr);
 if(logFile){fprintf(logFile,"%s\n",msg);fflush(logFile);}else if(!exporting)MessageBoxA(NULL,msg,"VerseGlide",MB_ICONERROR);else fprintf(stderr,"%s\n",msg);
 ExitProcess(2);
}
#define OK(f) fail((f),#f)
ID3D11Device *dev;ID3D11DeviceContext *ctx;IDXGISwapChain2* chain;ID3D11RenderTargetView *rt;ID3D11Texture2D *back,*readback;ID3D11Buffer *vb;
IDCompositionDevice* dcomp;IDCompositionTarget *target;IDCompositionVisual *visual;HANDLE frameReady;
struct Vertex{float x,y,u,v,opacity,blur,head,glow,night,trim,focus,pad;};
Vertex vertices[6*((192+96)*4+80)];int vc;
#ifdef BUNDLED
struct Compiled {
 void* data;DWORD size;
 void* GetBufferPointer(){return data;}
 DWORD GetBufferSize(){return size;}
 void Release(){}
};
Compiled* compile(const char* entry,const char*){
 HRSRC handle=FindResourceW(nullptr,MAKEINTRESOURCEW(*entry=='v'?103:104),RT_RCDATA);
 if(!handle)fail(E_FAIL,"shader");
 static Compiled buffers[2];auto blob=&buffers[*entry=='v'?0:1];
 blob->data=LockResource(LoadResource(nullptr,handle));blob->size=SizeofResource(nullptr,handle);
 return blob;
}
#else
const char* shader=R"(
struct V{float4 xyuv:POSITION;float4 val:TEXCOORD0;float4 param:TEXCOORD1;};
struct P{float4 pos:SV_Position;float2 uv:TEXCOORD0;float4 val:TEXCOORD1;float4 param:TEXCOORD2;};
P vs(V v){P p;p.pos=float4(v.xyuv.xy,0,1);p.uv=v.xyuv.zw;p.val=v.val;p.param=v.param;return p;}
Texture2D priorTex:register(t2);Texture2D uiTex:register(t1);Texture2D atlas:register(t0);SamplerState sm:register(s0);
// Distance to a symmetric tapered shape. Rounding after the distance
// calculation gives every corner the same radius at any window scale.
float tapered(float2 p,float x0,float x1,float h0,float h1,float radius){
 p.y=abs(p.y);
 float2 l=float2(x0,h0),r=float2(x1,h1),v=r-l;
 float2 d=p-l-v*saturate(dot(p-l,v)/dot(v,v));
 float edge=length(d);
 float a=length(float2(p.x-x0,max(0,p.y-h0)));
 float b=length(float2(p.x-x1,max(0,p.y-h1)));
 float dist=min(edge,min(a,b));
 bool inside=p.x>=x0&&p.x<=x1&&(p.y-h0)*v.x<=(p.x-x0)*v.y;
 return (inside?-dist:dist)-radius;
}
float transport(float2 p,float morph,float dir,float wave){
 if(abs(dir)<.5){
  // Split the play symbol along its slope. The split opens into two bars.
  float m=morph;
  float radius=lerp(2.65,2.05,m);
  float a=tapered(p,lerp(-8.6,-8.7,m),lerp(.95,-3.82,m),
                   11.65,lerp(6.32,11.65,m),radius);
  float b=tapered(p,lerp(.95,3.82,m),lerp(12.25,8.7,m),
                   lerp(6.32,11.65,m),lerp(0,11.65,m),radius);
  return min(a,b);
 }
 p.x*=dir;
 // A skip passes one lobe forward while the other rolls into its place.
 float travel=17.35*wave;
 float mid=tapered(p,-15.65+travel,-1.70+travel,8.02,0,1.85);
 float lead=max(.001,1-wave);
 float tail=max(.001,wave);
 float a=tapered((p-float2(8.675+wave*8.675,0))/lead,-6.975,6.975,8.02,0,1.85)*lead;
 float b=tapered((p-float2(-8.675-(1-wave)*8.675,0))/tail,-6.975,6.975,8.02,0,1.85)*tail;
 return min(mid,min(a+max(0,1-14*lead),b+max(0,1-14*tail)));
}
cbuffer Material:register(b0){float4 foreground;float4 tint;float4 props;};
Texture2D screen:register(t3);
float3 blurred(float2 uv,float radius){
 float2 d=float2(.025,.0416667)*radius;
 float3 sum=screen.SampleLevel(sm,uv,0).rgb*4;
 sum+=2*(screen.SampleLevel(sm,uv+float2(d.x,0),0).rgb+screen.SampleLevel(sm,uv-float2(d.x,0),0).rgb+
         screen.SampleLevel(sm,uv+float2(0,d.y),0).rgb+screen.SampleLevel(sm,uv-float2(0,d.y),0).rgb);
 sum+=screen.SampleLevel(sm,uv+d,0).rgb+screen.SampleLevel(sm,uv-d,0).rgb+
      screen.SampleLevel(sm,uv+float2(d.x,-d.y),0).rgb+screen.SampleLevel(sm,uv-float2(d.x,-d.y),0).rgb;
 return sum/16;
}
float4 ps(P i):SV_Target{
 if(i.param.w>5.5){
  float a=saturate(.5+(.5-length(i.uv-.5))*i.val.y)*i.val.x*foreground.a;
  return float4(lerp(foreground.rgb,(1-i.param.x).xxx,props.x)*a,a);
 }
 if(i.param.w>3.5){
  float2 wh=i.val.yz,p=(i.uv-.5)*wh;
  float r=min(wh.x,wh.y)*(i.param.w>4.5?.04:.105);
  float2 q=abs(p)-wh*.5+r;
  float dist=length(max(q,0))+min(max(q.x,q.y),0)-r;
  if(i.param.w>4.5){
   float along=q.x>q.y?p.y:p.x;
   float dash=1-smoothstep(.18,.32,abs(frac(along/clamp(wh.y*.044,12.,26.))-.5));
   float a=i.val.x*dash*exp2(-.84*(dist+2)*(dist+2));
   return float4((1-i.param.x).xxx*a,a);
  }
  float mask=saturate(.5-dist);
  float3 color=tint.rgb;
  float alpha=tint.a;
  if(props.z>.5){
   float rim=exp2(-abs(dist)*.12);
   float2 uv=.5+(i.uv-.5)*(1-.048*rim);
   float3 bg=blurred(uv,.35+props.y*1.75);
   float l=dot(bg,float3(.213,.715,.072));
   bg=lerp(l.xxx,bg,1.25);
   float frost=props.y*.84;
   alpha=tint.a+(1-tint.a)*frost*saturate(tint.a*6);
   color=lerp(bg,color,tint.a/max(.001,alpha));
   color+=.06*(1-i.uv.y)+.038*rim;
  }
  float shine=(.11+.36*pow(abs(i.uv.y*2-1),5))*(1-smoothstep(.35,1.6,abs(dist+1)));
  color=lerp(color,float3(1,1,1),shine);
  return float4(color*(alpha*mask),alpha*mask);
 }
 if(i.param.w>2.5){
  float2 p=(i.uv-.5)*64;
  float dist=transport(p,i.val.z,i.val.w,i.param.y)*i.val.y;
  float ink=saturate(.5-dist)*i.val.x;
  float shadow=i.param.z*.28*i.val.x*exp2(-.21*max(0,dist)*max(0,dist))*(1-ink);
  float tone=ink*(1-i.param.x)+shadow*i.param.x;
  return float4(tone.xxx,ink+shadow);
 }
 if(i.param.w>1.5){
  float2 d=abs((i.uv-.5)*i.val.yz)-float2(max(0,(i.val.y-i.val.z)*.5),0);
  float a=saturate(.5+.5*i.val.z-length(max(d,0)))*i.val.x;
  return float4((1-i.param.x)*a.xxx,a);
 }
 if(i.param.w>.5){
  float2 ui=i.param.w>1.2?priorTex.Sample(sm,i.uv).rg:uiTex.Sample(sm,i.uv).rg;
  float a=ui.r*i.val.x, shade=ui.g*i.val.x*(1-a)*i.param.z;
  float c=(1-i.param.x)*a+i.param.x*shade;
  return float4(c,c,c,a+shade);
 }
 float4 a=atlas.Sample(sm,i.uv);
 // Interpolate adjacent blur radii, never mix a crisp outline into a far line.
 float focusDistance=i.val.y*props.w;
 float ink=lerp(lerp(a.r,a.g,saturate(focusDistance*2.15)),a.b,
                smoothstep(.32,1.,focusDistance)*.65);
 float k=lerp(1-smoothstep(.3,.76,dot(foreground.rgb,float3(.21,.72,.07))),i.param.x,props.x);
 float h=i.val.z;
 float lit=smoothstep(-.216,.216,h);
 float crest=exp2(-10*h*h)*i.param.z;
 float opa=i.val.x*lerp(.334,.952,lit);
 float core=ink*saturate(opa+.046*crest+.045*i.val.w);
 float halo=(.35*a.b+.16*a.a)*i.val.w*(.38+.62*lit)+(.10*a.b+.055*a.a)*crest;
 halo*=lerp(1,.27,k);
 float edge=(.52*a.b+.33*a.a)*i.val.x*lerp(.75+.25*lit,.42,focusDistance);
 float alpha=core+(1-core)*(halo+(1-halo)*edge);
 float3 inkColor=lerp(foreground.rgb,(1-k).xxx,props.x);
 float3 color=inkColor*(core+(1-core)*halo)+k*(1-core)*(1-halo)*edge;
 return float4(color,alpha)*foreground.a;
}
)";
ID3DBlob* compile(const char*entry,const char*model){
 ID3DBlob *code=0,*err=0;HRESULT hr=D3DCompile(shader,strlen(shader),0,0,0,entry,model,D3DCOMPILE_OPTIMIZATION_LEVEL3,0,&code,&err);
 fail(hr,err?(char*)err->GetBufferPointer():"shader");return code;
}
#endif
DWORD geometry=0;
void buffer(){
 geometry++;
 if(back){ctx->OMSetRenderTargets(0,0,0);rt->Release();back->Release();OK(chain->ResizeBuffers(0,W,H,DXGI_FORMAT_UNKNOWN,DXGI_SWAP_CHAIN_FLAG_FRAME_LATENCY_WAITABLE_OBJECT));}
 if(exporting){
  D3D11_TEXTURE2D_DESC t={};t.Width=W;t.Height=H;t.MipLevels=1;t.ArraySize=1;t.Format=DXGI_FORMAT_B8G8R8A8_UNORM;t.SampleDesc.Count=1;t.BindFlags=D3D11_BIND_RENDER_TARGET;
  OK(dev->CreateTexture2D(&t,0,&back));t.BindFlags=0;t.Usage=D3D11_USAGE_STAGING;t.CPUAccessFlags=D3D11_CPU_ACCESS_READ;OK(dev->CreateTexture2D(&t,0,&readback));
 }else OK(chain->GetBuffer(0,__uuidof(ID3D11Texture2D),(void**)&back));
 OK(dev->CreateRenderTargetView(back,0,&rt));D3D11_VIEWPORT vp={0,0,(float)W,(float)H,0,1};ctx->RSSetViewports(1,&vp);
}
void initGPU(){
 // Allow the tray and lyrics to work on a remote desktop without a hardware adapter.
 // This overlay has one render thread. Avoid speculative driver workers.
 UINT flags=D3D11_CREATE_DEVICE_BGRA_SUPPORT|D3D11_CREATE_DEVICE_PREVENT_INTERNAL_THREADING_OPTIMIZATIONS;
 HRESULT created=D3D11CreateDevice(0,D3D_DRIVER_TYPE_HARDWARE,0,flags,0,0,D3D11_SDK_VERSION,&dev,0,&ctx);
 if(FAILED(created))created=D3D11CreateDevice(0,D3D_DRIVER_TYPE_HARDWARE,0,D3D11_CREATE_DEVICE_BGRA_SUPPORT,0,0,D3D11_SDK_VERSION,&dev,0,&ctx);
 if(FAILED(created))OK(D3D11CreateDevice(0,D3D_DRIVER_TYPE_WARP,0,D3D11_CREATE_DEVICE_BGRA_SUPPORT,0,0,D3D11_SDK_VERSION,&dev,0,&ctx));
 if(!exporting){
 IDXGIDevice *dx;IDXGIAdapter *ad;IDXGIFactory2 *factory;IDXGISwapChain1* s;
 OK(dev->QueryInterface(__uuidof(IDXGIDevice),(void**)&dx));OK(dx->GetAdapter(&ad));OK(ad->GetParent(__uuidof(IDXGIFactory2),(void**)&factory));
 DXGI_SWAP_CHAIN_DESC1 desc={};desc.Width=W;desc.Height=H;desc.Format=DXGI_FORMAT_B8G8R8A8_UNORM;desc.SampleDesc.Count=1;
 desc.BufferUsage=DXGI_USAGE_RENDER_TARGET_OUTPUT;desc.BufferCount=2;desc.Scaling=DXGI_SCALING_STRETCH;desc.SwapEffect=DXGI_SWAP_EFFECT_FLIP_SEQUENTIAL;
 desc.AlphaMode=DXGI_ALPHA_MODE_PREMULTIPLIED;desc.Flags=DXGI_SWAP_CHAIN_FLAG_FRAME_LATENCY_WAITABLE_OBJECT;
 OK(factory->CreateSwapChainForComposition(dev,&desc,0,&s));OK(s->QueryInterface(__uuidof(IDXGISwapChain2),(void**)&chain));
 OK(chain->SetMaximumFrameLatency(1));frameReady=chain->GetFrameLatencyWaitableObject();
 OK(DCompositionCreateDevice(dx,__uuidof(IDCompositionDevice),(void**)&dcomp));OK(dcomp->CreateTargetForHwnd(win,TRUE,&target));OK(dcomp->CreateVisual(&visual));OK(visual->SetContent(chain));OK(target->SetRoot(visual));OK(dcomp->Commit());
 s->Release();dx->Release();factory->Release();ad->Release();
 }
 buffer();
 auto vs=compile("vs","vs_4_0");auto ps=compile("ps","ps_4_0");ID3D11VertexShader *v;ID3D11PixelShader *p;
 OK(dev->CreateVertexShader(vs->GetBufferPointer(),vs->GetBufferSize(),0,&v));OK(dev->CreatePixelShader(ps->GetBufferPointer(),ps->GetBufferSize(),0,&p));ctx->VSSetShader(v,0,0);ctx->PSSetShader(p,0,0);
 D3D11_INPUT_ELEMENT_DESC attr[]={{"POSITION",0,DXGI_FORMAT_R32G32B32A32_FLOAT,0,0,D3D11_INPUT_PER_VERTEX_DATA,0},{"TEXCOORD",0,DXGI_FORMAT_R32G32B32A32_FLOAT,0,16,D3D11_INPUT_PER_VERTEX_DATA,0},{"TEXCOORD",1,DXGI_FORMAT_R32G32B32A32_FLOAT,0,32,D3D11_INPUT_PER_VERTEX_DATA,0}};
 ID3D11InputLayout *layout;OK(dev->CreateInputLayout(attr,3,vs->GetBufferPointer(),vs->GetBufferSize(),&layout));ctx->IASetInputLayout(layout);layout->Release();vs->Release();ps->Release();v->Release();p->Release();ctx->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
 D3D11_BUFFER_DESC bd={};bd.ByteWidth=sizeof(vertices);bd.Usage=D3D11_USAGE_DYNAMIC;bd.CPUAccessFlags=D3D11_CPU_ACCESS_WRITE;bd.BindFlags=D3D11_BIND_VERTEX_BUFFER;OK(dev->CreateBuffer(&bd,0,&vb));UINT stride=sizeof(Vertex),off=0;ctx->IASetVertexBuffers(0,1,&vb,&stride,&off);
 D3D11_SAMPLER_DESC sd={};sd.Filter=D3D11_FILTER_MIN_MAG_MIP_LINEAR;sd.AddressU=sd.AddressV=sd.AddressW=D3D11_TEXTURE_ADDRESS_CLAMP;sd.MaxLOD=2;sd.MipLODBias=-.55f;
 ID3D11SamplerState *sam;OK(dev->CreateSamplerState(&sd,&sam));ctx->PSSetSamplers(0,1,&sam);sam->Release();
 D3D11_BLEND_DESC blend={};auto &r=blend.RenderTarget[0];r.BlendEnable=TRUE;r.SrcBlend=r.SrcBlendAlpha=D3D11_BLEND_ONE;r.DestBlend=r.DestBlendAlpha=D3D11_BLEND_INV_SRC_ALPHA;r.BlendOp=r.BlendOpAlpha=D3D11_BLEND_OP_ADD;r.RenderTargetWriteMask=D3D11_COLOR_WRITE_ENABLE_ALL;
 ID3D11BlendState* bs;OK(dev->CreateBlendState(&blend,&bs));ctx->OMSetBlendState(bs,0,0xffffffff);bs->Release();
}

// The renderer owns the mapping for its entire lifetime. A stopped helper
// cannot keep valid command/clock slots or acknowledge the next generation.
static double nextLaunch=0,launchedAt=0;
static unsigned failedStarts=0;
static bool recovering=false;
static void bridgeDiagnostic(const char* stage,DWORD code,DWORD delay){
 wchar_t path[2048];
 ExpandEnvironmentStringsW(L"%LOCALAPPDATA%\\VerseGlide\\bridge-watch.log",path,2048);
 FILE* f=_wfopen(path,L"ab");if(!f)return;
 fseek(f,0,SEEK_END);
 if(ftell(f)>32768){fclose(f);f=_wfopen(path,L"wb");if(!f)return;}
 SYSTEMTIME t;GetLocalTime(&t);
 fprintf(f,"%04d-%02d-%02d %02d:%02d:%02d %s 0x%08lX retry_ms=%lu\n",
  t.wYear,t.wMonth,t.wDay,t.wHour,t.wMinute,t.wSecond,stage,code,delay);
 fclose(f);
}
static void retryBridge(double now,DWORD code,bool launchError){
 static const DWORD delays[]={300,1000,3000,10000,30000,60000,180000};
 if(!launchError&&now-launchedAt>60000)failedStarts=0;
 DWORD delay=delays[failedStarts];
 if(failedStarts<6)failedStarts++;
 if(launchError&&delay<10000)delay=10000;
 nextLaunch=now+delay;recovering=true;
 bridgeDiagnostic(launchError?"start":"exit",code,delay);
 swprintf(statusText,512,launchError?UiLang::tr(L"助手启动失败 · 自动重试中 (%08lX)"):UiLang::tr(L"播放连接已中断 · 正在自动重连 (%08lX)"),code);
}
void startBridge(){
 wchar_t name[64];swprintf(name,64,L"Local\\VerseGlideLive%lu",GetCurrentProcessId());
 mapping=CreateFileMappingW(INVALID_HANDLE_VALUE,0,PAGE_READWRITE,0,4096+2*1024*1024,name);
 linkData=(BYTE*)MapViewOfFile(mapping,FILE_MAP_ALL_ACCESS,0,0,0);
 if(!linkData)fail(E_FAIL,"shared memory");
 swprintf(name,64,L"Local\\VerseGlideChange%lu",GetCurrentProcessId());
 mediaNotice=CreateEventW(nullptr,FALSE,FALSE,name);
 // This private job contains only our bridge and its own media helper.
 // If the overlay dies, neither may remain running or keep the bundle busy.
 helperJob=CreateJobObjectW(nullptr,nullptr);
 if(helperJob){
  JOBOBJECT_EXTENDED_LIMIT_INFORMATION info={};
  info.BasicLimitInformation.LimitFlags=JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
  if(!SetInformationJobObject(helperJob,JobObjectExtendedLimitInformation,&info,sizeof(info))){
   CloseHandle(helperJob);helperJob=nullptr;
  }
 }
 sendStyle();
}
#ifdef BUNDLED
#include "runtime.h"
#endif
static void launchBridge(double now){
 wchar_t root[2048]={},cmd[4096],exe[2048];
#ifdef BUNDLED
 if(!ensureRuntime(root)){retryBridge(now,ERROR_INVALID_DATA,true);return;}
 swprintf(exe,2048,L"%ls\\pythonw.exe",root);
#else
 GetModuleFileNameW(NULL,root,2048);
 *wcsrchr(root,L'\\')=0;
 swprintf(exe,2048,L"%ls\\.venv\\Scripts\\pythonw.exe",root);
#endif
 swprintf(cmd,4096,L"\"%ls\" -I -B -X utf8 \"%ls\\bridge.py\" %lu",exe,root,GetCurrentProcessId());
 STARTUPINFOW st={};st.cb=sizeof(st);PROCESS_INFORMATION pi={};
 if(!CreateProcessW(exe,cmd,0,0,FALSE,CREATE_NO_WINDOW|CREATE_SUSPENDED,0,root,&st,&pi)){
  retryBridge(now,GetLastError(),true);return;
 }
 // Some hosts restrict nested jobs. The bridge's parent check still works there.
 if(helperJob)AssignProcessToJobObject(helperJob,pi.hProcess);
 if(ResumeThread(pi.hThread)==(DWORD)-1){
  DWORD err=GetLastError();TerminateProcess(pi.hProcess,1);
  CloseHandle(pi.hProcess);CloseHandle(pi.hThread);retryBridge(now,err,true);return;
 }
 CloseHandle(pi.hThread);helper=pi.hProcess;launchedAt=now;
}
int lineSpace=100;
float cueStep(){return 1.83f*lineSpace*.01f;}
float lyricSpan(){return (bilingual?8.94f:6.22f)+3.66f*(lineSpace*.01f-1); }
#include "player.h"
void watchBridge(double now){
 if(helper&&WaitForSingleObject(helper,0)==WAIT_OBJECT_0){
  DWORD code=0;GetExitCodeProcess(helper,&code);
  CloseHandle(helper);helper=nullptr;
  // Drop stale metadata, pending clicks, and any partial writes from the
  // failed process. Preserve frame and traffic counters, and user options.
  memset(linkData,0,72);memset(linkData+84,0,12);memset(linkData+104,0,4096-104);
  sendStyle();
  playerID[0]=playerLabel[0]=0;sessionToken=0;rev=uiRev=duration=songNo=0;clockAt=clockPos=rate=playTime=0;
  current=-1;N=0;free(rows);rows=nullptr;
  ID3D11ShaderResourceView* none[3]={};
  if(ctx)ctx->PSSetShaderResources(0,3,none);
  canSeek=false;emptyAt=leaveAt=opacity=0;titlePhase=1;dirAge=0;
  InterlockedExchange(&wantMeter,0);geometry++;
  if(pressed){pressed=0;if(GetCapture()==win)ReleaseCapture();}
  retryBridge(now,code,false);
 }
 if(!helper&&now>=nextLaunch)launchBridge(now);
 DWORD acknowledged=*(volatile DWORD*)linkData;
 if(helper&&recovering&&acknowledged&&!(acknowledged&1)){
  recovering=false;bridgeDiagnostic("ready",0,0);
 }
}
// A revision-specific view cannot be overwritten by a rapid track change.
struct Upload {
 HANDLE handle=nullptr;
 BYTE* view=nullptr;
 ~Upload(){if(view)UnmapViewOfFile(view);if(handle)CloseHandle(handle);}
 bool open(DWORD id,DWORD bytes){
  wchar_t name[80];swprintf(name,80,L"Local\\VerseGlideScore%lu_%lu",GetCurrentProcessId(),id);
  handle=OpenFileMappingW(FILE_MAP_READ,FALSE,name);
  if(handle)view=(BYTE*)MapViewOfFile(handle,FILE_MAP_READ,0,0,bytes);
  return view!=nullptr;
 }
};
void update(){
 auto seq=(volatile DWORD*)linkData;
 readUI(seq);
 DWORD stamp=seq[1];
 if(stamp&&!(stamp&1)){
  double v[3];MemoryBarrier();memcpy(v,linkData+8,24);MemoryBarrier();
  if(seq[1]==stamp){clockAt=v[0];clockPos=v[1];rate=v[2];}
 }
 DWORD id=seq[0];if(!id||id==rev||(id&1))return;
 MemoryBarrier();N=0;current=-1;
 memcpy(statusText,linkData+128,1024);statusText[511]=0;
 BYTE* src=linkData+2048;
 unsigned hdr[4];memcpy(hdr,src,16);src+=16;
 unsigned lines=hdr[0],glyphCount=hdr[1],dim=hdr[2],sz=hdr[3];
 if(seq[0]!=id)return;
 if(!lines){
  rev=id;free(rows);rows=nullptr;
  ID3D11ShaderResourceView* none=nullptr;ctx->PSSetShaderResources(0,1,&none);return;
 }
 if(lines>1500||!glyphCount||glyphCount>1024||dim>4096||dim<128||sz>1500*sizeof(Row))return;
 Upload upload;
 if(!exporting){
  DWORD bytes=seq[22];
  if(bytes!=16+glyphCount*sizeof(Glyph)+sz+dim*dim*4||!upload.open(id,bytes))return;
  if(memcmp(upload.view,hdr,16)||seq[0]!=id)return;
  src=upload.view+16;
 }
 auto fresh=(Row*)realloc(rows,lines*sizeof(Row));if(!fresh)return;rows=fresh;
 memcpy(glyphs,src,glyphCount*sizeof(Glyph));src+=glyphCount*sizeof(Glyph);auto end=src+sz;
 for(unsigned j=0;j<lines;j++){
  if(src+36>end)return;
  Row &r=rows[j];memcpy(&r,src,36);src+=36;
  if(r.count<0||r.cut<0||(r.cut>0&&r.cut>=r.count)||r.count>192||src+sizeof(Letter)*r.count>end)return;
  memcpy(r.letters,src,sizeof(Letter)*r.count);src+=sizeof(Letter)*r.count;
  if(r.subs<0||r.subs>96||r.subcut<0||(r.subcut&&r.subcut>=r.subs)||src+sizeof(SubGlyph)*r.subs>end)return;
  memcpy(r.text,src,sizeof(SubGlyph)*r.subs);src+=sizeof(SubGlyph)*r.subs;
  for(int z=0;z<r.subs;z++)if((unsigned)r.text[z].id>=glyphCount)return;
  for(int z=0;z<r.count;z++)if((unsigned)r.letters[z].id>=glyphCount)return;
 }
 if(src!=end||seq[0]!=id)return;
 D3D11_TEXTURE2D_DESC t={};t.Width=t.Height=dim;t.MipLevels=3;t.ArraySize=1;t.Format=DXGI_FORMAT_R8G8B8A8_UNORM;t.SampleDesc.Count=1;t.BindFlags=D3D11_BIND_SHADER_RESOURCE|D3D11_BIND_RENDER_TARGET;t.MiscFlags=D3D11_RESOURCE_MISC_GENERATE_MIPS;
 ID3D11Texture2D* texture;OK(dev->CreateTexture2D(&t,0,&texture));ctx->UpdateSubresource(texture,0,0,src,dim*4,0);
 ID3D11ShaderResourceView *srv;OK(dev->CreateShaderResourceView(texture,0,&srv));ctx->GenerateMips(srv);ctx->PSSetShaderResources(0,1,&srv);texture->Release();srv->Release();
 if(seq[0]==id){
  N=lines;rev=id;atlasSize=dim;
  if(!exporting)InterlockedExchange((LONG*)(linkData+92),id);
  float beat[2];memcpy(beat,linkData+64,sizeof(beat));resetPulse(beat[0],beat[1]);
 }
}
void quad(int id,float x,float y,float size,float opacity,float blur,float front,float glow,float focus){
 const Glyph &g=glyphs[id];static int ix[]={0,1,2,2,1,3};
 for(int j:ix){
  float dx=(j&1)?.782f:-.782f,dy=(j&2)?.782f:-.782f;
  vertices[vc++]={2*(x+dx*size)*unit/W-1,1-2*(lyricTop+(y+dy*size)*unit)/H,g.u+dx*80/atlasSize,g.v+dy*80/atlasSize,opacity,blur,front-dx*size,glow,black,0,focus,0};
 }
}
float sweep(const Row& r,float t,int line){
 if(t<=0)return -.28f;
 float prev=-.28f;
 for(int i=0;i<r.count;i++){
  const auto &c=r.letters[i];if(c.j)continue;
  float stop=c.start+c.width;
  if(i+c.count==r.count)stop+=.28f;
  if(t<c.at+c.dur){
   float p=sat((t-c.at)/c.dur);

   return prev+(stop-prev)*p;
  }
  prev=stop;
 }
 return prev;
}
#include "surface.h"
// Release only after a sustained absence of media, never between adjacent songs.
template<class T> void releaseGPUObject(T*& obj){if(obj){obj->Release();obj=nullptr;}}
void releaseIdleGPU(){
 InterlockedExchange(&glassEnabled,0);
 ctx->ClearState();
 visual->SetContent(nullptr);target->SetRoot(nullptr);dcomp->Commit();
 releaseGPUObject(surfaceTex);releaseGPUObject(appearanceBuffer);uploaded=0;
 releaseGPUObject(rt);releaseGPUObject(back);releaseGPUObject(vb);
 releaseGPUObject(visual);releaseGPUObject(target);releaseGPUObject(dcomp);
 if(frameReady){CloseHandle(frameReady);frameReady=nullptr;}
 releaseGPUObject(chain);
 ctx->Flush();releaseGPUObject(ctx);releaseGPUObject(dev);
 geometry++;
}
float posX=.86f;
void paint(double ms,float bg){
 vc=0;
 drawSurface(lyricsOn&&(N||duration));
 if(!N||!lyricsOn||!look.motion)InterlockedExchange(&wantMeter,0);
 if(!N&&lyricsOn&&duration){
  float w=fminf(W-unit*1.72f,unit*14.f),h=w*109/1024;
  float x=unit*.86f+justification()*(W-1.72f*unit-w);
  InterlockedExchange(&box,LONG(w));InterlockedExchange(&sampleX,LONG(x));
  shape(x,lyricTop+(lyricHeight-h)*.5f,w,h,1.f,1,0,0,1024,109);
 }
 if(N&&lyricsOn){
 bool pre=rows[0].begin>=4300&&ms<rows[0].begin;
 int n=pre?-1:0;while(n+1<N&&ms>=rows[n+1].begin)n++;current=n;
 static Row intro={};intro.end=rows[0].begin;
 const auto&active=pre?intro:rows[n];float t=(float)(ms-active.begin);
 float edge=look.motion&&active.word?sweep(active,t,n):(t<0?-1:1000);
 float activeWidth=fminf(column(),!active.count&&n+1<N?rows[n+1].width:active.width);
 InterlockedExchange(&box,LONG(fmaxf(1,activeWidth*unit)));
 InterlockedExchange(&sampleX,LONG(unit*(posX+justification()*(column()-activeWidth))));
 float introLight=1;
 if(look.motion&&n==0&&active.begin>0&&active.begin<4300){
  float ramp=fminf(360,active.begin);introLight=.41f+.59f*S((t+ramp)/ramp);
 }
 float next=n+1<N?(float)rows[n+1].begin:1e8f;
 float interval=next-active.begin;
 float span=fminf(420,interval*.33f);
 float gap=next-active.end;span=fminf(span,fmaxf(210,gap+205));
 bool lineChange=n+1<N&&(!rows[n+1].word||!active.count);
 if(lineChange)span=fminf(active.count?405.f:480.f,interval*.38f);
 // A rest and the incoming lyric share a moving baseline. Reserve room for
 // the translation under a wrapped first cue, without lifting the active cue.
 auto restLift=[](int k){
  if(k+1>=N||(k>=0&&rows[k].count)||!bilingual)return 0.f;
  const auto& r=rows[k+1];
  return r.subs&&r.cut?.56f:0.f;
 };
 if(!active.count&&n+1<N){
  float slide=look.motion?S(1+(float(ms)-next)/span):0;
  const auto& incoming=rows[n+1];
  float travel=cueStep()+(incoming.cut?.59f:0.f)+
    (bilingual&&incoming.subs?(incoming.subcut?1.055f:.67f)-.15f:0.f);
  dots(fmaxf(0,t),float(active.end-active.begin),active.begin,false,
       restLift(n)*(1-slide)+slide*travel);
 }
 InterlockedExchange(&wantMeter,look.motion&&!active.count&&rate?1:0);
 float extra=fminf(55,fmaxf(0,gap-span));
 for(int slot=-1;slot<=2;slot++){
  int idx=n+slot;if(idx<0||idx>=N)continue;const Row&r=rows[idx];
  float u=sat(1+(float(ms)-next+extra+(.05f*span)*(2-slot))/span);
  if(lineChange)u=sat(1+(float(ms)-next)/span);
  if(!look.motion)u=0;
  float pos=lineChange?slot-S(u):slot-1+(1+5*u)*powf(1-u,5);
  float softEdge=S(fabsf(pos)),alpha=1-S(fabsf(pos)-1);
  if(alpha<=0)continue;
  // Scroll whole cues as blocks. Keep the same font scale on both baselines.
  constexpr float lineStep=1.18f;
  auto half=[](int k){return k>=0&&k<N&&rows[k].cut?.59f:0.f;};
  auto subHeight=[](int k){return bilingual&&k>=0&&k<N&&rows[k].subs?(rows[k].subcut?2.11f:1.34f):0.f;};
  auto distance=[&](int k){return cueStep()-(subHeight(k)+subHeight(k+1)>0?.15f:0.f)+half(k)+half(k+1)+.5f*(subHeight(k)+subHeight(k+1));};
  float cy=(lyricSpan()*.5f)-(slot-pos)*distance(n);
  for(int k=n;k<idx;k++)cy+=distance(k);
  if(slot<0)cy-=distance(idx);
  cy-=.5f*subHeight(idx)+restLift(n)*(1-(slot-pos))+restLift(n+1)*(slot-pos);
  const float size=1.f;
  float second=r.cut?r.letters[r.cut].x:0;
  auto endX=[&](int j){return r.letters[j].x+r.letters[j].w;};
  float left0=posX,left1=posX;
  if(r.count){
   left0+=justification()*(column()-endX((r.cut?r.cut:r.count)-1));
   if(r.cut)left1+=justification()*(column()-endX(r.count-1)+second);
  }

  for(int j=0;j<r.count;j++){
   const Letter& c=r.letters[j];
   float offset=0,spread=0,rise=0,glow=0,amp=0,front=slot<0?4.f:-4.f;
   if(slot==0&&r.word&&look.motion){
   float dt=t-c.at,frac=c.count>1?(float)c.j/(c.count-1):0;
   amp=c.stress;

   float delay=frac*fminf(c.dur*.55f,145*(c.count-1.f));
   if(c.count>6)amp*=.58f;float release=c.dur-62,attack=fminf(450,c.dur*.56f),decay=fminf(275,c.dur*.40f),scale=.112f;
   if(c.count==2&&c.dur>1100){delay=155*frac;attack=610;release=c.dur-360+frac*70;decay=255;scale=.061f;}
   else if(c.count==2){delay=125*frac;attack=fminf(370,c.dur*.65f);release=c.dur-26+frac*84;decay=330;scale=.136f;}
   else if(c.count>=3){attack=fminf(475,c.dur*.66f)-.16f*delay;scale=.123f;}
   float height=amp*S((dt-delay+28)/attack)*(1-S((dt-release)/decay));
   float delta=dt-c.dur*c.center;
   float base=S((delta+240)/470);
   float moving=gauss(delta/(235+.055f*c.dur));
   rise=(.034f*base+.005f*moving+height*.017f);
   spread=scale*height;
   offset=(c.center-.5f)*.078f*height;
   front=(edge-(c.x+.5f*c.w))*size;
   glow=height*(.57f+.31f*gauss(front/.48f));
   rise*=1-softEdge;glow*=1-softEdge;offset*=1-softEdge;spread*=1-softEdge;}
   float opacity=alpha;
   if(!r.word||!look.motion){
    // The same continuous emphasis is used on both sides of the cue boundary.
    front=4;opacity*=1-.59f*softEdge;
    if(slot==0)opacity*=introLight;
   }else if(slot<=0)opacity*=1-.59f*softEdge;
   else {
    // Match the luminance of the outgoing cue while it comes into focus.
    front=4;opacity*=.334f+.076f*softEdge;
   }
   bool wrapped=r.cut&&j>=r.cut;
   float baseline=cy-half(idx)+(wrapped?lineStep:0);
   float margin=bilingual?.40f:.34f;
   opacity*=S((baseline-margin)/.32f)*S((lyricSpan()-margin-baseline)/.32f);
   if(opacity<=0)continue;
   float cx=(wrapped?left1:left0)+(c.x-(wrapped?second:0)+.5f*c.w+offset)*size;
   quad(c.id,cx,baseline-(rise+.326f*spread)*size,size*(1+spread),opacity,softEdge,front,glow,slot==0&&r.word&&look.motion?(.35f+.65f*amp)*(1-softEdge):0);
  }
  if(bilingual&&r.subs){
   float scale=fminf(.535f,column()/fmaxf(1,r.subwidth));
   float a=.957f*alpha*(1-.585f*softEdge);
   if(slot==0)a*=introLight;
   auto subLeft=[&](int j){
    const SubGlyph& letter=r.text[j];
    return posX+justification()*(column()-scale*(letter.center+.5f*glyphs[letter.id].width));
   };
   float x0=subLeft((r.subcut?r.subcut:r.subs)-1),x1=subLeft(r.subs-1);
   for(int j=0;j<r.subs;j++){
    float y=cy+half(idx)+1.34f+((r.subcut&&j>=r.subcut)?.77f:0.f);
    float opacity=a*S((lyricSpan()-.22f-y)/.30f)*S((y-.22f)/.30f);
    if(opacity>.001f)quad(r.text[j].id,(r.subcut&&j>=r.subcut?x1:x0)+r.text[j].center*scale,y,scale,opacity,softEdge,4,0,0);
   }
  }
 }
 }
 drawOutline();controls();
 float clear[]={.066f+bg*.871f,.087f+bg*.855f,.129f+bg*.823f,1};if(!exporting)memset(clear,0,sizeof(clear));
 ctx->OMSetRenderTargets(1,&rt,0);ctx->ClearRenderTargetView(rt,clear);
 D3D11_MAPPED_SUBRESOURCE mapped;OK(ctx->Map(vb,0,D3D11_MAP_WRITE_DISCARD,0,&mapped));memcpy(mapped.pData,vertices,vc*sizeof(Vertex));ctx->Unmap(vb,0);ctx->Draw(vc,0);
}
volatile LONG sampleNeeded=0;
DWORD WINAPI sample(void*){
 HDC mem=CreateCompatibleDC(NULL);BITMAPINFO bi={};bi.bmiHeader.biSize=sizeof(BITMAPINFOHEADER);bi.bmiHeader.biWidth=40;bi.bmiHeader.biHeight=-24;bi.bmiHeader.biPlanes=1;bi.bmiHeader.biBitCount=32;unsigned char *bits;
 HBITMAP bitmap=CreateDIBSection(mem,&bi,DIB_RGB_COLORS,(void**)&bits,0,0);if(!bitmap){DeleteDC(mem);return 1;}HGDIOBJ old=SelectObject(mem,bitmap);SetStretchBltMode(mem,HALFTONE);SetBrushOrgEx(mem,0,0,0);
 int candidate=0,n=0,uiCandidate=0,uiCount=0;
 DWORD delay=100;
 do{
 if(!IsWindowVisible(win)||!sampleNeeded){delay=240;continue;}
 RECT r;if(!GetWindowRect(win,&r))break;int h=lyricHeight,w=r.right-r.left;
 HWND source=nullptr;
 if(auditBoardOnly){
  source=(HWND)InterlockedCompareExchangePointer(&auditBoard,nullptr,nullptr);
  if(!source||!IsWindow(source)){delay=80;continue;}
  r.left=r.top=0;
 }
 HDC screen=GetDC(source);
 if(!screen){delay=160;continue;}
 if(glassEnabled&&StretchBlt(mem,0,0,40,24,screen,r.left,r.top+lyricTop,w,h,SRCCOPY)){
  GdiFlush();AcquireSRWLockExclusive(&pixelsLock);
  if(!pixelSeq||memcmp(bits,colors,sizeof(colors))){memcpy(colors,bits,sizeof(colors));InterlockedIncrement(&pixelSeq);}
  ReleaseSRWLockExclusive(&pixelsLock);
 }
 BOOL valid=StretchBlt(mem,0,0,40,12,screen,r.left+sampleX,r.top+lyricTop+h/6,box,h*2/3,SRCCOPY);GdiFlush();ReleaseDC(source,screen);
 if(valid){int sum=0;for(int i=0;i<480;i++){BYTE*p=bits+i*4;sum+=((54*p[2]+183*p[1]+19*p[0])>>8)*((i>=160&&i<320)?4:1);}
 int level=sum/960;InterlockedExchange(&lum,level);int state=level>=239?1:level<228?0:(int)light;
 if(state==candidate)n++;else{candidate=state;n=1;}if(n>=2)InterlockedExchange(&light,state);}
 LONG width=panelWidth;
 if(width>0){
  screen=GetDC(source);
  if(!screen){delay=160;continue;}
  valid=StretchBlt(mem,0,0,40,12,screen,r.left+samplePanelX,r.top+samplePanelY,width,(int)(width*.227f),SRCCOPY);
  GdiFlush();ReleaseDC(source,screen);
  if(valid){
   int total=0;
   for(int i=0;i<480;i++){BYTE*p=bits+i*4;total+=((54*p[2]+183*p[1]+19*p[0])>>8);}
   int level=total/480;InterlockedExchange(&panelLevel,level);int state=level>=239?1:level<228?0:(int)panelLight;
   if(state==uiCandidate)uiCount++;else{uiCandidate=state;uiCount=1;}
   if(uiCount>=2)InterlockedExchange(&panelLight,state);
  }
 }else{uiCount=0;InterlockedExchange(&panelLight,light);InterlockedExchange(&panelLevel,lum);}
 delay=glassEnabled?85:(n<2||width>0)?75:165;
 }while(WaitForSingleObject(stopEvent,delay)==WAIT_TIMEOUT);
 SelectObject(mem,old);DeleteObject(bitmap);DeleteDC(mem);return 0;
}
// The drag anchor belongs to the lyrics. The transient controls may flip sides
// without changing that anchor, the desktop background sample, or mouse capture.
#include "interaction.h"
// Start the replacement first. A launch failure leaves the current overlay usable.
static bool launchReplacement(const wchar_t* mode){
 wchar_t exe[2048],args[2112];
 DWORD n=GetModuleFileNameW(nullptr,exe,2048);
 if(!n||n>=2048)return false;
 swprintf(args,2112,L"\"%ls\" %ls %lu",exe,mode,GetCurrentProcessId());
 STARTUPINFOW si={};si.cb=sizeof(si);
 PROCESS_INFORMATION pi={};
 if(!CreateProcessW(exe,args,nullptr,nullptr,FALSE,0,nullptr,nullptr,&si,&pi))return false;
 CloseHandle(pi.hThread);CloseHandle(pi.hProcess);
 return true;
}
#include "settings.h"
LRESULT CALLBACK wnd(HWND h,UINT m,WPARAM w,LPARAM l){
 if(m==shellReady&&tray.hWnd){Shell_NotifyIcon(NIM_ADD,&tray);return 0;}
 switch(m){
 case unlockRequest:if(fixedLock)menu(true);return 0;
 case WM_HOTKEY:if(!settingsOpen)toggle();return 0;
 case WM_APP+7:if(l==WM_RBUTTONUP)menu();if(l==WM_LBUTTONDBLCLK)toggle();return 0;
 case WM_NCHITTEST:if(locked)return HTTRANSPARENT;break;
 case WM_MOUSEACTIVATE:return MA_NOACTIVATE;
 case WM_SETCURSOR:{
  POINT p;GetCursorPos(&p);ScreenToClient(h,&p);int e=sizing?sizing:borderAt(p);
  if(e&&!drag){SetCursor(edgeCursor(e));return TRUE;}
 }if(hot&& (hot!=7||canSeek)){SetCursor(LoadCursor(NULL,IDC_HAND));return TRUE;}break;
 case WM_LBUTTONDOWN:if(!locked){
  pressedToken=sessionToken;
  grip={GET_X_LPARAM(l),GET_Y_LPARAM(l)};SetCapture(h);
  pressed=hit(grip.x,grip.y);if(!pressed)startEdit(grip);if(pressed==7)seekRatio=ratio(grip.x);
 }return 0;
 case WM_MOUSEMOVE:
  if(pressed==7)seekRatio=ratio(GET_X_LPARAM(l));
  if(sizing){GetCursorPos(&newPoint);pendingSize=true;}
  if(drag){
   POINT p;GetCursorPos(&p);dragTo(p);
  }
  return 0;
 case WM_LBUTTONUP:{
  int key=pressed;endEdit();ReleaseCapture();
  if(pressedToken!=sessionToken||!key||(key!=7&&hit(GET_X_LPARAM(l),GET_Y_LPARAM(l))!=key))return 0;
  if(key==1)volume(0);else if(key==2)menu();else if(key==6)lyricsOn=!lyricsOn;
  else if((key!=7||canSeek)&&!*(volatile DWORD*)(linkData+40)){
   if(key==7)InterlockedExchange((LONG*)(linkData+44),LONG(ratio(GET_X_LPARAM(l))*duration));
   InterlockedExchange((LONG*)(linkData+116),sessionToken);
   InterlockedExchange((LONG*)(linkData+40),key==7?4:key-2);acknowledgeClick(key);
  }
  return 0;
 }
 case WM_CAPTURECHANGED:endEdit();return 0;
 case WM_MOUSEWHEEL:if(locked||manipulating())return 0;if(hot==1)volume(GET_WHEEL_DELTA_WPARAM(w)>0?1:-1);else{resize(unit*powf(1.08f,GET_WHEEL_DELTA_WPARAM(w)/120.f),false);savePrefs();}return 0;
 case WM_POWERBROADCAST:
  if(w==PBT_POWERSETTINGCHANGE&&l){
   auto ev=(const POWERBROADCAST_SETTING*)l;
   if(IsEqualGUID(ev->PowerSetting,sessionDisplay)&&ev->DataLength==sizeof(DWORD)){
    DWORD state;memcpy(&state,ev->Data,sizeof(state));displayOff=state==0;geometry++;
   }
  }else if(w==PBT_APMRESUMEAUTOMATIC||w==PBT_APMRESUMESUSPEND){displayOff=false;displayChanged=true;geometry++;}
  return TRUE;
 case WM_WTSSESSION_CHANGE:
  if(w==WTS_SESSION_LOCK||w==WTS_SESSION_UNLOCK){sessionLocked=w==WTS_SESSION_LOCK;geometry++;}
  return 0;
 case WM_DISPLAYCHANGE:displayChanged=true;if(prefsPath[0]){if(!restorePrefs())defaults();sendStyle();}return 0;
 case WM_RBUTTONUP:menu();return 0;
 case WM_CLOSE:run=false;return 0;
 case WM_ERASEBKGND:return 1;
 }
 return DefWindowProc(h,m,w,l);
}

int main(int argc,char**argv){
 LARGE_INTEGER f;QueryPerformanceFrequency(&f);freq=(double)f.QuadPart;
 CoInitializeEx(nullptr,COINIT_MULTITHREADED);
 SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);

 bool compare=argc>1&&!strcmp(argv[1],"--compare");bool audit=compare||(argc>1&&!strcmp(argv[1],"--audit"));
 SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_SYSTEM32);
 if(audit)logFile=fopen("live.log","w");
 // Wait for the previous tray icon, hotkey and singleton to be released.
 bool displayRecovery=argc==3&&!strcmp(argv[1],"--recover-display-from");
 if(displayRecovery)graphicsRetryAfter=GetTickCount64()+60000;
 if(argc==3&&(displayRecovery||!strcmp(argv[1],"--restart-from"))){
  DWORD pid=strtoul(argv[2],nullptr,10);
  HANDLE old=OpenProcess(SYNCHRONIZE,FALSE,pid);
  if(old){
   DWORD result=WaitForSingleObject(old,15000);
   CloseHandle(old);
   if(result!=WAIT_OBJECT_0)return 1;
  }
 }
 HANDLE one=CreateMutexW(0,FALSE,L"Local\\VerseGlideLive11");if(GetLastError()==ERROR_ALREADY_EXISTS){
  if(!audit&&argc==1){
   HWND active=FindWindowW(L"VerseGlideLive11",NULL);
   if(active){DWORD pid=0;GetWindowThreadProcessId(active,&pid);AllowSetForegroundWindow(pid);PostMessageW(active,WM_APP+7,1,WM_RBUTTONUP);}
  }
  return 0;
 }
 HINSTANCE instance=GetModuleHandle(NULL);
 WNDCLASS wc={};wc.hInstance=instance;wc.lpszClassName=L"VerseGlideLive11";wc.hCursor=LoadCursor(0,IDC_ARROW);wc.lpfnWndProc=wnd;wc.hIcon=LoadIconW(instance,MAKEINTRESOURCEW(101));RegisterClass(&wc);
 win=CreateWindowEx(WS_EX_NOREDIRECTIONBITMAP|WS_EX_TOPMOST|WS_EX_TOOLWINDOW, wc.lpszClassName,UiLang::tr(L"词漾 · VerseGlide"),WS_POPUP,0,0,300,100,0,0,instance,0);
 if(argc>1&&(!strcmp(argv[1],"--save-test")||!strcmp(argv[1],"--read-test"))){
  preparePrefs(true);defaults();
  if(!strcmp(argv[1],"--save-test")){
   bilingual=false;resize(unit*.83f,false);
   MONITORINFO mi={sizeof(mi)};GetMonitorInfo(MonitorFromWindow(win,MONITOR_DEFAULTTONEAREST),&mi);
   place(mi.rcWork.left+283,mi.rcWork.bottom-lyricHeight,mi.rcWork);
   if(!writePrefs())return 2;
  }else if(!restorePrefs())return 3;
  RECT rect;GetWindowRect(win,&rect);FILE* test=fopen("geometry.log","a");
  if(test){fprintf(test,"%ld %ld %d %ld %.4f %d\n",rect.left,rect.top+lyricTop,W,lyricHeight,unit,bilingual);fclose(test);}
  return 0;
 }
 if(!audit){
  preparePrefs(false);UiLang::load();SetWindowTextW(win,UiLang::tr(L"词漾 · VerseGlide"));
  if(argc>1&&!strcmp(argv[1],"--migrate"))return restorePrefs()?0:1;
  if(!restorePrefs()){defaults();savePrefs();}
 }else resize(GetSystemMetrics(SM_CXSCREEN)*.0198f,true);
#ifdef BUNDLED
 wchar_t runtime[2048];
 if(!ensureRuntime(runtime)){
  MessageBoxW(win,UiLang::tr(L"无法展开运行组件，请检查本地磁盘空间和文件夹写入权限。"),L"VerseGlide",MB_ICONERROR);return 2;
 }
#else
 wchar_t pythonPath[2048]={};GetModuleFileNameW(NULL,pythonPath,1900);
 *wcsrchr(pythonPath,L'\\')=0;wcscat(pythonPath,L"\\.venv\\Scripts\\pythonw.exe");
 if(GetFileAttributesW(pythonPath)==INVALID_FILE_ATTRIBUTES){
  MessageBoxW(win,UiLang::tr(L"请在项目目录运行 build.ps1 完成安装。"),L"VerseGlide",MB_ICONERROR);return 2;
 }
#endif
 if(!audit){
  wchar_t choice[2048];ExpandEnvironmentStringsW(L"%LOCALAPPDATA%\\VerseGlide\\network-choice.flag",choice,2048);
  if(GetFileAttributesW(choice)==INVALID_FILE_ATTRIBUTES){
   int answer=MessageBoxW(win,UiLang::tr(L"是否自动查找同步歌词？\n\n优先读取播放器专用歌词目录。网易云音乐播放时优先向网易云查询。缺词时可按文件编号从 GitHub 获取 AMLL 歌词，向网易云音乐发送歌名和歌手，向 LRCLIB 发送歌名、歌手、专辑和时长。\n\n不上传音频或歌词。可在「播放源」单独关闭。选「否」只用本机文件与缓存。"),UiLang::tr(L"词漾 · VerseGlide"),MB_YESNO|MB_DEFBUTTON2|MB_ICONQUESTION);
   if(!setOffline(answer!=IDYES)||!setFlag(choice,true))return 2;
  }
  // The earlier third-party lookup choice does not imply Apple panel access.
  storageOK=chooseApple(true);
 }
 if(audit)initGPU();
 HPOWERNOTIFY power=audit?nullptr:RegisterPowerSettingNotification(win,&sessionDisplay,DEVICE_NOTIFY_WINDOW_HANDLE);
 HMODULE wts=LoadLibraryExW(L"wtsapi32.dll",nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32);
 auto subscribe=wts?(decltype(&WTSRegisterSessionNotification))GetProcAddress(wts,"WTSRegisterSessionNotification"):nullptr;
 auto unsubscribe=wts?(decltype(&WTSUnRegisterSessionNotification))GetProcAddress(wts,"WTSUnRegisterSessionNotification"):nullptr;
 bool subscribed=!audit&&subscribe&&unsubscribe&&subscribe(win,NOTIFY_FOR_THIS_SESSION);
 bool initiallyLocked=desktopLocked(wts);
 sessionLocked=subscribed&&initiallyLocked;
 auditBoardOnly=audit&&argc>2&&!compare&&initiallyLocked;
 if(logFile)fprintf(logFile,"audit-contrast=%s\n",auditBoardOnly?"test-window-DC":"desktop");
 startBridge();
 BOOL excluded=(compare||(audit&&argc>2&&!strcmp(argv[2],"layout")))?FALSE:SetWindowDisplayAffinity(win,0x11);if(compare){SetWindowPos(win,HWND_TOPMOST,1920,175,W,H,SWP_NOACTIVATE);toggle();}
 canSample=excluded!=FALSE;if(fixedLock)setLock(true,true);
 tray.cbSize=sizeof(tray);tray.hWnd=win;tray.uID=1;tray.uFlags=NIF_ICON|NIF_MESSAGE|NIF_TIP;tray.hIcon=(HICON)LoadImageW(instance,MAKEINTRESOURCEW(101),IMAGE_ICON,GetSystemMetrics(SM_CXSMICON),GetSystemMetrics(SM_CYSMICON),LR_SHARED);if(!tray.hIcon)tray.hIcon=LoadIcon(NULL,IDI_APPLICATION);tray.uCallbackMessage=WM_APP+7;wcscpy(tray.szTip,UiLang::tr(L"词漾 · VerseGlide · 右键打开设置与解锁"));Shell_NotifyIcon(NIM_ADD,&tray);
 BOOL hk=RegisterHotKey(win,33,MOD_CONTROL|MOD_ALT|MOD_NOREPEAT,'L');
 stopEvent=CreateEvent(0,TRUE,FALSE,0);HANDLE worker=CreateThread(0,0,sample,0,0,0);HANDLE meterWorker=CreateThread(0,0,monitorMusic,0,0,0);
 SetThreadPriority(GetCurrentThread(),THREAD_PRIORITY_ABOVE_NORMAL); HANDLE clockTimer=CreateWaitableTimerExW(NULL,NULL,2,TIMER_ALL_ACCESS);double interval=6.25; DXGI_FRAME_STATISTICS prevStats={},basis={};
 double start=timeMs(),last=start,due=start,ms=0,change=-300,logAt=0,check=0;int goal=0;float from=0;bool visible=false;int stage=0;HWND board=NULL;
 bool ready=false,wasExpanded=false,hadLyrics=false;
 DWORD painted=0,paintedUI=0,lastGeometry=0,presents=0;
 int lastTop=-1,lastOffset=0;
 double lastVisual=-1,lastRate=-1;
 float lastBlack=-1;
 int previousControl=-1;
 double settleAt=0,idleSince=0,scenarioStart=-1;
 HMONITOR display=nullptr;
 while(run){
  DWORD result=ready||!chain||!frameReady?WAIT_OBJECT_0:MsgWaitForMultipleObjectsEx(1,&frameReady,250,QS_ALLINPUT,MWMO_INPUTAVAILABLE);MSG msg;
  while(PeekMessage(&msg,0,0,0,PM_REMOVE)){if(msg.message==WM_QUIT)run=false;TranslateMessage(&msg);DispatchMessage(&msg);}
  if(!run)break;
  if(!audit&&(sessionLocked||displayOff)){
   // Continue following the transport; do not render or sample a hidden desktop.
   InterlockedExchange(&sampleNeeded,0);InterlockedExchange(&wantMeter,0);
   double hiddenNow=timeMs();
   if(hiddenNow>=check){watchBridge(hiddenNow);check=hiddenNow+800;}
   ready=true;prevStats={};basis={};due=last=hiddenNow;
   MsgWaitForMultipleObjectsEx(0,nullptr,800,QS_ALLINPUT,MWMO_INPUTAVAILABLE);
   continue;
  }
  if(result==WAIT_TIMEOUT&&dev)OK(dev->GetDeviceRemovedReason());
  if(result==WAIT_FAILED&&frameReady){CloseHandle(frameReady);frameReady=nullptr;}
  if(result!=WAIT_OBJECT_0)continue;
    double lead=due-timeMs();
  if(chain&&clockTimer&&lead>.10&&lead<19){LARGE_INTEGER delay;delay.QuadPart=-(long long)(lead*10000);SetWaitableTimer(clockTimer,&delay,0,0,0,FALSE);WaitForSingleObject(clockTimer,20);}
  double now=timeMs(),elapsed=now-start;
    due+=interval;
  if(due<now+.45*interval)due+=interval*ceil((now+.45*interval-due)/interval);
  if(prevStats.SyncRefreshCount>0){
      if(!basis.SyncRefreshCount||prevStats.SyncRefreshCount<basis.SyncRefreshCount)basis=prevStats;
   if(prevStats.SyncRefreshCount-basis.SyncRefreshCount>=36){
    double step=1000.*(prevStats.SyncQPCTime.QuadPart-basis.SyncQPCTime.QuadPart)/(freq*(prevStats.SyncRefreshCount-basis.SyncRefreshCount));
    if(step>2&&step<25)interval=fmax(1000./240,fmin(1000./60,step));
    basis=prevStats;
   }
   const double tick=1000.*prevStats.SyncQPCTime.QuadPart/freq;
   double phase=fmod(due-tick+interval*2,interval);
   due+=fmax(-.22,fmin(.22,interval*.38-phase));
  }

  applySize();
  if(now>=check){
   check=now+240;
   watchBridge(now);
   if(chain){
    HMONITOR screen=MonitorFromWindow(win,MONITOR_DEFAULTTONEAREST);
    if(displayChanged||display!=screen){
     display=screen;displayChanged=false;interval=displayInterval(screen);
     prevStats={};basis={};due=now+interval;
    }
   }
  }
  // Opening settings or waiting in the tray needs no GPU device. Start it
  // when the bridge publishes a real track, before uploading either texture.
  if(!audit){
   auto media=(volatile DWORD*)linkData;
   bool hasTrack=media[9]!=0||media[15]!=0;
   if(hasTrack||visible||duration||N||manipulating())idleSince=0;
   else if(!idleSince)idleSince=now;
   if(chain&&idleSince&&now-idleSince>15000){
    releaseIdleGPU();ready=false;prevStats={};basis={};
   }
   if(!chain){
    if(!hasTrack){
     DWORD status=media[0];
     if(helper&&status&&!(status&1)&&status!=rev&&!media[22]){
      MemoryBarrier();memcpy(statusText,linkData+128,1024);statusText[511]=0;MemoryBarrier();
      if(status==media[0]){
       rev=status;
       if(settingsOpen&&Sheet::tab>=2)Sheet::draw();
      }
     }
     waitForMedia(mediaNotice?250:100);
     continue;
    }
    initGPU();idleSince=0;
    display=MonitorFromWindow(win,MONITOR_DEFAULTTONEAREST);
    interval=displayInterval(display);displayChanged=false;
    now=timeMs();elapsed=now-start;due=now+interval;
   }
  }
  DWORD oldRev=rev,oldUi=uiRev;
  if(helper)update();
  if(settingsOpen&&Sheet::tab>=2&&(rev!=oldRev||uiRev!=oldUi))Sheet::draw();
  double truth=clockPos+rate*fmax(0.,now-clockAt);
  double step=now-last;last=now;
  if(!rate||lastRate==0||fabs(ms+step-truth)>280)ms=truth;
  else {
   // Keep small phase corrections monotonic, even after a late report.
   // A confirmed large discontinuity is handled above in a single frame.
   const double error=truth-(ms+step);
   const double tau=fabs(error)>85.?60.:125.;
   const double adjust=error*(1-exp(-step/tau));
   ms+=step+fmax(-.80*step,fmin(1.50*step,adjust));
  }
  playTime=duration?fmin(ms,duration):ms;
  double visual=playTime+offsetMs;
  bool show=duration>0;
  bool demo=audit&&!compare&&argc>2;
  if(demo){
   // Scripted pointer motion must start over the lyrics, before moving
   // onto the controls. Startup latency is measured separately by the test.
   if(scenarioStart<0&&(duration||elapsed>4000))scenarioStart=now;
   elapsed=scenarioStart<0?0:now-scenarioStart;
  }
  if(demo&&N&&!strcmp(argv[2],"intro"))visual=rows[0].begin*.55;
  if(demo&&N&&!strcmp(argv[2],"outro"))visual=rows[N-1].end+15000;
  POINT mouse;GetCursorPos(&mouse);ScreenToClient(win,&mouse);
  bool layoutTest=demo&&!strcmp(argv[2],"layout");
  if(layoutTest){
   if(N&&argc>3)playTime=visual=atof(argv[3]);
   static int phase=-1;
   int part=elapsed<600?0:elapsed<1150?1:elapsed<2450?2:elapsed<3000?3:4;
   if(part!=phase){
    RECT q;GetWindowRect(win,&q);
    MONITORINFO mi={sizeof(mi)};GetMonitorInfo(MonitorFromWindow(win,MONITOR_DEFAULTTONEAREST),&mi);
    RECT r=mi.rcWork;
    grip={W/2,lyricHeight/2};
    if(part==1||part==2||part==3)dragTo({q.left+grip.x,part==3?r.top+grip.y+90:r.bottom-1});
    GetWindowRect(win,&q);
    fprintf(logFile,"phase=%d top=%ld bottom=%ld workBottom=%ld origin=%ld panel=%.0f..%.0f unit=%.1f\n",
      part,q.top+lyricTop,q.top+lyricTop+lyricHeight,r.bottom,lyricTop,q.top+panelY,q.top+panelY+238*scaleUI,unit);
    phase=part;
   }
  }
  if(demo){
   mouse={W/2,lyricTop+int(unit*(lyricSpan()*.5f))};
   if(layoutTest){
    if(elapsed>3000)mouse={-1,-1};
    else if(elapsed>1200&&elapsed<2400)mouse={int(panelX+512*scaleUI),int(panelY+198*scaleUI)};
   }
   if(!strcmp(argv[2],"hover")){
    if(elapsed<950||elapsed>3200)mouse={-20,-20};
    else if(elapsed>1650)mouse={int(panelX+512*scaleUI),int(panelY+198*scaleUI)};
   }
  }
  int border=settingsOpen||manipulating()?0:borderAt(mouse);
  if(border!=edgeHover){edgeHover=border;geometry++;}
  hover(now,fmin(step,32.),mouse);
  animateControls(step,rate!=0);
  if(show!=visible){SetWindowPos(win,HWND_TOPMOST,0,0,0,0,SWP_NOSIZE|SWP_NOMOVE|SWP_NOACTIVATE|(settingsOpen?SWP_NOZORDER:0)|(show?SWP_SHOWWINDOW:SWP_HIDEWINDOW));visible=show;}
  static unsigned frame=0;frame++;
  if(logFile&&now>=logAt){
   char name[2048]={};WideCharToMultiByte(CP_UTF8,0,statusText,-1,name,2048,0,0);
   fprintf(logFile,"%.0f %s | clock %.0f render %.0f active %d/%d speed %.0f luminance %ld black %.1f\n",elapsed,name,truth,visual,current+1,N,rate,lum,black);fprintf(logFile,"visible=%d vertices=%d excluded=%d frame=%u hover=%.2f hit=%d expanded=%d width=%.0f\n",IsWindowVisible(win),vc,excluded,frame,opacity,hot,expanded,scaleUI*1024);fflush(logFile);logAt=now+70;
  }
  int targetLight=light;
  if(look.surface&&look.alpha>=35){
   int y=((look.tint>>16)*54+((look.tint>>8)&255)*183+(look.tint&255)*19)/256;
   targetLight=(y*look.alpha+lum*(100-look.alpha))>=23500;
  }
  if(goal!=targetLight){goal=targetLight;from=black;change=elapsed;}
  black=from+(goal-from)*S((elapsed-change)/175);


  if(layoutTest)stage=1;
  if(!layoutTest&&audit&&argc>2&&stage<3&&elapsed>1200+stage*1650){
   if(board){InterlockedExchangePointer(&auditBoard,nullptr);DestroyWindow(board);board=NULL;}
   if(stage<2){
    RECT q;GetWindowRect(win,&q);
    board=CreateWindowEx(WS_EX_TOOLWINDOW|WS_EX_NOACTIVATE,L"STATIC",L"",WS_POPUP|(stage==0?SS_GRAYRECT:SS_WHITERECT),q.left,q.top,W,H,NULL,0,instance,0);
    SetWindowPos(board,win,q.left,q.top,W,H,SWP_NOACTIVATE|SWP_SHOWWINDOW);
    if(auditBoardOnly&&board){UpdateWindow(board);InterlockedExchangePointer(&auditBoard,board);}
   }
   stage++;
  }
  // Preserve native refresh for motion. DWM keeps the last submitted surface
  // while a paused line, instrumental tail or hidden overlay is unchanged.
  bool hasInk=visible&&(expanded||(lyricsOn&&(N||duration)));
  if(fixedLock&&canUnlock!=int(hasInk&&!settingsOpen))InterlockedExchange(&canUnlock,hasInk&&!settingsOpen);
  bool sampling=hasInk&&(expanded||look.autoColor||(look.surface==1&&look.alpha));
  if(sampleNeeded!=int(sampling))InterlockedExchange(&sampleNeeded,int(sampling));
  // A parked pointer on a paused control does not need a 160 Hz redraw.
  int state=hot|(pressed<<4)|(int(muted)<<8)|(int(canSeek)<<9)|(int(panelLight)<<10)|
            (int(expanded)<<11)|(int(locked)<<12)|((int(panelLevel)/12)<<13);
  if(previousControl!=state||lastRate!=rate||paintedUI!=uiRev||lastGeometry!=geometry){
   previousControl=state;settleAt=now+540;
  }
  bool quietPanel=(!expanded&&!wasExpanded)||(expanded&&wasExpanded&&!pressed&&!rate&&now>=settleAt);
  bool unchanged=(!glassEnabled||pixelSeq==uploaded)&&painted==rev&&paintedUI==uiRev&&lastGeometry==geometry&&lastTop==lyricTop&&
    hadLyrics==lyricsOn&&lastOffset==offsetMs&&lastRate==rate&&quietPanel&&lastBlack==black;
  bool still=!hasInk||(!N&&!expanded)||(!rate&&visual==lastVisual);
  if(unchanged&&!look.motion&&rate&&N&&lyricsOn&&current>=0&&current<N&&rows[current].count){
   double next=current+1<N?rows[current+1].begin:1.e10;
   still=visual>=lastVisual&&visual<next;
  }else if(unchanged&&rate&&current>=0&&current<N&&N&&lyricsOn){
   const Row& row=rows[current];
   double until=current+1<N?rows[current+1].begin:1.e10;
   double stableAt=look.motion&&row.word?row.end+1200.:row.begin;
   // Always draw at least one frame *after* the last animated interval.
   if(row.count&&visual>=lastVisual&&lastVisual>=stableAt&&visual>=stableAt&&visual<until-570&&lastVisual<until-570)
    still=true;
  }
  if(!audit&&unchanged&&still){
   ready=true;
   waitForMedia(visible?(rate||expanded||manipulating()?28:80):180);
   continue;
  }
  ready=false;painted=rev;paintedUI=uiRev;lastGeometry=geometry;lastTop=lyricTop;
  hadLyrics=lyricsOn;lastOffset=offsetMs;lastVisual=visual;lastRate=rate;wasExpanded=expanded;lastBlack=black;
  paint(visual,0);
  if(audit&&argc>2&&visible&&stage==1&&elapsed>1900&&!readback){
   D3D11_TEXTURE2D_DESC t;back->GetDesc(&t);t.BindFlags=0;t.Usage=D3D11_USAGE_STAGING;t.CPUAccessFlags=D3D11_CPU_ACCESS_READ;t.MiscFlags=0;
   OK(dev->CreateTexture2D(&t,0,&readback));ctx->CopyResource(readback,back);
   D3D11_MAPPED_SUBRESOURCE m;OK(ctx->Map(readback,0,D3D11_MAP_READ,0,&m));
   FILE* auditImage=fopen("verify.bgra","wb");if(auditImage){fwrite(&W,4,1,auditImage);fwrite(&H,4,1,auditImage);for(int y=0;y<H;y++)fwrite((BYTE*)m.pData+y*m.RowPitch,1,W*4,auditImage);fclose(auditImage);}
   ctx->Unmap(readback,0);
  }
  OK(chain->Present(0,0));if(FAILED(chain->GetFrameStatistics(&prevStats)))prevStats={};
  // Diagnostics: report the cue actually presented, even when static frames are skipped.
  bool cue=lyricsOn&&current>=0&&current<N;
  *(volatile DWORD*)(linkData+120)=cue?current+1:0;
  *(volatile DWORD*)(linkData+124)=cue?rows[current].begin:0;
  *(volatile DWORD*)(linkData+96)=++presents;
  if(audit&&elapsed>(compare?22500:layoutTest?3700:7200))run=false;
 }
 InterlockedExchange((LONG*)(linkData+84),1);
 if(subscribed)unsubscribe(win);
 if(wts)FreeLibrary(wts);
 if(power)UnregisterPowerSettingNotification(power);
 if(mediaNotice)CloseHandle(mediaNotice);
 closePanel();releaseHook();SetEvent(stopEvent);WaitForSingleObject(worker,1000);WaitForSingleObject(meterWorker,1000);CloseHandle(meterWorker);CloseHandle(worker);UnregisterHotKey(win,33);Shell_NotifyIcon(NIM_DELETE,&tray);DestroyWindow(win);
 if(helper)WaitForSingleObject(helper,1000);
 if(helperJob)CloseHandle(helperJob);
 if(helper)WaitForSingleObject(helper,450);
 CloseHandle(one);

 if(logFile)fclose(logFile);if(helper)CloseHandle(helper);if(clockTimer)CloseHandle(clockTimer);UnmapViewOfFile(linkData);CloseHandle(mapping);
 return 0;
}
