// Isolated test source. Publishes playback events without producing sound.
using System;
using System.Threading;
using Windows.Media;
using Windows.Media.Playback;
class TrialPlayer{
 [MTAThread] static void Main(){
  using(var player=new MediaPlayer()){
   player.CommandManager.IsEnabled=false;
   var c=player.SystemMediaTransportControls;
   c.IsEnabled=true;c.IsPlayEnabled=true;c.IsPauseEnabled=true;c.IsNextEnabled=true;c.IsPreviousEnabled=true;
   var info=c.DisplayUpdater;info.Type=MediaPlaybackType.Music;
   info.MusicProperties.Title="Test Track";info.MusicProperties.Artist="Test Performer";info.MusicProperties.AlbumTitle="Test Album";info.Update();
   c.PlaybackPositionChangeRequested+=(sender,e)=>Console.WriteLine("Seek "+e.RequestedPlaybackPosition.Ticks/10000);
   c.ButtonPressed+=(control,e)=>{Console.WriteLine(e.Button);if(e.Button==SystemMediaTransportControlsButton.Pause)c.PlaybackStatus=MediaPlaybackStatus.Paused;if(e.Button==SystemMediaTransportControlsButton.Play)c.PlaybackStatus=MediaPlaybackStatus.Playing;};
   var p=new SystemMediaTransportControlsTimelineProperties();
   p.StartTime=TimeSpan.Zero;p.MinSeekTime=TimeSpan.Zero;
   p.MaxSeekTime=p.EndTime=TimeSpan.FromSeconds(180);
   c.PlaybackStatus=MediaPlaybackStatus.Playing;
   for(int i=0;i<52;i++){
    p.Position=TimeSpan.FromMilliseconds(25412+i*250);
    c.UpdateTimelineProperties(p);Thread.Sleep(250);
   }
   c.IsEnabled=false;
  }
 }
}