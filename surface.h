#pragma once
// The sampler produces just 40x24 BGRA pixels. No full-resolution screen copy.
static DWORD colors[40*24]={};
static SRWLOCK pixelsLock=SRWLOCK_INIT;
static volatile LONG glassEnabled=0,sampleX=0,pixelSeq=0;
static LONG uploaded=0;
static ID3D11Texture2D* surfaceTex=nullptr;
static ID3D11Buffer* appearanceBuffer=nullptr;
static bool canSample=true;
struct ColorParams {float color[4],tint[4],extra[4];};
void rgb(float *to,int color){
 to[0]=((color>>16)&255)/255.f;to[1]=((color>>8)&255)/255.f;to[2]=(color&255)/255.f;
}
void drawSurface(bool active){
 bool glass=look.surface==1&&active&&look.alpha&&canSample;
 if(glassEnabled!=int(glass))InterlockedExchange(&glassEnabled,glass);
 if(glass&&!surfaceTex){
  D3D11_TEXTURE2D_DESC t={};t.Width=40;t.Height=24;t.ArraySize=t.MipLevels=1;
  t.Format=DXGI_FORMAT_B8G8R8A8_UNORM;t.SampleDesc.Count=1;t.BindFlags=D3D11_BIND_SHADER_RESOURCE;
  OK(dev->CreateTexture2D(&t,0,&surfaceTex));
  ID3D11ShaderResourceView* view;OK(dev->CreateShaderResourceView(surfaceTex,0,&view));
  ctx->PSSetShaderResources(3,1,&view);view->Release();
 }
 if(glass&&uploaded!=pixelSeq){
  AcquireSRWLockShared(&pixelsLock);
  ctx->UpdateSubresource(surfaceTex,0,0,colors,40*4,0);uploaded=pixelSeq;
  ReleaseSRWLockShared(&pixelsLock);
 }
 ColorParams next={};
 rgb(next.color,look.ink);rgb(next.tint,look.tint);
 next.color[3]=look.strength*.01f;next.tint[3]=look.alpha*.01f;
 next.extra[0]=look.autoColor;next.extra[1]=look.frost*.01f;
 next.extra[2]=glass&&uploaded?1:0;next.extra[3]=look.blur*.01f;
 static ColorParams last={};
 bool createdBuffer=!appearanceBuffer;
 if(createdBuffer){
  D3D11_BUFFER_DESC desc={};desc.ByteWidth=sizeof(next);desc.BindFlags=D3D11_BIND_CONSTANT_BUFFER;
  OK(dev->CreateBuffer(&desc,0,&appearanceBuffer));ctx->PSSetConstantBuffers(0,1,&appearanceBuffer);
 }
 if(createdBuffer||memcmp(&next,&last,sizeof(last))){ctx->UpdateSubresource(appearanceBuffer,0,0,&next,0,0);last=next;}
 if(active&&look.surface&&look.alpha)shape(0,lyricTop,W,lyricHeight,1,4);
}
void drawOutline(){
 if(manipulating()||edgeHover)
  shape(1.f,lyricTop+1.f,W-2.f,lyricHeight-2.f,manipulating()?.30f:.17f,5);
}
