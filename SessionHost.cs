// Windows media transport is isolated from the Python font / lyric worker.
using System;
using System.Diagnostics;
using System.Threading;
using System.Threading.Tasks;
using System.Text;
using Windows.Media.Control;
using Session = Windows.Media.Control.GlobalSystemMediaTransportControlsSession;
using Manager = Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager;
class SessionHost {
 static AutoResetEvent wake=new AutoResetEvent(false);
 static volatile bool done;
 static int meta=1,sessions=1,serial;
 static string command,preference="";
 static bool Apple(string id){return id.StartsWith("AppleInc.AppleMusicWin_",StringComparison.OrdinalIgnoreCase);}
 internal static int Rank(string id,int state,int kind,bool current,bool same,string pref){
  bool apple=Apple(id);
  if(pref=="apple"&&!apple)return -1;
  if(pref.StartsWith("=")&&!id.Equals(pref.Substring(1),StringComparison.OrdinalIgnoreCase))return -1;
  if(state!=4&&state!=5)return -1;
  string lower=id.ToLowerInvariant();
  if(lower.StartsWith("openai.codex")||lower.Contains("msteams")||lower.Contains("discord")||lower.Contains("zoom.us"))return -1;
  bool music=apple||lower.Contains("spotify")||lower.Contains("cloudmusic")||lower.Contains("qqmusic")||
   lower.Contains("kugou")||lower.Contains("kuwo")||lower.Contains("zunemusic")||lower.Contains("sodamusic")||lower.Contains("foobar2000")||
   lower.Contains("tidal")||lower.Contains("deezer")||lower.Contains("amazonmusic")||lower.Contains("qobuz")||
   lower.Contains("musicbee")||lower.Contains("itunes")||lower.Contains("aimp")||lower.Contains("musicplayer2");
  if(kind==2&&!apple&&pref!="system"&&!pref.StartsWith("="))return -1;
  int playing=state==4?1000:0;
  // Apple wins simultaneous playback. When both apps are paused keep
  // following the last active music session, including seeks while paused.
  return playing+(pref=="system"&&current?500:0)+(apple&&state==4?300:music?150:kind==1?90:0)+(same?30:0)+(current?20:0);
 }
 static Session Select(Manager manager,string pref,out int count){
  Session best=null,current=manager.GetCurrentSession();int top=-1;count=0;
  foreach(var item in manager.GetSessions()){
   count++;
   try{
    var info=item.GetPlaybackInfo();if(info==null)continue;
    var kind=info.PlaybackType;
    int score=Rank(item.SourceAppUserModelId,(int)info.PlaybackStatus,kind.HasValue?(int)kind.Value:0,
                   Object.ReferenceEquals(current,item),Object.ReferenceEquals(song,item),pref);
    if(score>top){top=score;best=item;}
   }catch{continue;}
  }
  return best;
 }
 static Session song;
 static string properties="";
 static void Time(Session s,TimelinePropertiesChangedEventArgs a){wake.Set();}
 static void Info(Session s,PlaybackInfoChangedEventArgs a){Interlocked.Exchange(ref sessions,1);wake.Set();}
 static void Media(Session s,MediaPropertiesChangedEventArgs a){Interlocked.Exchange(ref meta,1);wake.Set();}
 static void List(Manager s,SessionsChangedEventArgs a){Interlocked.Exchange(ref sessions,1);wake.Set();}
 static void Bind(Session s){
  if(Object.ReferenceEquals(s,song))return;
  if(song!=null){
   try{song.TimelinePropertiesChanged-=Time;}catch{}
   try{song.PlaybackInfoChanged-=Info;}catch{}
   try{song.MediaPropertiesChanged-=Media;}catch{}
  }
  song=s;serial++;properties="";Interlocked.Exchange(ref meta,1);
  if(s!=null){
   s.TimelinePropertiesChanged+=Time;s.PlaybackInfoChanged+=Info;s.MediaPropertiesChanged+=Media;
  }
 }
 static T Result<T>(Windows.Foundation.IAsyncOperation<T> op){
  var timeout=Stopwatch.StartNew();
  while(op.Status==Windows.Foundation.AsyncStatus.Started){
   if(timeout.ElapsedMilliseconds>3200){op.Cancel();throw new TimeoutException();}
   Thread.Sleep(4);
  }
  return op.GetResults();
 }
 static string Encode(string s){return Convert.ToBase64String(Encoding.UTF8.GetBytes(s??""));}
 static void Input(){
  try{
   string line;
   while((line=Console.ReadLine())!=null){
    if(line.StartsWith("@")){
     Interlocked.Exchange(ref preference,Encoding.UTF8.GetString(Convert.FromBase64String(line.Substring(1))));
     Interlocked.Exchange(ref sessions,1);
    }else Interlocked.Exchange(ref command,line);
    wake.Set();
   }
  }finally{done=true;wake.Set();}
 }
 static bool Control(int k){
  if(song==null)return false;
  if(k==1)return Result(song.TrySkipPreviousAsync());
  if(k==2)return Result(song.TryTogglePlayPauseAsync());
  if(k==3)return Result(song.TrySkipNextAsync());
  if(k==4)return Result(song.TryPlayAsync());
  if(k==5)return Result(song.TryPauseAsync());
  if(k>=10)return Result(song.TryChangePlaybackPositionAsync((k-10L)*10000));
  return false;
 }
 [MTAThread] static int Main(string[] args){
  bool probe=args.Length>0&&args[0]=="probe";
  if(args.Length>1)preference=Encoding.UTF8.GetString(Convert.FromBase64String(args[1]));
  if(args.Length>0&&args[0]=="list"){
   foreach(var item in Result(Manager.RequestAsync()).GetSessions())
    Console.WriteLine(item.SourceAppUserModelId+" "+item.GetPlaybackInfo().PlaybackStatus+" "+item.GetPlaybackInfo().PlaybackType);
   return 0;
  }
  if(!probe)new Thread(Input){IsBackground=true}.Start();
  var clock=Stopwatch.StartNew();Manager manager=null;
  long nextSession=0,nextMeta=0,last=-1,length=-1;
  string previous=null;int failures=0;
  while(!done){
   try{
    long now=clock.ElapsedMilliseconds;
    if(manager==null){manager=Result(Manager.RequestAsync());manager.SessionsChanged+=List;}
    if(Interlocked.Exchange(ref sessions,0)!=0||now>=nextSession){
     int count;
     Bind(Select(manager,preference,out count));nextSession=now+(count>1?550:song==null?800:2600);
    }
    string cmd=Interlocked.Exchange(ref command,null);
    if(cmd!=null){
     bool ok=false;
     try{
      string[] fields=cmd.Split(':');
      if(fields.Length==2&&int.Parse(fields[0])==serial)ok=Control(int.Parse(fields[1]));
     }catch{}
     Console.WriteLine(ok?"ok":"failed");nextMeta=0;
    }
    string report="-";int delay=600;
    if(song!=null){
     var timeline=song.GetTimelineProperties();
     var playing=song.GetPlaybackInfo();
     if(timeline==null||playing==null)throw new InvalidOperationException();
     long pos=timeline.Position.Ticks/10000,dur=timeline.EndTime.Ticks/10000;
     if(Interlocked.Exchange(ref meta,0)!=0||nextMeta<=now||dur!=length||pos+1600<last||properties==""){
      var media=Result(song.TryGetMediaPropertiesAsync());
      if(media==null)throw new InvalidOperationException();
      string next=Encode(media.Title)+"\t"+Encode(media.Artist)+"\t"+Encode(media.AlbumTitle);
      if(properties!=next)serial++;
      properties=next;
      nextMeta=now+((int)playing.PlaybackStatus==4?2000:8000);
     }
     last=pos;length=dur;
     var controls=playing.Controls;
     int flags=(controls.IsPlaybackPositionEnabled?1:0)|(controls.IsPlayEnabled?2:0)|(controls.IsPauseEnabled?4:0);
     long stamp=timeline.LastUpdatedTime.ToUnixTimeMilliseconds();
     report=pos+"\t"+dur+"\t"+stamp+"\t"+(int)playing.PlaybackStatus+"\t"+flags+"\t"+properties+"\t"+Encode(song.SourceAppUserModelId)+"\t"+serial;
     delay=(int)playing.PlaybackStatus==4?230:550;
    }
    if(previous!=report||probe){Console.WriteLine(report);previous=report;}
    if(probe)return 0;
    failures=0;wake.WaitOne(delay);
   }catch(Exception ex){
    if(probe){Console.Error.WriteLine(ex);return 1;}
    try{Bind(null);if(manager!=null)manager.SessionsChanged-=List;}catch{}
    manager=null;nextSession=0;previous=null;Console.WriteLine("-");
    if(++failures>=6)return 2;
    wake.WaitOne(450);
   }
  }
  return 0;
 }
}
