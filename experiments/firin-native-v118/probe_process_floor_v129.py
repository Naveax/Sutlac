"""Diagnostic process floor, not a universal lower bound or scored workload."""
import hashlib,json,os,pathlib,random,statistics,struct,subprocess,tempfile,time
R=pathlib.Path(__file__).resolve().parent
V=R.parent/'firin-native-v110'
def elf(code):
    n=176+len(code)
    return (struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01',2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)
        +struct.pack('<II6Q',1,5,0,0x400000,0x400000,n,n,4096)
        +struct.pack('<II6Q',0x6474e551,6,0,0,0,0,0,16)+code)
def main():
    data=(V/'launch.c').read_bytes()
    assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()=='ea03c7090c1b1de26d3cb4088c81c69f3e7df41d'
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    body=bytearray.fromhex('4889e6 ba08000000 31c031ff 0f05 4883f808 7515 b801000000 89c7 0f05 4883f808 7509 31ff b83c000000 0f05 bf4a000000 b83c000000 0f05')
    cold=len(body)-12
    for off in [i for i,b in enumerate(body) if b==0x75]:body[off+1]=cold-off-2
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);launcher=p/'launch'
        subprocess.run([os.getenv('CC','gcc'),'-O2',V/'launch.c','-o',launcher],check=True)
        bins={}
        for label,code in [('exit',bytes.fromhex('31ffb83c0000000f05')),('push',b'\x50'+body),('entry',body),('aa',body)]:
            f=p/label;f.write_bytes(elf(code));f.chmod(0o700);bins[label]=f
        assert bins['entry'].read_bytes()==bins['aa'].read_bytes()
        for label in ['push','entry','aa']:
            for k in range(9):
                data=bytes(range(k));q=subprocess.run([bins[label]],input=data,capture_output=True,timeout=30)
                assert (q.returncode,q.stdout,q.stderr)==((0,data,b'') if k==8 else (74,b'',b''))
            with open('/dev/full','wb') as f:
                q=subprocess.run([bins[label]],input=b'12345678',stdout=f,stderr=subprocess.PIPE,timeout=30);assert q.returncode==74
        inp=p/'input';inp.write_bytes(b'12345678');keys=list(bins);rng=random.Random(129129)
        blocks=[]
        for _ in range(3):
            order=keys[:];rng.shuffle(order);v={k:[] for k in keys};w={k:[] for k in keys}
            native_order=order[:];python_orders=[]
            q=subprocess.run([launcher,inp,*[bins[k] for k in order]],capture_output=True,text=True,check=True,timeout=180)
            for line in q.stdout.splitlines():
                i,n=map(int,line.split());assert 0<=i<len(order) and n>0;v[order[i]].append(n)
            for i in range(36):
                order=keys[:];rng.shuffle(order)
                if i>=5:python_orders.append(order[:])
                for k in order:
                    start=time.perf_counter_ns();q=subprocess.run([bins[k]],input=b'12345678',capture_output=True,timeout=30);ns=time.perf_counter_ns()-start
                    assert q.returncode==0 and not q.stderr and q.stdout==(b'' if k=='exit' else b'12345678')
                    if i>=5:w[k].append(ns)
            assert all(len(x)==101 for x in v.values()) and all(len(x)==31 for x in w.values())
            blocks.append({'native_ns':v,'python_ns':w,'native_order':native_order,'python_orders':python_orders})
        summary={m:{k:statistics.median([x for b in blocks for x in b[m][k]]) for k in keys} for m in ('native_ns','python_ns')}
        provenance={'affinity':sorted(os.sched_getaffinity(0)),'launcher_source_sha1':'ea03c7090c1b1de26d3cb4088c81c69f3e7df41d',
                    'launcher_sha256':hashlib.sha256(launcher.read_bytes()).hexdigest(),
                    'binary_sha256':{k:hashlib.sha256(f.read_bytes()).hexdigest() for k,f in bins.items()}}
        report={'provenance':provenance,'head':os.getenv('EXPECTED','local'),'bootstrap':os.getenv('CC','gcc'),'cpu':pathlib.Path('/proc/cpuinfo').read_text().split('model name')[1].split('\n')[0].strip(),'kernel':os.uname().release,'blocks':blocks,'median':summary,'diagnostic_only':True}
        (R/'v129_process_floor.json').write_text(json.dumps(report,indent=2))
        print('V129_PROCESS_FLOOR',json.dumps(summary),flush=True)
if __name__=='__main__':main()
