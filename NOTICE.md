# 依赖与权利说明

[MIT](LICENSE) 适用于本项目有权许可的源代码、图标生成脚本和自写示例。第三方商标、字体、服务、用户文件、歌词及译文归相应权利人所有，未随项目许可转授。

## 歌词服务

- 感谢 [AMLL TTML DB](https://github.com/amll-dev/amll-ttml-db) 及逐词时间轴贡献者。构建时按上游 metadata/raw-lyrics-index.jsonl 生成本地索引，使用时只获取命中的文件。上游仓库标注 CC0-1.0，具体歌曲文字及翻译的权利应分别核实。
- [LRCLIB](https://lrclib.net/docs) 提供同步歌词查询，另见其[隐私说明](https://lrclib.net/privacy)。
- [网易云音乐](https://music.163.com/) 接入使用非官方查询端点。未获平台背书，不保证长期可用。请在符合适用条款和授权范围时使用，来源可关闭。
- Apple Music 原词为用户主动启用的非官方兼容功能。词漾通过 Windows 媒体会话识别播放状态，并可在本机匹配客户端已提供的同步歌词，通过 Windows UI 自动化请求客户端显示歌词。请遵守 [Apple 媒体服务条款](https://www.apple.com/legal/internet-services/itunes/) 及适用的内容授权要求。项目与 Apple 无隶属或认证关系，不附带 Apple 歌词、账号、字体或客户端组件。
- 播放器名称仅供说明兼容性。请勿在 Issue 或 PR 中发布受保护的歌词或译文。

## 构建与运行依赖

|组件|用途与许可入口|
|---|---|
|[CPython](https://docs.python.org/3/license.html)|单文件版内含精简运行时，PSF 许可及附带声明|
|[Pillow](https://github.com/python-pillow/Pillow/blob/main/LICENSE)|字体栅格化和图标生成，适用其自身许可和原生依赖声明|
|[Zig](https://github.com/ziglang/zig/blob/master/LICENSE)|C++ 编译器，通过 ziglang 安装。编译器及随附支持库各有许可|
|Windows|系统 C# 编译器、媒体会话、Core Audio、Direct3D、DirectWrite、WinHTTP 和本机字体。参见[系统字体说明](https://learn.microsoft.com/en-us/typography/fonts/font-faq)|

程序通过系统字体接口读取本机已安装字体。发行包不包含字体文件。联网查询使用 Windows 提供的 WinHTTP 与系统证书验证。

单文件版包含 CPython 3.13 运行组件、Pillow 部分模块及其原生依赖、构建时可用的 AMLL 元数据索引。首次运行后可在 %LOCALAPPDATA%\VerseGlide 下 runtime- 开头的目录中查看 Components.txt、LICENSE.txt 和 Pillow-LICENSE.txt。项目许可见 LICENSE。
