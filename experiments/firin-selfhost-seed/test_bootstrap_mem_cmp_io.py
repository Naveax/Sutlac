"""Private blocking framed-stream native I/O: buffered input/output and error prefixes."""
import hashlib,json,os,pathlib,random,struct,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_full_bootstrap_slice import framed
from test_bootstrap_hash_intern import frame,longname,oracle,bucket
ROOT=pathlib.Path(__file__).parent
HELPER=bytes.fromhex("4983ff08733b4c89fa4b8d7435004c89ef4889d1fcf3a44531f631c031ff4b8d743d00ba001000004c29fa0f054883f8fc74e74885c07e174901c74983ff0872d94b8b4435004983c6084983ef08c3bf4a000000eb164989841d001000004883c3084881fb001000007411c357e80a0000005fb83c0000000f050f0b4885db742b498db5001000004889dab801000000bf010000000f054883f8fc74ee4885c07e0b4801c64829c275e131dbc3bf4a000000b83c0000000f050f0b0f1f440000")
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB1280)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);old=bundle/"emit_bootstrap_module";new=t/"buffer";seed=t/"seed"
        obj=t/"io.o";raw=t/"io.bin"
        subprocess.run(["as","--64",ROOT/"private_stream_io.s","-o",obj],check=True)
        subprocess.run(["objcopy","-O","binary","-j",".text",obj,raw],check=True)
        assert raw.read_bytes()==HELPER
        assert "There are no relocations" in subprocess.check_output(["readelf","-r",obj],text=True)
        src=ROOT/"emit_bootstrap_mem_cmp_io.stc"
        subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,src,new],check=True,timeout=65)
        subprocess.run([cc,src,"-o",seed,"--wide-live-alloc"],check=True,timeout=180)
        def ir(raw):
            if isinstance(raw,str):raw=raw.encode()
            st,tok=run(bundle/"lexer_bootstrap",pack(len(raw),*raw));assert st==0
            st,d=run(bundle/"parse_bootstrap_module",tok);assert st==0
            return d
        def elf(e,d):
            st,b=run(e,d);assert st==0 and b[:4]==b"\x7fELF"
            assert struct.unpack_from("<QQ",b,96)==(len(b),len(b));return b
        def put(p,b):p.write_bytes(b);p.chmod(0o700)
        own=ir(src.read_bytes());s2=t/"s2";s3=t/"s3"
        a=elf(new,own);put(s2,a);put(s3,elf(s2,own))
        assert a.endswith(HELPER) and a==s3.read_bytes()==elf(seed,own)
        print("MEM_CMP_BOOTSTRAP",len(a),hashlib.sha256(a).hexdigest(),"byte-identical PASS",flush=True)
        base=t/"base";fast=t/"fast"
        def build(d):
            a,b=elf(old,d),elf(s3,d)
            for e in (new,seed,s2):assert elf(e,d)==b
            assert b.endswith(HELPER)
            put(base,a);put(fast,b);return a,b
        source="let n=input64\nlet i=0\nwhile i<n\nwrite64 input64\nset i=i+1\nend\nexit 0\n"
        build(ir(source))
        cases=0
        for n in (0,1,2,511,512,513,1023,1024,1025,2048,8192):
            values=[rng.getrandbits(64) for _ in range(n)]
            assert run(base,pack(n,*values))==run(fast,pack(n,*values))==(0,pack(*values))
            cases+=1
            if n:
                for cut in (0,1,7):
                    payload=pack(n,*values[:-1])+pack(values[-1])[:cut]
                    want=74,pack(*values[:-1])
                    assert run(base,payload)==run(fast,payload)==want
                    cases+=1
        # Positive partial read across arbitrary non-word boundaries on private pipes.
        values=[rng.getrandbits(64) for _ in range(1025)];payload=pack(len(values),*values)
        p=subprocess.Popen([fast],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        import threading
        def writer():
            with p.stdin:
                for i in range(0,len(payload),13):
                    p.stdin.write(payload[i:i+13]);p.stdin.flush()
        th=threading.Thread(target=writer);th.start()
        got=p.stdout.read();th.join(timeout=10);assert not th.is_alive()
        assert p.wait(timeout=10)==0 and p.stderr.read()==b"" and got==pack(*values)
        print("MEM_CMP_BOUNDARIES",cases,"plus fragmented pipe PASS",flush=True)
        traps=[
            ("write64 1\nwrite64 2\nwrite64 input64\nexit 0\n",b"",74,pack(1,2)),
            ("write64 1\nwrite64 2\nwrite64 3%0\nexit 0\n",b"",75,pack(1,2)),
            ("array a[1]\nwrite64 1\nwrite64 2\nwrite64 a[1]\nexit 0\n",b"",76,pack(1,2)),
            ("array a[1]\nwrite64 1\nwrite64 2\nset a[1]=4\nexit 0\n",b"",76,pack(1,2)),
            ("array a[2]\nset a[1]=input64\nwrite64 a[1]%3\nexit 7\n",pack(11),7,pack(2)),
            ("fn f(x)\nreturn x%3\nend\nwrite64 9\nwrite64 f(input64)\nexit 0\n",pack(11),0,pack(9,2))]
        for raw,payload,status,want in traps:
            build(ir(raw));assert run(base,payload)==run(fast,payload)==(status,want)
        # /dev/full makes the buffered flush fail; report I/O error, not successful exit.
        build(ir("write64 7\nexit 0\n"))
        with open("/dev/full","wb") as sink:
            p=subprocess.run([fast],input=b"",stdout=sink,stderr=subprocess.PIPE,timeout=10)
            assert p.returncode==74 and p.stderr==b""
        for d in ([(1,0),(9,0),(9,0),(1,0),(10,0)],[(1,1),(7,0),(16,4),(1,1),(1,2),(2,0),(9,0),(1,0),(10,0)]):
            for e in (old,new,seed,s2,s3):assert run(e,framed([],[],d))==(65,b"")
        print("MEM_CMP_GUARDS",len(traps),"trap/effect cases; full sink; 2 rejects PASS",flush=True)
        # Full-width arithmetic; literal power of two only, dynamic and nonpower fallbacks.
        maskcases=0
        for divisor in [1<<k for k in range(33)]+[0,3,7,255,4095,4294967297,1<<63,MAX]:
            source=f"let x=input64\nwrite64 17\nwrite64 x%{divisor}\nexit 0\n"
            a,b=build(ir(source))
            for x in [0,1,MAX,1<<63,(1<<63)-1]+[rng.getrandbits(64) for _ in range(9)]:
                want=(0,pack(17,x%divisor)) if divisor else (75,pack(17))
                assert run(base,pack(x))==run(fast,pack(x))==want,(divisor,x)
                maskcases+=1
        for divisor in (1,2,3,256,4096,1<<32,1<<63,MAX,0):
            build(ir("let x=input64\nlet d=input64\nwrite64 7\nwrite64 x%d\nexit 0\n"))
            want=(0,pack(7,MAX%divisor)) if divisor else (75,pack(7))
            assert run(base,pack(MAX,divisor))==run(fast,pack(MAX,divisor))==want
            maskcases+=1
        # Exact backward/forward branch relocation around removed literal slots.
        build(ir("let x=input64\nlet i=0\nwhile i<x\nif i%2==0\nwrite64 i%256\nelse\nwrite64 i%4096\nend\nset i=i+1\nend\nexit 0\n"))
        for n in (0,1,2,17,513):
            assert run(base,pack(n))==run(fast,pack(n))==(0,pack(*[i%(256 if i%2==0 else 4096) for i in range(n)]))
        print("MEM_CMP_MASK",maskcases,"plus 5 branch cases PASS",flush=True)
        # Register homes survive I/O, helper flushes, functions and branch joins.
        parent_emitter=t/"parent-emitter"
        subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/"emit_bootstrap_shift_write_io.stc",parent_emitter],check=True,timeout=65)
        regcases=0
        for nlocals in (1,2,3,4,8,16,24):
            raw="fn mix(a,b)\nreturn a*b+b\nend\n"
            raw+="".join(f"let x{i}=input64\n" for i in range(nlocals))
            raw+="let n=input64\nlet i=0\nwhile i<n\n"
            for j in range(nlocals):
                raw+=f"set x{j}=mix(x{j},i+{j+1})\n"
            raw+="set i=i+1\nend\n"
            raw+="".join(f"write64 x{i}\n" for i in range(nlocals))+"exit 0\n"
            d=ir(raw);a,b=build(d)
            prev=elf(parent_emitter,d)
            assert len(prev)>=len(b)
            assert any(bytes([0x41,0x50+i])+b"\x90"*6 in b for i in range(3))
            for n in (0,1,3,17,513):
                xs=[rng.getrandbits(64) for _ in range(nlocals)]
                want=xs[:]
                for i in range(n):
                    want=[(v*(i+j+1)+(i+j+1))&MAX for j,v in enumerate(want)]
                assert run(base,pack(*xs,n))==run(fast,pack(*xs,n))==(0,pack(*want))
                regcases+=1
        print("MEM_CMP_HOMES",regcases,"function/branch/live-home cases PASS",flush=True)
        # Check all direct forms, aliasing, signed-32 immediate boundaries and full u64 wraps.
        vals=[0,1,MAX,1<<63,(1<<63)-1,0x5555555555555555,0xaaaaaaaaaaaaaaaa]
        operations={"+":lambda a,b:a+b,"-":lambda a,b:a-b,"*":lambda a,b:a*b,"^":lambda a,b:a^b}
        directcases=0
        savings=set()
        for sign,calc in operations.items():
            for dest in ("a","b","c"):
                for rhs in ("a","b","c","0","1","2147483647","18446744071562067968","18446744073709551615","2147483648","4294967296"):
                    raw=f"let a=input64\nlet b=input64\nlet c=input64\nset {dest}=a{sign}{rhs}\nwrite64 a\nwrite64 b\nwrite64 c\nexit 0\n"
                    d=ir(raw);a,b=build(d);prev=elf(parent_emitter,d);savings.add(len(prev)-len(b))
                    for x in vals:
                        for y in vals:
                            env={"a":x,"b":y,"c":x^y}
                            r=env[rhs] if rhs in env else int(rhs)
                            want=env.copy();want[dest]=calc(env["a"],r)&MAX
                            expect=0,pack(want["a"],want["b"],want["c"])
                            assert run(base,pack(x,y,x^y))==run(fast,pack(x,y,x^y))==expect,(sign,dest,rhs,x,y)
                            directcases+=1
        assert savings=={0},savings
        # Exact loop offsets and no change for non-admitted input/mod/array/call expressions.
        for raw in ("let a=input64\nset a=input64\nwrite64 a\nexit 0\n",
                    "let a=input64\nset a=a%7\nwrite64 a\nexit 0\n",
                    "array arr[1]\nlet a=input64\nset a=arr[0]+a\nwrite64 a\nexit 0\n"):
            d=ir(raw.replace("write64 a\n","write64 a+0\n"));a,b=build(d);assert elf(parent_emitter,d)==b
        print("MEM_CMP_ALIAS",directcases,"independent executions; savings",sorted(savings),"PASS",flush=True)
        # Independent unsigned comparison oracle, both operand orders and all home assignments.
        comparisons={"<":lambda a,b:a<b,"==":lambda a,b:a==b,"!=":lambda a,b:a!=b}
        cmpcases=0;shrink=set()
        operands=["a","b","c","0","1","2147483647","18446744071562067968","18446744073709551615","2147483648","4294967296"]
        for sign,pred in comparisons.items():
            for lhs,rhs in [(a,b) for a in operands for b in operands if a in ("a","b") or b in ("a","b")]:
                raw=f"let a=input64\nlet b=input64\nlet c=input64\nif {lhs}{sign}{rhs}\nwrite64 11\nelse\nwrite64 22\nend\nwrite64 a\nwrite64 b\nwrite64 c\nexit 0\n"
                d=ir(raw);a,b=build(d);prev=elf(parent_emitter,d);shrink.add(len(prev)-len(b))
                for x in vals:
                    for y in vals:
                        env={"a":x,"b":y,"c":x^y}
                        l=env[lhs] if lhs in env else int(lhs)
                        r=env[rhs] if rhs in env else int(rhs)
                        want=0,pack(11 if pred(l,r) else 22,x,y,x^y)
                        assert run(base,pack(x,y,x^y))==run(fast,pack(x,y,x^y))==want,(sign,lhs,rhs,x,y)
                        cmpcases+=1
        assert shrink=={0,8},shrink
        # Exact new lowering across home pairs, spills, signed32 extremes
        # and unsigned comparisons. Compare with S70, not Stage0 codegen.
        cmp_parent=t/"cmp-parent"
        subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/"emit_bootstrap_mask_home_io.stc",cmp_parent],check=True,timeout=65)
        extra=0;delta=set()
        for sign,pred in comparisons.items():
            for lhs in ("a","b","c","d","e"):
                for rhs in ("a","b","c","d","e","0","2147483647","18446744071562067968","18446744073709551615","2147483648"):
                    raw="".join(f"let {k}=input64\n" for k in "abcde")
                    raw+=f"if {lhs}{sign}{rhs}\nwrite64 11\nelse\nwrite64 22\nend\n"
                    raw+="write64 a\nwrite64 a\nwrite64 b\nwrite64 b\nwrite64 c\nwrite64 c\nwrite64 d\nwrite64 e\nexit 0\n"
                    d=ir(raw);_,b=build(d);delta.add(len(elf(cmp_parent,d))-len(b))
                    for x in vals:
                        env=dict(a=x,b=x^MAX,c=(x+1)&MAX,d=x^0xaaaaaaaaaaaaaaaa,e=x>>1)
                        r=env[rhs] if rhs in env else int(rhs)
                        want=0,pack(11 if pred(env[lhs],r) else 22,*(env[k] for k in "aabbccde"))
                        payload=pack(*(env[k] for k in "abcde"))
                        assert run(base,payload)==run(fast,payload)==want
                        extra+=1
        assert delta=={0,8},delta
        print("MEM_CMP_DIRECT",extra,"new native cases; savings",sorted(delta),"PASS",flush=True)
        # Compare against S79 exactly. Force a,b,c hot and d,e spilled
        # with a strictly higher static access count. Check both operand
        # directions, all three homes, stack displacement and loop joins.
        mem_parent=t/"mem-parent"
        subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/"emit_bootstrap_home_cmp_io.stc",mem_parent],check=True,timeout=65)
        memcases=0
        for sign,pred in comparisons.items():
            for lhs in "abcde":
                for rhs in "abcde":
                    raw="".join(f"let {k}=input64\n" for k in "abcde")
                    raw+=f"if {lhs}{sign}{rhs}\nwrite64 11\nelse\nwrite64 22\nend\n"
                    writes="aaaaaaaaaabbbbbbbccccde"
                    raw+="".join(f"write64 {k}\n" for k in writes)+"exit 0\n"
                    d=ir(raw);_,b=build(d);prev=elf(mem_parent,d)
                    mixed=(lhs in "abc")!=(rhs in "abc")
                    assert len(prev)-len(b)==(8 if mixed else 0),(lhs,rhs,sign,len(prev)-len(b))
                    if not mixed:assert prev==b
                    else:
                        reg="abc".index(lhs if lhs in "abc" else rhs)
                        mem="abcde".index(rhs if lhs in "abc" else lhs)
                        enc=bytes([0x4c,0x3b if lhs in "abc" else 0x39,0x85+reg*8])+struct.pack("<i",-8*(mem+1))+b"\x90"
                        assert enc in b,(lhs,rhs,enc.hex())
                    for x in vals:
                        env=dict(a=x,b=x^MAX,c=(x+1)&MAX,d=x^0xaaaaaaaaaaaaaaaa,e=x>>1)
                        want=0,pack(11 if pred(env[lhs],env[rhs]) else 22,*(env[k] for k in writes))
                        payload=pack(*(env[k] for k in "abcde"))
                        assert run(base,payload)==run(fast,payload)==want
                        memcases+=1
        print("MEM_CMP_MIXED",memcases,"exact encoding, alias and fallback cases PASS",flush=True)
        # Nontrivial stack expression falls back, exact old binary.
        for raw in ("let a=input64\nif a+1<7\nwrite64 a\nend\nexit 0\n",
                    "let a=input64\nif a%3==2\nwrite64 a\nend\nexit 0\n",
                    "let a=input64\nif a<input64\nwrite64 a\nend\nexit 0\n"):
            d=ir(raw.replace("write64 a\n","write64 a+0\n"));a,b=build(d);assert elf(parent_emitter,d)==b
        print("MEM_CMP_COMPARE",cmpcases,"unsigned comparison oracle cases; savings",sorted(shrink),"PASS",flush=True)
        # Left-associative mixed chains; full unsigned wrap and destination aliases.
        chaincases=0
        for width in (2,3,4,8,16,32,63):
            for dest in ("a","b","c"):
                for start in ("a","0","18446744073709551615"):
                    for mode in range(4):
                        terms=[(("a","b","c","1","2147483647","18446744071562067968")[j%6],
                                ("+","-","*","^")[(j+mode)%4]) for j in range(width)]
                        expr=start
                        for rhs,sign in terms:expr=f"({expr}{sign}{rhs})"
                        raw=f"let a=input64\nlet b=input64\nlet c=input64\nset {dest}={expr}\nwrite64 a\nwrite64 b\nwrite64 c\nexit 0\n"
                        d=ir(raw);a,b=build(d);prev=elf(parent_emitter,d)
                        assert len(prev)==len(b),(width,dest,start,mode,len(prev)-len(b))
                        for x,y in [(0,0),(MAX,MAX),(1<<63,1)]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(5)]:
                            env={"a":x,"b":y,"c":x^y}
                            acc=env[start] if start in env else int(start)
                            for rhs,sign in terms:
                                acc=operations[sign](acc,env[rhs] if rhs in env else int(rhs))&MAX
                            env[dest]=acc
                            want=0,pack(env["a"],env["b"],env["c"])
                            assert run(base,pack(x,y,x^y))==run(fast,pack(x,y,x^y))==want
                            chaincases+=1
        for expr in ("a+(b*c)","(a+b)%3","a+input64+1","a+4294967296+b","a+arr[0]+b","a+f(b)+1"):
            prefix="array arr[1]\n" if "arr[" in expr else ("fn f(x)\nreturn x+1\nend\n" if "f(" in expr else "")
            raw=prefix+f"let a=input64\nlet b=input64\nlet c=input64\nset a={expr}\nwrite64 a\nexit 0\n"
            try:d=ir(raw.replace("write64 a\n","write64 a+0\n"))
            except AssertionError as exc:raise AssertionError(("fallback source rejected",expr,raw)) from exc
            a,b=build(d);assert elf(parent_emitter,d)==b,expr
            for x,y,z in [(0,0,0),(MAX,MAX,MAX),(1<<63,1,3),(17,29,31)]:
                want={"a+(b*c)":x+y*z,"(a+b)%3":((x+y)&MAX)%3,"a+input64+1":x+z+1,"a+4294967296+b":x+4294967296+y,"a+arr[0]+b":x+y,"a+f(b)+1":x+y+2}[expr]&MAX
                payload=pack(x,y,z,*([z] if "input64" in expr else []))
                assert run(base,payload)==run(fast,payload)==(0,pack(want)),(expr,x,y,z)
        # Exercise repeated loop entry/exit with removed ALU slots.
        raw="let a=input64\nlet n=input64\nlet i=0\nwhile i<n\nset a=((a*17)+i)^7\nset i=i+1\nend\nwrite64 a\nexit 0\n"
        build(ir(raw))
        for n in (0,1,2,63,511):
            x=rng.getrandbits(64);want=x
            for i in range(n):want=((want*17+i)^7)&MAX
            assert run(base,pack(x,n))==run(fast,pack(x,n))==(0,pack(want))
        print("MEM_CMP_NATIVE",chaincases,"cases; 6 exact fallbacks; 5 loop cases PASS",flush=True)
        # Every legal shift count and alias combination. Force both home and stack locals.
        shifts=0; sizes=set()
        for direction in ("shl64","shr64"):
            for dest in ("a","b","e"):
                for source in ("a","b","e"):
                    for count in range(64):
                        raw="let a=input64\nlet b=input64\nlet c=input64\nlet d=input64\nlet e=input64\n"
                        raw+=f"set {dest}={direction}({source},{count})\n"
                        raw+="write64 a\nwrite64 a\nwrite64 b\nwrite64 b\nwrite64 c\nwrite64 c\nwrite64 d\nwrite64 e\nexit 0\n"
                        irdata=ir(raw);aa,bb=build(irdata);prev=elf(parent_emitter,irdata);sizes.add(len(prev)-len(bb))
                        for x in (0,1,MAX,1<<63,rng.getrandbits(64)):
                            env=dict(a=x,b=x^MAX,c=11,d=13,e=x^0xaaaaaaaaaaaaaaaa)
                            payload=pack(*(env[k] for k in "abcde"))
                            val=env[source]
                            env[dest]=((val<<count)&MAX) if direction=="shl64" else val>>count
                            want=0,pack(*(env[k] for k in "aabbccde"))
                            assert run(base,payload)==run(fast,payload)==want,(direction,dest,source,count,x)
                            shifts+=1
        assert sizes=={0},sizes
        copies=0
        for dest in "abcde":
            for source in "abcde":
                raw="".join(f"let {k}=input64\n" for k in "abcde")
                raw+=f"set {dest}={source}\nwrite64 a\nwrite64 a\nwrite64 b\nwrite64 b\nwrite64 c\nwrite64 c\nwrite64 d\nwrite64 e\nexit 0\n"
                build(ir(raw))
                for _ in range(7):
                    env={k:rng.getrandbits(64) for k in "abcde"}
                    payload=pack(*(env[k] for k in "abcde"));env[dest]=env[source]
                    want=0,pack(*(env[k] for k in "aabbccde"))
                    assert run(base,payload)==run(fast,payload)==want
                    copies+=1
        # Direct writes across flush and failure boundaries, with distinct register homes.
        raw="let a=input64\nlet b=input64\nlet c=input64\nlet i=0\nwhile i<600\nwrite64 a\nwrite64 b\nwrite64 c\nset i=i+1\nend\nwrite64 input64\nexit 0\n"
        build(ir(raw))
        for payload in (pack(1,MAX,3),pack(1,MAX,3,77)):
            want=(74,pack(*([1,MAX,3]*600))) if len(payload)==24 else (0,pack(*([1,MAX,3]*600),77))
            assert run(base,payload)==run(fast,payload)==want
        print("MEM_CMP_NATIVE",shifts,"shift cases",copies,"copies; two flush/error cases PASS",flush=True)
        # Direct power-of-two remainder assignments: all masks, homes, spills and aliases.
        maskhomes=0;shrink=set()
        for dest in ("a","b","e"):
            for source in ("a","b","e"):
                for divisor in [1<<k for k in range(33)]+[0,3,255,4294967297,1<<63]:
                    raw="".join(f"let {k}=input64\n" for k in "abcde")
                    raw+=f"write64 17\nset {dest}={source}%{divisor}\nwrite64 a\nwrite64 a\nwrite64 b\nwrite64 b\nwrite64 c\nwrite64 c\nwrite64 d\nwrite64 e\nexit 0\n"
                    d=ir(raw);a,b=build(d);prev=elf(parent_emitter,d);shrink.add(len(prev)-len(b))
                    if divisor==0 or divisor&(divisor-1) or divisor>1<<32:
                        assert prev==b,(dest,source,divisor)
                    for x in (0,1,MAX,1<<63,(1<<32)-1,1<<32,rng.getrandbits(64)):
                        env=dict(a=x,b=x^MAX,c=11,d=13,e=x^0xaaaaaaaaaaaaaaaa)
                        payload=pack(*(env[k] for k in "abcde"))
                        if divisor:
                            env[dest]=env[source]%divisor
                            want=0,pack(17,*(env[k] for k in "aabbccde"))
                        else:want=75,pack(17)
                        assert run(base,payload)==run(fast,payload)==want,(dest,source,divisor,x)
                        maskhomes+=1
        assert shrink=={0,16},shrink
        # Repeat across a relocated backward branch and all unsigned high bits.
        raw="let x=input64\nlet i=0\nwhile i<513\nset x=x%4294967296\nset x=x+4294967297\nset i=i+1\nend\nwrite64 x\nexit 0\n"
        build(ir(raw))
        for x in (0,1,MAX,1<<63):
            want=x
            for i in range(513):want=((want%4294967296)+4294967297)&MAX
            assert run(base,pack(x))==run(fast,pack(x))==(0,pack(want))
        print("MEM_CMP_DIRECT",maskhomes,"cases; four loop cases; savings",sorted(shrink),"PASS",flush=True)
        # Compare classifier candidate against original lexer across all lanes and prefixes.
        d=ir((ROOT/"lexer_bootstrap_adaptive_intern.stc").read_bytes())
        a=elf(old,d);put(base,a)
        d=ir((ROOT/"lexer_bootstrap_ident_bounds.stc").read_bytes())
        b=elf(s3,d)
        for e in (new,seed,s2):assert elf(e,d)==b
        put(fast,b)
        lexer=t/"lexer";put(lexer,b)
        parent=t/"parent";put(parent,elf(s3,ir((ROOT/"lexer_bootstrap_adaptive_intern.stc").read_bytes())))
        unique=[longname(i) for i in range(2049)]
        for n in (0,1,8,31,32,33,128,512,1024,2048,2049):
            names=unique[:n];payload=frame(b" ".join(names)+(b" " if names else b""))
            assert run(base,payload)==run(fast,payload)==oracle(names)
        for lane in range(8):
            for x in range(256):
                payload=frame(b" "*lane+bytes([x])+b"\n")
                assert run(base,payload)==run(fast,payload)
        for _ in range(128):
            raw=b" ".join(rng.choices([b"let",b"long_variable",b"123",b"=",b"\n",b"x",b"18446744073709551615",b"^",b"@"],k=rng.randrange(1,100)))
            payload=frame(raw);assert run(base,payload)==run(fast,payload)
        # Truncate packed frames in the middle of multiple input/output refill boundaries.
        payload=frame(b" ".join(unique[:1024])+b" ")
        for n in (0,1,7,8,9,15,16,4095,4096,4097,8191,8192,8193,len(payload)-1):
            assert run(base,payload[:n])==run(fast,payload[:n]),n
        # Exhaustively exercise every byte after identifiers, digits and punctuation.
        for prefix in (b"",b"a",b"12",b"long_variable",b"=",b" "):
            for value in range(256):
                payload=frame(prefix+bytes([value])+b" ")
                assert run(base,payload)==run(fast,payload)==run(parent,payload)
        raw=(ROOT/"lexer_bootstrap_ident_bounds.stc").read_bytes()
        st,tok=run(fast,frame(raw));assert st==0
        st,d=run(bundle/"parse_bootstrap_module",tok);assert st==0
        assert elf(s3,d)==b
        print("MEM_CMP_LEXER",3737,"differential cases PASS",flush=True)
        subprocess.run([sys.executable,ROOT/"test_stc_integrated_rebuild.py",bundle,s3],check=True,timeout=180)
        if len(sys.argv)==4:
            lexir=ir((ROOT/"lexer_bootstrap_class_block.stc").read_bytes())
            prior=t/"prior-lexer";put(prior,elf(mem_parent,lexir))
            candidate=t/"candidate-lexer";put(candidate,elf(s3,lexir))
            subprocess.run([sys.executable,ROOT/"test_intern_rivals.py",bundle,candidate,prior],check=True,timeout=180)
            subprocess.run([sys.executable,ROOT/"test_stc_arithmetic_rivals.py",bundle,mem_parent,s3],check=True,timeout=240)
    print("PRIVATE_STREAM_ONLY; GENERAL_IO_PROMOTION NOT_RUN; FULL_SELF_HOST NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()
