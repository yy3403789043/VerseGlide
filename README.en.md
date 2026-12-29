# VerseGlide · 词漾

[**Download · Windows 11 x64**](https://github.com/yy3403789043/VerseGlide/releases/latest/download/VerseGlide.exe) · [中文](README.md) · [More languages](README.md#languages) · [Release notes](https://github.com/yy3403789043/VerseGlide/releases/latest) · [MIT](LICENSE)

**Floating lyrics for Windows, wherever you want them.** Drag the transparent overlay across your desktop, resize it from a corner, then right-click to change the font, pick a color or lock it in place.

![Drag and resize the lyrics, open settings, change the color and lock the overlay](docs/images/en/desktop.gif)

*Rendered with VerseGlide v0.1.2 in English using original lyrics, a simulated desktop and pointer. The smaller Chinese text demonstrates lyric translation.*

## Word-by-word sync

VerseGlide follows Apple Music, Spotify, NetEase Cloud Music, QQ Music, TIDAL and other players that support Windows media sessions. Inspired by Apple Music’s full-screen lyrics, highlights sweep across each word, held notes lift and glow, and surrounding lines soften as they scroll.

![Timed highlights, held notes and bilingual scrolling](docs/images/en/lyrics.gif)

Lyrics follow the player as you pause, resume or seek. Word timestamps enable animated highlights. Line-timed lyrics keep their original text and timing. Dots mark instrumental breaks, and the last line stays visible through the outro.

## Customize your overlay

Right-click the lyrics or tray icon to open settings. Choose a transparent, frosted or solid background. Adjust type, spacing, alignment and motion. Choose from 12 translation languages when translations are available.

![Layout, transparency and frosted glass](docs/images/en/settings.png)

**App language** follows the Windows display language and falls back to English. Right-click the tray icon and select **Language** at the bottom of settings. Changes apply immediately and persist after restart. This leaves the original lyrics and translation language unchanged.

简体中文 · 繁體中文 · English · 日本語 · 한국어 · Español · Português

![App language, translation language and sources](docs/images/en/languages.png)

## Hover to control playback

Hover over unlocked lyrics to reveal the track, timeline and playback buttons. Move away to hide the controls. Available actions depend on the player.

![English lyrics and playback controls](docs/images/en/controls.png)

## Click-through and automatic contrast

Lock the overlay to let clicks and scrolling reach the app underneath. Right-click the lyrics or tray icon to unlock. Select color **A** for white text on most backgrounds and black text over near-white windows.

![Simulated clicks on a checklist beneath the lyrics and a change of theme](docs/images/en/work.gif)

## Download

Run the EXE directly. No Python installation is required. On first launch it extracts components under %LOCALAPPDATA%\VerseGlide and asks whether to enable online lyrics. Use the tray menu to exit before updating. The executable is unsigned.

Choose **Yes** at first launch for automatic lyric lookup. **No** uses local files and cached results only. Right-click the tray icon and open **Sources** to change this later. Ctrl + Alt + L toggles temporary click-through. Right-click the tray icon to unlock or recover the overlay.

### Apple Music lyrics

With online lookup enabled and Apple Music for Windows installed, VerseGlide asks separately for permission to load Apple Music lyrics on launch or upgrade. Choose **Yes** once or right-click the tray icon and enable **Sources → Auto-load Apple Music lyrics**. Look for **Apple Music** under **More** to confirm the source.

After checking your player-specific files, VerseGlide matches timed lyrics in the local Apple Music client. If they are missing during playback, it may briefly open the lyrics panel, then tries to restore the previous panel or queue. It skips this step while paused, in local-only mode or when usable native lyrics are already available. Late native lyrics replace temporary fallback results, preserving the original script, line breaks, timing and available translations. Client updates, missing controls, catalog coverage and connectivity can affect availability. See [Privacy](PRIVACY.md#apple-music-for-windows).

## Players and lyrics

**No lyrics with NetEase Cloud Music?** Turn on SMTC in the player under Settings → System to share playback metadata with Windows and compatible apps. If the player omits its position, VerseGlide checks the latest local playback record in read-only mode. When the track matches, it uses the progress bar in the main NetEase window to follow seeks while playing or paused.

Tested in the standard library and lyrics views of NetEase Cloud Music 3.1.44 for Windows. When the player is minimized, hidden in the tray or uses an unrecognized layout, VerseGlide keeps time from its last known position, freezes on pause and checks again when the window returns. The bar updates in one-second steps. Playback speed, custom skins and other versions may affect accuracy. See [Privacy](PRIVACY.md).

Windows media sessions provide track metadata, playback position and supported controls. Recognized IDs include Spotify desktop and Store, Apple Music, NetEase Cloud Music, QQ Music, TIDAL, Deezer, Amazon Music and Qobuz. Availability depends on each player's Windows integration. Recognition tests do not establish compatibility with every client build. Browser and unknown sessions stay local.

VerseGlide checks the active player’s subfolder first. For Apple Music and NetEase Cloud Music, the player's own enabled source comes next. Shared local files and enabled caches take precedence over other online sources. Usable line timing is preserved even when another provider has word timing.

If needed and enabled, online lookup uses a local AMLL index to request a matching TTML file from GitHub. NetEase can supply YRC or line timing via an unofficial endpoint. LRCLIB is the fallback for synchronized lines. No audio, credentials or lyric text is uploaded for lookup. GitHub receives the matched filename. NetEase receives the matched track ID or a title and artist search. LRCLIB can also receive album and duration. These services can see your IP address. Respect their terms and applicable rights.

For player-specific lyrics, create a subfolder named after the player and put your own timed lyrics and translations there. For example, `歌词\Apple Music\Artist - Title.ttml` applies only to Apple Music. Supply shared files in `%LOCALAPPDATA%\VerseGlide\歌词` using `Artist - Title.lrc`, TTML, enhanced LRC or plaintext YRC. Translation files use matching timestamps and a language suffix, e.g. `Artist - Title.en.lrc`. Missing translations are left blank. No machine translation. Word emphasis is estimated from timing. Songs without word timing use line transitions.

The overlay samples small desktop regions for contrast and glass effects. Locking uses a mouse hook to handle right-click unlock. Settings and cached files stay in the local user profile. Exit from the tray before removing the program. Back up your own lyrics before deleting local data.

Independent project. No endorsement or affiliation with Apple, Spotify or other service providers.

## Build from source

Append -Bundle to the build command below to embed the runtime.

Install 64-bit Python 3.13 and verify that `python` points to it. Extract the source and open PowerShell in the project directory. Review the script before running it.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
.\VerseGlide.exe
```

Keep the project directory intact. The build installs Pillow and Zig into a virtual environment, compiles the native overlay, Windows media helper and optional Apple Music panel helper, and downloads the AMLL metadata index from GitHub. No commercial lyrics are bundled.
