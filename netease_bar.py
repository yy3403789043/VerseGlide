"""Local NetEase playhead. Only the narrow transport strip is read back from GDI."""
import ctypes as c
from ctypes import wintypes as w
import os
import struct
import threading
import time
from fallback import norm

# NetEase 3.x uses the same bottom transport in the library and lyrics view.
# All dimensions below are logical pixels. The filled portion can be a gradient.
BOTTOM = 82
RADIUS = 8

def distance(a, b):
    return max(abs((a & 255) - (b & 255)),
               abs(((a >> 8) & 255) - ((b >> 8) & 255)),
               abs(((a >> 16) & 255) - ((b >> 16) & 255)))

def white(v):
    return min(v & 255, (v >> 8) & 255, (v >> 16) & 255) >= 251

def thumb(line, width, scale):
    """A hovered handle extends above the rail and the smaller cue marks."""
    mid = line(0)
    offset = round(5.5 * scale)
    radius = round(((RADIUS * scale)**2 - offset**2)**.5)
    step = max(1, round(4 * scale))
    for y in (offset, -offset):
        probe = line(y)
        x = 0
        while x < width:
            if not white(probe[x]):
                x += step
                continue
            start = x
            while start and white(probe[start-1]):
                start -= 1
            while x < width and white(probe[x]):
                x += 1
            end = x
            x += step
            if not radius - scale <= end - start <= 15 * scale:
                continue
            if start == 0:
                pos = max(0, end - radius)
            elif end == width:
                pos = min(width, start + radius)
            elif end - start >= 8 * scale:
                pos = (start + end) / 2
            else:
                continue
            # A toolbar icon or other white content above a thin rail is
            # not a handle. Its whole middle must be white through the rail.
            span = round(5 * scale)
            if all(white(mid[max(0, min(width-1, int(pos) + dx))])
                   for dx in (-span, 0, span)):
                return pos

