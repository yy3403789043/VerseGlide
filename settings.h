#pragma once
#include <d2d1.h>
#include <dwrite.h>
// A small, on-demand, per-pixel-alpha popover. All hit rectangles come from
// the same logical coordinates as the drawing. No browser or resident UI host.
namespace Sheet {
using namespace D2D1;
constexpr float PW=376,PH=556;
constexpr int White=0xffffff,Accent=0x98d7ff,Blue=0x348eed,Red=0xff9e9d;
enum {Close=1,Lock,Show,Lang,Motion,Size,NormalSize,CenterWindow,Restore,Confirm,Cancel,Exit,Local,Earlier,Later,Zero,
      Strength,Blur,Alpha,Frost,BackDefault,InkWheel,TintWheel,R,G,B,Done,Revert,Quick,Backup,Spacing,Netease,Amll,Folder,AppleLyrics,
      Tab=40,Align=50,Width=60,Font=70,Back=80,Ink=90,Tint=110,Mode=130,ChooseLanguage=140,Language=150,ChooseUI=180,UIChoice=190,Restart=200};
struct Hit{int code;float x,y,w,h;bool slider;};
static Hit targets[72];int count=0;
static int tab=0,hovered=0,pressedKey=0,dialog=0,custom=0,oldColor,oldAuto;
static HWND pop=nullptr;
static int X,Y,bw,bh;
static POINT moveAnchor;static bool moving=false;
static float factor=1,height=PH;
static HDC dc=nullptr;
static HBITMAP bmp=nullptr;
static HGDIOBJ oldBmp=nullptr;
static void *pixels=nullptr;
static ID2D1Factory* factory=nullptr;
static IDWriteFactory* textFactory=nullptr;
static ID2D1DCRenderTarget* rt=nullptr;
static ID2D1SolidColorBrush* brush=nullptr;
static ID2D1Bitmap* backdrop=nullptr;
static bool tracking=false,unlockHere=false,changed=false;
static int customPalette[]={0xffffff,0x12151c,0xaff4e3,0x99ceff,0xc6b3ff,0xffb2cf,0xffdc98};
static int tints[]={0x202539,0x101016,0xf8f8fa,0x14433f,0x1c497b,0x59396c,0x862747,0x7a4c2b};
void freeResources(){
 drop(backdrop);backdrop=nullptr;drop(brush);brush=nullptr;drop(rt);rt=nullptr;
 drop(textFactory);textFactory=nullptr;drop(factory);factory=nullptr;
 if(dc){SelectObject(dc,oldBmp);DeleteDC(dc);dc=nullptr;}
 if(bmp){DeleteObject(bmp);bmp=nullptr;}pixels=nullptr;
}
bool init(){
 bw=int(PW*factor+.5f);bh=int(height*factor+.5f);
 BITMAPINFO info={};auto& h=info.bmiHeader;
 h.biSize=sizeof(h);h.biWidth=bw;h.biHeight=-bh;h.biPlanes=1;h.biBitCount=32;
 dc=CreateCompatibleDC(NULL);bmp=CreateDIBSection(dc,&info,DIB_RGB_COLORS,&pixels,NULL,0);
 if(!bmp||!dc)return false;
 oldBmp=SelectObject(dc,bmp);
 if(FAILED(D2D1CreateFactory(D2D1_FACTORY_TYPE_SINGLE_THREADED,&factory)))return false;
 if(FAILED(DWriteCreateFactory(DWRITE_FACTORY_TYPE_SHARED,__uuidof(IDWriteFactory),(IUnknown**)&textFactory)))return false;
 auto prop=RenderTargetProperties(D2D1_RENDER_TARGET_TYPE_SOFTWARE,
   PixelFormat(DXGI_FORMAT_B8G8R8A8_UNORM,D2D1_ALPHA_MODE_PREMULTIPLIED),96,96);
 if(FAILED(factory->CreateDCRenderTarget(&prop,&rt)))return false;
 RECT rect={0,0,bw,bh};
 if(FAILED(rt->BindDC(dc,&rect))||FAILED(rt->CreateSolidColorBrush(ColorF(White),&brush)))return false;
 rt->SetTextAntialiasMode(D2D1_TEXT_ANTIALIAS_MODE_GRAYSCALE);
 // One tiny sample at open. It stays behind a dark tint for contrast.
 HDC screenDC=GetDC(NULL);HDC small=CreateCompatibleDC(screenDC);
 h.biWidth=12;h.biHeight=-18;void *data=nullptr;
 HBITMAP preview=CreateDIBSection(small,&info,DIB_RGB_COLORS,&data,0,0);
 if(preview){
  auto old=SelectObject(small,preview);SetStretchBltMode(small,HALFTONE);SetBrushOrgEx(small,0,0,0);
  if(StretchBlt(small,0,0,12,18,screenDC,X,Y,bw,bh,SRCCOPY)){
   GdiFlush();
   auto bp=BitmapProperties(PixelFormat(DXGI_FORMAT_B8G8R8A8_UNORM,D2D1_ALPHA_MODE_IGNORE));
   rt->CreateBitmap(SizeU(12,18),data,48,bp,&backdrop);
  }
  SelectObject(small,old);DeleteObject(preview);
 }
 DeleteDC(small);ReleaseDC(NULL,screenDC);return true;
}
ID2D1Brush* color(int c,float a=1){brush->SetColor(ColorF((UINT32)c,a));return brush;}
void rect(float x,float y,float w,float h,float r,int c=White,float a=.075f,float stroke=0){
 auto rr=RoundedRect(RectF(x,y,x+w,y+h),r,r);
 if(stroke)rt->DrawRoundedRectangle(rr,color(c,a),stroke);else rt->FillRoundedRectangle(rr,color(c,a));
}
void circle(float x,float y,float r,int c,float a=1,float stroke=0){
 auto e=Ellipse(Point2F(x,y),r,r);
 if(stroke)rt->DrawEllipse(e,color(c,a),stroke);else rt->FillEllipse(e,color(c,a));
}
void line(float x,float y,float x2,float y2,int c=White,float a=.13f,float w=1){
 rt->DrawLine(Point2F(x,y),Point2F(x2,y2),color(c,a),w);
}
void text(const wchar_t* label,float x,float y,float w,float size=14,int weight=500,int c=White,float a=.95f,int align=0,const wchar_t* family=L"Microsoft YaHei UI"){
 if(!wcscmp(family,L"Microsoft YaHei UI")){
  switch(UiLang::current){
  case UiLang::Hant:family=L"Microsoft JhengHei UI";break;
  case UiLang::Japanese:family=L"Yu Gothic UI";break;
  case UiLang::Korean:family=L"Malgun Gothic";break;
  case UiLang::Hans:break;
  default:family=L"Segoe UI";
  }
 }
 IDWriteTextFormat* fmt=nullptr;
 if(FAILED(textFactory->CreateTextFormat(family,nullptr,(DWRITE_FONT_WEIGHT)weight,DWRITE_FONT_STYLE_NORMAL,
       DWRITE_FONT_STRETCH_NORMAL,size,UiLang::locales[UiLang::current],&fmt)))return;
 // Measure in logical units so hover, selection and DPI never change hit boxes.
 IDWriteTextLayout* measured=nullptr;
 if(*label&&SUCCEEDED(textFactory->CreateTextLayout(label,(UINT32)wcslen(label),fmt,4096,48,&measured))){
  DWRITE_TEXT_METRICS m={};measured->GetMetrics(&m);measured->Release();
  if(m.width>w-4&&size>11){
   float fitted=fmaxf(11,size*(w-4)/m.width);
   IDWriteTextFormat* small=nullptr;
   if(SUCCEEDED(textFactory->CreateTextFormat(family,nullptr,(DWRITE_FONT_WEIGHT)weight,DWRITE_FONT_STYLE_NORMAL,
       DWRITE_FONT_STRETCH_NORMAL,fitted,UiLang::locales[UiLang::current],&small))){
    fmt->Release();fmt=small;
   }
  }
#ifdef VG_UI_CHECK
  if(m.width*fmt->GetFontSize()/size>w-.5f){
   char msg[512]={};WideCharToMultiByte(CP_UTF8,0,label,-1,msg,512,NULL,NULL);
   fprintf(stderr,"Overflow %d %.1f/%.1f %s\n",UiLang::current,m.width*fmt->GetFontSize()/size,w,msg);
   ++overflowCount;
  }
#endif
 }
 fmt->SetTextAlignment(align==1?DWRITE_TEXT_ALIGNMENT_CENTER:align==2?DWRITE_TEXT_ALIGNMENT_TRAILING:DWRITE_TEXT_ALIGNMENT_LEADING);
 fmt->SetParagraphAlignment(DWRITE_PARAGRAPH_ALIGNMENT_CENTER);fmt->SetWordWrapping(DWRITE_WORD_WRAPPING_NO_WRAP);
 DWRITE_TRIMMING trim={DWRITE_TRIMMING_GRANULARITY_CHARACTER};IDWriteInlineObject* ell=nullptr;
 if(SUCCEEDED(textFactory->CreateEllipsisTrimmingSign(fmt,&ell))){fmt->SetTrimming(&trim,ell);ell->Release();}
 rt->DrawText(label,(UINT32)wcslen(label),fmt,RectF(x,y-17,x+w,y+17),color(c,a),D2D1_DRAW_TEXT_OPTIONS_CLIP);
 fmt->Release();
}
void mark(const wchar_t* label,float x,float y,int c=White,float size=15){
 text(label,x-14,y,28,size,400,c,.95f,1,L"Segoe MDL2 Assets");
}
bool target(int key,float x,float y,float w,float h,bool slide=false){
 targets[count++]={key,x,y,w,h,slide};return hovered==key||pressedKey==key;
}
Hit find(float x,float y){
 for(int j=count-1;j>=0;j--){Hit b=targets[j];if(x>=b.x&&y>=b.y&&x<b.x+b.w&&y<b.y+b.h)return b;}
 return {};
}
void pillButton(int key,const wchar_t* name,float x,float y,float w,int c=White,bool solid=false){
 bool hi=target(key,x,y-17,w,34);
 rect(x,y-16,w,32,16,solid?Blue:White,solid?(hi?1:.90f):hi?.17f:.085f);
 rect(x+.5f,y-15.5f,w-1,31,15.5f,White,hi?.19f:.09f,1);
 text(name,x,y,w,13,600,c,.98f,1);
}
void choice(float y,int first,int value,const wchar_t** names,int n,float x=119,float w=224){
 rect(x,y-16,w,32,16,0,.25f);
 float cw=(w-4)/n;
 for(int j=0;j<n;j++){
  float l=x+2+j*cw;
  bool hi=target(first+j,l,y-17,cw,34);
  if(j==value||hi){
   rect(l,y-14,cw,28,14,White,j==value?.225f:.09f);
   if(j==value)rect(l+.5f,y-13.5f,cw-1,27,13.5f,White,.17f,1);
  }
  text(names[j],l,y,cw,13,j==value?650:400,White,j==value?1:.8f,1);
 }
}
void sw(int id,const wchar_t* label,float y,bool on,float left=25){
 bool hi=target(id,left,y-20,351-left,40);
 if(hi)rect(left-1,y-19,353-left,38,13,White,.055f);
 text(label,34,y,252);
 rect(302,y-12,42,24,12,on?0x38be79:White,on?.98f:.23f);
 circle(on?332:314,y+1,10,0,.22f);circle(on?332:314,y,9.8f,White);
}
void slider(int id,const wchar_t* label,float y,int val,int lo=0,int hi=100,int c=Accent,bool percent=true){
 float x=126,w=156;
 bool hot=target(id,x-10,y-17,w+20,34,true);
 text(label,34,y,88,13);
 float p=sat(float(val-lo)/(hi-lo));
 rect(x,y-2.5f,w,5,2.5f,White,.17f);
 if(p>0)rect(x,y-2.5f,fmaxf(5,w*p),5,2.5f,c,.97f);
 circle(x+w*p,y+1,hot?9:7.5f,0,.32f);circle(x+w*p,y,hot?8.6f:7,White);
 wchar_t v[30];swprintf(v,30,percent?L"%d%%":L"%d",val);text(v,288,y,54,13,500,White,.82f,2);
}
void palette(float y,bool fg){
 text(fg?UiLang::tr(L"歌词颜色"):UiLang::tr(L"背景颜色"),34,y,76,13);
 int c=fg?look.ink:look.tint,first=fg?Ink:Tint;
 bool any=false;
 for(int j=0;j<8;j++){
  int item=fg?(j?customPalette[j-1]:0):tints[j];
  float x=120+j*26.5f;
  bool sel=fg?(j?(!look.autoColor&&c==item):look.autoColor):c==item;any|=sel;
  bool hi=target(first+j,x-13,y-16,26,32);
  circle(x,y,9.2f,item,fg&&!j?.27f:1);
  circle(x,y,9.2f,White,.29f,1);
  if(fg&&!j)text(L"A",x-8,y,16,12,650,White,1,1);
  if(sel||hi)circle(x,y,11.6f,White,sel?.99f:.5f,1.45f);
 }
 bool hi=target(fg?InkWheel:TintWheel,320,y-16,28,32);
 if(!any){circle(333,y,10,c);circle(333,y,11.6f,White,1,1.4f);}
 else for(int i=0;i<12;i++){
  static const int hues[]={0xfc847a,0xf1a655,0xffdf66,0xc8ed6f,0x5ddd8e,0x53dbd6,0x57bcf2,0x4e8bff,0x9376ff,0xc882f3,0xff77bb,0xff7590};
  circle(333+7.6f*cosf(.5236f*i),y+7.6f*sinf(.5236f*i),hi?3.9f:3.1f,hues[i]);
 }
}
void shell(){
 for(int k=11;k>0;k--)rect(12-k,16-k,PW-24+2*k,height-26+2*k,26+k,0,.019f);
 auto frame=RoundedRect(RectF(12,10,PW-12,height-14),26,26);
 rect(12,10,PW-24,height-24,26,0x141725,.97f);
 if(backdrop){
  ID2D1RoundedRectangleGeometry* mask=nullptr;ID2D1Layer* layer=nullptr;
  if(SUCCEEDED(factory->CreateRoundedRectangleGeometry(frame,&mask))&&SUCCEEDED(rt->CreateLayer(&layer))){
   rt->PushLayer(LayerParameters(InfiniteRect(),mask),layer);
   rt->DrawBitmap(backdrop,frame.rect,.255f);
   rt->PopLayer();
  }
  drop(layer);drop(mask);
 }
 D2D1_GRADIENT_STOP stops[]={{0,ColorF(0xb0cfff,.175f)},{.42f,ColorF(0x7987c9,.04f)},{1,ColorF(0x131629,.42f)}};
 ID2D1GradientStopCollection* sc=nullptr;ID2D1LinearGradientBrush* fill=nullptr;
 if(SUCCEEDED(rt->CreateGradientStopCollection(stops,3,&sc))&&
    SUCCEEDED(rt->CreateLinearGradientBrush(LinearGradientBrushProperties(Point2F(24,8),Point2F(PW-30,height)),sc,&fill)))
  rt->FillRoundedRectangle(frame,fill);
 drop(fill);drop(sc);
 rect(12.7f,10.7f,PW-25.4f,height-25.4f,25.3f,White,.26f,1.05f);
 rect(14.1f,12.1f,PW-28.2f,height-28.2f,24.f,White,.075f,1);
}
void dismissIcon(){
 bool hi=target(Close,311,27,40,38);
 circle(331,46,14,White,hi?.2f:.09f);mark(L"\xE711",331,46,White,11);
}
void heading(){
 float heights[]={11,23,16,28,12};
 for(int j=0;j<5;j++)rect(33+5*j,46-heights[j]/2,3.25f,heights[j],1.6f,0xb4dfff,.99f);
 text(UiLang::tr(L"词漾  VerseGlide"),64,storageOK?45:38,132,15,700,White,.97f,0,L"Microsoft YaHei UI");
 if(!storageOK)text(UiLang::tr(L"未保存"),66,57,63,12,500,Red);
 if(fixedLock&&unlockHere){dismissIcon();return;}
 bool hi=target(Lock,199,26,109,40);
 rect(199,30,109,32,16,0xc1e0ff,hi?.25f:.135f);
 mark(fixedLock?L"\xE785":L"\xE72E",219,46,0xc4e5ff,14);
 text(fixedLock?UiLang::tr(L"解除锁定"):UiLang::tr(L"锁定歌词"),232,46,70,13,600,0xc4e5ff,1,1);dismissIcon();
}
void layoutPage(){
 sw(Show,UiLang::tr(L"显示歌词"),141,lyricsOn);
 bool hi=target(ChooseLanguage,25,164,265,40);
 text(UiLang::tr(L"译文语言"),34,184,110);
 rect(167,169,117,30,15,White,hi?.19f:.095f);
 text(languages[targetLanguage],171,184,89,13,600,Accent,1,1);
 mark(L"\xE70D",265,185,Accent,10);
 sw(Lang,L"",184,bilingual,294);sw(Motion,UiLang::tr(L"歌词动效"),227,look.motion);
 line(34,252,342,252);
 const wchar_t* alignment[]={UiLang::tr(L"自动"),UiLang::tr(L"靠左"),UiLang::tr(L"居中"),UiLang::tr(L"靠右")};
 const wchar_t* widths[]={UiLang::tr(L"紧凑"),UiLang::tr(L"标准"),UiLang::tr(L"宽松")};
 text(UiLang::tr(L"对齐方式"),34,281,82);choice(281,Align,look.align,alignment,4);
 text(UiLang::tr(L"每行宽度"),34,326,82);choice(326,Width,2-look.width,widths,3);
 slider(Size,UiLang::tr(L"整体大小"),371,int(unit/defaultUnit()*100+.5f),int(1800/defaultUnit()+.5f),int(16400/defaultUnit()+.5f));
 pillButton(NormalSize,UiLang::tr(L"恢复默认大小"),33,419,150);
 pillButton(CenterWindow,UiLang::tr(L"移回主屏"),193,419,150);
 slider(Spacing,UiLang::tr(L"歌词行距"),458,lineSpace,80,145);
}
void stylePage(){
 const wchar_t* faces[]={UiLang::tr(L"经典"),UiLang::tr(L"轻盈"),UiLang::tr(L"宋体"),UiLang::tr(L"粗黑")};
 const wchar_t* backs[]={UiLang::tr(L"透明"),UiLang::tr(L"玻璃"),UiLang::tr(L"纯色")};
 text(UiLang::tr(L"字体"),34,143,73);choice(143,Font,look.face,faces,4,108,235);
 palette(186,true);slider(Strength,UiLang::tr(L"歌词不透明度"),226,look.strength,25);
 slider(Blur,UiLang::tr(L"上下句虚化"),265,look.blur);
 line(34,289,342,289);
 text(UiLang::tr(L"背景"),34,317,73);choice(317,Back,look.surface,backs,3,108,235);
 if(look.surface){
  palette(357,false);slider(Alpha,UiLang::tr(L"背景不透明度"),396,look.alpha);
  if(look.surface==1)slider(Frost,UiLang::tr(L"磨砂强度"),434,look.frost);
 }else{
  text(UiLang::tr(L"仅显示歌词，不添加背景"),33,374,310,13,400,White,.6f,1);
  text(UiLang::tr(L"颜色 A 随屏幕明暗切换"),33,400,310,12,400,White,.56f,1);
 }
 if(target(BackDefault,110,454,156,30))rect(110,454,156,30,15);
 text(UiLang::tr(L"恢复默认背景"),110,469,156,13,550,Accent,1,1);
}
void playerPage(){
 text(UiLang::tr(L"当前播放器"),34,142,105,14,600);
 text(playerID[0]?UiLang::tr(playerLabel):UiLang::tr(L"等待播放"),137,142,205,14,600,Accent,1,2);
 const wchar_t* modes[]={UiLang::tr(L"自动"),UiLang::tr(L"仅苹果"),UiLang::tr(L"跟随系统"),UiLang::tr(L"固定当前")};
 choice(181,Mode,playerMode(),modes,4,33,310);
 const wchar_t* tips[]={UiLang::tr(L"优先正在播放的音乐，同时播放时苹果优先"),UiLang::tr(L"仅连接 Apple Music"),UiLang::tr(L"优先正在播放的系统媒体会话"),UiLang::tr(L"仅连接选定的播放器，切歌时继续跟随")};
 text(tips[playerMode()],34,211,308,12,400,White,.63f);
 line(34,228,342,228);
 bool on=!offline();
 sw(Local,UiLang::tr(L"仅用本机缓存"),249,!on);
 sw(AppleLyrics,UiLang::tr(L"自动加载 Apple Music 原词"),289,on&&appleEnabled());
 sw(Amll,UiLang::tr(L"AMLL 逐字歌词"),329,on&&GetFileAttributesW(amllPath)==INVALID_FILE_ATTRIBUTES);
 sw(Netease,UiLang::tr(L"网易云音乐补充歌词"),369,on&&GetFileAttributesW(ncmPath)==INVALID_FILE_ATTRIBUTES);
 sw(Backup,UiLang::tr(L"LRCLIB 同步歌词"),409,on&&!backupDisabled());
 pillButton(Folder,UiLang::tr(L"打开本地歌词文件夹"),33,447,310);
 text(UiLang::tr(L"按「歌手 - 歌名」命名，支持 TTML、YRC、LRC"),26,475,324,12,400,White,.62f,1);
}
void morePage(){
 wchar_t s[640];
 text(UiLang::tr(L"歌词时间"),34,143,118);
 swprintf(s,640,L"%+d ms",offsetMs);text(s,156,143,186,14,650,Accent,1,2);
 pillButton(Earlier,UiLang::tr(L"提前 0.1 秒"),33,181,105);pillButton(Zero,UiLang::tr(L"归零"),145,181,86);pillButton(Later,UiLang::tr(L"延后 0.1 秒"),238,181,105);
 line(34,212,342,212);
 text(UiLang::tr(L"当前歌词"),34,237,308,14,650,Accent);
 DWORD queries=0;unsigned long long bytes=0;
 if(linkData){memcpy(&queries,linkData+72,4);memcpy(&bytes,linkData+76,8);}
 swprintf(s,640,UiLang::tr(L"本次联网查询 %lu 次    ·    响应正文 %.1f KiB"),queries,bytes/1024.);
 text(s,34,361,309,12,400,White,.65f);
 line(34,336,342,336);
 wcscpy(s,statusText);wchar_t* split=wcsstr(s,L" | ");if(split)*split=0;
 wchar_t* checking=wcsstr(s,L"核对本机歌词 · ");
 if(checking&&!split){split=wcsstr(s,L" · ");*split=0;}
 wchar_t* id=wcsstr(s,L" · ID ");if(id)*id=0;
 text(split?split+3:UiLang::tr(L"歌词来源"),34,266,308,14,600);
 text(UiLang::status(s),34,292,308,12,400,White,.68f);
 if(id)text(id+3,34,314,308,12,400,White,.63f);
 if(!fixedLock)pillButton(Quick,locked?UiLang::tr(L"关闭临时穿透"):UiLang::tr(L"临时穿透   Ctrl + Alt + L"),33,409,310);
 pillButton(Restore,UiLang::tr(L"恢复全部默认设置"),33,455,310,Red);
}
void draw(){
 if(!rt)return;count=0;rt->BeginDraw();rt->SetTransform(Matrix3x2F::Scale(factor,factor));
 rt->Clear(ColorF(0,0.f));shell();heading();
 if(fixedLock&&unlockHere){
  pillButton(Lock,UiLang::tr(L"解除锁定"),32,96,312,White,true);
 }else if(dialog==ChooseUI){
  text(UiLang::tr(L"界面语言"),34,107,308,19,700);
  text(UiLang::tr(L"不影响歌词原文或译文语言"),34,139,308,12,400,White,.72f);
  for(int i=0;i<UiLang::Count;i++){
   const wchar_t* name=i?UiLang::names[i]:UiLang::tr(L"跟随 Windows");
   pillButton(UIChoice+i,name,32+160*(i%2),205+58*(i/2),152,White,UiLang::pref==i);
  }
  if(!UiLang::pref)text(UiLang::names[UiLang::current],32,434,312,14,600,Accent,1,1);
  pillButton(Cancel,UiLang::tr(L"返回"),32,496,312);
 }else if(dialog==ChooseLanguage){
  text(UiLang::tr(L"译文目标语言"),34,101,308,19,700);
  text(UiLang::tr(L"原词保留原字形，简繁中文不重复显示"),34,131,308,12,400,White,.72f);
  for(int i=0;i<languageCount;i++){
   float x=32+160*(i%2),y=178+44*(i/2);
   bool sel=i==targetLanguage,hi=target(Language+i,x,y-19,152,38);
   rect(x,y-18,152,36,14,sel?Blue:White,sel?.86f:hi?.18f:.075f);
   text(languages[i],x+14,y,108,14,sel?650:500);
   if(sel)mark(L"\xE73E",x+131,y,White,13);
  }
  text(UiLang::tr(L"只用已有译文，缺译的行保留原词"),30,447,316,12,400,White,.66f,1);
  pillButton(Cancel,UiLang::tr(L"返回"),32,496,312);
 }else if(dialog){
  circle(188,164,34,Red,.12f);mark(L"\xE7BA",188,164,Red,31);
  text(UiLang::tr(L"恢复全部默认设置？"),30,240,316,19,700,White,1,1);
  text(UiLang::tr(L"将重置布局、语言、外观和同步偏移，"),25,288,326,14,400,White,.79f,1);
  text(UiLang::tr(L"联网总开关不变，各歌词源恢复默认。"),25,314,326,14,400,White,.79f,1);
  pillButton(Cancel,UiLang::tr(L"取消"),33,405,150);pillButton(Confirm,UiLang::tr(L"确认恢复"),193,405,150,Red);
 }else if(custom){
  int c=custom==InkWheel?look.ink:look.tint;
  text(custom==InkWheel?UiLang::tr(L"歌词颜色"):UiLang::tr(L"背景颜色"),34,106,308,18,600);
  rect(34,139,308,82,20,c,1);rect(34,139,308,82,20,White,.21f,1);
  wchar_t s[32];swprintf(s,32,L"#%06X",c);text(s,34,246,308,15,500,White,.87f,1);
  slider(R,UiLang::tr(L"红色"),297,c>>16,0,255,0xff999e,false);
  slider(G,UiLang::tr(L"绿色"),343,(c>>8)&255,0,255,0x83efac,false);
  slider(B,UiLang::tr(L"蓝色"),389,c&255,0,255,0x8dcfff,false);
  pillButton(Revert,UiLang::tr(L"取消"),33,472,150);pillButton(Done,UiLang::tr(L"完成"),193,472,150,White,true);
 }else{
  const wchar_t* tabs[]={UiLang::tr(L"歌词"),UiLang::tr(L"外观"),UiLang::tr(L"播放源"),UiLang::tr(L"更多")};
  choice(94,Tab,tab,tabs,4,30,316);
  if(tab==0)layoutPage();else if(tab==1)stylePage();else if(tab==2)playerPage();else morePage();
  line(34,489,342,489);
  pillButton(ChooseUI,UiLang::tr(L"界面语言 · Language"),30,514,139);
  bool restartHover=target(Restart,174,495,92,39);
  if(restartHover)rect(174,498,92,32,16,White,.10f);
  mark(L"\xE72C",188,514,restartHover?Accent:White,13);
  text(UiLang::tr(L"重启"),199,514,65,13,550,restartHover?Accent:White,restartHover?1:.87f,1);
  bool over=target(Exit,270,495,80,39);
  if(over)rect(270,498,80,32,16,Red,.10f);
  mark(L"\xE7E8",282,514,over?Red:White,13);
  text(UiLang::tr(L"退出软件"),292,514,58,13,500,over?Red:White,over?1:.78f,1);
 }
 rt->EndDraw();
 if(pop){
  POINT dest={X,Y},zero={};SIZE size={bw,bh};BLENDFUNCTION blend={AC_SRC_OVER,0,255,AC_SRC_ALPHA};
  UpdateLayeredWindow(pop,NULL,&dest,&size,dc,&zero,0,&blend,ULW_ALPHA);
 }
}
void restoreColor(){
 if(custom==InkWheel){look.ink=oldColor;look.autoColor=oldAuto;}
 if(custom==TintWheel)look.tint=oldColor;
 custom=0;geometry++;
}
void dismiss(){
 if(!pop)return;
 if(custom)restoreColor();
 if(changed){savePrefs();changed=false;}
 HWND old=pop;pop=nullptr;settingsOpen=false;InterlockedExchange(&canUnlock,fixedLock&&!emptyRegion);geometry++;pressedKey=hovered=0;
 DestroyWindow(old);freeResources();
}
void slide(Hit b,float x){
 float p=sat((x-b.x-10)/(b.w-20));
 auto amount=[&](int lo,int hi){return lo+int((hi-lo)*p+.5f);};
 switch(b.code){
 case Strength:look.strength=amount(25,100);break;
 case Blur:look.blur=amount(0,100);break;
 case Alpha:look.alpha=amount(0,100);break;
 case Frost:look.frost=amount(0,100);break;
 case Spacing:lineSpace=amount(80,145);resize(unit,false);break;
 case Size:resize(18+p*146,false);break;
 case R:case G:case B:{
  int shift=(B-b.code)*8;
  int& c=custom==InkWheel?look.ink:look.tint;
  c=(c&~(255<<shift))|(amount(0,255)<<shift);if(custom==InkWheel)look.autoColor=0;break;
 }
 }
 changed=true;geometry++;draw();
}
bool changeUI(int value){
 if(!UiLang::save(value)){storageOK=false;return false;}
 if(win)SetWindowTextW(win,UiLang::tr(L"词漾 · VerseGlide"));
 if(pop)SetWindowTextW(pop,UiLang::tr(L"词漾 · VerseGlide · 设置"));
 if(tray.hWnd){
  wcscpy(tray.szTip,UiLang::tr(L"词漾 · VerseGlide · 右键打开设置与解锁"));
  Shell_NotifyIconW(NIM_MODIFY,&tray);
 }
 return true;
}
void action(int k){
 if(k==Close){dismiss();return;}
 if(k==Restart){
  if(!run)return;
  dismiss();
  if(launchReplacement())run=false;
  else MessageBoxW(win,UiLang::tr(L"重启失败，当前程序仍在运行。"),L"VerseGlide",MB_ICONWARNING);
  return;
 }
 if(k==Exit){run=false;dismiss();return;}
 if(k==CenterWindow){lyricsOn=true;home();savePrefs();dismiss();return;}
 if(k==Lock){
  lyricsOn=true;
  if(custom)restoreColor();
  setLock(!fixedLock,!fixedLock);savePrefs();dismiss();return;
 }
 if(k==Quick){toggle();dismiss();return;}
 if(k>=Tab&&k<Tab+4){tab=k-Tab;hovered=0;draw();return;}
 if(k>=UIChoice&&k<UIChoice+UiLang::Count){
  if(changeUI(k-UIChoice))dialog=0;
  hovered=0;draw();return;
 }
 if(k==ChooseUI||k==ChooseLanguage){dialog=k;hovered=0;draw();return;}
 if(k>=Language&&k<Language+languageCount){
  targetLanguage=k-Language;dialog=0;hovered=0;sendStyle();geometry++;savePrefs();draw();return;
 }
 if(k==Restore||k==Cancel){dialog=k==Restore;draw();return;}
 if(k==InkWheel||k==TintWheel){custom=k;oldAuto=look.autoColor;oldColor=k==InkWheel?look.ink:look.tint;draw();return;}
 if(k==Confirm){
  look=Appearance{};lineSpace=100;targetLanguage=0;bilingual=lyricsOn=true;offsetMs=0;setLock(false,false);
  bool netOK=setFlag(lrPath,false)&&setFlag(ncmPath,false)&&setFlag(amllPath,false)&&setFlag(applePath,false)&&setMode(0);netOK=changeUI(0)&&netOK;if(linkData)linkData[108]++;defaults();sendStyle();tab=0;dialog=0;
  if(!netOK){savePrefs();storageOK=false;draw();return;}
 }else if(k==Revert)restoreColor();
 else if(k==Done){if(custom==InkWheel)look.autoColor=0;custom=0;}
 else if(k==Folder){
  CreateDirectoryW(lyricPath,NULL);
  storageOK=(INT_PTR)ShellExecuteW(pop,L"open",lyricPath,NULL,NULL,SW_SHOWNORMAL)>32;
  if(storageOK)dismiss();else draw();return;
 }
 else if(k>=Mode&&k<Mode+4){
  if(k==Mode+3&&!playerID[0])return;
  storageOK=setMode(k-Mode);if(storageOK&&linkData)linkData[108]++;draw();return;
 }
 else if(k==AppleLyrics){
  if(offline())return;
  storageOK=chooseApple(false);
  if(storageOK&&linkData)linkData[108]++;
  draw();return;
 }
 else if(k==Local||k==Backup||k==Netease||k==Amll){
  if(k!=Local&&offline())return;
  const wchar_t* path=k==Local?offlinePath:k==Backup?lrPath:k==Netease?ncmPath:amllPath;
  storageOK=setFlag(path,GetFileAttributesW(path)==INVALID_FILE_ATTRIBUTES);
  if(storageOK&&linkData)linkData[108]++;
  draw();return;
 }
 else if(k==Earlier)offsetMs=(int)fmin(5000,offsetMs+100);
 else if(k==Later)offsetMs=(int)fmax(-5000,offsetMs-100);
 else if(k==Zero)offsetMs=0;
 else if(k==NormalSize){lineSpace=100;look.width=1;resize(defaultUnit(),false);sendStyle();}
 else if(k==Show)lyricsOn=!lyricsOn;
 else if(k==Lang){bilingual=!bilingual;resize(unit,false);sendStyle();}
 else if(k==Motion)look.motion=!look.motion;
 else if(k>=Align&&k<Align+4)look.align=k-Align;
 else if(k>=Width&&k<Width+3){look.width=2-(k-Width);resize(unit,false);sendStyle();}
 else if(k>=Font&&k<Font+4){look.face=k-Font;sendStyle();}
 else if(k>=Back&&k<Back+3)look.surface=k-Back;
 else if(k>=Ink&&k<Ink+8){look.autoColor=k==Ink;if(k!=Ink)look.ink=customPalette[k-Ink-1];}
 else if(k>=Tint&&k<Tint+8)look.tint=tints[k-Tint];
 else if(k==BackDefault){
  Appearance a;look.surface=a.surface;look.tint=a.tint;look.alpha=a.alpha;look.frost=a.frost;
 }
 geometry++;savePrefs();draw();
}
LRESULT CALLBACK proc(HWND h,UINT m,WPARAM w,LPARAM l){
 if(!pop||h!=pop)return DefWindowProc(h,m,w,l);
 float x=GET_X_LPARAM(l)/factor,y=GET_Y_LPARAM(l)/factor;
 switch(m){
 case WM_ERASEBKGND:return 1;
 case WM_ACTIVATE:if(LOWORD(w)==WA_INACTIVE)PostMessage(h,WM_CLOSE,0,0);return 0;
 case WM_CLOSE:dismiss();return 0;
 case WM_KEYDOWN:
  if(w==VK_ESCAPE){
   if(dialog)action(Cancel);else if(custom)action(Revert);else dismiss();
  }
  return 0;
 case WM_LBUTTONDOWN:{
  Hit b=find(x,y);
  if(!b.code){
   if(y>12&&y<70){moving=true;moveAnchor={GET_X_LPARAM(l),GET_Y_LPARAM(l)};SetCapture(h);}
   return 0;
  }
  SetCapture(h);pressedKey=b.code;if(b.slider)slide(b,x);else draw();return 0;
 }
 case WM_MOUSEMOVE:{
  if(moving){
   POINT pt;GetCursorPos(&pt);auto a=areaAt(pt);
   X=int(fmax(a.left,fmin(pt.x-moveAnchor.x,a.right-bw)));
   Y=int(fmax(a.top,fmin(pt.y-moveAnchor.y,a.bottom-bh)));
   SetWindowPos(pop,HWND_TOPMOST,X,Y,0,0,SWP_NOACTIVATE|SWP_NOSIZE);
   return 0;
  }
  if(!tracking){TRACKMOUSEEVENT t={sizeof(t),TME_LEAVE,h,0};TrackMouseEvent(&t);tracking=true;}
  if(pressedKey){
   for(int i=0;i<count;i++)if(targets[i].code==pressedKey&&targets[i].slider){slide(targets[i],x);return 0;}
  }
  int code=find(x,y).code;if(code!=hovered){hovered=code;draw();}
  SetCursor(LoadCursor(NULL,code?IDC_HAND:IDC_ARROW));return 0;
 }
 case WM_MOUSELEAVE:hovered=0;tracking=false;draw();return 0;
 case WM_LBUTTONUP:{
  int k=pressedKey;pressedKey=0;if(GetCapture()==h)ReleaseCapture();
  if(changed&&!custom){savePrefs();changed=false;}
  Hit b=find(x,y);
  if(k&&k==b.code&&!b.slider)action(k);else draw();return 0;
 }
 case WM_CAPTURECHANGED:moving=false;pressedKey=0;return 0;
 }
 return DefWindowProc(h,m,w,l);
}
void show(bool atLyrics){
 if(pop){dismiss();return;}
 POINT pt;GetCursorPos(&pt);RECT area=areaAt(pt);
 unlockHere=atLyrics;tracking=moving=false;hovered=pressedKey=custom=dialog=0;
 height=fixedLock&&atLyrics?143.f:PH;if(!atLyrics)tab=0;
 factor=fminf(GetDpiForWindow(win)/96.f,fminf((area.bottom-area.top)/height,(area.right-area.left)/PW));
 X=(int)fmax(area.left,fmin(area.right-PW*factor,pt.x-32*factor));
 Y=(int)fmax(area.top,fmin(area.bottom-height*factor,pt.y-26*factor));
 if(!init()){freeResources();MessageBox(win,UiLang::tr(L"设置面板初始化失败。"),L"VerseGlide",MB_ICONWARNING);return;}
 WNDCLASSW wc={};wc.hInstance=GetModuleHandle(NULL);wc.lpszClassName=L"VerseGlideSheet11";wc.lpfnWndProc=proc;
 wc.hCursor=LoadCursor(NULL,IDC_ARROW);RegisterClassW(&wc);
 DWORD style=WS_EX_LAYERED|WS_EX_TOPMOST;
#ifndef CX_INPUT_CHECK
 style|=WS_EX_TOOLWINDOW;
#endif
 pop=CreateWindowExW(style,wc.lpszClassName,UiLang::tr(L"词漾 · VerseGlide · 设置"),
       WS_POPUP,X,Y,bw,bh,NULL,NULL,wc.hInstance,NULL);
 if(!pop){freeResources();return;}
 settingsOpen=true;InterlockedExchange(&canUnlock,0);geometry++;opacity=0;leaveAt=0;region(false);
#ifndef CX_INPUT_CHECK
 SetWindowDisplayAffinity(pop,0x11);
#endif
 draw();ShowWindow(pop,SW_SHOW);SetForegroundWindow(pop);
}
}
void menu(bool atLyrics=false){Sheet::show(atLyrics);}
void closePanel(){Sheet::dismiss();}
