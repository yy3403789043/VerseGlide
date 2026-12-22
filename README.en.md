# VerseGlide · 词漾

[中文](README.md) · [Privacy](PRIVACY.md) · [License](LICENSE)

**Lyrics float above your work. Clicks go straight through.** VerseGlide is a borderless Windows overlay with a fully transparent background. Lock the lyrics to keep working underneath them. The text switches between white and black as the window behind it changes.

Follow Apple Music, Spotify, NetEase Cloud Music, QQ Music and other Windows media sessions with word-by-word highlights and smooth scrolling inspired by Apple Music’s full-screen lyrics.

[**Download for Windows 11 x64**](https://github.com/yy3403789043/VerseGlide/releases/latest/download/VerseGlide.exe) · [Release notes](https://github.com/yy3403789043/VerseGlide/releases/latest) · Single EXE · Simplified Chinese interface

![Clicks on top of the lyrics complete tasks in the window below. White text turns black when the task list switches to light mode.](docs/images/work.gif)

**Watch the task status on the right.** Two clicks over the words check off two rows. Switching the task list to light mode changes the lyric color without changing the wallpaper.

- **Fully transparent.** No frame, background panel or persistent buttons cover the window below.
- **Click-through lock.** Left clicks and scrolling reach the app underneath. Hovering keeps controls hidden and dragging leaves the lyrics in place. Right-click the lyrics or tray icon to unlock.
- **Automatic contrast.** VerseGlide samples the actual screen behind the lyrics. Text stays white on most backgrounds and turns black on near-white surfaces.

*This demo uses a local test checklist and simulated clicks. VerseGlide renders the lyrics and Windows identifies the window at each click point.*

## Settings and customization

Right-click the lyrics or tray icon. In 歌词 (Lyrics), adjust size, spacing, alignment, translation and motion. In 外观 (Appearance), set the font, color and blur. Choose 透明 (Transparent) and color A for automatic contrast, or select glass or a solid fill.

![Native settings showing layout, locked transparent mode with automatic color, and glass with opacity and frost sliders](docs/images/settings.png)

*Left to right — lyric layout, locked transparent mode and adjustable frosted glass.*

## Follow each word

![Word highlights sweep across letters, held notes glow and the translation scrolls with the next line](docs/images/lyrics.gif)

- **Animated lyrics.** Highlights travel across individual letters and characters. Held notes lift, expand and glow as surrounding lines slide out of focus.
- **Live playback sync.** The overlay checks the player’s timeline as you pause, resume or seek. Animated dots mark the intro and the last line stays visible through the outro.
- **Automatic player detection.** With online lookup enabled, VerseGlide can find lyrics through AMLL, NetEase Cloud Music and LRCLIB. Tracks with word timestamps get animated highlights. Line-timed lyrics fade in one line at a time.

## Hover for playback controls when unlocked

![Chinese lyrics above the track title, seek bar, volume and playback controls](docs/images/controls.png)

Captured from the VerseGlide renderer using original sample lyrics. Gradients illustrate the transparent overlay. Controls and synchronization depend on the player’s Windows media session. VerseGlide is an independent project unaffiliated with Apple.

## Download

Run the EXE directly. No Python installation is required. On first launch it extracts components under %LOCALAPPDATA%\VerseGlide and asks whether to enable online lyrics. Use the tray menu to exit before updating. The executable is unsigned.

Choose **Yes** at first launch for automatic lyric lookup. **No** uses local files and cached results only. Right-click the tray icon and open 播放源 (Sources) to change this later. Ctrl + Alt + L toggles temporary click-through. Right-click the tray icon to unlock or recover the overlay.

## Players and lyrics

Windows media sessions provide track metadata, playback position and supported controls. Recognized IDs include Spotify desktop and Store, Apple Music, NetEase Cloud Music, QQ Music, TIDAL, Deezer, Amazon Music and Qobuz. Availability depends on each player's Windows integration. Recognition tests do not establish compatibility with every client build. Browser and unknown sessions stay local.

VerseGlide checks the active player’s subfolder first. For NetEase Cloud Music, its own enabled provider comes next. Shared local files and enabled caches take precedence over other online sources. Usable line timing is preserved even when another provider has word timing. The app does not read private player caches or reconstruct missing lyrics.

If needed and enabled, online lookup uses a local AMLL index to request a matching TTML file from GitHub. NetEase can supply YRC or line timing via an unofficial endpoint. LRCLIB is the fallback for synchronized lines. No audio, credentials or lyric text is uploaded for lookup. GitHub receives the matched filename. NetEase receives title and artist. LRCLIB can also receive album and duration. These services can see your IP address. Respect their terms and applicable rights.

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

Keep the project directory intact. The build installs Pillow and Zig into a virtual environment, compiles the native overlay and Windows media helper, and downloads the AMLL metadata index from GitHub. No commercial lyrics are bundled.
