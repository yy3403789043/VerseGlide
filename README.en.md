# VerseGlide · 词漾

[中文](README.md) · [Privacy](PRIVACY.md) · [License](LICENSE)

A floating lyrics overlay for Windows 11 x64. Follow playback across compatible desktop players, highlight timed words, keep the final line visible, and reveal playback controls on hover. The settings interface is in Simplified Chinese.

## Download

[Download VerseGlide.exe for Windows 11 x64](https://github.com/yy3403789043/VerseGlide/releases/latest/download/VerseGlide.exe) · [Release notes and checksums](https://github.com/yy3403789043/VerseGlide/releases/latest)

Run the EXE directly. No Python installation is required. On first launch it extracts components under %LOCALAPPDATA%\VerseGlide and asks whether to enable online lyrics. Use the tray menu to exit before updating. The executable is unsigned.

## Build from source

Append -Bundle to the build command below to embed the runtime.

Install 64-bit Python 3.13 and verify that `python` points to it. Extract the source and open PowerShell in the project directory. Review the script before running it.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
.\VerseGlide.exe
```

Keep the project directory intact. The build installs Pillow and Zig into a virtual environment, compiles the native overlay and Windows media helper, and downloads the AMLL metadata index from GitHub. No commercial lyrics are bundled.

Choose **Yes** at first launch for automatic lyric lookup. **No** uses local files and cached results only. Right-click the tray icon and open 播放源 (Sources) to change this later. Ctrl + Alt + L toggles temporary click-through. Right-click the tray icon to unlock or recover the overlay.

## Players and lyrics

Windows media sessions provide track metadata, playback position and supported controls. Recognized IDs include Spotify desktop and Store, Apple Music, NetEase Cloud Music, QQ Music, TIDAL, Deezer, Amazon Music and Qobuz. Availability depends on each player's Windows integration. Recognition tests do not establish compatibility with every client build. Browser and unknown sessions stay local.

With lookup enabled, VerseGlide checks local files and cache, matches AMLL metadata locally, then requests a matching TTML file from GitHub. NetEase can supply YRC or line timing via an unofficial endpoint. LRCLIB is the fallback for synchronized lines. No audio, credentials or lyric text is uploaded for lookup. GitHub receives the matched filename. NetEase receives title and artist. LRCLIB can also receive album and duration. These services can see your IP address. Respect their terms and applicable rights.

Supply your own files in `%LOCALAPPDATA%\VerseGlide\歌词` using `Artist - Title.lrc`, TTML, enhanced LRC or plaintext YRC. Translation files use matching timestamps and a language suffix, e.g. `Artist - Title.en.lrc`. Missing translations are left blank. No machine translation. Word emphasis is estimated from timing. Songs without word timing use line transitions.

The overlay samples small desktop regions for contrast and glass effects. Locking uses a mouse hook to handle right-click unlock. Settings and cached files stay in the local user profile. Exit from the tray before removing the program. Back up your own lyrics before deleting local data.

Independent project. No endorsement or affiliation with Apple, Spotify or other service providers.
