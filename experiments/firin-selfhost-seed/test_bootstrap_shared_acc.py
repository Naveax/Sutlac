"""Slice 78: shared head/tail accumulator and packed continuation loop."""
import hashlib,pathlib,random,subprocess,sys,tempfile
from test_bootstrap_slices import MAX,pack,run
from test_bootstrap_hash_intern import frame,longname,oracle,bucket
from test_full_bootstrap_slice import lex_oracle
ROOT=pathlib.Path(__file__).parent
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB1278)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);em=t/"emitter";old=t/"parent";new=t/"candidate";seed=t/"seed";rebuilt=t/"rebuilt"
        subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/"emit_bootstrap_mask_home_io.stc",em],check=True,timeout=65)
        def put(path,blob):path.write_bytes(blob);path.chmod(0o700)
        def ir(raw):
            status,tok=run(bundle/"lexer_bootstrap",pack(len(raw),*raw));assert status==0
            status,data=run(bundle/"parse_bootstrap_module",tok);assert status==0
            return data
        def compile_native(src,dest):
            status,b=run(em,ir(src.read_bytes()));assert status==0 and b[:4]==b"\x7fELF"
            put(dest,b)
        src=ROOT/"lexer_bootstrap_shared_acc.stc"
        compile_native(ROOT/"lexer_bootstrap_class_block.stc",old)
        compile_native(src,new)
        subprocess.run([cc,src,"-o",seed,"--wide-live-alloc"],check=True,timeout=180)
        raw=src.read_bytes()
        status,tok=run(new,frame(raw));assert status==0
        assert run(old,frame(raw))==run(seed,frame(raw))==(0,tok)
        status,d=run(bundle/"parse_bootstrap_module",tok);assert status==0
        status,b=run(em,d);assert status==0 and b==new.read_bytes()
        put(rebuilt,b)
        assert run(rebuilt,frame(raw))==(0,tok)
        print("SHARED_ACC_REBUILD",len(b),hashlib.sha256(b).hexdigest(),"PASS",flush=True)
        cases=0
        def check(payload,want=None):
            nonlocal cases
            prev=run(old,payload)
            if want is not None:assert prev==want,(payload[:80],prev,want)
            for exe in (new,seed,rebuilt):assert run(exe,payload)==prev,(exe.name,payload[:80],prev[0])
            cases+=1
        # All bytes at every input lane and all identifier lengths.
        for n in range(18):
            for x in range(256):
                check(frame(b"a"*n+bytes([x])+b" "))
        for lane in range(8):
            for x in range(256):
                check(frame(b" "*lane+b"abc"+bytes([x])+b" "))
        # Explicit start offsets and length transitions, including delimiter and EOF.
        for lane in range(16):
            for length in range(1,18):
                raw=b" "*lane+b"a"+b"9"*(length-1)
                for suffix in (b"",b" ",b"\n",b"+b",b"\xff"):
                    data=raw+suffix
                    want=(0,lex_oracle(data)) if length<=16 and suffix!=b"\xff" else None
                    check(frame(data),want)
        # Last identifier starts near the maximum admitted source position.
        for length in (1,7,8,9,15,16,17):
            raw=b" "*(65536-length)+b"a"*length
            check(frame(raw),(0,lex_oracle(raw)) if length<=16 else None)
        # Adjacent tokens exercise resetting the cached boundaries.
        for _ in range(128):
            names=[b"a"+bytes(rng.choice(b"abcXYZ0123456789_") for _ in range(rng.randrange(16))) for _ in range(rng.randrange(1,65))]
            raw=b" ".join(names)
            check(frame(raw),(0,lex_oracle(raw)))
        # Mixed valid grammar checked by an independent lexer oracle.
        for _ in range(256):
            words=[rng.choice([b"let",b"input64",b"foo",b"abc123",b"12345",b"=",b"+",b"\n",b"long_identifier",b"(",b")",b"0",b"^"]) for _ in range(rng.randrange(1,100))]
            raw=b" ".join(words)
            check(frame(raw),(0,lex_oracle(raw)))
        # Exact refill boundaries with legal and illegal bytes, truncated input,
        # nonzero pad lanes and preserved token prefixes.
        for size in (0,1,7,8,9,15,16,17,23,24,25,31,32,33,63,64,65,511,512,513,4095,4096,4097,65535,65536):
            raw=(b"abc 123 + "*((size+9)//10))[:size]
            check(frame(raw),(0,lex_oracle(raw)))
            if size:
                for cut in (0,1,7,8,min(len(frame(raw))-1,15),len(frame(raw))-1):
                    check(frame(raw)[:cut])
                if size%8:
                    payload=bytearray(frame(raw))
                    for lane in range(size%8,8):
                        bad=bytearray(payload);bad[len(bad)-8+lane]=1
                        check(bytes(bad))
        # Every non-ASCII byte at all refill lanes after a completed token.
        for lane in range(8):
            for x in range(128,256):
                check(frame(b"abc "+b" "*lane+bytes([x])+b"next"))
        # Delimiter lookahead must not consume bytes, including invalid bytes
        # and tokens crossing head/tail, refill and final source boundaries.
        for lane in range(8):
            for length in range(1,18):
                prefix=b"prev "+b" "*lane+b"a"+b"7"*(length-1)
                for stop in (b" ",b"\n",b"+",b"\t",b"\r",b"\x00",b"\xff",b"@"):
                    raw=prefix+stop+b"next9"
                    want=(0,lex_oracle(raw)) if length<=16 and stop in (b" ",b"\n",b"+",b"\t",b"\r") else None
                    check(frame(raw),want)
        # Full alphabet and numeric continuation, with varying head/tail lengths.
        for _ in range(256):
            names=[b"A"+bytes(rng.choice(b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_0123456789") for _ in range(rng.randrange(16))) for _ in range(rng.randrange(1,80))]
            raw=b" ".join(names)
            check(frame(raw),(0,lex_oracle(raw)))
        # Validate emitted token classes and failure prefixes for every byte
        # following each lexical state, at a boundary and inside a packed run.
        for prefix in (b"",b"1",b"a",b"abc12345",b"abc123456789012",b"+",b"abc "):
            for byte in range(256):
                raw=prefix+bytes([byte])+b" "
                check(frame(raw))
        # Explicit independent oracle for every supported punctuation and
        # whitespace character, and for digits in both lexical states.
        for punct in (10,33,37,40,41,42,43,44,45,60,61,91,93,94):
            for prefix in (b"",b"123",b"a",b"abcdefgh",b"abcdefghi",b"abcdefghijklmnop"):
                raw=prefix+bytes([punct])+b" next"
                check(frame(raw),(0,lex_oracle(raw)))
        for blank in b"\t\r ":
            for prefix in (b"",b"123",b"a",b"abcdefgh",b"abcdefghi",b"abcdefghijklmnop"):
                raw=prefix+bytes([blank])+b"next"
                check(frame(raw),(0,lex_oracle(raw)))
        # Independent oracle for all legal starts and transition states.
        for first in b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_0123456789":
            for suffix in (b"",b" ",b"+",b"\n",b"123",b" 18446744073709551615"):
                raw=bytes([first])+suffix
                check(frame(raw),(0,lex_oracle(raw)))
        # Fresh mmap zero state must reject all high bytes even after valid
        # emitted prefixes, across all word lanes.
        for byte in range(128,256):
            for prefix in (b"abc ",b"123 ",b"a123456789012345 ",b"\t\n"):
                check(frame(prefix+bytes([byte])))
        # Prefix failures, numeric overflow, sentinel, capacity, raw frame boundaries.
        unique=[longname(i) for i in range(2049)]
        for n in (0,1,31,32,33,128,512,1024,2048,2049):
            names=unique[:n];raw=b" ".join(names)+(b" " if names else b"")
            check(frame(raw),oracle(names))
        # Validate one-based indexes through migration, exact first-seen
        # numbering, capacity hits, wraparound probing and duplicate lookups.
        for count in (1,2,30,31,32,33,34,63,64,127,512,1024,2047,2048):
            names=unique[:count]
            for order in (names+names[::-1],names+names[:1]+names[-1:]):
                raw=b" ".join(order)+b" "
                if len(raw)<=65536:check(frame(raw),oracle(order))
        for target in (0,4095):
            names=[]
            for q in range(1500000):
                name=longname(q)
                if bucket(name)==target:names.append(name)
                if len(names)==64:break
            assert len(names)==64
            for count in (31,32,33,64):
                order=names[:count]+names[:count][::-1]
                check(frame(b" ".join(order)+b" "),oracle(order))
        for _ in range(128):
            names=rng.sample(unique[:2048],rng.randrange(1,513))
            order=names+rng.choices(names,k=rng.randrange(0,513))
            rng.shuffle(order)
            check(frame(b" ".join(order)+b" "),oracle(order))
        # Independently derive probe parameters and find actual equal
        # (primary, stride) pairs; verify that collisions never merge IDs.
        def probe(name):
            a=int.from_bytes(name[:8],"big");b=int.from_bytes(name[8:],"big")
            value=(a*11400714819323198485+b*14029467366897019727)&MAX
            return value>>52,2*(value%2048)+1
        # Every admitted odd stride visits all 4096 buckets, even with wrap.
        for step in range(1,4096,2):
            assert ((step*2048)%4096)==2048
            assert ((step*4096)%4096)==0
        seen={};pairs=[]
        for q in range(100000):
            name=b"A"+bytes(rng.choice(b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_0123456789") for _ in range(15))
            key=probe(name)
            if key in seen and seen[key]!=name:
                pairs.append((seen[key],name))
                if len(pairs)==32:break
            else:seen[key]=name
        assert len(pairs)==32
        for a,b in pairs:
            order=unique[:33]+[a,b,a,b]+unique[33:65]+[b,a]
            check(frame(b" ".join(order)+b" "),oracle(order))
        # Same-head / varying-tail and varying-head / same-tail keys.
        for offset in range(16):
            names=[(b"abcdefgh"+f"{q:08x}".encode()) if offset%2 else (b"A"+f"{q:07x}".encode()+b"abcdefgh") for q in range(256)]
            rng.shuffle(names)
            order=names+names[::-1]
            check(frame(b" ".join(order)+b" "),oracle(order))
        # First-probe and collision semantics before the former migration
        # threshold: same bucket, duplicates, and first-seen ordering.
        for target in (0,4095):
            names=[]
            for q in range(1500000):
                name=longname(q)
                if bucket(name)==target:names.append(name)
                if len(names)==32:break
            assert len(names)==32
            for count in (1,2,3,4,7,8,15,16,30,31,32):
                for order in (names[:count],names[:count][::-1]+names[:count]):
                    check(frame(b" ".join(order)+b" "),oracle(order))
        # Short identifiers must never consume long-identifier IDs.
        for count in (1,2,8,31,32,33,64,128):
            raw=b" ".join(b"x "+name+b" y" for name in unique[:count])
            check(frame(raw),(0,lex_oracle(raw)))
        # Head/tail transition, no ninth-byte rollover on an eight-byte
        # identifier, and exact first-seen IDs across distinct lengths.
        for lane in range(8):
            for size in range(7,18):
                name=b"abcdefgh"+b"Z01234567"[:max(0,size-8)] if size>=8 else b"abcdefg"
                for suffix in (b"",b" ",b"\n",b"+12",b"\xff"):
                    raw=b" "*lane+name+suffix
                    want=(0,lex_oracle(raw)) if size<=16 and suffix!=b"\xff" else None
                    check(frame(raw),want)
        # Shared head, distinct tail lengths; shared tail, distinct heads.
        # Interleave short IDs and integers to detect stale saved head.
        for lane in range(8):
            for _ in range(16):
                names=[b"abcdefgh"+bytes(rng.choice(b"AZ09_") for _ in range(length)) for length in range(1,9)]
                names+= [bytes([65+j])+b"bcdefghZ" for j in range(8)]
                order=names+names[::-1]
                raw=b" "*lane+b" ".join(b"x 18446744073709551615 "+name+b" abcdefgh" for name in order)
                check(frame(raw),(0,lex_oracle(raw)))
        # Two-word strings with repeated eight-byte halves must retain
        # order, including capacity failure after a prior short token.
        for head in (b"abcdefgh",b"ABCDEFGH",b"A1234567"):
            for tail in (b"87654321",b"abcdefgh",b"ABCDEFGH"):
                if tail[0:1].isdigit():other=b"A"+tail[1:]
                else:other=tail
                order=[head+tail,other+head,head+tail,head+other]
                check(frame(b" ".join(order)+b" "),oracle(order))
        # Full capacity: existing first and last IDs still resolve;
        # next new ID must fail with exactly the prior emitted prefix.
        for order in (unique[:2048]+[unique[0],unique[-2]],unique[:2048]+[unique[0],unique[-2],unique[-1]]):
            check(frame(b" ".join(order)+b" "),oracle(order))
        for raw in (b"a"*16,b"a"*17,b"12abc",b"18446744073709551616",b"a "*32768,b"a"*65537,b" "*65536,b""):
            check(frame(raw))
        payload=frame(b" ".join(unique[:1024])+b" ")
        for n in (0,1,7,8,9,15,16,4095,4096,4097,8191,8192,8193,len(payload)-1):
            check(payload[:n])
        for _ in range(128):
            raw=bytes(rng.getrandbits(8) for _ in range(rng.randrange(0,100)))
            check(frame(raw))
        check(pack(1)+b"a"+b"\0"*6+b"\1")
        print("SHARED_ACC_ORACLE",cases,"four-engine comparisons PASS",flush=True)
        if len(sys.argv)==4:
            subprocess.run([sys.executable,ROOT/"test_intern_rivals.py",bundle,new,old],check=True,timeout=180)
    print("PRIVATE_STREAM_ONLY; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()
