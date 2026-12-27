"""Release build: original -> patched folder (+ Ultra Hard) -> CDI -> IPS/xdelta."""
import glob, subprocess, sys
def run(*a): subprocess.run([sys.executable, *a], check=True)
run('mkpatch.py')
run('ultra.py', glob.glob(r'C:\Everdr\DC\Xeno Crisis patched\*(Track 21).bin')[0])
run('mkcdi.py')
run('mkrelease.py')
