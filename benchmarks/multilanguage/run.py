#!/usr/bin/env python3
"""Exploratory multi-language integer recurrence; no change to core parity gates."""
import hashlib, json, os, pathlib, platform, random, shutil, statistics, subprocess, time, sys
ROOT=pathlib.Path(__file__).resolve().parents[2]
OUT=ROOT/"target"/"multilanguage-runtime-v0"
OUT.mkdir(parents=True,exist_ok=True)
MOD=1000003
CASES=(0,1,7,1000000,10000000)
TIMED=CASES[-2:]
SAMPLES=7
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
"Sutlac":("main.evo","n = input_int\nx = n - n + 1\nrepeat n\n    x = x * 33 + 17\n    x = x - (x / 1000003) * 1000003\nend\nprint x\n"),
"Rust":("main.rs",'''use std::io;
fn main(){let mut s=String::new();io::stdin().read_line(&mut s).unwrap();let n:i64=s.trim().parse().unwrap();let mut x:i64=1;for _ in 0..n{x=x*33+17;x=x-(x/1000003)*1000003;}println!("{x}");}
'''),
"C17 GCC i64":("main.c",'''#include <stdio.h>
#include <stdint.h>
#include <inttypes.h>
int main(void){int64_t n,x=1;if(scanf("%" SCNd64,&n)!=1)return 1;for(int64_t i=0;i<n;++i){x=x*33+17;x=x-(x/1000003)*1000003;}printf("%" PRId64 "\\n",x);return 0;}
'''),
"C17 GCC u32":("main.c",'''#include <stdio.h>
#include <stdint.h>
#include <inttypes.h>
int main(void){int64_t n;uint32_t x=1;if(scanf("%" SCNd64,&n)!=1)return 1;for(int64_t i=0;i<n;++i){x=(x*33u+17u)%1000003u;}printf("%" PRIu32 "\\n",x);return 0;}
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
sources["C17 Clang i64"]=sources["C17 GCC i64"]
sources["C17 Clang u32"]=sources["C17 GCC u32"]
sources["Sutlac baseline"]=sources["Sutlac"]

def adapter(name, s, exe, folder):
    p=str(s); e=str(exe)
    if name=="Sutlac":
        return ["cargo","rustc"],["rustc","-Vv"],[str(ROOT/"target/release/evo"),"build",p,e,"--no-cache"],[e]
    if name=="Sutlac baseline":
        baseline=os.environ.get("SUTLAC_BASELINE_EVO","sutlac-baseline-unavailable")
        return [baseline,"rustc"],["rustc","-Vv"],[baseline,"build",p,e,"--no-cache"],[e]
    if name.startswith("C17 "):
        compiler="gcc" if "GCC" in name else "clang"
        return [compiler],[compiler,"--version"],[compiler,"-O3","-std=c17","-Wall","-Wextra","-Werror",p,"-o",e],[e]
    if name=="Rust": return ["rustc"],["rustc","-Vv"],["rustc","--edition=2024","-C","opt-level=3","-C","codegen-units=1",p,"-o",e],[e]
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
def provision():
    # Optional isolated installs. Never turn a failed install into a fabricated score.
    results={}
    if os.environ.get("GITHUB_ACTIONS")!="true":
        return results
    root=OUT/"toolchains"
    root.mkdir(exist_ok=True)
    env=root/"venv"
    os.environ["PATH"]=str(env/"bin")+os.pathsep+os.environ["PATH"]
    def attempt(name, commands, paths=()):
        print(f"Provisioning {name}",flush=True)
        try:
            for cmd in commands: checked(cmd,timeout=240)
            for p in paths: os.environ["PATH"]=str(p)+os.pathsep+os.environ["PATH"]
            results[name]={"status":"INSTALLED"}
        except (OSError,RuntimeError,subprocess.TimeoutExpired) as exc:
            results[name]={"status":"INSTALL_FAIL","error":str(exc)}
            print(f"{name}: {exc}",flush=True)
    attempt("venv",[[sys.executable,"-m","venv",str(env)]])
    if not (shutil.which("zig") or shutil.which("python-zig")):
        attempt("Zig",[[str(env/"bin/python"),"-m","pip","install","--disable-pip-version-check","ziglang==0.15.2"]])
    if not shutil.which("mojo"):
        attempt("Mojo",[[str(env/"bin/python"),"-m","pip","install","--disable-pip-version-check","mojo==1.2.0"]])
    if not shutil.which("v"):
        archive=root/"v_linux.zip"
        attempt("V",[
            ["curl","--fail","--location","--retry","2","--connect-timeout","15","--max-time","150","https://github.com/vlang/v/releases/download/0.4.12/v_linux.zip","-o",str(archive)],
            ["unzip","-q",str(archive),"-d",str(root)]],
            [root/"v"])
    if not shutil.which("carbon"):
        carbon_version="0.0.0-0.nightly.2026.12.01"
        archive=root/("carbon_toolchain-"+carbon_version+".tar.gz")
        release="https://github.com/carbon-language/carbon-lang/releases/download/v"+carbon_version+"/"
        attempt("Carbon",[
            ["curl","--fail","--location","--retry","2","--connect-timeout","15","--max-time","150",release+archive.name,"-o",str(archive)],
            ["tar","-xzf",str(archive),"-C",str(root)]],
            [root/("carbon_toolchain-"+carbon_version)/"bin"])
    return results

def validate_optimization():
    baseline=os.environ.get("SUTLAC_BASELINE_EVO")
    if not baseline:
        return {"status":"BASELINE_UNAVAILABLE"}
    folder=OUT/"optimization-evidence"
    folder.mkdir(exist_ok=True)
    source=folder/"boundary.evo"
    source.write_text("n = input_int\nx = input_int\nrepeat n\nx = x * 33 + 17\nx = x - (x / 1000003) * 1000003\nend\nprint x\n")
    candidate=str(ROOT/"target/release/evo")
    for label,compiler in (("baseline",baseline),("candidate",candidate)):
        checked([compiler,"build",source,folder/label,"--no-cache"])
        emitted=checked([compiler,"emit-rust",source]).stdout
        generated=folder/(label+".rs")
        generated.write_bytes(emitted)
        checked(["rustc","--edition=2024","-C","opt-level=3","-C","codegen-units=1","--emit=asm,llvm-ir","--out-dir",folder,generated])
    cases=[(n,x) for n in (-1,0,1,7,100) for x in (-9223372036854775808,-1000004,-1,0,1,1000002,1000003,2147483647,9223372036854775807)]
    for n,x in cases:
        data=f"{n}\n{x}\n".encode()
        a=checked([folder/"baseline"],data=data)
        b=checked([folder/"candidate"],data=data)
        if (a.stdout,a.stderr)!=(b.stdout,b.stderr):
            raise ValueError(f"optimization differential mismatch n={n} x={x}: {a.stdout!r} != {b.stdout!r}")
    if b"__sutlac_opt_state" not in (folder/"candidate.rs").read_bytes():
        raise ValueError("optimized code path missing")
    if b"__sutlac_opt_state" in (folder/"baseline.rs").read_bytes():
        raise ValueError("baseline contaminated")
    return {"status":"PASS","cases":len(cases),"baseline_sha256":hashlib.sha256((folder/"baseline").read_bytes()).hexdigest(),"candidate_sha256":hashlib.sha256((folder/"candidate").read_bytes()).hexdigest()}

def main():
    report={"sha":checked(["git","rev-parse","HEAD"]).stdout.decode().strip() if (ROOT/".git").exists() else None,
        "platform":platform.platform(),"cpu":platform.processor(),"cpu_info":pathlib.Path("/proc/cpuinfo").read_text().splitlines()[:30] if pathlib.Path("/proc/cpuinfo").exists() else [],
        "metric":"process wall time, startup and JIT included; compilation separate; no cross-machine comparisons",
        "samples":SAMPLES,"cases":list(CASES),"languages":{}}
    report["provisioning"]=provision()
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
            if name=="Sutlac":
                # The workspace has no committed lockfile; all current dependencies are local.
                checked(["cargo","generate-lockfile","--offline"],timeout=120)
                row["cargo_lock_sha256"]=hashlib.sha256((ROOT/"Cargo.lock").read_bytes()).hexdigest()
                checked(["cargo","build","--release","--offline","--locked","-p","evo-cli"],timeout=600)
            if build:
                start=time.perf_counter_ns();checked(build,timeout=300,cwd=folder);row["build_ns"]=time.perf_counter_ns()-start
            else: row["build_ns"]=None
            row["build_command"]=build;row["run_command"]=run
            for n in CASES:
                p=checked(run,data=f"{n}\n".encode(),timeout=60,cwd=folder)
                if p.stdout!=answers[n] or p.stderr: raise ValueError(f"incorrect n={n}: {p.stdout!r} {p.stderr!r}, expected={answers[n]!r}")
            row["status"]="CORRECT";row["measurements"]={str(n):[] for n in TIMED};ready[name]=(run,folder)
        except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired) as exc:
            row.update(status="BUILD_OR_CORRECTNESS_FAIL",error=str(exc))
            print(f"{name}: {exc}",flush=True)
    try:
        report["optimization_differential"]=validate_optimization()
    except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired) as exc:
        report["optimization_differential"]={"status":"FAIL","error":str(exc)}
    print("Optimization differential:",json.dumps(report["optimization_differential"]),flush=True)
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
                    p=checked(run,data=f"{n}\n".encode(),timeout=60,cwd=folder)
                    elapsed=time.perf_counter_ns()-start
                    if p.stdout!=answers[n] or p.stderr: raise ValueError("timed output mismatch")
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
    required=("Sutlac","Rust","Sutlac baseline","C17 GCC i64","C17 GCC u32","C17 Clang i64","C17 Clang u32")
    if any(results[n]["status"]!="MEASURED" for n in required):raise SystemExit("Required C/Rust/Sutlac comparator unavailable")
    if report["optimization_differential"]["status"]!="PASS":raise SystemExit("Optimization differential not accepted")
    candidate=results["Sutlac"]["summary"]["10000000"]
    baseline=results["Sutlac baseline"]["summary"]["10000000"]
    c_rows={n:results[n]["summary"]["10000000"] for n in required if n.startswith("C17 ")}
    fastest=min(c_rows,key=lambda n:c_rows[n]["median_ns"])
    print(f"C research target: candidate/baseline={candidate['median_ns']/baseline['median_ns']:.6f}; candidate/{fastest}={candidate['median_ns']/c_rows[fastest]['median_ns']:.6f}; relative MAD candidate={candidate['relative_mad']:.6f}; fastest C={c_rows[fastest]['relative_mad']:.6f}")
if __name__=="__main__": main()
