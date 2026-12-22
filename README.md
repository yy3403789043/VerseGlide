# 词漾 · VerseGlide

[English](README.en.md) · [隐私与联网](PRIVACY.md) · [参与开发](CONTRIBUTING.md) · [MIT](LICENSE)

让歌词浮在正在使用的窗口上。播放音乐时，词漾通过 Windows 媒体会话跟踪进度，自动匹配带时间戳的歌词。鼠标移入显示控制栏，移开后只留歌词。

**Windows 11 x64 · 0.1.0 · 中文界面**

## 下载使用

[下载 VerseGlide.exe（Windows 11 x64）](https://github.com/yy3403789043/VerseGlide/releases/latest/download/VerseGlide.exe) · [版本说明和校验值](https://github.com/yy3403789043/VerseGlide/releases/latest)

双击运行，无需安装 Python 或编译器。首次运行会在 %LOCALAPPDATA%\VerseGlide 展开组件，并询问是否自动联网查词。播放音乐后显示歌词，右键托盘图标可打开设置或退出。更新时先退出旧版。程序暂未签名。

## 从源码构建

需要生成独立 EXE 时，在下方构建命令末尾加上 -Bundle。

安装 [Python 3.13 x64](https://www.python.org/downloads/windows/)，确保终端的 `python --version` 显示 3.13。下载并解压源码 ZIP，在含有 build.ps1 的目录打开 PowerShell。检查脚本后执行以下命令。

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
.\VerseGlide.exe
```

构建脚本创建独立的 .venv，安装 Pillow、Zig 编译器，通过系统 C# 编译器和 Direct3D 构建桌面程序。构建时下载 [AMLL 元数据索引](https://github.com/amll-dev/amll-ttml-db)，不下载整库歌词。索引下载失败仍可使用其他来源。保留项目目录，之后双击 VerseGlide.exe 即可。

首次启动选择「是」启用自动查词。选「否」仅使用本机文件和缓存。右键托盘声波图标 → 播放源，可随时切换。打开播放器并播放一首歌，在「更多」查看当前来源和本次请求统计。

## 支持范围

|播放器|连接方式与边界|
|---|---|
|Apple Music、Spotify 桌面版及 Microsoft Store 版|通过 Windows 媒体会话获取曲名、歌手和进度。不需要向词漾提供账号，不读取播放器私有歌词缓存|
|网易云音乐、QQ 音乐、酷狗、酷我、汽水音乐|已配置播放器识别。是否提供进度和控制取决于客户端版本|
|TIDAL、Deezer、Amazon Music、Qobuz、MusicBee、foobar2000、VLC 等|已配置常见程序名或包标识。有些播放器需要自己开启系统媒体集成|
|浏览器与未知程序|仅匹配本地文件和已有缓存，不发送网页标题查词|

仅支持向 Windows 报告媒体会话的客户端。多个播放器同时播放时自动模式优先 Apple Music，也可选择跟随系统、仅苹果或固定当前。Spotify 等客户端只提供播放信息，歌词由独立来源匹配。名称识别测试不代表每个客户端均通过实机验证。

## 自动歌词与翻译

1. 优先匹配本地文件和已启用来源的缓存。已有逐行歌词会先显示，再尝试补充逐字时间轴。
2. 本地缺少逐字歌词时，先用歌名、歌手和专辑匹配 AMLL 索引，命中后从 GitHub 下载对应 TTML。再尝试网易云音乐的 YRC 或逐行歌词。仍无同步歌词时请求 LRCLIB。
3. 有字词时间戳时启用扫光与长音强调。强调程度由时长估算。只有逐行时间戳时整行过渡。无法可靠匹配时保留曲名和歌手。
4. 可选择 12 种译文语言，优先使用现成译文。缺译保留原文，简繁中文不互译。不调用机器翻译。

外部接口、曲库覆盖和地区限制会影响结果。网易云接口为非官方集成，可能变化。请确认使用符合各来源条款和所在地要求。可单独关闭任一来源。详见[第三方说明](NOTICE.md)。

## 手动补词

在「播放源」打开本地歌词目录，放入 `歌手 - 歌名.ttml`、明文 YRC、增强 LRC 或普通 LRC。也会检查用户 Music 下的 Lyrics 和 歌词目录。文件名按播放器实际显示填写，单个文件不超过 1 MiB，建议 UTF-8。没有歌手时仅用歌名。添加后重新播放或切换曲目。

外置译文使用同时间戳的 `歌手 - 歌名.zh-Hans.lrc`。可选语言代码为 zh-Hans、zh-Hant、en、ja、ko、fr、de、es、pt、it、ru、vi。参见[原创示例](examples/Lantern%20-%20Window.lrc)与[简体中文译文](examples/Lantern%20-%20Window.zh-Hans.lrc)。

## 操作与排障

|需求|操作|
|---|---|
|移动和缩放|拖动歌词或拖拽边缘。靠近底边时播放栏可翻到上方|
|锁定和穿透|右键锁定，左键和滚轮穿透。右键歌词或托盘解锁。Ctrl + Alt + L 切换临时穿透|
|找回窗口|托盘右键 → 移回主屏，检查播放器是否有会话|
|播放控制|悬停显示控制栏，点击进度条跳转，在音量图标上滚动调整音量。依赖播放器支持|
|同步和外观|「更多」可按 0.1 秒校时。「外观」可设置配色、背景和模糊度。前奏提示、末句保留按歌词时间轴工作|
|缺词|检查时长、来源开关、网络和歌曲版本。单文件版更新索引请下载新版 EXE。源码版可执行 `.\.venv\Scripts\python.exe update_index.py`，再重启|
|卸载|从托盘退出并删除 EXE 或源码版项目目录。个人数据在 `%LOCALAPPDATA%\VerseGlide`，清理前备份自己的歌词|

本项目独立开发，与 Apple、Spotify 及其他平台无隶属、赞助或认证关系。请勿上传未经授权的歌词、录音、字体、账号或缓存。
