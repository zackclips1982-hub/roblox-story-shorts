"""Second half of the installer, the same on every system. install.ps1 / install.sh prepare Python and start it.
Safe to run again: finished steps are skipped and broken ones are repaired.
Options: --models DIR (use already downloaded models, still hash checked)  --no-test"""
import sys, os, json, time, shutil, hashlib, platform, subprocess, argparse
from pathlib import Path
SRC = Path(__file__).resolve().parent
DATA = Path(os.environ.get('RSS_DATA') or Path.home()/'.roblox-story-shorts')
SKILL = Path(os.environ.get('CLAUDE_CONFIG_DIR') or Path.home()/'.claude')/'skills'/'roblox-story-shorts'
SHORTS = Path(os.environ.get('RSS_SHORTS') or Path.home()/'RobloxStoryShorts')
MODEL = ('kokoro-v1.0.onnx', 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx', '7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5')
WHISPER = 'models--Systran--faster-whisper-base.en'
SHIP = 'SKILL.md reference.md run.py setup.py install.ps1 install.sh Install.cmd requirements.txt version.json LICENSE THIRD_PARTY_NOTICES.md engine presets assets examples'.split()
WIN = os.name == 'nt'; T0 = time.time()

def step(n, s): print(f'[{n}/7] {s}', flush=True)
def fail(what, fix): sys.exit(f'\nINSTALL FAILED: {what}\nFIX: {fix}\nThen run the installer again: finished steps are kept.')
def path_add(*d): os.environ['PATH'] = os.pathsep.join([str(x) for x in d]+[os.environ.get('PATH', '')])
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        while b := f.read(1 << 22): h.update(b)
    return h.hexdigest()
def quiet(*c, **k):
    try: return subprocess.run(c, capture_output=True, text=True, errors='replace', **k)
    except (OSError, subprocess.TimeoutExpired): return subprocess.CompletedProcess(c, 1, '', '')
def have_ffmpeg(): return quiet('ffprobe', '-version').returncode == 0 and quiet('ffmpeg', '-version').returncode == 0
def pip(*a):
    r = subprocess.run([shutil.which('uv') or 'uv', 'pip', 'install', '--python', sys.executable, *a])
    return r.returncode == 0

def hardware():
    ram = 0.
    try:
        if WIN:
            import ctypes
            class M(ctypes.Structure): _fields_ = [('n', ctypes.c_ulong), ('l', ctypes.c_ulong)]+[(f'x{i}', ctypes.c_ulonglong) for i in range(7)]
            m = M(); m.n = ctypes.sizeof(m); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); ram = m.x0/2**30
        else: ram = os.sysconf('SC_PAGE_SIZE')*os.sysconf('SC_PHYS_PAGES')/2**30
    except (OSError, ValueError, AttributeError): pass
    DATA.mkdir(parents=True, exist_ok=True); free = shutil.disk_usage(DATA).free/2**30
    print(f'      {platform.system()} {platform.release()} {platform.machine()}, {os.cpu_count()} threads, {ram:.0f} GB memory, {free:.0f} GB free', flush=True)
    if free < 3 and not (DATA/'models'/MODEL[0]).exists(): fail('less than 3 GB of free disk space', 'free some space, or set RSS_DATA to a folder on another disk')
    return dict(system=platform.system(), machine=platform.machine(), threads=os.cpu_count(), memory_gb=round(ram, 1))

