# 参与开发

欢迎提交能复现的问题和小范围改动。请使用有权分享的自写测试内容。不要提交歌词缓存、录音、私人路径、登录信息、字体文件、编译产物或未获许可的第三方代码。

## 在 Windows 11 上验证

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Tests
foreach ($test in 'test_local','test_clock_recovery','test_language','test_files','test_providers','test_source_priority','test_apple_native','test_apple_load','test_netease','test_netease_bar','test_transport','test_efficiency') {
  & .\.venv\Scripts\python.exe -B -X utf8 "$test.py"
  if ($LASTEXITCODE) { throw $test }
}
```

以上测试使用模拟响应，不向歌词服务发送查询。构建会获取开发依赖和索引。桌面环境下另可从托盘退出已运行的公开版，执行 `.\.venv\Scripts\python.exe -B -X utf8 test_windows.py`。这会创建临时静音媒体会话和隔离配置，显示约七秒的窗口并核对同步。仅用于交互式 Windows 桌面。

## 代码入口

- live.cpp、player.h、settings.h 处理原生绘制、控制和设置。
- SessionHost.cs、session.py、ticker.py 处理 Windows 媒体会话和播放时钟。
- apple_native.py、apple_load.py 和 ApplePanel.cs 处理经用户开启的本机原词匹配和面板请求。测试只用临时目录、自写歌词、模拟网络和模拟窗口。
- bridge.py 负责异步匹配、字体排版、进度与渲染通信。
- sources.py、fallback.py、update_index.py、translation.py 处理来源、缓存及现成译文。

提交说明请包含改动原因、Windows 版本、播放器版本、测试步骤和验证范围。新增播放器时确认浏览器和未知程序不会误发查词请求。增加来源前请说明授权依据、所需字段、开关及超时回退。
