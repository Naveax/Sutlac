"""Exact near-power GF2 table, independent matrix oracle, explicit modes preserved."""
import os,pathlib,random,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v116'))
from test_v116 import build,pack,MASK
sys.path.insert(0,str(R.parent/'firin-native-v115'))
from test_v115 import source,powers,expected
def main():
    mode=os.getenv('GF2_NEAR_MODE','--gf2-field-gfni-v122')
    assert mode in ('--gf2-field-gfni-v122','--gf2-field-gfni-v122-mask')
    table_bytes=3584 if 'compact8' in mode else 7168 if 'compact4' in mode else 28672
    field='--gf2-field' in mode
    field_bytes=544
    rng=random.Random(116600);pows=powers();checks=equal=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'cc';old=p/'old';build(cc);build(old,115);src=p/'case.stc'
        def comp(compiler,label,flags):
            ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True,timeout=60)
            assert q.returncode==0,q.stderr
            return ex,q.stderr
        # Reassemble auditable inline code and compare exact bytes.
        import re
        obj=p/'blobs.o';raw=p/'blobs.bin'
        subprocess.run([os.getenv('CC','gcc'),'-c',R/'v122_gfni_blobs.S','-o',obj],check=True)
        subprocess.run(['objcopy','-O','binary','--only-section=.text',obj,raw],check=True)
        sym={line.split()[-1]:int(line.split()[0],16) for line in subprocess.check_output(['nm','-n',obj],text=True).splitlines()}
        compiler=(R.parent/'firin-native-v116'/'firin_v116.c').read_text()
        blobs={}
        for k in ('transform','guard'):
            m=re.search(r'v122_'+k+r'_code\[\]=\{([^}]+)\}',compiler)
            assert m
            blob=bytes(int(v,16) for v in m[1].split(','))
            assert blob==raw.read_bytes()[sym['v122_'+k+'_body']:sym['v122_'+k+'_end']]
            blobs[k]=blob
        print('V122_BLOB_EXACT',len(blobs['transform']),len(blobs['guard']),flush=True)
        for copies in (1,2,8):
            src.write_text(source(copies))
            ex,log=comp(cc,'new',[mode,'--gf2-near-v116-stats','--gf2-field-v116-stats'])
            assert f'V116_GF2_NEAR sites={1 if mode=="--gf2-near-v116" else copies} bytes={table_bytes}'.encode() in log,log
            if field:assert f'GF2_FIELD sites={copies} table_bytes={field_bytes} masked={int("mask" in mode)}'.encode() in log,log
            assert blobs['transform'] in ex.read_bytes()
            assert (blobs['guard'] in ex.read_bytes())==('mask' not in mode)
            ns={0,1,255,256,257,32749,MASK,0x5555555555555555}
            for k in range(8,64):
                for d in (-33,-32,-31,-19,-1,0,1,31,32,33):
                    ns.add((1<<k)+d)
            ns.update(rng.getrandbits(64) for _ in range(64))
            # Cover every signed offset at every supported exponent for
            # the new compressed table, including all correction lengths.
            if copies==1 and ('compact' in mode or 'unroll' in mode):
                ns.update((1<<k)+d for k in range(8,64) for d in range(-32,32))
            for n in sorted(ns):
                for i in (0,1,n):
                    x=rng.getrandbits(64);v=(n,i,x)
                    q=subprocess.run([ex],input=pack(v),capture_output=True,timeout=5)
                    assert (q.returncode,q.stdout,q.stderr)==(0,pack(expected(pows,copies,*v)),b''),(copies,v,q)
                    checks+=1
            if field and copies==1:
                for n in (257,32749,1<<40,0x5555555555555555,0xf0f0f0f0f0f0f0f0,MASK-33):
                    for j in range(64):
                        v=(n,0,1<<j)
                        q=subprocess.run([ex],input=pack(v),capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==(0,pack(expected(pows,copies,*v)),b''),(mode,v,q)
                        checks+=1
            for flags in ([],['--auto-v109'],['--gf2-v108'],['--gf2-window-v111=4'],['--gf2-pclmul-v112'],['--gf2-adaptive-v113'],['--gf2-general-v114'],['--gf2-cache-v115'],['--no-opt']):
                a,_=comp(old,'oldbin',flags);b,_=comp(cc,'newbin',flags)
                assert a.read_bytes()==b.read_bytes(),flags;equal+=1
            for flags in (['--gf2-v108'],['--gf2-window-v111=4'],['--gf2-pclmul-v112'],['--gf2-adaptive-v113'],['--gf2-general-v114'],['--gf2-cache-v115'],['--no-opt']):
                a,_=comp(old,'oldbin',flags);b,log=comp(cc,'newbin',[*flags,mode,'--gf2-near-v116-stats','--gf2-field-v116-stats'])
                assert b'V116_GF2_NEAR sites=0 bytes=0' in log and a.read_bytes()==b.read_bytes(),(flags,log);equal+=1
                assert b'GF2_FIELD sites=0 table_bytes=0 masked=0' in log,log
        print('GF2_NEAR_NATIVE',mode,checks,'PASS',equal,'byte_equal',flush=True)
if __name__=='__main__':main()
