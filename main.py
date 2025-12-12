import subprocess
subprocess.run(["python", "src/collect.py"])

import glob, os
raw_files = sorted(glob.glob("data/raw/*.csv"))
if raw_files:
    last_file = raw_files[-1]
    subprocess.run(["python", "src/process.py", last_file])
