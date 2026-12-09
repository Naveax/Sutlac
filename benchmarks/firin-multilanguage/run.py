#!/usr/bin/env python3
"""Independent Fırın .stc modulo comparison, adapted from the frozen legacy research harness. No evo invocation."""
import hashlib, json, os, pathlib, platform, random, shutil, statistics, subprocess, time, sys, struct
ROOT=pathlib.Path(__file__).resolve().parents[2]
OUT=ROOT/"target"/"firin-multilanguage-v2"
V2=ROOT/"experiments/firin-native-v2"
FIRIN=OUT/"firin-v2-host"
NATIVE={"SUTLAC v2","SUTLAC v2 no-opt","C GCC u64","C Clang u64","C GCC u32","C Clang u32"}
OUT.mkdir(parents=True,exist_ok=True)
MOD=1000003
CASES=(0,1,7,1000000,10000000)
TIMED=CASES[-2:]
SAMPLES=7
def input_for(name,n): return struct.pack("<Q",n) if name in NATIVE else f"{n}\n".encode()
def output_for(name,value): return struct.pack("<Q",int(value)) if name in NATIVE else value
def expected(n):
    x=1
    for _ in range(n):
        x=(x*33+17)%MOD
    return str(x).encode()+b"\n"
def invoke(cmd, data=None, timeout=90, cwd=None):
    return subprocess.run([str(a) for a in cmd],input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,cwd=cwd or ROOT)
def checked(cmd, **kw):
    p=invoke(cmd,**kw)
    if p.returncode: raise RuntimeError(f"{cmd[0]} exit {p.returncode}: {p.stderr.decode(errors='replace')[-3000:]}")
    return p
def version(cmd):
    p=checked(cmd,timeout=120)
    return (p.stdout+p.stderr).decode(errors="replace").strip()[:4000]
