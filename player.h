// The media controls share the lyric swap chain. Coordinates are in a 1024-wide design space.
#include <mmdeviceapi.h>
#include <audiopolicy.h>
static volatile LONG lyricTop=0,lyricHeight=0,samplePanelY=0,samplePanelX=0;
static int available=0;
static DWORD uiRev=0,duration=0;
static bool lyricsOn=true,muted=false,canSeek=false,expanded=false,emptyRegion=false;
static volatile LONG panelLight=0,panelWidth=0,panelLevel=104;
static float panelBlack=0,shadowStrength=.19f;
static float scaleUI=1,panelX,panelY,opacity=0,seekRatio=0;
static int pressed=0,hot=0;
static double leaveAt=0,playTime=0;
static const int centers[]={0,36,96,447,512,577,988};
template<typename T> void drop(T* p){if(p)p->Release();}
#include "pulse.h"
void volume(int step){
 IMMDeviceEnumerator* devices=nullptr;IMMDevice* device=nullptr;
 IAudioSessionManager2* manager=nullptr;IAudioSessionEnumerator* sessions=nullptr;
 int count=0;
 if(SUCCEEDED(CoCreateInstance(__uuidof(MMDeviceEnumerator),nullptr,CLSCTX_ALL,__uuidof(IMMDeviceEnumerator),(void**)&devices)) &&
 SUCCEEDED(devices->GetDefaultAudioEndpoint(eRender,eMultimedia,&device)) &&
 SUCCEEDED(device->Activate(__uuidof(IAudioSessionManager2),CLSCTX_ALL,nullptr,(void**)&manager)) &&
 SUCCEEDED(manager->GetSessionEnumerator(&sessions)))sessions->GetCount(&count);
 for(int i=0;i<count;i++){
  IAudioSessionControl* c=nullptr;IAudioSessionControl2* c2=nullptr;ISimpleAudioVolume* v=nullptr;DWORD pid=0;
  if(SUCCEEDED(sessions->GetSession(i,&c))&&SUCCEEDED(c->QueryInterface(__uuidof(IAudioSessionControl2),(void**)&c2))&&SUCCEEDED(c2->GetProcessId(&pid))&&pid){
   HANDLE proc=OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION,FALSE,pid);WCHAR path[2048];DWORD len=2048;
   if(proc&&QueryFullProcessImageNameW(proc,0,path,&len)&&isMusicPath(path)&&SUCCEEDED(c->QueryInterface(__uuidof(ISimpleAudioVolume),(void**)&v))){
    BOOL wasMuted=FALSE;float level=0;v->GetMute(&wasMuted);
    if(step==0)v->SetMute(!wasMuted,nullptr);
    else if(step!=100&&SUCCEEDED(v->GetMasterVolume(&level))){v->SetMasterVolume(sat(level+.05f*step),nullptr);v->SetMute(FALSE,nullptr);}
    v->GetMute(&wasMuted);muted=wasMuted;
   }
   if(proc)CloseHandle(proc);
  }
  drop(v);drop(c2);drop(c);
 }
 drop(sessions);drop(manager);drop(device);drop(devices);
}
static DWORD songNo=0,sessionToken=0,pressedToken=0;
static wchar_t playerID[256]={},playerLabel[80]={};
static float titlePhase=1,slideDir=1,pendingDir=1,dirAge=0;
static double emptyAt=0;
void setArtwork(ID3D11ShaderResourceView* srv,DWORD nextSong){
 if(songNo&&nextSong!=songNo&&opacity>.01f&&duration){
  ID3D11ShaderResourceView *prior=nullptr;
  ctx->PSGetShaderResources(1,1,&prior);ctx->PSSetShaderResources(2,1,&prior);drop(prior);
  titlePhase=0;slideDir=dirAge>0?pendingDir:1.f;dirAge=0;
 }
 songNo=nextSong;
 ctx->PSSetShaderResources(1,1,&srv);
}
void readUI(volatile DWORD* seq){
 DWORD id=seq[8];canSeek=seq[12]!=0;
 if(!id||id==uiRev||(id&1))return;
 MemoryBarrier();DWORD length=seq[9],song=seq[14];
 // The player may briefly publish an empty session between titles.
 if(!length&&duration&&expanded){
  if(!emptyAt)emptyAt=timeMs();
  if(timeMs()-emptyAt<320)return;
 }
 emptyAt=0;
 if(length){
  D3D11_TEXTURE2D_DESC t={};t.Width=2048;t.Height=512;t.MipLevels=3;t.ArraySize=1;t.Format=DXGI_FORMAT_R8G8_UNORM;t.SampleDesc.Count=1;
  t.BindFlags=D3D11_BIND_SHADER_RESOURCE|D3D11_BIND_RENDER_TARGET;t.MiscFlags=D3D11_RESOURCE_MISC_GENERATE_MIPS;
  ID3D11Texture2D* tex;OK(dev->CreateTexture2D(&t,0,&tex));ctx->UpdateSubresource(tex,0,0,linkData+4096,4096,0);
  ID3D11ShaderResourceView *srv;OK(dev->CreateShaderResourceView(tex,0,&srv));ctx->GenerateMips(srv);
  if(seq[8]==id)setArtwork(srv,song);tex->Release();srv->Release();
 }
 wchar_t idbuf[256]={},label[80]={},exe[112]={};
 memcpy(idbuf,linkData+1152,510);memcpy(label,linkData+1664,158);memcpy(exe,linkData+1824,222);
 DWORD token=seq[28];
 MemoryBarrier();if(seq[8]==id){
  if(sessionToken!=token){leaveAt=0;hot=pressed=0;if(GetCapture()==win)ReleaseCapture();}
  wcscpy(playerID,idbuf);wcscpy(playerLabel,label);sessionToken=token;
  if(wcscmp(exe,playerExe)){
   AcquireSRWLockExclusive(&playerLock);wcscpy(playerExe,exe);ReleaseSRWLockExclusive(&playerLock);
   InterlockedIncrement(&playerGeneration);muted=false;
  }
  uiRev=id;duration=length;
  if(!length){ID3D11ShaderResourceView* none[2]={};ctx->PSSetShaderResources(1,2,none);}
 }
}
void shape(float x,float y,float w,float h,float a,float type=2,float sx=0,float sy=0,float sw=1024,float sh=256){
 if(a<=0||w<=0||h<=0)return;
 static int order[]={0,1,2,2,1,3};
 for(int i:order){
  float u=i&1,v=i>>1;
  vertices[vc++]={2*(x+w*u)/W-1,1-2*(y+h*v)/H,(sx+u*sw)/1024,(sy+v*sh)/256,a,w,h,0,black,0,shadowStrength,type};
 }
}
void pill(float x,float y,float w,float h,float a){
 shape(panelX+x*scaleUI,panelY+(y-.5f*h)*scaleUI,w*scaleUI,h*scaleUI,opacity*a);
}
void icon(float x,float y,float sx,float sy,float w,float h,float a,float zoom=1){
 shape(panelX+(x-w*.5f*zoom)*scaleUI,panelY+(y-h*.5f*zoom)*scaleUI,w*zoom*scaleUI,h*zoom*scaleUI,opacity*a,1,sx,sy,w,h);
}
void timeLabel(float x,int seconds,bool remaining){
 char str[32];snprintf(str,sizeof(str),"%s%d:%02d",remaining?"-":"",seconds/60,seconds%60);
 float z=strlen(str)>5?.82f:1;x-=.5f*z*(15*strlen(str)-6-(remaining?4:0));
 for(char *p=str;*p;p++){
  int j=*p==':'?10:*p=='-'?11:*p-'0';float advance=(j==10?9:j==11?11:15)*z;
  icon(x+advance*.5f,132,j*48,126,48,54,.68f,z);x+=advance;
 }
}
float ratio(int x){return sat(((x-panelX)/scaleUI-120)/784);}
int hit(int x,int y){
 if(locked||opacity<.12f||!duration)return 0;
 float a=(x-panelX)/scaleUI,b=(y-panelY)/scaleUI;
 if(duration>1&&fabsf(b-132)<24&&a>=108&&a<=916)return 7;
 if(fabsf(b-198)<32){
  if(fabsf(a-512)<97.5f)return a<479.5f?3:a<544.5f?4:5;
  if(playerExe[0]&&fabsf(a-36)<30)return 1;
  if(fabsf(a-96)<=30)return 2;
  if(fabsf(a-988)<31)return 6;
 }
 return 0;
}
void positionPanel(){
 float width=0;
 for(int i=current-1;i<=current+1;i++)if(i>=0&&i<N)width=fmaxf(width,rows[i].width);
 scaleUI=fminf((width?fmaxf(10.65f,fminf(column(),width)):fminf(12.3f,column()))*unit/1024,available/239.f);
 panelX=.86f*unit+justification()*(column()*unit-1024*scaleUI);
 InterlockedExchange(&samplePanelX,LONG(panelX));
 panelY=lyricTop?lyricTop-238*scaleUI:lyricHeight;
 InterlockedExchange(&samplePanelY,LONG(panelY));
}
void region(bool open){
 expanded=open;
 emptyRegion=!open&&(!lyricsOn||(!N&&!duration));
 InterlockedExchange(&panelWidth,open?LONG(scaleUI*1024):0);
 HRGN r=CreateRectRgn(0,lyricTop,emptyRegion?0:W,lyricTop+lyricHeight);
 if(open){
  HRGN bar=CreateRectRgn(int(panelX-12),int(panelY),int(panelX+1024*scaleUI+12),int(ceilf(panelY+238*scaleUI)));
  CombineRgn(r,r,bar,RGN_OR);DeleteObject(bar);
 }
 if(!SetWindowRgn(win,r,TRUE))DeleteObject(r);
}
void hover(double now,double dt,POINT p){
 bool over=p.x>=0&&p.x<W&&p.y>=lyricTop&&p.y<=lyricTop+lyricHeight;
 bool inBar=expanded&&p.x>=panelX-12&&p.x<=panelX+1024*scaleUI+12&&p.y>=panelY-1&&p.y<=panelY+238*scaleUI;
 if(!expanded&&emptyRegion!=(!lyricsOn||(!N&&!duration)))region(false);
 if(settingsOpen||manipulating()||locked){leaveAt=0;opacity=0;hot=0;if(expanded)region(false);return;}
 if(!locked&&duration&&(over||inBar||pressed))leaveAt=now+145;
 bool open=!locked&&duration&&now<leaveAt;
 if(!expanded&&open){
  positionPanel();
  panelBlack=black;region(true);volume(100);
 }
 opacity=sat(opacity+(float)dt/(open?160.f:-180.f));
 if(!open&&expanded&&opacity==0)region(false);
 panelBlack+=(float(panelLight)-panelBlack)*float(1-exp(-dt/78));
 float contrast=.19f+.57f*S((panelLevel-118.f)/102.f)*(1-panelBlack);
 shadowStrength+=(contrast-shadowStrength)*float(1-exp(-dt/105));
 hot=hit(p.x,p.y);
}
// All durations are time-based. The glyph follows confirmed playback state,
// while pointer feedback starts immediately, even for a very quick click.
struct ButtonMotion{float hover,down,recoil,skip;};
static ButtonMotion motion[8]={};
static float pauseBlend=0,fromPause=0,blendAge=1;
static bool transportPlaying=false;
void acknowledgeClick(int key){
 if(key<3||key>5)return;
 motion[key].recoil=1;
 if(key!=4){motion[key].skip=1;pendingDir=key==5?1.f:-1.f;dirAge=1600;}
}
void animateControls(double milliseconds,bool playing){
 float dt=(float)fmin(120.,milliseconds);
 dirAge=fmaxf(0,dirAge-dt);
 if(titlePhase<1){
  titlePhase=opacity<=0?1:sat(titlePhase+dt/272.f);
  if(titlePhase>=1){ID3D11ShaderResourceView* none=nullptr;ctx->PSSetShaderResources(2,1,&none);}
 }
 if(opacity<=0||!duration){
  memset(motion,0,sizeof(motion));transportPlaying=playing;
  fromPause=pauseBlend=playing?1.f:0.f;blendAge=1;return;
 }
 if(playing!=transportPlaying){
  fromPause=pauseBlend;blendAge=0;transportPlaying=playing;
 }
 blendAge=sat(blendAge+dt/215.f);
 pauseBlend=fromPause+((playing?1.f:0.f)-fromPause)*soft(blendAge);
 for(int i=1;i<=7;i++){
  auto &a=motion[i];
  bool over=hot==i&&(i!=7||canSeek),down=over&&pressed==i;
  a.hover=sat(a.hover+dt/(over?128.f:-174.f));
  a.down=sat(a.down+dt/(down?78.f:-126.f));
  a.recoil=sat(a.recoil-dt/220.f);
  a.skip=sat(a.skip-dt/275.f);
 }
}
void transportIcon(int i,float a,float zoom){
 const float size=64*scaleUI*zoom,x=panelX+centers[i]*scaleUI,y=panelY+198*scaleUI;
 int first=vc;
 shape(x-.5f*size,y-.5f*size,size,size,opacity*a,3);
 for(int n=first;n<vc;n++){
  auto& v=vertices[n];v.blur=size/64;v.head=pauseBlend;
  v.glow=(float)(i-4);v.trim=soft(1-motion[i].skip);
 }
}
void controls(){
 if(!duration||opacity<=0)return;
 float saved=black;black=panelBlack;
 float fade=opacity;opacity=S(fade);
 if(titlePhase<.46f){
  float out=S(titlePhase/.46f);
  shape(panelX-13*slideDir*out*scaleUI,panelY,1024*scaleUI,109*scaleUI,
        .965f*opacity*(1-out),1.3f,0,0,1024,109);
 }
 float in=S((titlePhase-.24f)/.76f);
 icon(512+slideDir*15*(1-in),54.5f,0,0,1024,109,.965f*in);
 if(duration>1){
 float p=pressed==7&&canSeek?seekRatio:sat(float(playTime/duration));
 timeLabel(54,int(p*duration/1000),false);timeLabel(966,int(ceil((1.-p)*duration/1000)),true);
 float scrub=canSeek?S(motion[7].hover):0;
 float h=12+4*scrub;
 pill(120,132,784,h,.125f);
 if(p>0)pill(120,132,fmaxf(h,p*784),h,.86f);
 if(scrub>0)pill(120+p*784-11*scrub,132,22*scrub,22*scrub,scrub);
 }
 for(int i=1;i<=6;i++){
  if(i==1&&!playerExe[0])continue;
  auto &button=motion[i];
  bool main=i>=3&&i<=5;
  float focus=S(button.hover),push=S(button.down);
  float recoil=1-button.recoil;
  float spring=.039f*gauss((recoil-.53f)/.18f)-.040f*gauss((recoil-.17f)/.14f);
  float zoom=1.f+.038f*focus-.105f*push+spring;
  float diameter=(main?54.f:49.f)*(.78f+.22f*focus-.06f*push);
  if(focus>0)pill(centers[i]-.5f*diameter,198,diameter,diameter,focus*(.113f+.088f*push));
  if(main)transportIcon(i,.925f+.075f*focus-.085f*push,zoom);
  else{
   int id=i==1?(muted?1:0):i==2?2:(lyricsOn?7:8);
   icon(centers[i],198,id*64,190,64,64,.67f+.33f*focus,zoom);
  }
 }
 opacity=fade;black=saved;
}
// Progress and pulse are independent. Brightness traverses the dots once
// during the rest. Apple Music level transients accent an estimated beat.
static float beatMs=730,beatPhase=0,lastTap=-3000,lastMeterTime=-1,levelMean=0,instant=0;
void resetPulse(float interval,float phase){
 beatMs=interval>=460&&interval<=1100?interval:730;
 beatPhase=isfinite(phase)?phase:0;lastTap=-3000;lastMeterTime=-1;instant=levelMean=0;
}
void dots(float t,float length,float start,bool pending,float lift=0){
 float now=start+t,dt=now-lastMeterTime;
 float level=peakLevel*.0001f;
 if(lastMeterTime<0||dt<0||dt>250){lastTap=now-3000;instant=levelMean=level;}
 else if(dt>0&&rate){
  float jump=(level-levelMean)/fmaxf(.025f,levelMean);
  if(level>.008f&&jump>.18f&&level>instant*1.07f&&now-lastTap>beatMs*.64f){
   lastTap=now;
   float err=remainderf(now-beatPhase,beatMs);
   if(fabsf(err)<beatMs*.28f)beatPhase+=err*.18f;
  }
  instant=level;levelMean+=(level-levelMean)*(1-expf(-dt/235));
 }
 lastMeterTime=now;
 // The three dots expand as a group around a fixed middle point. An
 // approximately four-second cycle follows whole beats, independent of
 // how many seconds remain before the first cue.
 float fade=pending||!look.motion?1:S((length-t)/480.f)*S(t/230.f);
 float cycle=beatMs*roundf(4000.f/beatMs);
 float swell=soft(.5f+.5f*cosf(6.2831853f*(t-.32f*beatMs)/cycle));
 if(pending||!look.motion)swell=.20f;
 float spacing=.613f+.241f*swell;
 for(int j=0;j<3;j++){
  float offset=now-16*j;
  float delta=remainderf(offset-beatPhase,beatMs);
  float grid=gauss(delta/(delta<0?beatMs*.11f:beatMs*.2f));
  float since=offset-lastTap;
  float accent=S(since/96.f)*(1-S((since-96)/335.f));
  float pulse=pending||!look.motion?0:.25f*grid+.75f*accent;
  float progress=pending||!look.motion?0:sat((t/length)*3.f-j);
  float d=(.313f+.125f*swell+.024f*pulse)*unit*(.70f+.30f*fade);
  float a=.237f+.66f*progress+.038f*pulse;
  shape((1.86f+justification()*(column()-2)+spacing*(j-1))*unit-d*.5f,lyricTop+(lyricSpan()*.5f-lift-.023f*pulse-.14f*(1-fade))*unit-d*.5f,d,d,a*fade,6);
 }
}
