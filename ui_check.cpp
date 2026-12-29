#define VG_UI_CHECK
static int overflowCount=0;
#define main overlay_main
#include "live.cpp"
#undef main
#include <assert.h>

static int pages=0;
static void checkPage(){
 using namespace Sheet;
 draw();++pages;
 if(!dialog&&!custom&&!unlockHere){
  if(tab==2){
   assert(find(325,249).code==Local);
   assert(find(325,289).code==AppleLyrics);
   assert(find(325,329).code==Amll);
   assert(find(325,369).code==Netease);
   assert(find(325,409).code==Backup);
   assert(find(144,447).code==Folder);
  }
  assert(find(100,514).code==ChooseUI);
  assert(find(220,514).code==Restart);
  assert(find(310,514).code==Exit);
 }
 assert(count>0&&count<72);
 for(int j=0;j<count;j++){
  auto b=targets[j];
  assert(find(b.x+b.w/2,b.y+b.h/2).code==b.code);
 }
}
int main(int argc,char**){
 using namespace Sheet;
 CoInitializeEx(nullptr,COINIT_MULTITHREADED);
 wchar_t dir[MAX_PATH];
 assert(GetTempPathW(MAX_PATH,dir)&&GetTempFileNameW(dir,L"vgu",0,UiLang::path));
 UiLang::load();assert(!UiLang::pref);
 // Exercise the source switches in isolated files, without showing a prompt.
 assert(GetTempFileNameW(dir,L"vga",0,appleChoice));
 assert(GetTempFileNameW(dir,L"vgp",0,applePath));
 assert(GetTempFileNameW(dir,L"vgo",0,offlinePath));
 assert(!appleUndecided()&&appleEnabled()&&offline());
 action(AppleLyrics);assert(appleEnabled());
 action(Local);assert(!offline());
 action(AppleLyrics);assert(!appleEnabled());
 assert(chooseApple(true)&&!appleEnabled());
 action(AppleLyrics);assert(appleEnabled());
 action(Local);assert(offline()&&appleEnabled());
 DeleteFileW(appleChoice);DeleteFileW(applePath);DeleteFileW(offlinePath);
 const int ids[]={0,0x804,0x404,0x409,0x411,0x412,0x80a,0x416};
 assert(UiLang::detect(0xc04)==2&&UiLang::detect(0x1404)==2);
 assert(UiLang::detect(0x40c)==3&&UiLang::detect(0x816)==7);
 unit=defaultUnit();X=Y=-30000;
 float scales[]={1,1.25f,1.5f,2};
 for(float scale:scales){
  factor=scale;assert(init());drop(backdrop);backdrop=nullptr;
  for(int i=1;i<UiLang::Count;i++){
   assert(UiLang::detect(ids[i])==i);
   action(ChooseUI);assert(dialog==ChooseUI);
   action(UIChoice+i);assert(!dialog);
   UiLang::pref=0;UiLang::load();assert(UiLang::pref==i&&UiLang::current==i);
   for(tab=0;tab<4;tab++)checkPage();
   for(int j=0;j<languageCount;j++){tab=0;targetLanguage=j;checkPage();}
   targetLanguage=0;
   tab=1;look.surface=1;checkPage();look.surface=0;
   dialog=ChooseLanguage;checkPage();dialog=ChooseUI;checkPage();
   dialog=1;checkPage();dialog=0;custom=InkWheel;checkPage();custom=0;
   fixedLock=true;checkPage();fixedLock=false;tab=0;
   if(argc>1&&scale==1){
    tab=i%4;if(i==1)dialog=ChooseUI;
    draw();char fn[36];sprintf(fn,"vg-lang%d.raw",i);
    FILE* f=fopen(fn,"wb");assert(f);fwrite(pixels,4,bw*bh,f);fclose(f);
    tab=dialog=0;
   }
  }
  action(UIChoice);UiLang::load();
  assert(!UiLang::pref&&UiLang::current==UiLang::detect(GetUserDefaultUILanguage()));
  freeResources();
 }
 DeleteFileW(UiLang::path);
 printf("%d pages, %d overflows\n",pages,overflowCount);
 return overflowCount?1:0;
}
