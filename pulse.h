// Read a single peak level from the selected audio session. Never use
// endpoint-wide levels, microphone input, or captured audio samples.
#pragma once
// Zig's MinGW headers only forward-declare this Core Audio interface.
struct SessionPeak: IUnknown{
 virtual HRESULT STDMETHODCALLTYPE GetPeakValue(float*)=0;
};
static const IID peakIID={0xc02216f6,0x8c67,0x4b5b,{0x9d,0x00,0xd0,0x08,0xe7,0x3e,0x00,0x64}};
static volatile LONG peakLevel=0,wantMeter=0;
SRWLOCK playerLock=SRWLOCK_INIT;
static wchar_t playerExe[112]=L"AppleMusic.exe";
volatile LONG playerGeneration=0;
bool isMusicPath(const wchar_t* path){
 const wchar_t* base=wcsrchr(path,L'\\');if(!base)return false;
 AcquireSRWLockShared(&playerLock);
 bool apple=!_wcsicmp(playerExe,L"AppleMusic.exe");
 bool match=apple?(wcsstr(path,L"\\AppleInc.AppleMusicWin_")&&
   (!_wcsicmp(base+1,L"AppleMusic.exe")||!_wcsicmp(base+1,L"AMPLibraryAgent.exe"))):
   (*playerExe&&!_wcsicmp(base+1,playerExe));
 ReleaseSRWLockShared(&playerLock);return match;
}
SessionPeak* musicMeter(){
 IMMDeviceEnumerator* devices=nullptr;IMMDeviceCollection* all=nullptr;
 SessionPeak* meter=nullptr;UINT n=0;
 if(SUCCEEDED(CoCreateInstance(__uuidof(MMDeviceEnumerator),nullptr,CLSCTX_ALL,__uuidof(IMMDeviceEnumerator),(void**)&devices))&&
    SUCCEEDED(devices->EnumAudioEndpoints(eRender,DEVICE_STATE_ACTIVE,&all)))all->GetCount(&n);
 for(UINT j=0;j<n&&!meter;j++){
 IMMDevice* device=nullptr;int count=0;
 IAudioSessionManager2* manager=nullptr;IAudioSessionEnumerator* sessions=nullptr;
 if(SUCCEEDED(all->Item(j,&device))&&
    SUCCEEDED(device->Activate(__uuidof(IAudioSessionManager2),CLSCTX_ALL,nullptr,(void**)&manager))&&
    SUCCEEDED(manager->GetSessionEnumerator(&sessions)))sessions->GetCount(&count);
 for(int i=0;!meter&&i<count;i++){
  IAudioSessionControl* c=nullptr;IAudioSessionControl2* c2=nullptr;DWORD pid=0;
  AudioSessionState state=AudioSessionStateInactive;
  if(SUCCEEDED(sessions->GetSession(i,&c))&&SUCCEEDED(c->GetState(&state))&&state==AudioSessionStateActive&&
     SUCCEEDED(c->QueryInterface(__uuidof(IAudioSessionControl2),(void**)&c2))&&SUCCEEDED(c2->GetProcessId(&pid))&&pid){
   HANDLE proc=OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION,FALSE,pid);WCHAR path[2048];DWORD size=2048;
   if(proc&&QueryFullProcessImageNameW(proc,0,path,&size)&&isMusicPath(path))
    c->QueryInterface(peakIID,(void**)&meter);
   if(proc)CloseHandle(proc);
  }
  drop(c2);drop(c);
 }
 drop(sessions);drop(manager);drop(device);}
 drop(all);drop(devices);return meter;
}
DWORD WINAPI monitorMusic(void*){
 CoInitializeEx(nullptr,COINIT_MULTITHREADED);
 SessionPeak* meter=nullptr;int silence=0;LONG generation=-1;
 do{
  if(generation!=playerGeneration){generation=playerGeneration;drop(meter);meter=nullptr;silence=0;}
  if(!wantMeter){drop(meter);meter=nullptr;silence=0;InterlockedExchange(&peakLevel,0);continue;}
  if(!meter)meter=musicMeter();
  float peak=0;
  if(meter){
   if(FAILED(meter->GetPeakValue(&peak))||silence>80){drop(meter);meter=nullptr;silence=0;}
   else silence=peak<.0001f?silence+1:0;
  }
  InterlockedExchange(&peakLevel,LONG(10000*sat(peak)));
 }while(WaitForSingleObject(stopEvent,meter?14:wantMeter?450:150)==WAIT_TIMEOUT);
 drop(meter);CoUninitialize();return 0;
}