# Positive bounded integers; intermediates < 34 million; JS Number is exact here.
sources={
"SUTLAC v2":("main.stc",(V2/"modulo.stc").read_text()),
"SUTLAC v2 no-opt":("main.stc",(V2/"modulo.stc").read_text()),
"C GCC u64":("main.c",(V2/"reference.c").read_text()),
"C Clang u64":("main.c",(V2/"reference.c").read_text()),
"C GCC u32":("main.c",'''#include <stdint.h>
#include <unistd.h>
int main(void){uint64_t n,out;uint32_t x=1;if(read(0,&n,8)!=8)return 74;for(uint64_t i=0;i<n;i++)x=(x*33u+17u)%1000003u;out=x;return write(1,&out,8)==8?0:74;}
'''),
"C Clang u32":("main.c",'''#include <stdint.h>
#include <unistd.h>
int main(void){uint64_t n,out;uint32_t x=1;if(read(0,&n,8)!=8)return 74;for(uint64_t i=0;i<n;i++)x=(x*33u+17u)%1000003u;out=x;return write(1,&out,8)==8?0:74;}
'''),
"Java":("Main.java",'''import java.util.Scanner;
class Main { public static void main(String[] args){long n=new Scanner(System.in).nextLong(),x=1;for(long i=0;i<n;i++)x=(x*33+17)%1000003;System.out.println(x);}}
'''),
"JavaScript":("main.js",'''const n=Number(require("fs").readFileSync(0,"utf8").trim());let x=1;for(let i=0;i<n;i++)x=(x*33+17)%1000003;console.log(x);
'''),
"Rust u32":("main.rs",'''use std::io;
fn main(){let mut s=String::new();io::stdin().read_line(&mut s).unwrap();let n:u64=s.trim().parse().unwrap();let mut x=1u32;for _ in 0..n{x=(x*33+17)%1000003;}println!("{x}");}
'''),
"Rust":("main.rs",'''use std::io;
fn main(){let mut s=String::new();io::stdin().read_line(&mut s).unwrap();let n:i64=s.trim().parse().unwrap();let mut x:i64=1;for _ in 0..n{x=x*33+17;x=x-(x/1000003)*1000003;}println!("{x}");}
'''),
"C++":("main.cpp",'''#include <iostream>
#include <cstdint>
int main(){int64_t n,x=1;if(!(std::cin>>n))return 1;for(int64_t i=0;i<n;++i){x=x*33+17;x=x-(x/1000003)*1000003;}std::cout<<x<<"\\n";}
'''),
"Python":("main.py",'''def main():
    n=int(input())
    x=1
    for _ in range(n):
        x=x*33+17
        x=x-(x//1000003)*1000003
    print(x)
if __name__=="__main__": main()
'''),
"Go":("main.go",'''package main
import "fmt"
func main(){var n int64;fmt.Scan(&n);var x int64=1;for i:=int64(0);i<n;i++{x=x*33+17;x=x-(x/1000003)*1000003};fmt.Println(x)}
'''),
"TypeScript":("main.ts",'''declare function require(name:string):any;
const fs=require("fs");
function main():void {const n=Number(fs.readFileSync(0,"utf8").trim());let x=1;for(let i=0;i<n;i++){x=x*33+17;x=x-Math.trunc(x/1000003)*1000003;} console.log(x);}
main();
'''),
"Zig":("main.zig",'''extern "c" fn scanf([*:0]const u8, ...) c_int;
extern "c" fn printf([*:0]const u8, ...) c_int;
pub fn main() void {var n:i64=0;if(scanf("%lld",&n)!=1) return;var x:i64=1;var i:i64=0;while(i<n):(i+=1){x=x*33+17;x=x-@divTrunc(x,1000003)*1000003;}_=printf("%lld\\n",x);}
'''),
"Swift":("main.swift",'''let n=Int64(readLine()!)!
var x:Int64=1
if n>0 {for _ in 0..<n {x=x*33+17;x=x-(x/1000003)*1000003}}
print(x)
'''),
"Kotlin":("Main.kt",'''fun main(){val n=readln().trim().toLong();var x=1L;for(i in 0L until n){x=x*33+17;x=x-(x/1000003)*1000003};println(x)}
'''),
"Nim":("main.nim",'''import strutils
let n = parseBiggestInt(stdin.readLine())
var x: int64 = 1
var i: int64 = 0
while i < n:
  x = x*33+17
  x = x-(x div 1000003)*1000003
  inc i
echo x
'''),
"Julia":("main.jl",'''function main()
    n=parse(Int64,readline())
    x=Int64(1)
    for i in 1:n
        x=x*33+17
        x=x-div(x,1000003)*1000003
    end
    println(x)
end
main()
'''),
"Mojo":("main.mojo",'''def main() raises:
    var n = Int(input().strip())
    var x = 1
    for _ in range(n):
        x = x*33+17
        x = x-(x//1000003)*1000003
    print(x)
'''),
"V":("main.v",'''import os
fn main() {
    n := os.input('').i64()
    mut x := i64(1)
    for i := i64(0); i < n; i++ {
        x = x*33+17
        x = x-(x/1000003)*1000003
    }
    println(x)
}
'''),
"D":("main.d",'''import std.stdio, std.conv, std.string;
void main(){long n=readln().strip().to!long;long x=1;for(long i=0;i<n;i++){x=x*33+17;x=x-(x/1000003)*1000003;}writeln(x);}
'''),
"C#":("Program.cs",'''using System;
class Program {static void Main(){long n=long.Parse(Console.ReadLine()!);long x=1;for(long i=0;i<n;i++){x=x*33+17;x=x-(x/1000003)*1000003;}Console.WriteLine(x);}}
'''),
"Carbon":("main.carbon",'''import Core library "io";
import Cpp library "<cstdio>";
fn Run() {
    var n: i64 = 0;
    var c: Cpp.int = Cpp.getchar();
    while (c >= 48 and c <= 57) {
        n = n * 10 + (c - 48) as i64;
        c = Cpp.getchar();
    }
    var x: i64 = 1;
    var i: i64 = 0;
    while (i < n) {
        x = x * 33 + 17;
        x = x - (x / 1000003) * 1000003;
        i = i + 1;
    }
    Core.Print(x);
}
'''),
"Elixir":("main.exs",'''defmodule Bench do
  def loop(0,x), do: x
  def loop(n,x) do
    y=x*33+17
    loop(n-1,y-div(y,1000003)*1000003)
  end
end
n=IO.read(:line)|>String.trim()|>String.to_integer()
IO.puts(Bench.loop(n,1))
''')
}
def adapter(name, s, exe, folder):
    p=str(s); e=str(exe)
    if name.startswith("SUTLAC v2"):
        return [str(FIRIN)],["gcc","--version"],[str(FIRIN),p,"-o",e]+(["--no-opt"] if name.endswith("no-opt") else []),[e]
    if name.startswith("C GCC") or name.startswith("C Clang"):
        cc="gcc" if name.startswith("C GCC") else "clang"
        return [cc],[cc,"--version"],[cc,"-O3","-std=c17","-DMODULO",p,"-o",e],[e]
    if name=="Java": return ["javac","java"],["java","-version"],["javac","-d",str(folder),p],["java","-cp",str(folder),"Main"]
    if name=="JavaScript": return ["node"],["node","--version"],None,["node",p]
    if name in ("Rust","Rust u32"): return ["rustc"],["rustc","-Vv"],["rustc","--edition=2024","-C","opt-level=3","-C","codegen-units=1",p,"-o",e],[e]
    if name=="C++": return ["g++"],["g++","--version"],["g++","-O3","-std=c++20",p,"-o",e],[e]
    if name=="Python": return ["python3"],["python3","--version"],None,["python3",p]
    if name=="Go": return ["go"],["go","version"],["go","build","-o",e,p],[e]
    if name=="TypeScript": return ["tsc","node"],["tsc","--version"],["tsc","--target","ES2022","--module","commonjs","--outDir",str(folder),p],["node",str(folder/"main.js")]
    if name=="Zig":
        z=shutil.which("zig") or shutil.which("python-zig") or "zig"
        return [z],[z,"version"],[z,"build-exe","-O","ReleaseFast","-lc",p,"-femit-bin="+e],[e]
    if name=="Swift": return ["swiftc"],["swiftc","--version"],["swiftc","-O",p,"-o",e],[e]
    if name=="Kotlin": return ["kotlinc","java"],["kotlinc","-version"],["kotlinc",p,"-include-runtime","-d",str(folder/"main.jar")],["java","-jar",str(folder/"main.jar")]
    if name=="Nim": return ["nim"],["nim","--version"],["nim","c","-d:release","--opt:speed","--out:"+e,p],[e]
    if name=="Julia": return ["julia"],["julia","--version"],None,["julia","--startup-file=no","-O3",p]
    if name=="Mojo": return ["mojo"],["mojo","--version"],["mojo","build","-O3",p,"-o",e],[e]
    if name=="V": return ["v"],["v","version"],["v","-prod","-o",e,p],[e]
    if name=="D": return ["ldc2"],["ldc2","--version"],["ldc2","-O3","-release",p,"-of="+e],[e]
    if name=="C#":
        if not shutil.which("dotnet"): return ["dotnet"],["dotnet","--version"],None,[]
        major=checked(["dotnet","--version"]).stdout.decode().split(".")[0]
        (folder/"main.csproj").write_text(f'<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net{major}.0</TargetFramework></PropertyGroup></Project>')
        return ["dotnet"],["dotnet","--info"],["dotnet","build",str(folder/"main.csproj"),"-c","Release","-o",str(folder/"build"),"--nologo"],["dotnet",str(folder/"build/main.dll")]
    if name=="Carbon":
        # The measured loop and input handling are Carbon; only standard getchar is imported.
        c=shutil.which("carbon")
        if not c: return ["carbon"],["carbon","--version"],None,[]
        wrapper=folder/"build_carbon.py"
        wrapper.write_text("""import subprocess,sys
c,src,out=sys.argv[1:]
help_text=subprocess.run([c,"compile","--help"],capture_output=True,text=True,check=True).stdout
if "--opt-level" in help_text:
    opt=["--opt-level=3"]
elif "-O" in help_text:
    opt=["-O3"]
else:
    raise SystemExit("Carbon optimization flag not verified; refusing unoptimized comparison")
subprocess.run([c,"compile",*opt,"--output="+out+".o",src],check=True)
subprocess.run([c,"link","--output="+out,out+".o"],check=True)
""")
        return [c],[c,"--version"],[sys.executable,str(wrapper),c,p,e],[e]
    if name=="Elixir": return ["elixir"],["elixir","--version"],None,["elixir",p]
    raise ValueError(name)

