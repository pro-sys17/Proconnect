import os
import subprocess
import sys

def build_standalone_exe():
    print("[BuildExe] Packaging ProConnect Windows Server into single standalone executable...")
    script_dir = os.path.dirname(os.path.abspath(__file__))
    main_script = os.path.join(script_dir, "main.py")

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--onefile",
        "--windowed",
        "--hidden-import=appdirs",
        "--hidden-import=jaraco.text",
        "--hidden-import=jaraco.functools",
        "--hidden-import=jaraco.context",
        "--hidden-import=jaraco.classes",
        "--hidden-import=more_itertools",
        "--hidden-import=packaging",
        "--hidden-import=keyring.backends.Windows",
        "--copy-metadata=setuptools",
        "--copy-metadata=keyring",
        "--name=ProConnect-Server",
        main_script
    ]

    print(f"[BuildExe] Running command: {' '.join(cmd)}")
    res = subprocess.run(cmd, cwd=script_dir)
    if res.returncode == 0:
        dist_path = os.path.join(script_dir, "dist", "ProConnect-Server.exe")
        print(f"[BuildExe] Packaging successful! Single Executable created at:\n{dist_path}")
    else:
        print("[BuildExe] Error packaging executable.")

if __name__ == "__main__":
    build_standalone_exe()
