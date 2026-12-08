"""Minimal measurement helpers, deliberately no profile training API."""
import hashlib,os,pathlib,platform,struct,subprocess
def digest(path):return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
def host():
    info=pathlib.Path('/proc/cpuinfo').read_text().splitlines()
    return {'machine':platform.machine(),'kernel':platform.release(),
            'cpu':next(x.split(':',1)[1].strip() for x in info if x.startswith('model name')),
            'vendor':next(x.split(':',1)[1].strip() for x in info if x.startswith('vendor_id')),
            'flags':next(x.split(':',1)[1].split() for x in info if x.startswith('flags')),
            'boot':pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
            'affinity':sorted(os.sched_getaffinity(0))}
def pack(words):
    if not isinstance(words,list) or len(words)>64 or any(type(x)!=int or not 0<=x<2**64 for x in words):raise ValueError('invalid input words')
    return struct.pack('<'+'Q'*len(words),*words)
def run(exe,data,timed,expected=None):
    q=subprocess.run([str(exe)],input=data,capture_output=True,timeout=30)
    if q.returncode or q.stderr or len(q.stdout)!=(16 if timed else 8):
        raise RuntimeError(f'invalid execution {exe}: {q.returncode}, {q.stderr!r}, {q.stdout!r}')
    if expected is not None and q.stdout[:8]!=expected:raise RuntimeError(f'checksum mismatch {exe}')
    return struct.unpack_from('<Q',q.stdout,8)[0] if timed else q.stdout