def main():
    cpu=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu})
    FIRIN.unlink(missing_ok=True)
    checked(["gcc","-std=c17","-D_POSIX_C_SOURCE=200809L","-Wall","-Wextra","-Werror","-pedantic","-O2",V2/"firin_v2.c","-o",FIRIN],timeout=120)
    report={"sha":checked(["git","rev-parse","HEAD"]).stdout.decode().strip() if (ROOT/".git").exists() else None,
        "platform":platform.platform(),"cpu":platform.processor(),"cpu_info":pathlib.Path("/proc/cpuinfo").read_text().splitlines()[:30] if pathlib.Path("/proc/cpuinfo").exists() else [],
        "metric":"process wall time, pinned CPU, startup and JIT included; native Firin/C rows use 8-byte binary I/O; other rows decimal text; same numerical input/output checked; no cross-machine comparisons",
        "affinity":cpu,"firin_source_sha256":hashlib.sha256((V2/"firin_v2.c").read_bytes()).hexdigest(),"firin_workload_sha256":hashlib.sha256((V2/"modulo.stc").read_bytes()).hexdigest(),
        "samples":SAMPLES,"cases":list(CASES),"languages":{}}
    report["provisioning"]="Installed runner tools only (Zig checksum-verified and optional distro packages via workflow); absent tools reported."
    results=report["languages"]; ready={}
    answers={n:expected(n) for n in CASES}
    for name,(filename,source) in sources.items():
        print(f"Validating {name}",flush=True)
        folder=OUT/name.replace("+","p").replace("#","sharp");folder.mkdir(exist_ok=True)
        s=folder/filename;s.write_text(source);exe=folder/"program"
        row=results[name]={"source_sha256":hashlib.sha256(source.encode()).hexdigest(),"status":"NOT_RUN"}
        try:
            tools,vc,build,run=adapter(name,s,exe,folder)
            missing=[t for t in tools if not shutil.which(t)]
            if missing:
                row.update(status="MISSING_TOOLCHAIN",missing=missing);continue
            row["version"]=version(vc)
            if name=="TypeScript": row["node_version"]=version(["node","--version"])
            if name=="Kotlin": row["java_version"]=version(["java","-version"])
            exe.unlink(missing_ok=True)
            if build:
                start=time.perf_counter_ns();checked(build,timeout=300,cwd=folder);row["build_ns"]=time.perf_counter_ns()-start
            else: row["build_ns"]=None
            row["build_command"]=build;row["run_command"]=run
            for n in CASES:
                p=checked(run,data=input_for(name,n),timeout=60,cwd=folder)
                if p.stdout!=output_for(name,answers[n]) or p.stderr: raise ValueError(f"incorrect n={n}: {p.stdout!r} {p.stderr!r}, expected={answers[n]!r}")
            row["status"]="CORRECT";row["measurements"]={str(n):[] for n in TIMED};ready[name]=(run,folder)
        except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired) as exc:
            row.update(status="BUILD_OR_CORRECTNESS_FAIL",error=str(exc))
            print(f"{name}: {exc}",flush=True)
    (OUT/"report.json").write_text(json.dumps(report,indent=2))
    rng=random.Random(90210)
    for n in TIMED:
        print(f"Timing {n} iterations",flush=True)
        for _ in range(SAMPLES):
            order=list(ready);rng.shuffle(order)
            for name in order:
                row=results[name]
                if row["status"]!="CORRECT":continue
                try:
                    run,folder=ready[name];start=time.perf_counter_ns()
                    p=checked(run,data=input_for(name,n),timeout=60,cwd=folder)
                    elapsed=time.perf_counter_ns()-start
                    if p.stdout!=output_for(name,answers[n]) or p.stderr: raise ValueError("timed output mismatch")
                    row["measurements"][str(n)].append(elapsed)
                except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired) as exc:
                    row.update(status="TIMED_FAIL",error=str(exc))
                    print(f"{name}: {exc}",flush=True)
    for row in results.values():
        if row["status"]=="CORRECT":
            row["status"]="MEASURED"
            row["summary"]={}
            for n,values in row["measurements"].items():
                med=statistics.median(values)
                row["summary"][n]={"median_ns":med,"min_ns":min(values),"max_ns":max(values),"relative_mad":statistics.median(abs(v-med) for v in values)/med}
    (OUT/"report.json").write_text(json.dumps(report,indent=2))
    print("language | status | 1m median ms | 10m median ms | build ms")
    for name,row in results.items():
        vals=[f"{row['summary'][str(n)]['median_ns']/1e6:.3f}" if row["status"]=="MEASURED" else "-" for n in TIMED]
        print(f"{name} | {row['status']} | {' | '.join(vals)} | {row['build_ns']/1e6:.3f}" if row.get("build_ns") is not None else f"{name} | {row['status']} | {' | '.join(vals)} | -")
    if any(results[n]["status"]!="MEASURED" for n in ("SUTLAC v2","SUTLAC v2 no-opt","Rust","Rust u32","C GCC u64","C Clang u64","C GCC u32","C Clang u32")):raise SystemExit("Required native comparators unavailable; no acceptance")
if __name__=="__main__": main()