def ffmpeg():
    path_add(DATA/'bin')
    if WIN:  # winget changes PATH only for new terminals
        import winreg
        for root, key in ((winreg.HKEY_CURRENT_USER, 'Environment'), (winreg.HKEY_LOCAL_MACHINE, r'SYSTEM\CurrentControlSet\Control\Session Manager\Environment')):
            try: os.environ['PATH'] += os.pathsep+os.path.expandvars(winreg.QueryValueEx(winreg.OpenKey(root, key), 'Path')[0])
            except OSError: pass
    else: path_add('/opt/homebrew/bin', '/usr/local/bin')
    if have_ffmpeg(): return
    print('      installing FFmpeg', flush=True)
    if WIN and shutil.which('winget'): quiet('winget', 'install', '--id', 'Gyan.FFmpeg', '-e', '--silent', '--accept-package-agreements', '--accept-source-agreements'); path_add(Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Links')
    elif shutil.which('brew'): quiet('brew', 'install', 'ffmpeg')
    elif shutil.which('apt-get') and (os.geteuid() == 0 or quiet('sudo', '-n', 'true').returncode == 0):
        s = [] if os.geteuid() == 0 else ['sudo', '-n']; quiet(*s, 'apt-get', 'update'); quiet(*s, 'apt-get', 'install', '-y', 'ffmpeg')
    if have_ffmpeg(): return
    if pip('static-ffmpeg'):  # no administrator rights needed
        r = quiet(sys.executable, '-c', 'from static_ffmpeg import run; print(*run.get_or_fetch_platform_executables_else_raise(), sep="\\n")'); f = r.stdout.strip().splitlines()[-2:]; (DATA/'bin').mkdir(exist_ok=True)
        for p in f:
            q = Path(p)
            if q.exists(): shutil.copy2(q, DATA/'bin'/q.name)
    if not have_ffmpeg(): fail('FFmpeg could not be installed', 'install FFmpeg yourself (https://ffmpeg.org/download.html) so that "ffmpeg" and "ffprobe" work in a terminal')

def fetch(url, out):
    if shutil.which('curl'): return subprocess.run(['curl', '-fL', '--retry', '8', '--retry-delay', '3', '-C', '-', '-sS', '-o', str(out), url]).returncode == 0
    import urllib.request, ssl
    try: import certifi; ctx = ssl.create_default_context(cafile=certifi.where())
    except ImportError: ctx = None
    try:
        with urllib.request.urlopen(url, context=ctx) as r, open(out, 'wb') as f: shutil.copyfileobj(r, f)
        return True
    except OSError: return False

def models(local):
    M = DATA/'models'; M.mkdir(parents=True, exist_ok=True); f = M/MODEL[0]
    if local:
        if not f.exists() and (local/MODEL[0]).exists(): shutil.copy2(local/MODEL[0], f)
        if not (M/WHISPER).exists() and (local/WHISPER).exists(): shutil.copytree(local/WHISPER, M/WHISPER)
    if not f.exists() or sha(f) != MODEL[2]:
        print('      downloading the voice model (310 MB)', flush=True); part = M/(MODEL[0]+'.part'); f.unlink(missing_ok=True)
        for _ in range(3):
            if fetch(MODEL[1], part) and sha(part) == MODEL[2]: os.replace(part, f); break
            if part.exists() and part.stat().st_size >= 325_000_000: part.unlink()
        else: fail('the voice model could not be downloaded', 'check the internet connection')
    os.environ['HF_HUB_DISABLE_SYMLINKS_WARNING'] = '1'
    code = "import sys; from faster_whisper import WhisperModel; WhisperModel('base.en', device='cpu', compute_type='int8', download_root=sys.argv[1])"
    for n in range(3):
        if subprocess.run([sys.executable, '-c', code, str(M)]).returncode == 0: return
        time.sleep(3); shutil.rmtree(M/WHISPER, ignore_errors=True)
    fail('the word-timing model could not be downloaded', 'check the internet connection')

def copy_skill():
    if SRC == SKILL.resolve(): return
    if (SKILL/'SKILL.md').exists():
        b = DATA/'backup'; shutil.rmtree(b, ignore_errors=True); shutil.copytree(SKILL, b, ignore=shutil.ignore_patterns('.git', '__pycache__'))
    SKILL.mkdir(parents=True, exist_ok=True)
    for n in SHIP:
        s = SRC/n
        if s.is_dir(): shutil.rmtree(SKILL/n, ignore_errors=True); shutil.copytree(s, SKILL/n, ignore=shutil.ignore_patterns('__pycache__'))
        elif s.exists(): shutil.copy2(s, SKILL/n)

def main():
    A = argparse.ArgumentParser(); A.add_argument('--models', type=Path); A.add_argument('--no-test', action='store_true'); a = A.parse_args(); V = json.loads((SRC/'version.json').read_text('utf8'))
    print(f'Roblox Story Shorts {V["version"]}', flush=True); path_add(Path.home()/'.local/bin')
    step(1, 'Computer'); hw = hardware()
    step(2, 'Python packages')
    if not (pip('-q', '-r', str(SRC/'requirements.txt')) or pip('-q', '--refresh', '-r', str(SRC/'requirements.txt'))): fail('Python packages could not be installed', 'check the internet connection; supported: Windows x64, Linux x64, macOS on Apple silicon')
    step(3, 'FFmpeg'); ffmpeg()
    step(4, 'Voice and word-timing models'); models(a.models)
    step(5, f'Skill files > {SKILL}'); copy_skill()
    for d in ('Shorts', 'drafts'): (SHORTS/d).mkdir(parents=True, exist_ok=True)
    cf = DATA/'config.json'; c = json.loads(cf.read_text('utf8')) if cf.exists() else {}; c.update(hw, version=V['version'], home=str(SHORTS), path=[str(DATA/'bin')]+[str(Path(p).parent) for p in {shutil.which('ffmpeg'), shutil.which('ffprobe')}]); cf.write_text(json.dumps(c, indent=1), 'utf8')
    step(6, 'Benchmark')
    rc = subprocess.run([sys.executable, str(SKILL/'run.py'), 'benchmark']).returncode
    if rc: fail(f'the graphics test did not run (exit code {rc})', 'update the graphics driver (OpenGL 3.3 is needed). On Linux also: sudo apt-get install -y libegl1 libgl1-mesa-dri')
    step(7, 'Test video')
    if not a.no_test and subprocess.run([sys.executable, str(SKILL/'run.py'), 'selftest']).returncode: fail('the test video did not pass its checks', 'read the message above and docs/TROUBLESHOOTING.md in the repository')
    print(f'\nINSTALLED {V["version"]} in {time.time()-T0:.0f} s\nSKILL {SKILL/"SKILL.md"}\nPYTHON {sys.executable}\nVIDEOS {SHORTS}\nNEXT Read the SKILL file above and follow "make the next video".', flush=True)
if __name__ == '__main__': main()
