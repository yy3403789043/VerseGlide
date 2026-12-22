#pragma once
#include <compressapi.h>
#include <bcrypt.h>
// An embedded, immutable manifest identifies the per-user runtime. On a warm
// start read only the installed files, without allocating a second copy.
namespace Bundle {
struct Entry { char name[64]; DWORD bytes; BYTE sha[32]; };
static_assert(sizeof(Entry)==100);
static bool verify(BYTE* ptr,const Entry& e) {
 BYTE result[32];
 return BCryptHash(BCRYPT_SHA256_ALG_HANDLE,nullptr,0,ptr,e.bytes,result,32)==0&&!memcmp(result,e.sha,32);
}
static bool matches(const WCHAR* path,const Entry& e){
 HANDLE f=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);
 if(f==INVALID_HANDLE_VALUE)return false;
 LARGE_INTEGER n={};
 HANDLE map=GetFileSizeEx(f,&n)&&n.QuadPart==e.bytes?CreateFileMappingW(f,nullptr,PAGE_READONLY,0,0,nullptr):nullptr;
 BYTE* v=map?(BYTE*)MapViewOfFile(map,FILE_MAP_READ,0,0,0):nullptr;
 bool ok=v&&verify(v,e);
 if(v)UnmapViewOfFile(v);
 if(map)CloseHandle(map);
 CloseHandle(f);return ok;
}
static bool install(const WCHAR* path,BYTE* data,const Entry& e){
 if(!verify(data,e))return false;
 WCHAR tmp[2048];swprintf(tmp,2048,L"%ls.part",path);
 HANDLE f=CreateFileW(tmp,GENERIC_WRITE,0,nullptr,CREATE_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
 if(f==INVALID_HANDLE_VALUE)return false;
 DWORD n=0;bool ok=WriteFile(f,data,e.bytes,&n,nullptr)&&n==e.bytes;
 CloseHandle(f);
 if(ok&&MoveFileExW(tmp,path,MOVEFILE_REPLACE_EXISTING))return true;
 DeleteFileW(tmp);return false;
}
static bool unpack(WCHAR* root){
 HRSRC id=FindResourceW(nullptr,MAKEINTRESOURCEW(102),RT_RCDATA);
 if(!id)return false;
 DWORD len=SizeofResource(nullptr,id);
 BYTE* blob=(BYTE*)LockResource(LoadResource(nullptr,id));if(!blob||len<24)return false;
 DWORD count=0,total=0;memcpy(&count,blob+16,4);memcpy(&total,blob+20,4);
 if(!count||count>256||total>64*1024*1024||len<=24+count*sizeof(Entry))return false;
 WCHAR tag[17]={};
 for(int i=0;i<16;i++){
  if(!isxdigit(blob[i]))return false;
  tag[i]=blob[i];
 }
 WCHAR base[2048];DWORD n=ExpandEnvironmentStringsW(L"%LOCALAPPDATA%\\VerseGlide",base,2048);
 if(!n||n>1800)return false;
 CreateDirectoryW(base,nullptr);
 swprintf(root,2048,L"%ls\\runtime-%ls",base,tag);
 CreateDirectoryW(root,nullptr);
 WCHAR path[2048];swprintf(path,2048,L"%ls\\PIL",root);CreateDirectoryW(path,nullptr);
 const Entry* entries=(const Entry*)(blob+24);
 BYTE* begin=blob+24+count*sizeof(Entry);
 BYTE* contents=nullptr;
 DWORD offset=0;
 for(DWORD i=0;i<count;i++){
  const auto& e=entries[i];
  if(e.name[63]||!e.name[0]||strstr(e.name,"..")||strpbrk(e.name,"\\:")||e.name[0]=='/'||e.bytes>total-offset)break;
  swprintf(path,2048,L"%ls\\%hs",root,e.name);
  if(!matches(path,e)){
   if(!contents){
    DECOMPRESSOR_HANDLE dec=nullptr;SIZE_T bytes=0;
    if(!CreateDecompressor(COMPRESS_ALGORITHM_LZMS,nullptr,&dec))break;
    contents=(BYTE*)VirtualAlloc(nullptr,total,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);
    bool ok=contents&&Decompress(dec,begin,len-(begin-blob),contents,total,&bytes)&&bytes==total;
    CloseDecompressor(dec);
    if(!ok)break;
   }
   if(!install(path,contents+offset,e))break;
  }
  offset+=e.bytes;
 }
 if(contents)VirtualFree(contents,0,MEM_RELEASE);
 return offset==total&&total>0;
}
}
static bool ensureRuntime(WCHAR* path){
 static WCHAR ready[2048]={};
 if(!ready[0]||failedStarts){
  WCHAR tmp[2048];if(!Bundle::unpack(tmp))return false;
  wcscpy(ready,tmp);
 }
 wcscpy(path,ready);return true;
}
