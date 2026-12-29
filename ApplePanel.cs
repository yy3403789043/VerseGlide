// Ask the Windows client to populate its own lyrics view.
// No keystrokes, global hotkeys, pointer movement, screen coordinates or web API.
using System;
using System.Diagnostics;
using System.Text;
using System.Threading;
using System.Windows.Automation;
using System.Runtime.InteropServices;
class ApplePanel {
 const string Family="AppleInc.AppleMusicWin_nzyj5cx40ttqa";
 [DllImport("kernel32.dll",CharSet=CharSet.Unicode)]
 static extern int GetPackageFamilyName(IntPtr process,ref uint len,StringBuilder name);
 [DllImport("kernel32.dll")] static extern IntPtr OpenProcess(uint access,bool inherit,int pid);
 [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr handle);
 [DllImport("user32.dll")] static extern bool IsIconic(IntPtr hwnd);
 [DllImport("user32.dll")] static extern bool IsWindow(IntPtr hwnd);
 [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
 [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr hwnd);
 [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr hwnd);
 [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr hwnd,out int pid);
 [DllImport("user32.dll")] static extern bool GetLastInputInfo(ref LastInput input);
 [StructLayout(LayoutKind.Sequential)] struct LastInput { public uint size,time; }
 static uint Last(){
  var data=new LastInput{size=8};
  return GetLastInputInfo(ref data)?data.time:0;
 }
 // Use only the system idle duration, never input content. Limit the wait
 // so a moving mouse cannot suppress loading for an entire song.
 static void Quiet(int budget){
  var timer=Stopwatch.StartNew();
  while(timer.ElapsedMilliseconds<budget){
   uint last=Last();
   if(last==0||unchecked((uint)Environment.TickCount-last)>=240)break;
   Thread.Sleep(40);
  }
 }
 static bool Owned(IntPtr hwnd,int pid){
  int actual;
  return hwnd!=IntPtr.Zero && GetWindowThreadProcessId(hwnd,out actual)!=0 && pid==actual;
 }
 // WinUI sometimes gives a secondary window foreground status even when
 // the player is minimized. Never undo a user-initiated focus change.
 static void Toggle(TogglePattern control,int pid){
  IntPtr before=GetForegroundWindow();
  uint input=Last();
  int original;
  if(before==IntPtr.Zero || input==0 || GetWindowThreadProcessId(before,out original)==0 ||
     original==pid || !IsWindowVisible(before) || IsIconic(before)){
   control.Toggle();return;
  }
  var timer=Stopwatch.StartNew();
  var worker=new Thread(delegate(){
   try{
    while(timer.ElapsedMilliseconds<210){
     var current=GetForegroundWindow();
     if(current!=IntPtr.Zero && current!=before){
      if(Owned(current,pid)&&Owned(before,original)&&(!IsWindowVisible(current)||Last()==input)&&
         IsWindowVisible(before)&&!IsIconic(before)&&GetForegroundWindow()==current)
         SetForegroundWindow(before);
      return;
     }
     Thread.Sleep(2);
    }
   }catch{}
  });
  worker.IsBackground=true;worker.Start();
  try{control.Toggle();}finally{worker.Join(240);}
 }
 static bool Verified(Process proc){
  var handle=OpenProcess(0x1000,false,proc.Id);
  if(handle==IntPtr.Zero)return false;
  try{
   uint n=256;
   var package=new StringBuilder((int)n);
   return GetPackageFamilyName(handle,ref n,package)==0 && package.ToString()==Family;
  }finally{CloseHandle(handle);}
 }
 static TogglePattern Find(AutomationElement root,int id,string key){
  var input=root.FindFirst(TreeScope.Descendants,new PropertyCondition(AutomationElement.AutomationIdProperty,key));
  if(input==null||input.Current.ProcessId!=id||!input.Current.IsEnabled||
     input.Current.ControlType!=ControlType.Button||input.Current.ClassName!="ToggleButton")return null;
  object v;
  return input.TryGetCurrentPattern(TogglePattern.Pattern,out v)?(TogglePattern)v:null;
 }
 static void Say(string v){Console.WriteLine(v);Console.Out.Flush();}
 static bool WaitState(TogglePattern b,ToggleState expected,int count){
  for(int i=0;i<count;i++){
   if(b.Current.ToggleState==expected)return true;
   Thread.Sleep(35);
  }
  return false;
 }
 static int Handle(Process proc,bool check){
  var hwnd=proc.MainWindowHandle;
  if(hwnd==IntPtr.Zero||!Verified(proc))return 2;
  var window=AutomationElement.FromHandle(hwnd);
  if(window.Current.ProcessId!=proc.Id||!window.Current.IsEnabled)return 2;
  var lyrics=Find(window,proc.Id,"LyricsToggleButton");
  var queue=Find(window,proc.Id,"PlayQueueToggleButton");
  if(lyrics==null||queue==null)return 3;
  var was=lyrics.Current.ToggleState;
  var oldQueue=queue.Current.ToggleState;
  var minimized=IsIconic(hwnd);
  var front=GetForegroundWindow();
  if(check){
   Say("lyrics="+was+" queue="+oldQueue+" minimized="+minimized+" foreground="+(front==hwnd));return 0;
  }
  if(was==ToggleState.On){Say("already");return 0;}
  if(was!=ToggleState.Off||oldQueue==ToggleState.Indeterminate)return 3;
  // Revalidate the selected playback session in the bridge after UIA discovery.
  Quiet(860);
  Say("ready");
  if(Console.ReadLine()!="load"||!IsWindow(hwnd)||proc.HasExited||
     lyrics.Current.ToggleState!=ToggleState.Off||queue.Current.ToggleState!=oldQueue)return 4;
  front=GetForegroundWindow();
  try{
   Toggle(lyrics,proc.Id);
   if(!WaitState(lyrics,ToggleState.On,18))return 5;
   Say("opened");
   var done=new ManualResetEvent(false);
   var reader=new Thread(delegate(){try{Console.ReadLine();}catch{}finally{done.Set();}});
   reader.IsBackground=true;reader.Start();
   done.WaitOne(3200);
  }finally{
   // A user who has already switched away or closed it owns the new state.
   Quiet(320);
   if(IsWindow(hwnd)&&!proc.HasExited&&lyrics.Current.ToggleState==ToggleState.On&&
      queue.Current.ToggleState==ToggleState.Off){
    if(oldQueue==ToggleState.On)Toggle(queue,proc.Id);
    else Toggle(lyrics,proc.Id);
   }
  }
  bool ok=WaitState(lyrics,ToggleState.Off,12)&&queue.Current.ToggleState==oldQueue;
  Say((ok?"restored":"changed")+" minimized="+IsIconic(hwnd)+" sameFocus="+(front==GetForegroundWindow()));
  return ok?0:6;
 }
 [MTAThread] static int Main(string[] args){
  if(args.Length!=1||(args[0]!="inspect"&&args[0]!="prepare"))return 1;
  try{
   var apps=Process.GetProcessesByName("AppleMusic");
   if(apps.Length!=1)return 2;
   using(var proc=apps[0])return Handle(proc,args[0]=="inspect");
  }catch(Exception){return 7;}
 }
}
