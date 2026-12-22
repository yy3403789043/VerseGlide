#pragma once
RECT areaAt(POINT pt){
 MONITORINFO info={sizeof(info)};
 GetMonitorInfo(MonitorFromPoint(pt,MONITOR_DEFAULTTONEAREST),&info);return info.rcWork;
}
RECT lyricBounds(){
 RECT r={};GetWindowRect(win,&r);
 r.top+=lyricTop;r.bottom=r.top+lyricHeight;return r;
}
void place(int left,int top,RECT area,bool resizing=false){
 int below=area.bottom-top-lyricHeight,above=top-area.top;
 bool flip=below<H-lyricHeight&&above>below;
 int newTop=flip?H-lyricHeight:0;
 bool edge=left+W*.5>area.left+.70*(area.right-area.left);
 if(rightSide!=edge){rightSide=edge;geometry++;}
 bool changed=lyricTop!=newTop;
 InterlockedExchange(&lyricTop,newTop);
 available=(int)fmax(1,flip?above:below);
 SetWindowPos(win,HWND_TOPMOST,left,top-newTop,W,H,SWP_NOACTIVATE|(settingsOpen?SWP_NOZORDER:0)|(resizing?0:SWP_NOSIZE));
 if(resizing||changed||(expanded&&available<239*scaleUI)){
  if(expanded)positionPanel();
  region(expanded);
 }
}
void setDimensions(float size){
 unit=fmaxf(18,fminf(164,size));W=int(spanWidth()*unit+.5f);
 H=int((lyricSpan()+4.28f)*unit+.5f);
 InterlockedExchange(&lyricHeight,LONG(lyricSpan()*unit+.5f));
}
void resize(float size,bool reset){
 RECT r=lyricBounds();
 int oldW=W,oldH=H;float anchor=justification();
 int x=r.left+int(anchor*W),y=r.top+lyricHeight/2;
 if(reset){x=int(GetSystemMetrics(SM_CXSCREEN)*.055f);y=int(GetSystemMetrics(SM_CYSCREEN)*.68f);}
 RECT area=areaAt({x,y});setDimensions(size);
 place(x-int(anchor*W),y-lyricHeight/2,area,true);
 if(chain&&(W!=oldW||H!=oldH))buffer();
 geometry++;
}
void dragTo(POINT cursor){
 place(cursor.x-grip.x,cursor.y-grip.y,areaAt(cursor));
}
#include "preferences.h"
enum {LeftEdge=1,RightEdge=2,TopEdge=4,BottomEdge=8};
int borderAt(POINT p){
 int y=p.y-lyricTop;
 if(locked||!lyricsOn||p.x<0||p.x>=W||y<0||y>=lyricHeight)return 0;
 int k=int(fmax(7,fmin(16,unit*.24)));
 return (p.x<k?1:p.x>=W-k?2:0)|(y<k?4:y>=lyricHeight-k?8:0);
}
HCURSOR edgeCursor(int edge){
 return LoadCursor(NULL,edge==5||edge==10?IDC_SIZENWSE:edge==6||edge==9?IDC_SIZENESW:
                         edge&3?IDC_SIZEWE:IDC_SIZENS);
}
RECT original;POINT sizeStart,newPoint;float startUnit;bool pendingSize=false;
void startEdit(POINT p){
 sizing=borderAt(p);drag=!sizing;grip=p;grip.y-=lyricTop;
 original=lyricBounds();GetCursorPos(&sizeStart);startUnit=unit;
 leaveAt=0;opacity=0;if(expanded)region(false);geometry++;
}
void applySize(){
 if(!pendingSize||!sizing)return;
 pendingSize=false;
 float sx=sizing&1?-1:sizing&2?1:0,sy=sizing&4?-1:sizing&8?1:0;
 float dx=sx*(newPoint.x-sizeStart.x),dy=sy*(newPoint.y-sizeStart.y);
 float w=spanWidth(),h=lyricSpan();
 float u=startUnit+(dx*w+dy*h)/(sx*sx*w*w+sy*sy*h*h);
 int oldW=W,oldH=H;
 setDimensions(u);
 if(W==oldW&&H==oldH)return;
 int x=sx<0?original.right-W:sx>0?original.left:(original.left+original.right-W)/2;
 int y=sy<0?original.bottom-lyricHeight:sy>0?original.top:(original.top+original.bottom-lyricHeight)/2;
 place(x,y,areaAt(newPoint),true);
 if(chain)buffer();
}
void endEdit(){
 if(manipulating()){applySize();drag=false;sizing=0;geometry++;savePrefs();}
 pressed=0;
}
// WS_EX_TRANSPARENT sends input straight to the window under the overlay.
// Only the deliberate unlock gesture needs interception while hard-locked.
HANDLE hookThread=nullptr;
DWORD hookId=0;
volatile LONG rightReady=0,canUnlock=0;
bool swallowUp=false;
constexpr UINT unlockRequest=WM_APP+11;
LRESULT CALLBACK onRight(int code,WPARAM event,LPARAM arg){
 if(code==HC_ACTION&&(event==WM_RBUTTONDOWN||event==WM_RBUTTONUP)){
  POINT p=((MSLLHOOKSTRUCT*)arg)->pt;
  if(event==WM_RBUTTONUP&&swallowUp){
   swallowUp=false;PostMessage(win,unlockRequest,0,0);return 1;
  }
  if(event==WM_RBUTTONDOWN&&canUnlock&&IsWindowVisible(win)){
   RECT r=lyricBounds();
   if(PtInRect(&r,p)){swallowUp=true;return 1;}
  }
 }
 return CallNextHookEx(nullptr,code,event,arg);
}
// Keep rendering, file access, and the frame limiter off the input thread.
DWORD WINAPI rightLoop(void* ready){
 MSG m;PeekMessage(&m,NULL,0,0,PM_NOREMOVE);
 HHOOK hook=SetWindowsHookExW(WH_MOUSE_LL,onRight,GetModuleHandle(NULL),0);
 InterlockedExchange(&rightReady,hook!=nullptr);SetEvent((HANDLE)ready);
 if(!hook)return 1;
 while(GetMessage(&m,nullptr,0,0)>0){TranslateMessage(&m);DispatchMessage(&m);}
 UnhookWindowsHookEx(hook);return 0;
}
bool installHook(){
 HANDLE ready=CreateEvent(NULL,FALSE,FALSE,NULL);if(!ready)return false;
 hookThread=CreateThread(NULL,0,rightLoop,ready,0,&hookId);
 if(hookThread)WaitForSingleObject(ready,INFINITE);
 CloseHandle(ready);
 return hookThread&&rightReady;
}
void releaseHook(){
 InterlockedExchange(&canUnlock,0);
 if(hookThread){
  PostThreadMessage(hookId,WM_QUIT,0,0);
  WaitForSingleObject(hookThread,INFINITE);
  CloseHandle(hookThread);hookThread=nullptr;
 }
 swallowUp=false;
}
void setLock(bool enabled,bool fixed){
 if(enabled&&fixed&&!hookThread){
  if(!installHook()){
   MessageBoxW(win,UiLang::tr(L"无法启用右键解锁。歌词仍可操作。"),L"VerseGlide",MB_ICONWARNING);
   enabled=fixed=false;
  }
 }
 if(!fixed)releaseHook();
 if(GetCapture()==win)ReleaseCapture();
 locked=enabled;fixedLock=enabled&&fixed;
 if(fixedLock)lyricsOn=true;
 edgeHover=0;leaveAt=0;opacity=0;hot=0;geometry++;
 region(false);
 InterlockedExchange(&canUnlock,fixedLock&&!emptyRegion&&!settingsOpen);
 LONG ex=GetWindowLong(win,GWL_EXSTYLE);
 const LONG pass=WS_EX_TRANSPARENT|WS_EX_LAYERED;
 SetWindowLong(win,GWL_EXSTYLE,locked?ex|pass:ex&~pass);
 if(locked)SetLayeredWindowAttributes(win,0,255,LWA_ALPHA);
 SetWindowPos(win,HWND_TOPMOST,0,0,0,0,SWP_NOMOVE|SWP_NOSIZE|SWP_FRAMECHANGED|SWP_NOACTIVATE);
}
void toggle(){if(!fixedLock)setLock(!locked,false);}
