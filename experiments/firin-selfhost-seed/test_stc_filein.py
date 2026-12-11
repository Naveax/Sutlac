"""S91: bounded read-only argv pathname to stdin; native STC oracle."""
import hashlib
import json
import pathlib
import os
import random
import struct
import subprocess
import sys
import tempfile
import time
from test_bootstrap_bundle_regression import stats
from test_bootstrap_slices import MAX, pack, run
from test_bootstrap_hash_intern import frame
from test_full_bootstrap_slice import lex_oracle

ROOT = pathlib.Path(__file__).parent
LEX = "lexer_bootstrap_class_block.stc"
P82 = "parse_bootstrap_token_budget.stc"
E82 = "emit_bootstrap_mem_cmp_io.stc"
P85 = "parse_bootstrap_wide_array.stc"
E85 = "emit_bootstrap_wide_array.stc"
P86 = "parse_bootstrap_wide_ir.stc"
E86 = "emit_bootstrap_wide_ir.stc"
P87 = "parse_bootstrap_input8.stc"
E87 = "emit_bootstrap_input8.stc"
P89 = "parse_bootstrap_argv.stc"
E89 = "emit_bootstrap_argv_buffered.stc"
P91 = "parse_bootstrap_filein.stc"
E91 = "emit_bootstrap_filein.stc"
PINS = ("9b2e79b4a11e98b7f395a3ec916131e30f985e9786c552489d2e15c9d9d0e30e",
        "d0033545b6c6340328907f4c9453d6e8557f9cc898b011196ba8b6e00fae6639",
        "747cde12b2f58170d4bee806ce25bb960910b07bf526afabcc4d81c047e2e029")

def digest(b):
    return hashlib.sha256(b).hexdigest()

def put(p, b):
    assert b[:4] == b"\x7fELF"
    assert struct.unpack_from("<QQ", b, 96) == (len(b), len(b))
    p.write_bytes(b)
    p.chmod(0o700)

def compile_stc(d, raw):
    status, tokens = run(d / "lexer", frame(raw))
    assert status == 0 and tokens == lex_oracle(raw), ("lexer", status, len(raw))
    status, ir = run(d / "parser", tokens)
    assert status == 0, ("parser", status, len(raw))
    status, elf = run(d / "emitter", ir)
    assert status == 0, ("emitter", status, len(raw))
    return elf

def source(name):
    return (ROOT / name).read_bytes()

def build(parent, d, names):
    d.mkdir()
    for name, src in zip(("lexer", "parser", "emitter"), names):
        put(d / name, compile_stc(parent, source(src)))
    return d

def exact_rebuild(d, nxt, names):
    build(d, nxt, names)
    for name in ("lexer", "parser", "emitter"):
        assert (d / name).read_bytes() == (nxt / name).read_bytes(), (d, name)
    return nxt

def parser(d, raw):
    status, tok = run(d / "lexer", frame(raw))
    assert status == 0 and tok == lex_oracle(raw)
    return run(d / "parser", tok)

