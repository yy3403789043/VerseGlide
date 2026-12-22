#pragma once
// RGB colors, and dimensions in em so scale never changes the line breaks.
struct Appearance {
 int width=1,face=0,align=0,motion=1,autoColor=1,ink=0xffffff;
 int surface=0,tint=0x202539,alpha=46,frost=72,blur=100,strength=100;
};
Appearance look;
int targetLanguage=0;
constexpr const wchar_t* languages[]={L"简体中文",L"繁体中文",L"英语",L"日语",L"韩语",L"法语",L"德语",L"西班牙语",L"葡萄牙语",L"意大利语",L"俄语",L"越南语"};
constexpr int languageCount=sizeof(languages)/sizeof(languages[0]);
bool validLook(const Appearance& a){
 return unsigned(a.width)<3&&unsigned(a.face)<4&&unsigned(a.align)<4&&
  unsigned(a.motion)<2&&unsigned(a.autoColor)<2&&unsigned(a.ink)<=0xffffff&&
  unsigned(a.surface)<3&&unsigned(a.tint)<=0xffffff&&unsigned(a.alpha)<=100&&
  unsigned(a.frost)<=100&&unsigned(a.blur)<=100&&a.strength>=25&&a.strength<=100;
}
float column(){return look.width==1?14.4f:look.width==2?11.6f:18.05f;}
float spanWidth(){return column()+1.72f;}
bool rightSide=false,fixedLock=false,settingsOpen=false;
float justification(){return look.align?float(look.align-1)*.5f:rightSide?1.f:0.f;}
int sizing=0,edgeHover=0;
bool manipulating(){return sizing||drag;}
void sendStyle(){
 if(linkData)InterlockedExchange((LONG*)(linkData+100),look.width+(look.face<<8)+(targetLanguage<<16)+(bilingual?0:1<<24));
}
float defaultUnit(){return fminf(164,fmaxf(26,GetSystemMetrics(SM_CXSCREEN)*.0198f));}
