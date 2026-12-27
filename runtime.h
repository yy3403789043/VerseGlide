#pragma once
#include <compressapi.h>
#include <bcrypt.h>
// The layout identifies the runtime directory. A fixed-size SHA-256 table
// inside this executable identifies the required file contents. On a warm
// start read only the installed files, without allocating a second copy.
namespace Bundle {
struct Entry { char name[64]; DWORD bytes; BYTE sha[32]; };
static_assert(sizeof(Entry)==100);
static bool verify(BYTE* ptr,const Entry& e) {
 BYTE result[32];
 return BCryptHash(BCRYPT_SHA256_ALG_HANDLE,nullptr,0,ptr,e.bytes,result,32)==0&&!memcmp(result,e.sha,32);
}
static bool plainDirectory(const WCHAR* path){
 if(!CreateDirectoryW(path,nullptr)&&GetLastError()!=ERROR_ALREADY_EXISTS)return false;
 DWORD attr=GetFileAttributesW(path);
 return attr!=INVALID_FILE_ATTRIBUTES&&(attr&FILE_ATTRIBUTE_DIRECTORY)&&!(attr&FILE_ATTRIBUTE_REPARSE_POINT);
}
static bool matches(const WCHAR* path,const Entry& e){
 DWORD attr=GetFileAttributesW(path);
 if(attr==INVALID_FILE_ATTRIBUTES||(attr&(FILE_ATTRIBUTE_REPARSE_POINT|FILE_ATTRIBUTE_DIRECTORY)))return false;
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
 // Never truncate a pre-existing link or another launch's staging file.
 WCHAR tmp[2048];
 swprintf(tmp,2048,L"%ls.%lu.%llu.part",path,GetCurrentProcessId(),GetTickCount64());
 HANDLE f=CreateFileW(tmp,GENERIC_WRITE,0,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr);
 if(f==INVALID_HANDLE_VALUE)return false;
 DWORD n=0;bool ok=WriteFile(f,data,e.bytes,&n,nullptr)&&n==e.bytes;
 CloseHandle(f);
 if(ok)for(int i=0;i<6;i++){
  if(MoveFileExW(tmp,path,MOVEFILE_REPLACE_EXISTING))return true;
  DWORD err=GetLastError();
  if(err!=ERROR_SHARING_VIOLATION&&err!=ERROR_ACCESS_DENIED)break;
  if(i<5)Sleep(50u<<i);
 }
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
 if(!plainDirectory(base))return false;
 swprintf(root,2048,L"%ls\\runtime-%ls",base,tag);
 if(!plainDirectory(root))return false;
 WCHAR path[2048];swprintf(path,2048,L"%ls\\PIL",root);if(!plainDirectory(path))return false;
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