def ir_count(data):
    words = struct.unpack("<" + "Q" * (len(data) // 8), data)
    na = words[0]
    nf = words[na + 1]
    pos = na + 2
    count = 0
    for _ in range(nf + 1):
        n = words[pos + 1]
        pos += 2 + 2 * n
        count += n
    assert pos == len(words)
    return count

def main():
    bundle = pathlib.Path(sys.argv[1]).resolve()
    subprocess.run(["sha256sum", "--strict", "--check", "--status", "SHA256SUMS"],
                   cwd=bundle, check=True)
    with tempfile.TemporaryDirectory() as td:
        t = pathlib.Path(td)
        seed = t / "s82"
        seed.mkdir()
        boot = t / "bootstrap-emitter"
        subprocess.run(["/bin/bash", bundle / "sutlac-bootstrap.sh", bundle,
                        ROOT / E82, boot], check=True, timeout=65)
        raw = source(E82)
        status, tok = run(bundle / "lexer_bootstrap", pack(len(raw), *raw))
        assert status == 0
        status, ir = run(bundle / "parse_bootstrap_module", tok)
        assert status == 0
        for generation in (2, 3):
            status, elf = run(boot, ir)
            assert status == 0
            nxt = t / f"bootstrap-emitter-{generation}"
            put(nxt, elf)
            boot = nxt
        for name, src, pin in zip(("lexer", "parser", "emitter"), (LEX, P82, E82), PINS):
            raw = source(src)
            status, tok = run(bundle / "lexer_bootstrap", pack(len(raw), *raw))
            assert status == 0 and tok == lex_oracle(raw)
            status, ir = run(bundle / "parse_bootstrap_module", tok)
            assert status == 0
            status, elf = run(boot, ir)
            assert status == 0 and digest(elf) == pin, (name, digest(elf))
            put(seed / name, elf)
        a = build(seed, t / "s85", (LEX, P85, E85))
        a = exact_rebuild(a, t / "s85-rebuild", (LEX, P85, E85))
        b = build(a, t / "s86", (LEX, P86, E86))
        b = exact_rebuild(b, t / "s86-rebuild", (LEX, P86, E86))
        b = exact_rebuild(b, t / "s86-rebuild2", (LEX, P86, E86))
        for d in (a, b):
            print("STC_WIDE_COMPONENTS", d.name, json.dumps({
                name: {"bytes": (d / name).stat().st_size,
                       "sha256": digest((d / name).read_bytes())}
                for name in ("lexer", "parser", "emitter")}), flush=True)
        c = build(b, t / "s87", (LEX, P87, E87))
        c = exact_rebuild(c, t / "s87-rebuild", (LEX, P87, E87))
        c = exact_rebuild(c, t / "s87-rebuild2", (LEX, P87, E87))
        d = build(c, t / "s89", (LEX, P89, E89))
        d = exact_rebuild(d, t / "s89-rebuild", (LEX, P89, E89))
        d = exact_rebuild(d, t / "s89-rebuild2", (LEX, P89, E89))
        for name,pin in (("lexer","9b2e79b4a11e98b7f395a3ec916131e30f985e9786c552489d2e15c9d9d0e30e"),
                         ("parser","fbb9f08e4dc5f404953e2a62fa1ec2764053e253c9817789628ea4a607f08563"),
                         ("emitter","5d7fb390411faf0f53dadadab570bbeb9564208a638e9617aa7205e03065b8c3")):
            assert digest((d/name).read_bytes())==pin
        candidate=build(d,t/"s91",(LEX,P91,E91))
        candidate=exact_rebuild(candidate,t/"s91-rebuild",(LEX,P91,E91))
        candidate=exact_rebuild(candidate,t/"s91-rebuild2",(LEX,P91,E91))
        print("STC_FILEIN_COMPONENTS",json.dumps({
              name:{"bytes":(candidate/name).stat().st_size,
                    "sha256":digest((candidate/name).read_bytes())}
              for name in ("lexer","parser","emitter")}),flush=True)
        exe=t/"program"
        checks=parity=0
        def launch(args,data=b"",**kw):
            q=subprocess.run([str(exe),*args],input=data,capture_output=True,timeout=10,**kw)
            assert not q.stderr,q.stderr
            return q.returncode,q.stdout
        for raw in (b"exit 0\n",b"write64 input8\nexit 0\n",b"write64 argcount\nexit 0\n",
                    b"write64 argbyte[0]\nexit 0\n",b"write64 input64\nexit 0\n",
                    b"array a[16384]\nset a[16383]=9\nwrite64 a[16383]\nexit 0\n",
                    b"fn f(a,b)\nreturn a*b\nend\nwrite64 f(3,7)\nexit 0\n",
                    b"write64 "+b"1+"*5000+b"1\nexit 0\n"):
            assert parser(candidate,raw)==parser(d,raw)
            assert compile_stc(candidate,raw)==compile_stc(d,raw)
            parity+=1
        raw=b"write64 filein[1]\nexit 0\n"
        assert parser(candidate,raw)==(0,pack(0,0,0,5,1,1,30,0,9,0,1,0,10,0))
        elf=compile_stc(candidate,raw)
        assert elf.count(pack(17835115477512964184,1208500216576081920,13258597305678594376,18446634942885527809,364510137924238079,9604182894037205832,5188146773910622144,13258597305397052553,10386633945809682437,364763572133167104,9604182894037205832,2672926255659776192,36029059012030464,40572788723381504,9491171000713216,158487456448512,17907235729935053056,3853041159901967612,2647143513103270840,2011707220533706896,13762772862337304760,364741202735529986,9604183993548833608,3550514572723648704,2631447112398680575,317827580056,167282613881835,1046735069659648,158487456448512,42824348146667264,73358140702720,690491574272,5764607524136814059))==1
        put(exe,elf)
        regular=t/"file with space"
        regular.write_bytes(b"ABC"+pack(MAX)+b"Z")
        empty=t/"empty";empty.touch()
        missing=t/"missing"
        link=t/"link";link.symlink_to(regular)
        dangling=t/"dangling";dangling.symlink_to(missing)
        fifo=t/"fifo";os.mkfifo(fifo)
        directory=t/"directory";directory.mkdir()
        for path,want in ((regular,0),(empty,0),(missing,66),(link,66),(dangling,66),
                          (fifo,66),(directory,66),(pathlib.Path("/dev/null"),66)):
            assert launch([str(path)])==(0,pack(want)),path
            checks+=1
        assert launch([])==(0,pack(65));checks+=1
        put(exe,compile_stc(candidate,b"write64 filein[input64]\nexit 0\n"))
        for idx in (2,3,MAX,1<<63):
            assert launch([str(regular)],pack(idx))==(0,pack(65))
            checks+=1
        # Successful switch discards prefetched input; failed switch
        # preserves both unread buffer and original descriptor.
        raw=(b"let a=input8\nlet s=filein[1]\nwrite64 a\nwrite64 s\n"
             b"write64 input8\nwrite64 input64\nwrite64 input8\nexit 0\n")
        put(exe,compile_stc(candidate,raw))
        data=b"q"+pack(0x1122334455667788)+b"z"
        assert launch([str(regular)],data)==(0,pack(113,0,65,int.from_bytes(b"BC"+pack(MAX)[:6],"little"),255))
        checks+=1
        data=b"pq"+pack(0x1122334455667788)+b"z"
        for path in (missing,link,directory,fifo,dangling):
            assert launch([str(path)],data)==(0,pack(112,66,113,0x1122334455667788,122)),path
            checks+=1
        # Closed stdin: openat may return 0; it must remain open.
        put(exe,compile_stc(candidate,b"let s=filein[1]\nwrite64 s\nwrite64 input8\nexit 0\n"))
        assert launch([str(regular)],preexec_fn=lambda:os.close(0))==(0,pack(0,65))
        assert launch([str(empty)])==(0,pack(0,256))
        checks+=2
        # Repeated successful/failed opens under a deliberately low fd limit.
        import resource
        def lowfd():
            resource.setrlimit(resource.RLIMIT_NOFILE,(16,16))
        raw=(b"let i=0\nlet s=0\nlet a=0\nwhile i<128\n"
             b"set s=filein[1]\nset a=input8\nwrite64 s\nwrite64 a\n"
             b"set s=filein[2]\nwrite64 s\nset i=i+1\nend\nexit 0\n")
        put(exe,compile_stc(candidate,raw))
        assert launch([str(regular),str(fifo)],preexec_fn=lowfd)==(0,pack(*([0,65,66]*128)))
        checks+=1
        # No register-home corruption or expression-stack imbalance.
        raw=(b"let a=input64\nlet b=input64\nlet c=input64\n"
             b"set a=a+1\nset b=b+2\nset c=c+3\n"
             b"write64 7+filein[1]*3\nwrite64 a\nwrite64 b\nwrite64 c\n"
             b"write64 argcount\nwrite64 input8\nexit 0\n")
        put(exe,compile_stc(candidate,raw))
        assert launch([str(regular)],pack(MAX,2,3))==(0,pack(7,0,4,6,2,65))
        checks+=1
        for raw in (b"let filein=1\nexit 0\n",b"array filein[1]\nexit 0\n",
                    b"fn filein()\nreturn 1\nend\nexit 0\n",
                    b"fn f(filein)\nreturn 1\nend\nexit 0\n",
                    b"fn f()\nreturn filein[0]\nend\nexit 0\n",
                    b"write64 filein[]\nexit 0\n",b"set filein[0]=1\nexit 0\n"):
            assert parser(candidate,raw)==(65,b""),raw
            checks+=1
        for ir in (pack(0,0,0,5,1,1,30,1,9,0,1,0,10,0),
                   pack(0,0,0,3,30,0,1,0,10,0),
                   pack(0,1,0,3,1,0,30,0,18,0,0,2,1,0,10,0)):
            assert run(candidate/"emitter",ir)==(65,b"")
            checks+=1
        adapter=t/"file-frame"
        put(adapter,compile_stc(candidate,source("frame_bootstrap_file.stc")))
        rng=random.Random(0x591)
        for size in (0,1,7,8,9,4095,4096,4097,65535,65536,65537):
            data=bytes(rng.randrange(256) for _ in range(size))
            regular.write_bytes(data)
            q=subprocess.run([adapter,regular],input=b"not the file",capture_output=True,timeout=10)
            expected=(65,b"") if size>65536 else (0,pack(size)+data+b"\0"*((-size)%8))
            assert (q.returncode,q.stdout)==expected and not q.stderr,size
            assert regular.read_bytes()==data
            checks+=1
        for args,status in (([],64),([regular,empty],64),([missing],66),([link],66),([fifo],66)):
            q=subprocess.run([adapter,*args],capture_output=True,timeout=10)
            assert (q.returncode,q.stdout,q.stderr)==(status,b"",b"")
            checks+=1
        raw=b"let x=input64\nwrite64 x+1\nexit 0\n"
        regular.write_bytes(raw)
        q=subprocess.run([adapter,regular],capture_output=True,timeout=10)
        assert q.returncode==0
        status,tok=run(candidate/"lexer",q.stdout)
        assert status==0 and tok==lex_oracle(raw)
        status,ir=run(candidate/"parser",tok);assert status==0
        status,elf=run(candidate/"emitter",ir)
        assert status==0 and elf==compile_stc(candidate,raw)
        put(exe,elf);assert run(exe,pack(MAX))==(0,pack(0))
        checks+=1
        print("STC_FILEIN_ACCEPT",json.dumps({"checks":checks,"old_exact_parity":parity,
              "native_exact_rebuilds":6,"stage0_after_seed":0,
              "file_framer_bytes":adapter.stat().st_size,"file_framer_sha256":digest(adapter.read_bytes()),
              "readonly":True,"final_symlink_reject":True,"standalone_cli":False}),flush=True)
if __name__=="__main__":
    main()
