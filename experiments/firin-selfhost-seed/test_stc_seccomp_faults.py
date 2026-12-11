"""Linux x86-64 seccomp fault injection for independent STC native syscall tests.

This is a test-only Python host harness. Generated FIRIN executables
continue to issue raw Linux syscalls without Python or C runtime.
"""
import ctypes
import os
import platform
import struct

class _Filter(ctypes.Structure):
    _fields_=(("code",ctypes.c_ushort),("jt",ctypes.c_ubyte),
              ("jf",ctypes.c_ubyte),("k",ctypes.c_uint32))

class _Program(ctypes.Structure):
    _fields_=(("len",ctypes.c_ushort),
              ("filter",ctypes.POINTER(_Filter)))

ARCH_X86_64=0xC000003E
RET_ERRNO=0x00050000
RET_ALLOW=0x7FFF0000
RET_KILL_PROCESS=0x80000000

def fault_filter(stage, error=5, action="errno", syscall_ip=None):
    """Return a preexec_fn that denies only the selected native syscall.

    stage: tmpfile_open, seal_fsync, fchmod, linkat,
           directory_open or dir_fsync.
    action: errno or kill. A kill filter terminates with SIGSYS.
    dir_fsync requires the exact post-syscall return address obtained
    from the verified native ELF, NOT an unreliable directory fd.
    """
    assert platform.machine()=="x86_64"
    assert 0<error<4096
    assert action in ("errno","kill")
    if stage=="dir_fsync":
        assert isinstance(syscall_ip,int) and syscall_ip>0
    syscall={"tmpfile_open":257,"directory_open":257,"seal_fsync":74,
             "dir_fsync":74,"fchmod":91,"linkat":265}[stage]
    ops=[]; labels={}
    def mark(name):
        assert name not in labels
        labels[name]=len(ops)
    def add(op,k=0,jt=0,jf=0):
        ops.append((op,k,jt,jf))
    add(0x20,4) # LD ABS: seccomp_data.arch
    add(0x15,ARCH_X86_64,"check_nr","kill_arch")
    mark("check_nr")
    add(0x20,0) # seccomp_data.nr
    add(0x15,syscall,
        "check_args" if stage in ("tmpfile_open","directory_open",
                                  "seal_fsync","dir_fsync") else "deny",
        "allow")
    mark("check_args")
    if stage in ("tmpfile_open","directory_open"):
        add(0x20,32) # low32 seccomp_data.args[2] (open flags)
        if stage=="tmpfile_open":
            add(0x54,0x410000) # O_TMPFILE mask
            add(0x15,0x410000,"deny","allow")
        else:
            add(0x15,0x90000,"deny","allow") # O_DIRECTORY|O_CLOEXEC
    elif stage=="seal_fsync":
        add(0x20,16) # low32 seccomp_data.args[0] (fd)
        add(0x15,1,"deny","allow")
    elif stage=="dir_fsync":
        # sealexe closes stdout fd1. The next openat(".",O_DIRECTORY)
        # can REUSE fd1; fd-based filters cannot distinguish the two
        # fsync calls. Filter the verified pubtmp syscall instruction.
        add(0x20,12) # high32 seccomp_data.instruction_pointer
        add(0x15,(syscall_ip>>32)&0xffffffff,"ip_low","allow")
        mark("ip_low")
        add(0x20,8) # low32 instruction pointer
        add(0x15,syscall_ip&0xffffffff,"deny","allow")
    mark("deny")
    add(0x06,(RET_ERRNO|error) if action=="errno" else RET_KILL_PROCESS)
    mark("allow");add(0x06,RET_ALLOW)
    mark("kill_arch");add(0x06,RET_KILL_PROCESS)
    compiled=[]
    for pos,(op,k,jt,jf) in enumerate(ops):
        a=labels[jt]-pos-1 if isinstance(jt,str) else jt
        b=labels[jf]-pos-1 if isinstance(jf,str) else jf
        assert 0<=a<=255 and 0<=b<=255,(stage,pos,a,b)
        compiled.append((op,a,b,k))
    def install():
        # This executes after fork only, never changes the test runner.
        raw=(_Filter*len(compiled))(*(_Filter(*v) for v in compiled))
        program=_Program(len(compiled),raw)
        libc=ctypes.CDLL(None,use_errno=True)
        if libc.prctl(38,1,0,0,0)!=0:os._exit(120) # NO_NEW_PRIVS
        if libc.prctl(22,2,ctypes.byref(program))!=0:os._exit(121)
    return install

def publisher_fsync_return_address(elf):
    """Return seccomp_data.instruction_pointer for pubtmp directory fsync.

    On Linux x86_64 seccomp IP is the instruction AFTER the 2-byte
    SYSCALL; map its file offset through the ELF PT_LOAD phdr.
    """
    marker=bytes.fromhex("b84a0000008b3c240f05")
    assert elf.count(marker)==1,"unique native pubtmp fsync required"
    file_off=elf.index(marker)+len(marker)
    assert elf[:4]==b"\\x7fELF"
    phoff=struct.unpack_from("<Q",elf,32)[0]
    phentsize=struct.unpack_from("<H",elf,54)[0]
    count=struct.unpack_from("<H",elf,56)[0]
    for i in range(count):
        off=phoff+i*phentsize
        p_type=struct.unpack_from("<I",elf,off)[0]
        if p_type!=1:continue
        p_file_off=struct.unpack_from("<Q",elf,off+8)[0]
        p_vaddr=struct.unpack_from("<Q",elf,off+16)[0]
        p_filesz=struct.unpack_from("<Q",elf,off+32)[0]
        if p_file_off<=file_off<p_file_off+p_filesz:
            return p_vaddr+(file_off-p_file_off)
    raise AssertionError("pubtmp syscall not in a loaded ELF segment")
