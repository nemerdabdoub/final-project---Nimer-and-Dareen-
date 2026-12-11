"""
h_reader.py - 11.12 (Dareen): read the drone HEIGHT 'H' that DJI Fly prints in FULL SCREEN (bottom-left, e.g. '0.5m').
Portrait does not show H. Uses the OCR built into Windows 10/11 (Windows.Media.Ocr) - nothing to install.
One PowerShell process stays open (start ~1 s once, then ~20 ms per read). H = height above the TAKE-OFF POINT (manual p.97),
not above the floor under the drone.
    from h_reader import HReader
    hr = HReader();  h = hr.read(phone_screen)   # metres or None
Self-test on a recording:  python h_reader.py <video.mp4>
"""
import os
import re
import subprocess
import sys
import tempfile
import threading
import time

import cv2

H_BOX = (925, 1000, 300, 700)       # top, bottom, left, right on the 2280 x 1080 full screen (H + vertical speed line)
_PS = r'''
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
$null=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime]
$null=[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$asTask=([System.WindowsRuntimeSystemExtensions].GetMethods()|?{$_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'})[0]
function Await($op,$t){$task=$asTask.MakeGenericMethod($t).Invoke($null,@($op));$task.Wait();$task.Result}
$eng=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
[Console]::Out.WriteLine("READY"); [Console]::Out.Flush()
while(($p=[Console]::In.ReadLine()) -ne $null){
 try{
  $f=Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($p)) ([Windows.Storage.StorageFile])
  $s=Await ($f.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
  $d=Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($s)) ([Windows.Graphics.Imaging.BitmapDecoder])
  $b=Await ($d.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
  $r=Await ($eng.RecognizeAsync($b)) ([Windows.Media.Ocr.OcrResult])
  $s.Dispose()
  [Console]::Out.WriteLine("TXT " + $r.Text)
 } catch { [Console]::Out.WriteLine("ERR") }
 [Console]::Out.Flush()
}
'''


def parse_h(text):
    """'0.5m O.Om/s' -> 0.5 ; the first number followed by 'm' that is not 'm/s'. OCR reads 0 as O sometimes."""
    t = text.replace("O", "0").replace("o", "0").replace(",", ".")
    m = re.search(r"(-?\d+\.\d)\s*m(?!\s*/)", t)          # DJI always prints ONE decimal: '0.5m', '12.3m'
    return float(m.group(1)) if m else None


class HReader:
    def __init__(self):
        self._dir = tempfile.mkdtemp(prefix="hread_")
        ps = os.path.join(self._dir, "ocr_loop.ps1")
        open(ps, "w", encoding="utf-8").write(_PS)
        self._p = subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1,
                                   encoding="utf-8", errors="replace")
        self._lock = threading.Lock()
        self.ok = self._p.stdout.readline().strip() == "READY"
        self.last_text = ""
        self._last = None                     # (h, time) of the last good read

    def read(self, screen):
        """screen = the whole FULL-SCREEN phone picture (BGR, 2280 x 1080). Returns H in metres or None."""
        if not self.ok or screen is None or screen.shape[1] < screen.shape[0]:
            return None
        t, b, l, r = H_BOX
        # 11.12: 4 versions tried on 98 frames: grey + inverted (white text -> dark) + 3x cubic = 93/98 plausible (best);
        # colour x2 88, soft-white 86, hard black/white 45 (breaks the letters)
        crop = cv2.resize(255 - cv2.cvtColor(screen[t:b, l:r], cv2.COLOR_BGR2GRAY), None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
        with self._lock:
            self._n = getattr(self, "_n", 0) + 1                  # a NEW file each time: Windows keeps the last one open
            path = os.path.join(self._dir, f"h{self._n % 50}.png")
            cv2.imwrite(path, crop)
            try:
                self._p.stdin.write(path + "\n")
                self._p.stdin.flush()
                line = self._p.stdout.readline().strip()
            except (OSError, ValueError):
                self.ok = False
                return None
        self.last_text = line[4:] if line.startswith("TXT ") else ""
        h = parse_h(self.last_text)
        now = time.time()
        if h is not None and (abs(h) > 30 or (self._last is not None and abs(h - self._last[0]) > 2.0 + 2.0 * (now - self._last[1]))):
            return None                       # impossible jump (> 2 m/s climb) = misread
        if h is not None:
            self._last = (h, now)
        return h

    def close(self):
        try:
            self._p.stdin.close()
            self._p.terminate()
        except Exception:
            pass


if __name__ == "__main__":
    hr = HReader()
    print("OCR ready:", hr.ok)
    for v in sys.argv[1:]:
        c = cv2.VideoCapture(v)
        fps, n = c.get(cv2.CAP_PROP_FPS) or 30, int(c.get(cv2.CAP_PROP_FRAME_COUNT))
        for i in range(0, n, int(fps)):
            c.set(cv2.CAP_PROP_POS_FRAMES, i)
            ok, f = c.read()
            if ok:
                t0 = time.perf_counter()
                h = hr.read(f)
                print(f"{i / fps:5.1f} s  H = {h}  ('{hr.last_text}', {1000 * (time.perf_counter() - t0):.0f} ms)")
    hr.close()
