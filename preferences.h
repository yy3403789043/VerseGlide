#pragma once
// v7 stored normalized, clamped coordinates. Preserve it for old versions.
struct LegacyBounds {
 DWORD version;WCHAR monitor[CCHDEVICENAME];float left,top,size;int translated;
};
struct Preferences {
 DWORD version;WCHAR monitor[CCHDEVICENAME];int x,y;float size;int translated;
 Appearance style;int offset,locked;
};
static wchar_t prefsPath[2048]={},offlinePath[2048]={},lrPath[2048]={},priorPath[2048]={};
static wchar_t ncmPath[2048]={},amllPath[2048]={},modePath[2048]={},lyricPath[2048]={},preferred[258]={};
static wchar_t applePath[2048]={},appleChoice[2048]={};
static bool storageOK=true;
int playerMode(){return preferred[0]=='='?3:!wcscmp(preferred,L"apple")?1:!wcscmp(preferred,L"system")?2:0;}
bool setMode(int mode){
 wchar_t name[258]={};
 if(mode==1)wcscpy(name,L"apple");
 if(mode==2)wcscpy(name,L"system");
 if(mode==3){if(!playerID[0])return false;name[0]='=';wcscat(name,playerID);}
 if(!modePath[0])return mode==0;
 FILE* out=_wfopen(modePath,L"wb");if(!out)return false;
 bool ok=fwrite(name,sizeof(wchar_t),wcslen(name),out)==wcslen(name);
 if(fclose(out)||!ok)return false;
 wcscpy(preferred,name);return true;
}
void preparePrefs(bool test){
 if(test){wcscpy(prefsPath,L"check-geometry.bin");return;}
 ExpandEnvironmentStringsW(L"%LOCALAPPDATA%\\VerseGlide",prefsPath,2000);
 CreateDirectoryW(prefsPath,NULL);
 swprintf(UiLang::path,2100,L"%ls\\ui-language.txt",prefsPath);
 swprintf(offlinePath,2048,L"%ls\\offline.flag",prefsPath);
 swprintf(priorPath,2048,L"%ls\\window-v7.bin",prefsPath);
 swprintf(lrPath,2048,L"%ls\\no-lrclib.flag",prefsPath);
 swprintf(ncmPath,2048,L"%ls\\no-netease.flag",prefsPath);
 swprintf(applePath,2048,L"%ls\\apple-native.flag",prefsPath);
 swprintf(appleChoice,2048,L"%ls\\apple-choice.flag",prefsPath);
 swprintf(amllPath,2048,L"%ls\\no-amll.flag",prefsPath);
 swprintf(modePath,2048,L"%ls\\player13.txt",prefsPath);
 swprintf(lyricPath,2048,L"%ls\\歌词",prefsPath);
 FILE* in=_wfopen(modePath,L"rb");if(in){preferred[fread(preferred,sizeof(wchar_t),257,in)]=0;fclose(in);}
 wchar_t lastPath[2048];swprintf(lastPath,2048,L"%ls\\window-v15.bin",prefsPath);
 wcscat(prefsPath,L"\\window-v16.bin");
 if(GetFileAttributesW(prefsPath)==INVALID_FILE_ATTRIBUTES)CopyFileW(lastPath,prefsPath,TRUE);
}
bool offline(){return GetFileAttributesW(offlinePath)!=INVALID_FILE_ATTRIBUTES;}
bool backupDisabled(){return GetFileAttributesW(lrPath)!=INVALID_FILE_ATTRIBUTES;}
bool setFlag(const wchar_t* path,bool value){
 if(value==(GetFileAttributesW(path)!=INVALID_FILE_ATTRIBUTES))return true;
 if(!value)return DeleteFileW(path)!=0;
 HANDLE f=CreateFileW(path,GENERIC_WRITE,0,NULL,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,NULL);
 if(f==INVALID_HANDLE_VALUE)return false;
 CloseHandle(f);return true;
}
bool setOffline(bool value){return setFlag(offlinePath,value);}
bool appleEnabled(){return GetFileAttributesW(applePath)!=INVALID_FILE_ATTRIBUTES;}
bool appleUndecided(){
 return !appleEnabled()&&GetFileAttributesW(appleChoice)==INVALID_FILE_ATTRIBUTES;
}
bool chooseApple(bool startup){
 if(offline())return true;
 if(startup){
  if(!appleUndecided())return true;
  wchar_t dir[2048];
  DWORD n=ExpandEnvironmentStringsW(L"%LOCALAPPDATA%\\Packages\\AppleInc.AppleMusicWin_nzyj5cx40ttqa",dir,2048);
  if(!n||n>2048||GetFileAttributesW(dir)==INVALID_FILE_ATTRIBUTES)return true;
 }
 bool enable=!appleEnabled();
 if(enable&&appleUndecided()){
  enable=MessageBoxW(win,UiLang::tr(L"自动加载 Apple Music 原词？\n\n播放时，词漾会读取本机 Apple Music 的同步歌词和下载曲目标识。缺词时可能短暂打开歌词面板，再尝试恢复原状。会向 Apple 发送候选歌曲编号来核对版本。\n\n不上传音频、歌词或账号。选「否」仍可使用其他来源。可在「播放源」随时更改。"),UiLang::tr(L"词漾 · VerseGlide"),MB_YESNO|MB_DEFBUTTON2|MB_ICONQUESTION)==IDYES;
 }
 return setFlag(appleChoice,true)&&setFlag(applePath,enable);
}
bool writePrefs(){
 if(!prefsPath[0])return true;
 RECT r;if(!GetWindowRect(win,&r))return false;
 r.top+=lyricTop;r.bottom=r.top+lyricHeight;
 MONITORINFOEXW info={};info.cbSize=sizeof(info);
 if(!GetMonitorInfoW(MonitorFromRect(&r,MONITOR_DEFAULTTONEAREST),&info))return false;
 Preferences data={};data.version=11;wcscpy(data.monitor,info.szDevice);
 data.x=r.left-info.rcWork.left;data.y=r.top-info.rcWork.top;
 data.size=unit;data.translated=bilingual;data.style=look;data.offset=offsetMs;data.locked=fixedLock;
 wchar_t tmp[2100];swprintf(tmp,2100,L"%ls.tmp",prefsPath);
 FILE* f=_wfopen(tmp,L"wb");if(!f)return false;
 bool ok=fwrite(&data,sizeof(data),1,f)==1&&fwrite(&lineSpace,sizeof(lineSpace),1,f)==1&&fwrite(&targetLanguage,sizeof(targetLanguage),1,f)==1;
 if(fclose(f)||!ok)return false;
 return MoveFileExW(tmp,prefsPath,MOVEFILE_REPLACE_EXISTING)!=FALSE;
}
void savePrefs(){storageOK=writePrefs();}
struct MonitorSearch{const WCHAR* name;HMONITOR found;};
BOOL CALLBACK matchDisplay(HMONITOR mon,HDC,LPRECT,LPARAM arg){
 MonitorSearch* search=(MonitorSearch*)arg;MONITORINFOEXW info={};info.cbSize=sizeof(info);
 if(GetMonitorInfoW(mon,&info)&&!wcscmp(info.szDevice,search->name)){search->found=mon;return FALSE;}
 return TRUE;
}
RECT primaryArea(){
 MONITORINFO m={sizeof(m)};
 GetMonitorInfo(MonitorFromPoint({0,0},MONITOR_DEFAULTTOPRIMARY),&m);return m.rcWork;
}
void home(){
 RECT a=primaryArea();
 place(a.left+int(.055f*(a.right-a.left)),a.bottom-lyricHeight,a,true);
}
void defaults(){
 resize(defaultUnit(),true);home();
}
bool restorePrefs(){
 if(!prefsPath[0])return false;
 Preferences data={};LegacyBounds old={};
 FILE* f=_wfopen(prefsPath,L"rb");
 bool legacy=!f;int space=100,lang=0;bool migrated=false;
 if(legacy){
  if(!priorPath[0]||!(f=_wfopen(priorPath,L"rb")))return false;
  bool ok=fread(&old,sizeof(old),1,f)==1;fclose(f);
  if(!ok||old.version!=7||!isfinite(old.left)||!isfinite(old.top))return false;
  memcpy(data.monitor,old.monitor,sizeof(data.monitor));data.size=old.size;data.translated=old.translated;
 }else{
  bool ok=fread(&data,sizeof(data),1,f)==1;migrated=fread(&space,sizeof(space),1,f)!=1;
  if(fread(&lang,sizeof(lang),1,f)!=1)lang=0;fclose(f);
  if(!ok||data.version!=11||!validLook(data.style)||unsigned(data.locked)>1||
      data.offset>5000||data.offset< -5000||fabs(double(data.x))>100000||fabs(double(data.y))>100000)return false;
 }
 if(data.monitor[CCHDEVICENAME-1]||!(data.size>0&&data.size<=164)||unsigned(data.translated)>1)return false;
 MonitorSearch search={data.monitor,NULL};EnumDisplayMonitors(NULL,NULL,matchDisplay,(LPARAM)&search);
 MONITORINFO mi={sizeof(mi)};
 bool present=search.found&&GetMonitorInfo(search.found,&mi);
 RECT a=present?mi.rcWork:primaryArea();
 look=data.style;bilingual=data.translated!=0;offsetMs=data.offset;fixedLock=data.locked!=0;
 targetLanguage=unsigned(lang)<languageCount?lang:0;
 lineSpace=space>=80&&space<=145?space:100;
 setDimensions(data.size);
 if(migrated){
  int h0=int((bilingual?7.78f:5.46f)*unit+.5f);
  if(data.y+h0>=(a.bottom-a.top)-unit)data.y-=lyricHeight-h0;
  else if(data.y>unit)data.y-=(lyricHeight-h0)/2;
 }
 if(legacy){
  data.x=int(sat(old.left)*(a.right-a.left-W)+.5f);
  data.y=int(sat(old.top)*(a.bottom-a.top-lyricHeight)+.5f);
 }
 if(!present)home();else place(a.left+data.x,a.top+data.y,a,true);
 if(chain)buffer();if(legacy||migrated)savePrefs();
 return true;
}
