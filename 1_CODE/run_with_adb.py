"""
run_with_adb.py - start any drone script with 1_CODE (where adb.exe lives) on the PATH.
The lab's scrcpy.py calls plain "adb"; in a fresh terminal Windows can't find it ("FileNotFoundError: [WinError 2]").
  python run_with_adb.py record_video.py 0.5 indoor_test
  python run_with_adb.py m06_follow.py --live --dry
"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GPU_PY = r"C:\Users\LOREN\venvs\gpu\Scripts\python.exe"   # 11.12: plain python = CPU = 5 FPS (delay test spoiled)
if os.path.exists(GPU_PY) and os.path.normcase(os.path.abspath(sys.executable)) != os.path.normcase(GPU_PY):
    import subprocess
    print("run_with_adb: switching to the GPU python (venvs\\gpu) ...")
    sys.exit(subprocess.call([GPU_PY, os.path.abspath(__file__)] + sys.argv[1:]))
if "--fullscreen" in sys.argv:                             # 11.12: DJI Fly in full screen -> settings_fullscreen.txt everywhere
    sys.argv.remove("--fullscreen")
    os.environ["DJI_LAYOUT"] = "fullscreen"
    print("run_with_adb: FULL SCREEN layout (settings_fullscreen.txt)")
os.environ["PATH"] = HERE + os.pathsep + os.environ.get("PATH", "")
os.chdir(HERE)
sys.path.insert(0, HERE)
if len(sys.argv) < 2:
    sys.exit(__doc__)
script = sys.argv[1]
sys.argv = sys.argv[1:]
runpy.run_path(os.path.join(HERE, script), run_name="__main__")