def edge(row, above, below, scale):
    """Return the filled edge in device pixels. Reject sidebar edges and cue dots."""
    width = len(row)
    tail = width - 1
    empty = row[tail]
    step = max(1, round(2 * scale))
    x = tail
    # The unplayed rail is nearly flat. A bookmark on it can be brighter
    # than the progress bar but is too short to be a continuous fill.
    while x >= 0:
        if distance(row[x], empty) >= 34:
            back = max(x // 2, x - round(12 * scale))
            mid = (x + back) // 2
            if distance(row[back], empty) >= 24 and distance(row[mid], empty) >= 23:
                break
        x -= 1 if x < 2 * step else step
    if x < 0:
        return None
    while x < tail and distance(row[x + 1], empty) >= 34:
        x += 1
    x += 1
    # The last pixel can still be painted on a full rail. A smooth
    # gradient by itself must never masquerade as the unplayed tail.
    if distance(row[max(x//2, x-step)], row[min(tail, x+step)]) < 20:
        return None
    # A cue dot straddling the boundary obscures up to its own diameter.
    for probe in (x, x-1):
        if white(row[probe]):
            left, right = probe, probe + 1
            while left and white(row[left-1]):
                left -= 1
            while right < width and white(row[right]):
                right += 1
            if right - left <= 4 * scale:
                if left and distance(row[left-1], empty) < 12:
                    x = left
                    while x > 0 and distance(row[x-1], empty) < 12:
                        x -= 1
                elif right < width and distance(row[right], empty) >= 34:
                    x = right
                    while x < width and distance(row[x], empty) >= 34:
                        x += 1
                else:
                    x = (left + right) / 2
            break
    if not 0 < x < width:
        return None
    # Check the contrast above and below more than one point on the bar.
    # A window divider, page transition or modal is not a progress update.
    valid = 0
    for ratio in (.54, .73, .90):
        j = int(x * ratio) if x <= 22 * scale else min(int(x * ratio), int(x - 11 * scale))
        color = row[j]
        if (distance(color, empty) >= 22 and
                max(distance(color, above[j]), distance(color, below[j])) >= 21):
            valid += 1
    return x if valid >= 2 else None

def empty_rail(line, width, scale):
    # Zero is a real seek destination. Require a thin flat unplayed rail
    # at the expected height. Do not treat a blank frame as time zero.
    a, b = line(0), line(1)
    left, right = line(-round(6*scale)), line(round(6*scale))
    color = a[width // 2]
    if not (10 <= (color & 255) <= 250) or white(color):
        return False
    valid = 0
    for n in range(1, 16):
        x = n * width // 16
        if max(distance(color,a[x]),distance(color,b[x])) > 4:
            continue
        hi, lo = sorted((distance(color,left[x]), distance(color,right[x])), reverse=True)
        if 5 <= hi <= 48 and lo >= 1:
            valid += 1
    if valid < 12:
        return False
    # A small, genuine leading fill should be measured rather than discarded.
    return distance(a[max(1,round(scale))], color) <= 9

def locate(pixels, width, scale):
    """Read a pair of lines through the rail, without assuming a theme color."""
    center = len(pixels) // width // 2
    def line(offset):
        start = (center + offset) * width
        return pixels[start:start+width]
    margin = round(8 * scale)
    if center < margin or width < 300:
        return None
    pos = thumb(line, width, scale)
    if pos is not None:
        # Require the rail as well as a handle. A white icon on an
        # unrelated flat panel at the same height is not a seek.
        middle, above, below = line(0), line(margin), line(-margin)
        visible = 0
        for i in range(1, 16):
            x = width * i // 16
            if max(distance(middle[x], above[x]), distance(middle[x], below[x])) >= 4:
                visible += 1
        if visible >= 11:
            return pos / width
        return None
    if empty_rail(line, width, scale):
        return 0.0
    top, bottom = line(-margin), line(margin)
    for y in (0, -round(2 * scale), round(2 * scale)):
        a = edge(line(y), top, bottom, scale)
        if a is None:
            continue
        for adjacent in (y+1, y-1):
            b = edge(line(adjacent), top, bottom, scale)
            if b is not None and abs(a-b) <= max(2, 2 * scale):
                return (a + b) / (2 * width)
    return None

# Private DLL wrappers avoid changing ctypes signatures used by the renderer.
P = c.c_void_p
u = c.WinDLL('user32', winmode=0x800)
g = c.WinDLL('gdi32', winmode=0x800)
kernel = c.WinDLL('kernel32', winmode=0x800)
for fn in (u.FindWindowExW, u.GetDC, u.GetForegroundWindow, u.SetThreadDpiAwarenessContext,
           g.CreateCompatibleDC, g.CreateCompatibleBitmap, g.SelectObject, kernel.OpenProcess):
    fn.restype = P

def is_player(hwnd):
    pid = w.DWORD()
    u.GetWindowThreadProcessId(hwnd, c.byref(pid))
    process = P(kernel.OpenProcess(0x1000, False, pid))  # query image name only
    if not process:
        return False
    try:
        name = c.create_unicode_buffer(1024)
        size = w.DWORD(len(name))
        return bool(kernel.QueryFullProcessImageNameW(process, 0, name, c.byref(size))
                    and os.path.basename(name.value).lower() == 'cloudmusic.exe')
    finally:
        kernel.CloseHandle(process)

def player_window(titles):
    hwnd = P()
    text = c.create_unicode_buffer(1024)
    for _ in range(16):
        hwnd = P(u.FindWindowExW(None, hwnd, 'OrpheusBrowserHost', None))
        if not hwnd:
            break
        if not u.IsWindowVisible(hwnd) or u.IsIconic(hwnd):
            continue
        if not u.GetWindowTextW(hwnd, text, len(text)):
            continue
        if norm(text.value) in titles and is_player(hwnd):
            return hwnd

def geometry(hwnd):
    rect = w.RECT()
    if (not hwnd or not u.IsWindowVisible(hwnd) or u.IsIconic(hwnd) or
            not u.GetClientRect(hwnd, c.byref(rect))):
        return None
    width, height = rect.right, rect.bottom
    scale = u.GetDpiForWindow(hwnd) / 96
    if not (.75 <= scale <= 5 and width >= 400 * scale and height >= 240 * scale):
        return None
    if width * height > 16777216:
        return None
    return width, height, scale

def read_bar(hwnd, dims):
    """Use the player window, never the desktop. No screen image is saved."""
    width, height, scale = dims
    center = height - round(BOTTOM * scale)
    margin = round(12 * scale)
    rows = 2 * margin + 1
    if center < margin or center + margin >= height or u.IsHungAppWindow(hwnd):
        return None
    dc = P(u.GetDC(hwnd))
    if not dc:
        return None
    dest = bitmap = old = None
    try:
        dest = P(g.CreateCompatibleDC(dc))
        bitmap = P(g.CreateCompatibleBitmap(dc, width, height))
        if not dest or not bitmap:
            return None
        old = P(g.SelectObject(dest, bitmap))
        if not old or geometry(hwnd) != dims or not u.PrintWindow(hwnd, dest, 3):
            return None
        g.SelectObject(dest, old)
        old = None
        # Only copy the band around the transport into Python. DIB rows
        # are bottom-up. The edge test is symmetric about the middle row.
        info = c.create_string_buffer(struct.pack('<IiiHH24x', 40, width, height, 1, 32))
        buf = c.create_string_buffer(width * rows * 4)
        start = height - center - margin - 1
        if g.GetDIBits(dest, bitmap, start, rows, buf, info, 0) != rows:
            return None
        return locate(memoryview(buf).cast('B').cast('I'), width, scale)
    finally:
        if old:
            g.SelectObject(dest, old)
        if bitmap:
            g.DeleteObject(bitmap)
        if dest:
            g.DeleteDC(dest)
        u.ReleaseDC(hwnd, dc)

# PrintWindow may wait for the client. Keep it off both the event loop and
# the animation thread. At most one worker exists, even across rapid skips.
_request = _result = _worker = None
_guard = threading.Lock()

def sample(token, titles, playing, duration, notify=None):
    global _request, _worker
    with _guard:
        _request = (token, titles, playing, duration, notify, time.monotonic())
        if not _worker or not _worker.is_alive():
            _worker = threading.Thread(target=_run, name='NetEase transport', daemon=True)
            _worker.start()
        if _result and _result[0] is token:
            return _result[1]

def _run():
    global _worker, _result, _request
    u.SetThreadDpiAwarenessContext(P(-4))
    owner = hwnd = previous = pointer = None
    next_check = next_read = fast_until = last_read = 0
    foreground = False
    while True:
        now = time.monotonic()
        with _guard:
            token, titles, playing, duration, notify, requested = _request
            if now - requested > 1.6:
                _worker = _result = _request = None
                return
        try:
            if owner is not token:
                owner, hwnd, previous, pointer = token, None, None, None
                next_check = next_read = fast_until = 0
            if now >= next_check:
                hwnd = player_window(titles)
                next_check = now + (1 if hwnd else .3)
            dims = geometry(hwnd)
            if not dims:
                previous = pointer = hwnd = None
                next_read = 0
                time.sleep(.12)
                continue
            width, height, scale = dims
            front = u.GetForegroundWindow() == hwnd.value
            if front and not foreground:
                next_read = 0
                fast_until = now + 1.5
            foreground = front
            # Mouse proximity only schedules observations. Never treat a
            # pointer location, hover preview or click as a playback time.
            cursor = w.POINT()
            near = (front and u.GetCursorPos(c.byref(cursor)) and
                    u.ScreenToClient(hwnd, c.byref(cursor)) and
                    0 <= cursor.x < width and
                    abs(height - cursor.y - BOTTOM * scale) <= 14 * scale)
            here = (cursor.x, cursor.y, u.GetAsyncKeyState(1) < 0) if near else None
            if here != pointer:
                pointer = here
                fast_until = now + 1.45
                next_read = min(next_read, now)
            if (now >= next_read or token.confirm) and now - last_read >= .11:
                last_read = now
                verified = player_window(titles)
                if not verified or verified.value != hwnd.value:
                    hwnd = None
                    continue
                ratio = read_bar(hwnd, dims)
                stamp = time.monotonic()
                if ratio is not None and stamp - now < .35 and geometry(hwnd) == dims:
                    report = (stamp, ratio, width / scale)
                    if previous:
                        jump = (ratio - previous[1]) * duration
                        elapsed = (stamp - previous[0]) * 1000 if playing else 0
                        if abs(jump) > 250 and abs(jump-elapsed) > 1350:
                            fast_until = stamp + 2.2
                    else:
                        fast_until = stamp + 1.5
                    previous = report
                    with _guard:
                        current = _request[0] is token
                        if current:
                            _result = (token, report)
                    if current and notify:
                        notify(None, None)
                normal = (1.05 if playing else 1.8) if front else 3.0
                next_read = stamp + (.115 if stamp < fast_until else normal)
            time.sleep(.045 if front or now < fast_until else .12)
        except (AttributeError, OSError, ValueError, OverflowError, RuntimeError):
            hwnd = None
            time.sleep(.35)
