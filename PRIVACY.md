# 隐私与联网

首次启动询问是否开启在线歌词。拒绝后只查本地与已有缓存。右键托盘 → 播放源，可打开「仅用本机缓存」或单独关闭各来源。已发出的请求可能不会立刻中断。

|场景|数据与接收方|
|---|---|
|构建|pip 获取 Pillow 与 Zig。更新索引从 GitHub 获取整份 AMLL 元数据，不提交当前曲目|
|Apple Music 原词（单独同意后）|只在需要校验时向 Apple 的 iTunes 目录查询接口发送按时长和最近写入时间筛出的候选歌曲编号，每批最多 4 个。编号可能关联到最近播放的其他歌曲|
|AMLL|按本地索引请求 GitHub 上匹配的歌词文件。文件编号可关联曲目|
|网易云音乐|歌名、歌手及匹配到的歌曲编号|
|LRCLIB|歌名、歌手、专辑和时长，搜索时可能使用简繁变体|

当前播放器专用目录中的可用歌词优先。网易云音乐播放时，如专用目录未匹配、联网和网易云来源均已启用，会优先查询网易云，再考虑通用本地文件与其他来源。

联网请求通过 Windows WinHTTP 发出，仅允许 HTTPS，不跟随跨主机重定向。若环境中配置了 HTTP 类型的 HTTPS 代理，程序会遵循代理和绕过规则。其他情况下使用系统代理设置。

服务商还可看到网络地址、请求时间与客户端标识。浏览器和未知会话不发起查词。媒体会话识别依赖应用报告的标识，程序会过滤明显的本机路径与网址。若曲名本身含私密内容，请选择仅本机。无账号登录、音频上传、机器翻译或使用统计上报。

当网易云音乐的 Windows 媒体会话缺少时间轴时，词漾以只读方式查询本机 `%LOCALAPPDATA%\NetEase\CloudMusic\Library\webdb.dat` 中最近一条播放记录，核对歌名、歌手和可用的专辑信息。匹配后使用歌曲编号、时长和起播时间。只有允许联网并启用网易云歌词时，才会向网易云发送匹配到的编号查询歌词。不会上传播放记录、起播时间或数据库文件。

若该会话也未提供播放位置，词漾会核对网易云进程、窗口标题和当前曲目。仅在匹配后，请求 Windows 在内存中临时绘制该播放器窗口，仅读回底部进度条附近的一小条像素用于校时。指针是否接近进度条和左键状态只用于调整采样频率。此功能不采集其他窗口或桌面，不保存或上传图像及鼠标信息。最小化或隐藏网易云主窗口时暂停取样。

When NetEase omits the playback timeline, VerseGlide checks its latest local play record in read-only mode. If the process, window title and track match, Windows temporarily renders the player window in memory. Only a narrow strip around the progress bar is read back. Pointer proximity and the left mouse button affect the sampling rate. This feature does not capture the desktop or other windows, save or upload images or pointer data, or sample a minimized or hidden player window.

应用在本机读取 Windows 媒体会话信息。自动配色、控制栏对比度和玻璃背景对窗口后方小区域取样。音量反馈读取播放器音量峰值，不录麦克风。固定锁定时使用鼠标钩子处理右键解锁。退出程序后停止。

同一套运行文件在兼容更新间复用解压目录。启动时逐文件校验，损坏或版本不符的组件从当前 EXE 恢复。不会清理用户手动放入的歌词。

设置、错误日志与缓存位于 `%LOCALAPPDATA%\VerseGlide`。自动歌词缓存在 songs 子目录，正常写入时按 200 个文件和 8 MiB 清理。退出后可单独删除 songs。手动歌词位于「歌词」子目录和用户音乐目录。开发诊断可能输出曲名、路径和渲染画面，提交反馈前请脱敏。

## Apple Music for Windows

**单独授权。** 只有用户同意后，词漾才会针对所选 Windows 版 Apple Music 会话查找同步歌词。启动时只检查本机是否有 Apple Music 应用包目录，以决定是否需要显示首次说明。可随时在「播放源」关闭此功能。使用「仅用本机缓存」会阻止面板触发和目录联网校验，已授权的本机匹配仍可使用。

- 读取 Apple Music 本机缓存里含有同步歌词的 JSON 记录。对下载曲目，仅核对匹配曲目目录中播放列表的歌曲编号和时长。不会读取音频片段、提取播放密钥或使用账号凭据。
- 当本机无法确认版本时，会向 `itunes.apple.com` 发送最近的候选编号，尝试中国大陆、美国和香港目录。歌名、歌手、专辑、时长在本机核对。另行启用的备用来源按上表工作。
- 播放中缺词时，短时辅助进程通过 Windows UI 自动化操作已核验的 Apple Music 客户端歌词和队列开关。面板可能短暂可见，焦点可能短暂切换。程序读取最近输入时间以避开交互，尝试还原之前的面板和焦点，不读取按键内容，不发送键盘或鼠标输入。控件不可用或状态已改变时会停止尝试。
- 匹配副本保存在 `songs`，目录元数据保存在 `apple-catalog.json`，面板尝试状态保存在 `apple-load.log`。关闭选项不会删除历史数据。退出后可清理上述文件或目录。不要公开分享这些内容。

**Separate permission is required.** At startup VerseGlide checks for the Apple Music package folder to decide whether to offer this feature. For an opted-in Apple Music session, it reads local timed-lyric JSON and checks IDs and durations in the matching downloaded track’s playlist metadata. It does not read audio segments, extract playback keys or use account credentials.

If local verification is insufficient, VerseGlide sends up to four candidate IDs per request, selected by duration and recency, to `itunes.apple.com` to check the recording against the CN, US and HK catalogs. These IDs may identify other recently played songs. Other enabled providers follow their own lookup rules. Local-only mode permits previously authorized local matching but disables panel automation and catalog requests.

A short-lived Windows UI Automation helper checks the client package and the lyrics and queue controls. The panel may appear briefly and focus can change momentarily. The helper checks the last input time, tries to restore the view and focus, and does not collect keystrokes or simulate keyboard or mouse input. Disable it under **Sources**. Disabling preserves existing data. After exiting, you can remove `songs`, `apple-catalog.json` and `apple-load.log` from the app data directory.
