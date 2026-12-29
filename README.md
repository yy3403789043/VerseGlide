# 词漾 · VerseGlide

[**下载 / Download · Windows 11 x64**](https://github.com/yy3403789043/VerseGlide/releases/latest/download/VerseGlide.exe) · [English guide](README.en.md) · [更多语言 / More languages](#languages) · [Release notes](https://github.com/yy3403789043/VerseGlide/releases/latest) · [MIT](LICENSE)

**把歌词放在桌面上你喜欢的位置。** 词漾是 Windows 上的透明悬浮歌词。拖到屏幕任意一侧，拉动边角调整大小，右键换字体、颜色或锁定位置。

**Floating lyrics for Windows, wherever you want them.** Drag the transparent overlay across your desktop, resize it from a corner, then right-click to change the font, pick a color or lock it in place.

![桌面悬浮歌词演示 · Drag and resize the lyrics, open settings, change the color and lock the overlay](docs/images/desktop.gif)

*词漾 v0.1.2 中文界面原生渲染，使用模拟桌面、指针和原创歌词。小字为英文译文。*<br>
*Rendered with VerseGlide v0.1.2 in Chinese using original lyrics, a simulated desktop and pointer. [See the English interface](README.en.md).*

## 跟着音乐逐字点亮 · Word-by-word sync

自动识别 Apple Music、Spotify、网易云音乐、QQ 音乐、TIDAL 等支持 Windows 媒体会话的播放器。借鉴 Apple Music 全屏歌词的动效，字词从左向右渐亮，长音轻抬发光，换行时上下句逐渐虚化。

VerseGlide follows Apple Music, Spotify, NetEase Cloud Music, QQ Music, TIDAL and other players that support Windows media sessions. Inspired by Apple Music’s full-screen lyrics, highlights sweep across each word, held notes lift and glow, and surrounding lines soften as they scroll.

![逐字扫光、长音和译文 · Timed highlights, held notes and bilingual scrolling](docs/images/lyrics.gif)

暂停、继续或跳转时，歌词跟随播放器进度重新对齐。有逐字时间戳时按字高亮，只有逐行时间时保留原词、分句和时间轴。前奏和间奏有圆点提示，尾奏保留最后一句。

Lyrics follow the player as you pause, resume or seek. Word timestamps enable animated highlights. Line-timed lyrics keep their original text and timing. Dots mark instrumental breaks, and the last line stays visible through the outro.

## 外观与设置 · Customize your overlay

右键歌词或托盘图标打开设置。选择全透明、磨砂玻璃或纯色背景，调整字体、行距、对齐和动效。支持 12 种译文目标语言，缺少现成译文时保留原文。

Right-click the lyrics or tray icon to open settings. Choose a transparent, frosted or solid background. Adjust type, spacing, alignment and motion. Choose from 12 translation languages when translations are available.

![歌词布局、透明与磨砂背景 · Layout, transparency and frosted glass](docs/images/settings.png)

**界面语言**默认跟随 Windows 显示语言，未支持的语言回退到英语。右键托盘图标，点击设置底部的 **界面语言 · Language**，即可切换并记住选择。歌词原文和译文目标语言保持不变。

**App language** follows the Windows display language and falls back to English. Right-click the tray icon and select **Language** at the bottom of settings. Changes apply immediately and persist after restart. This leaves the original lyrics and translation language unchanged.

简体中文 · 繁體中文 · English · 日本語 · 한국어 · Español · Português

![界面语言、译文语言和播放源 · App language, translation language and sources](docs/images/languages.png)

## 悬停控制播放 · Hover to control playback

未锁定时，鼠标移入显示曲名、进度条和播放按钮，移开后只留歌词。可用操作取决于播放器。

Hover over unlocked lyrics to reveal the track, timeline and playback buttons. Move away to hide the controls. Available actions depend on the player.

![中文歌词和播放控制 · Chinese lyrics and playback controls](docs/images/controls.png)

## 锁定穿透与自动字色 · Click-through and automatic contrast

锁定后左键和滚轮穿透到下方窗口，移入不弹控制栏。右键歌词或托盘图标即可解锁。颜色选 A 时，词漾会根据歌词下方的应用画面自动调整，通常使用白字，接近纯白时切换为黑字。

Lock the overlay to let clicks and scrolling reach the app underneath. Right-click the lyrics or tray icon to unlock. Select color **A** for white text on most backgrounds and black text over near-white windows.

![模拟点击下方清单并切换明暗主题 · Simulated clicks on a checklist beneath the lyrics and a change of theme](docs/images/work.gif)

<a id="languages"></a>

<details>
<summary>快速上手 / Quick start · 繁體中文 · 日本語 · 한국어 · Español · Português</summary>

**繁體中文**　下載並執行 VerseGlide.exe，無須安裝。首次啟動時選「是」可啟用線上歌詞。拖曳歌詞移動位置，拉動邊角調整大小。按滑鼠右鍵開啟設定，選「鎖定歌詞」即可鎖定。介面預設跟隨 Windows，可在設定底部選擇「介面語言」。

**日本語**　VerseGlide.exe をダウンロードして起動します。インストールは不要です。初回に「はい」を選ぶとオンラインで歌詞を検索できます。歌詞をドラッグして移動し、角をドラッグしてサイズを変更します。右クリックして「ロック」を選ぶと位置を固定できます。表示言語は Windows に合わせて選択され、設定下部の「表示言語」で変更できます。

**한국어**　VerseGlide.exe를 내려받아 바로 실행하세요. 처음 실행할 때 ‘예’를 선택하면 온라인 가사 검색을 사용합니다. 가사를 드래그해 옮기고 모서리를 끌어 크기를 조절하세요. 마우스 오른쪽 버튼을 눌러 ‘잠금’을 선택하면 위치가 고정됩니다. 기본 언어는 Windows를 따르며 설정 하단의 ‘언어’에서 변경할 수 있습니다.

**Español**　Descarga y ejecuta VerseGlide.exe sin instalarlo. Elige «Sí» al iniciar para buscar letras en línea. Arrastra la letra para moverla o una esquina para cambiar el tamaño. Haz clic derecho y selecciona «Bloquear» para fijarla. El idioma sigue a Windows. Puedes cambiarlo en «Idioma», al pie de los ajustes.

**Português**　Baixe e execute o VerseGlide.exe sem instalar. Na primeira vez, escolha “Sim” para buscar letras online. Arraste a letra para movê-la ou um canto para ajustar o tamanho. Clique com o botão direito e escolha “Travar” para fixá-la. O idioma segue o Windows. Altere em “Idioma” na parte inferior das configurações.

</details>

[隐私与联网 / Privacy](PRIVACY.md) · [参与开发 / Contributing](CONTRIBUTING.md) · [第三方说明 / Notices](NOTICE.md)

## 下载使用

双击运行，无需安装 Python 或编译器。首次运行会在 %LOCALAPPDATA%\VerseGlide 展开组件，并询问是否自动联网查词。播放音乐后显示歌词，右键托盘图标可打开设置或退出。更新时先退出旧版。程序暂未签名。

首次启动选择「是」启用自动查词。选「否」仅使用本机文件和缓存。右键托盘声波图标 → 播放源，可随时切换。打开播放器并播放一首歌，在「更多」查看当前来源和本次请求统计。

### Apple Music 原词自动加载 · Apple Music lyrics

在装有 Windows 版 Apple Music 的电脑上，开启联网查词后，首次启动或升级时会单独询问是否自动加载 Apple Music 原词。选「是」后，切歌时无需手动点开歌词页。也可右键托盘图标，打开 **播放源 → 自动加载 Apple Music 原词**。在「更多」查看来源是否显示 **Apple Music**。

词漾先查播放器专用目录，再核对苹果客户端的同步歌词。缺词时，词漾可能短暂打开歌词面板并尝试恢复原来的面板或队列。已有原词、暂停播放或开启「仅用本机缓存」时不会自动打开面板。苹果原词晚到时会替换临时备用歌词，保留原字形、分句、时间轴及可用译文。客户端版本、可用的歌词控件、曲目和网络会影响结果。详见[隐私与联网](PRIVACY.md)。

**English** · Enable **Sources → Auto-load Apple Music lyrics** to use the Windows client’s timed lyrics. If needed, VerseGlide briefly opens the lyrics panel and tries to restore the previous view. [Setup and limits](README.en.md#apple-music-lyrics).

## 支持范围

**网易云音乐不显示歌词？** 打开网易云音乐「设置 → 系统 → 开启 SMTC」，允许 Windows 和支持该功能的应用收到播放信息。如果播放器没有提供进度，词漾会只读核对本机最新一条播放记录。匹配成功后，词漾根据网易云主窗口底部的进度条校准歌词，播放中或暂停时拖动都能重新定位。

在网易云 Windows 版 3.1.44 的标准主窗口和歌词页实测。最小化到任务栏、隐藏到托盘或布局无法识别时，词漾会从上一次有效位置继续计时，暂停时停住。恢复窗口后重新核对。进度条按秒更新，倍速、特殊皮肤或其他版本可能存在偏差。详见[隐私说明](PRIVACY.md)。

|播放器|连接方式与边界|
|---|---|
|Apple Music Windows 版|通过 Windows 媒体会话跟随播放。用户同意后可在本机匹配苹果同步歌词，缺词时尝试让客户端加载|
|Spotify 桌面版及 Microsoft Store 版|通过 Windows 媒体会话获取曲名、歌手和进度，无需向词漾提供账号|
|网易云音乐、QQ 音乐、酷狗、酷我、汽水音乐|已配置播放器识别。是否提供进度和控制取决于客户端版本|
|TIDAL、Deezer、Amazon Music、Qobuz、MusicBee、foobar2000、VLC 等|已配置常见程序名或包标识。有些播放器需要自己开启系统媒体集成|
|浏览器与未知程序|仅匹配本地文件和已有缓存，不发送网页标题查词|

仅支持向 Windows 报告媒体会话的客户端。多个播放器同时播放时自动模式优先 Apple Music，也可选择跟随系统、仅苹果或固定当前。Spotify 等客户端只提供播放信息，歌词由独立来源匹配。名称识别测试不代表每个客户端均通过实机验证。

## 自动歌词与翻译

1. 优先读取当前播放器的专用歌词目录。使用 Apple Music 或网易云音乐时，接着查对应的已启用来源。其余情况按顺序检查通用本地文件和已启用来源的缓存。第一份可用的同步歌词会保留原文、字形、分句和时间轴，即使只有逐行时间也不会被其他来源的逐字版替换。
2. 以上都没有可用歌词且允许联网时，按本地索引从 GitHub 获取 AMLL 歌词，再尝试网易云音乐和 LRCLIB。如果备用来源缺少某句，程序无法凭空补出原句。
3. 有字词时间戳时启用扫光与长音强调。强调程度由时长估算。只有逐行时间戳时整行过渡。无法可靠匹配时保留曲名和歌手。
4. 可选择 12 种译文语言，优先使用现成译文。缺译保留原文，简繁中文不互译。不调用机器翻译。

外部接口、曲库覆盖和地区限制会影响结果。网易云接口为非官方集成，可能变化。请确认使用符合各来源条款和所在地要求。可单独关闭任一来源。详见[第三方说明](NOTICE.md)。

## 手动补词

右键托盘图标，在「播放源」打开本地歌词目录。可以新建以播放器显示名命名的子目录，例如 `Apple Music`、`Spotify` 或 `网易云音乐`。放在 `歌词\Apple Music\歌手 - 歌名.ttml` 的文件仅在 Apple Music 播放时匹配，配套译文也放在该目录。

多个播放器共用的歌词可直接放入歌词根目录。支持 `歌手 - 歌名.ttml`、明文 YRC、增强 LRC 或普通 LRC。也会检查用户 Music 下的 Lyrics 和 歌词目录。文件名按播放器实际显示填写，单个文件不超过 1 MiB，建议 UTF-8。没有歌手时仅用歌名。添加后重新播放或切换曲目。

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

## 从源码构建

需要生成独立 EXE 时，在下方构建命令末尾加上 -Bundle。

安装 [Python 3.13 x64](https://www.python.org/downloads/windows/)，确保终端的 `python --version` 显示 3.13。下载并解压源码 ZIP，在含有 build.ps1 的目录打开 PowerShell。检查脚本后执行以下命令。

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
.\VerseGlide.exe
```

构建脚本创建独立的 .venv，安装 Pillow、Zig 编译器，通过系统 C# 编译器和 Direct3D 构建桌面程序。构建时下载 [AMLL 元数据索引](https://github.com/amll-dev/amll-ttml-db)，不下载整库歌词。索引下载失败仍可使用其他来源。保留项目目录，之后双击 VerseGlide.exe 即可。
