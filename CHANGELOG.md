# 版本记录

## 0.1.9 · Windows 11 x64

- 在「播放源」单独开启「自动加载 Apple Music 原词」。切歌时优先核对苹果本机的同步歌词，缺词时尝试短暂打开歌词面板，随后恢复原来的视图。播放暂停、仅用本机或切到其他播放器时不触发。
- 苹果原词晚到时自动替换备用歌词。保留原文、分句及逐字或逐行时间。专用目录内的手动歌词仍然优先。新增七种界面的开关与说明。
- Enable **Sources → Auto-load Apple Music lyrics** separately. VerseGlide checks the local Windows client first and can briefly open its lyrics panel when needed, then tries to restore the previous view. No panel requests while paused, in local-only mode or on other players.
- Late native lyrics replace temporary fallback results. Original script, line breaks and word or line timing are preserved. Player-specific manual files still take priority. The new switch and prompt are available in all seven interface languages.

## 0.1.8 · Windows 11 x64

- 修复歌词目录中其他文件的连续写入可能使在线查词一直无法完成的问题。播放器专用目录里的当前曲目歌词到达后，仍会优先切回原词。公开版只监听用户的歌词目录，不操作 Apple Music 的界面。
- Fixed a case where unrelated writes to the lyrics folder could prevent online lookups from completing. A matching file in the current player’s folder still takes priority as soon as it arrives. The public build watches user-provided lyrics and leaves the Apple Music interface untouched.

## 0.1.7 · Windows 11 x64

- 精简单文件与运行库，联网查词使用 Windows 的 WinHTTP 和系统证书。兼容的更新可复用运行库目录，启动时会校验并修复损坏的组件。
- 降低逐字动画的 CPU 和排版内存开销。画面静止时减少重绘，锁屏时暂停渲染。播放器会话结束约 15 秒后释放图形资源和字形缓存，暂停播放时保留歌词。
- 切歌时并行准备歌词与播放控制栏。上一首歌取消的查词请求不再导致下一首暂时跳过同一来源。改进播放器连接中断、显卡设备丢失和异常退出后的恢复。

- The smaller standalone build uses Windows WinHTTP and the system certificate store for lyric lookups. Compatible updates reuse the runtime folder and check for missing or damaged components at launch.
- Word animations use less CPU and text layout needs less memory. VerseGlide skips redundant frames, stops rendering when Windows locks, and releases graphics resources and cached glyphs about 15 seconds after the media session ends. Pausing keeps the lyrics visible.
- Lyric matching now runs alongside playback panel rendering. Cancelling a lookup during a track change no longer puts that provider on hold for the next track. Improved recovery after a media connection or graphics device is lost, and cleanup after an unexpected exit.

## 0.1.6 · Windows 11 x64

- 网易云音乐没有提供系统播放进度时，词漾在本机核对曲目与进度条。向前、向后或暂停时拖动，歌词会重新对齐。最小化后沿用最近一次有效位置，恢复主窗口后重新校准。
- 修复多个播放器同时暂停时，词漾可能切到另一个播放器的问题。保留手动指定的播放源。
- When NetEase omits the Windows timeline, VerseGlide checks the matching track and its progress bar locally. Lyrics follow forward and backward seeks, including while paused. Timing continues from the last known position when minimized and resyncs when the main window returns.
- Fixed an unexpected change of player when several music sessions were paused. Explicit player preferences still take priority.

## 0.1.5 · Windows 11 x64

- 保留混合 LRC 中的普通行和首个时间标签前的歌词。逐字时长异常时保留整句，优先使用同一来源的有效逐行版。网络服务临时出错时会重试。
- Preserve plain lines and leading words in mixed LRC files. Invalid syllable durations fall back to the line text or a usable line-timed copy from the same provider. Retry temporary provider errors.

- 修复播放器返回无效时间戳时词漾反复重连的问题。网易云音乐只提供歌名和歌手时，可从本机最新播放记录匹配歌曲编号、时长和起播时间。支持暂停、恢复和单曲循环。手动跳转后可能有偏差。
- Fixed reconnect loops caused by invalid media timestamps. If NetEase Cloud Music omits its timeline, VerseGlide can match the latest local play record for the track ID, duration and start time. The estimated clock follows pauses, resumes and repeats but may drift after a seek.

## 0.1.4 · Windows 11 x64

- 右键托盘图标，点击面板底部的「重启」，可保留设置重新连接播放器。锁定歌词时也可使用。
- Right-click the tray icon and choose **Restart** to reconnect without changing your settings. This also works while the overlay is locked.

## 0.1.3 · Windows 11 x64

- 识别嵌套在样式标签内的 TTML 逐字时间、毫秒时间和仅在字词上标注时间的行。逐行歌词保留原有时间轴。
- 播放器专用目录出现原词时，优先读取新文件。切歌中断的在线请求不会再导致该曲一小时内无法重试。
- Read nested TTML word timings, millisecond timestamps and lines timed only at the word level. Line-only lyrics keep their original timing.
- New player-specific files can interrupt a pending fallback. Switching away and back no longer treats a cancelled request as a one-hour cache miss.

## 0.1.2 · Windows 11 x64

- 界面支持简体中文、繁體中文、English、日本語、한국어、Español 和 Português。默认跟随 Windows，可在设置底部单独切换，不改变歌词译文偏好。
- 设置面板按文字实际宽度排版，增加语言切换、偏好保存和多档缩放测试。
- Seven interface languages with Windows detection, an English fallback and a persistent manual override. Lyrics and translation preferences remain independent.
- Settings now measure labels before drawing. Automated tests cover switching, persistence and layout at four scales.

## 0.1.1 · Windows 11 x64

- 优先使用当前播放器专用目录中的同步歌词。网易云音乐优先匹配已启用的同平台来源。可用的逐行原词不会再被其他来源的逐字版覆盖。
- 保留原词繁简字形、分句和时间轴，避免不同来源的译文串用。
- 修复部分 YRC 时间轴把间奏误标为连续超长音、导致单字持续放大的问题。仅异常句按行显示。
- 带明确结束时间的歌词，间奏达到 3 秒即可显示圆点。保留尾奏末句。

## 0.1.0 · Windows 11 x64

- 提供可直接运行的单文件 VerseGlide.exe，首次启动自动展开运行组件。
- 使用 Windows 媒体会话识别播放器，支持自动选择、跟随系统和固定当前。
- 通过 AMLL、网易云音乐与 LRCLIB 自动补词。逐字优先，缺失时逐行显示。
- 支持本地 TTML、明文 YRC、增强 LRC、普通 LRC 和 12 种现成译文。
- 增加首次联网选择、来源开关、离线缓存与本次流量统计。
- 支持动态配色、玻璃背景、边缘缩放、锁定穿透与托盘恢复。
- 根据播放器进度实时校准歌词，过滤偶发的异常报时，持续偏移时重新对齐。
