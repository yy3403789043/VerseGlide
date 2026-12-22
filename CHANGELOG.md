# 版本记录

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
