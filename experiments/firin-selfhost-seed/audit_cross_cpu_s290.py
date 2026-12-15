"""Strict cross-CPU audit. Historical exact input, fastest rival, worst fixed candidate."""
import argparse, concurrent.futures, json, math, re, statistics, subprocess
from pathlib import Path

RIVALS=("gcc","clang","g++","clang++","rustc")
CPU_REQUIRED=("AMD EPYC 9V74 80-Core Processor","AMD EPYC 9V45 96-Core Processor",
 "AMD EPYC 7763 64-Core Processor","Intel(R) Xeon(R) 6975P-C","Intel(R) Xeon(R) 6973P-C",
 "INTEL(R) XEON(R) PLATINUM 8573C","Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz")
PAIRS=(("affine_multi","nested"),("affine_multi","hybrid"),("cfg_backedge","nested"),
 ("hash1","nested"),("hash1","hybrid"))
def plan(s):
 pairs=tuple((f,"") for f in ("affine_sum","affine_bias","affine_multi","cfg_backedge","hash1")) if s=="S279" else PAIRS
 return {f"{f}{'-'+m if m else ''}-w{w}":(f,m,w) for f,m in pairs for w in (range(6,11) if s in ("S283","S287","S288","S289") else range(2,7))}
def require(ok,msg):
 if not ok:raise ValueError(msg)
def cpu(s):
 require(isinstance(s,str) and bool(s.strip()),"empty cpu")
 return " ".join(s.split()).casefold()
def median(x):
 a=x["raw_ns"]
 require(len(a)==101 and all(type(v) is int and v>0 for v in a),"invalid raw samples")
 a=sorted(a);m=statistics.median(a)
 require((x["median_ns"],x["p95_ns"],x["p99_ns"],x["mad_ns"])==
  (m,a[95],a[99],statistics.median(abs(v-m) for v in a)),"statistics mismatch")
 return m
def extract(log,s,lane,cc,jid,rid,head):
 marks={k:[] for k in ("FAMILY","SCORE","ACCEPT")}
 for line in log.splitlines():
  line=re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]","",line)
  m=re.search(r"STC_"+s+r"_(FAMILY|SCORE|ACCEPT) (\{.*\})\s*$",line)
  if m:marks[m[1]].append(json.loads(m[2]))
 require([len(marks[k]) for k in ("FAMILY","SCORE","ACCEPT")]==[1,3,1],"missing evidence")
 meta=marks["FAMILY"][0];acc=marks["ACCEPT"][0];candidate=s.lower()
 family,mode,width=plan(s)[lane]
 require(acc["lane"]==lane and acc["profiles"]==3 and acc["pure_STC"] and not acc["runtime_init"]
  and acc["oracle"]>0 and acc["negative"]>0,"invalid correctness evidence")
 require((meta["family"],meta.get("mode",""),meta["width"])==(family,mode,width),"wrong family")
 require(cpu(meta["cpu"])==cpu(acc["cpu"]),"cpu mismatch")
 ident=tuple(meta["variants"][candidate][k] for k in ("source_blob","ir_sha256","elf_sha256","clock_sha256"))
 require(all(re.fullmatch(r"[0-9a-f]{"+str(n)+"}",v) for n,v in zip((40,64,64,64),ident)),"bad candidate identity")
 require(all(re.fullmatch(r"[0-9a-f]{64}",meta["variants"][k]["elf_sha256"]) for k in RIVALS),"bad rival identity")
 out=[];raw=0
 for x in marks["SCORE"]:
  require((x["family"],x.get("mode",""),x["width"])==(family,mode,width) and cpu(x["cpu"])==cpu(meta["cpu"]),"wrong score")
  require(re.fullmatch(r"(?:[0-9a-f]{2})+",x["input"]) and re.fullmatch(r"[0-9a-f]{16}",x["checksum"]),"invalid input")
  med={k:median(v) for k,v in x["body"].items()};raw+=101*len(med)
  fastest=min(RIVALS,key=lambda k:med[k])
  require(med[x["fastest"]]==med[fastest] and x["fastest"] in RIVALS,"wrong fastest rival")
  require(math.isclose(x["ratios"][candidate],med[fastest]/med[candidate],rel_tol=1e-12),"wrong ratio")
  require(x["fivefold"][candidate]==(med[fastest]>=5*med[candidate]),"wrong fivefold")
  out.append(dict(slice=s,lane=lane,cc=cc,job=jid,run=rid,head=head,family=family,
   position=x["position"],input=x["input"],checksum=x["checksum"],cpu=cpu(x["cpu"]),
   cpu_name=x["cpu"],rival=fastest,rival_ns=med[fastest],stc_ns=med[candidate],identity=ident))
 require({x["position"] for x in out}=={3,4,5} and raw==acc["raw"],"denominator mismatch")
 return out,acc["oracle"],acc["negative"],raw
def aggregate(rows,s,required):
 required={cpu(x) for x in required}|{r["cpu"] for r in rows}
 profiles={};baselines={};group={}
 for r in rows:
  key=(r["family"],r["position"]);full=key+(r["input"],r["checksum"])
  require(key not in profiles or profiles[key]==full,"mixed input/checksum")
  profiles[key]=full
  if full not in baselines or r["rival_ns"]<baselines[full]["rival_ns"]:baselines[full]=r
  if r["slice"]==s:group.setdefault((r["lane"],full),[]).append(r)
 results=[];lanes={}
 for (lane,key),rr in sorted(group.items()):
  fast=baselines[key];slow=max(rr,key=lambda r:r["stc_ns"])
  seen={r["cpu"] for r in rr};missing=sorted(required-seen);ids={tuple(r["identity"]) for r in rr}
  ratio=fast["rival_ns"]/slow["stc_ns"]
  status="FAIL" if 5*slow["stc_ns"]>fast["rival_ns"] else "INCOMPLETE" if missing or len(ids)!=1 else "PASS"
  v=dict(lane=lane,family=key[0],position=key[1],input=key[2],checksum=key[3],status=status,
   ratio=ratio,target_ns=fast["rival_ns"]/5,fastest_rival=fast,slowest_stc=slow,
   missing_cpus=missing,observed_cpus=sorted(seen),identities=len(ids))
  results.append(v);lanes.setdefault(lane,[]).append(v)
 require(set(lanes)==set(plan(s)),"incomplete candidate plan")
 def all_status(states):
  return "FAIL" if "FAIL" in states else "INCOMPLETE" if "INCOMPLETE" in states else "PASS"
 lane_results=[]
 for lane,rr in sorted(lanes.items()):
  require({r["position"] for r in rr}=={3,4,5},"missing positions")
  lane_results.append(dict(lane=lane,family=plan(s)[lane][0],status=all_status({r["status"] for r in rr}),
   worst_ratio=min(r["ratio"] for r in rr)))
 families=[]
 for f in sorted({r["family"] for r in lane_results}):
  choices=[r for r in lane_results if r["family"]==f];states={r["status"] for r in choices}
  best=max(choices,key=lambda r:r["worst_ratio"])
  families.append(dict(family=f,status="PASS" if "PASS" in states else "INCOMPLETE" if "INCOMPLETE" in states else "FAIL",best_observed_candidate=best))
 return dict(candidate_slice=s,scope="selected frozen classical body profiles",global_release="NOT_EVALUATED",
  status=all_status({r["status"] for r in families}),required_cpus=sorted(required),
  family_results=families,lane_results=lane_results,profile_results=results)
def api(path):
 # Capture raw log bytes, never forward terminal escapes to the console.
 cmd=["gh","api"]
 if path.endswith("/logs"):cmd.append("--allow-escape-sequences")
 return subprocess.check_output(cmd+[path],timeout=90)
def get_run(repo,s,rid,head,cache):
 obj=json.loads(api(f"repos/{repo}/actions/runs/{rid}"))
 require(obj["head_sha"]==head and obj["status"]=="completed" and obj["conclusion"]=="success"
  and obj["event"]=="push" and obj["path"].split("@")[0]==f".github/workflows/firin-{s.lower()}-replay.yml","wrong run")
 mixed=s in ("S288","S289")
 count=200 if mixed else 50
 jobs=[]
 for page in range(1,(count+99)//100+1):
  batch=json.loads(api(f"repos/{repo}/actions/runs/{rid}/jobs?per_page=100&filter=latest&page={page}"))
  require(batch["total_count"]==count,"job denominator")
  jobs.extend(batch["jobs"])
 require(len(jobs)==count and len({j["id"] for j in jobs})==count,"incomplete paginated jobs")
 expected={(cc,lane) for cc in ("gcc","clang") for lane in plan(s)}
 probes={(cc,f"probe-{i}") for cc in ("gcc","clang") for i in range(75)} if mixed else set()
 found={};generated={}
 for j in jobs:
  m=re.fullmatch(r"frozen \((gcc|clang), ([a-z0-9_-]+)\)",j["name"])
  require(m and j["conclusion"]=="success" and j["head_sha"]==head,"unexpected job")
  key=tuple(m.groups())
  require(key not in found and key not in generated and key in expected|probes,"duplicate or unexpected lane")
  (generated if key in probes else found)[key]=j["id"]
 require(set(found)==expected and set(generated)==probes,"missing lanes")
 cache.mkdir(parents=True,exist_ok=True)
 def one(item):
  (cc,lane),jid=item;raw=api(f"repos/{repo}/actions/jobs/{jid}/logs")
  (cache/f"{rid}-{jid}.log").write_bytes(raw)
  return extract(raw.decode("utf-8"),s,lane,cc,jid,rid,head)
 def read_probe(item):
  (cc,lane),jid=item
  raw=api(f"repos/{repo}/actions/jobs/{jid}/logs")
  (cache/f"{rid}-{jid}.log").write_bytes(raw)
  found=[]
  for line in raw.decode("utf-8").splitlines():
   line=re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]","",line)
   m=re.search(r"STC_"+s+r"_GENERATED_ACCEPT (\{.*\})\s*$",line)
   if m:found.append(json.loads(m[1]))
  require(len(found)==1,"generated marker missing/duplicate")
  x=found[0]
  require(x["lane"]==lane and x["programs"]==18 and x["oracle"]>0 and x["negative"]>0 and x["timed_oracle"]>0 and x["removed_bytes"]>0,"bad generated denominator")
  require(len(x["ir_sha256"])==18 and len(set(x["ir_sha256"]))==18 and all(re.fullmatch(r"[0-9a-f]{64}",h) for h in x["ir_sha256"]),"bad generated identities")
  return cc,lane,x
 with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
  scores=list(ex.map(one,found.items()))
  probe_rows=list(ex.map(read_probe,generated.items()))
 if mixed:
  groups={}
  for cc,lane,x in probe_rows:groups.setdefault(lane,{})[cc]=x
  require(len(groups)==75 and all(set(q)=={"gcc","clang"} and q["gcc"]["ir_sha256"]==q["clang"]["ir_sha256"] for q in groups.values()),"seed parity mismatch")
  require(len({h for q in groups.values() for h in q["gcc"]["ir_sha256"]})==1350,"duplicate generated programs")
  print("STRICT_GENERATED_EVIDENCE",json.dumps(dict(slice=s,jobs=len(probe_rows),programs=sum(x["programs"] for _,_,x in probe_rows),oracle=sum(x["oracle"] for _,_,x in probe_rows),negative=sum(x["negative"] for _,_,x in probe_rows),removed_bytes=sum(x["removed_bytes"] for _,_,x in probe_rows))),flush=True)
 return scores
def selftest():
 rows=[]
 for lane,(family,mode,w) in plan("S283").items():
  for p in (3,4,5):
   for c in ("fast","slow"):
    rows.append(dict(slice="S283",lane=lane,family=family,position=p,input=str(p),checksum="x",cpu=c,cpu_name=c,
     rival_ns=100 if c=="fast" else 500,stc_ns=10 if c=="fast" else 20,identity=("same",)))
 require(aggregate(rows,"S283",["fast","slow"])["status"]=="PASS","boundary")
 require(aggregate(rows,"S283",["fast","slow","absent"])["status"]=="INCOMPLETE","coverage")
 require(aggregate([dict(x,stc_ns=21) if x["cpu"]=="slow" else x for x in rows],"S283",[])["status"]=="FAIL","worst")
 old=dict(rows[0],slice="S279",rival_ns=99)
 require(aggregate(rows+[old],"S283",[])["status"]=="FAIL","historical faster rival")
 require(aggregate([dict(x,identity=("other",)) if x["cpu"]=="slow" else x for x in rows],"S283",[])["status"]=="INCOMPLETE","identity")
 bad=dict(rows[0],input="different")
 try:aggregate(rows+[bad],"S283",[])
 except ValueError:pass
 else:raise ValueError("accepted mixed input")
 # Verify captured terminal color escapes cannot alter the parsed JSON.
 sample="\x1b[36;1mSTC_S283_SCORE {\"ok\":1}\x1b[0m"
 require(re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]","",sample)=='STC_S283_SCORE {"ok":1}',"ansi stripping")
 print("STRICT_CROSS_CPU_SELFTEST 7/7 PASS")
def main():
 p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true");p.add_argument("--repo")
 p.add_argument("--run",action="append",default=[]);p.add_argument("--candidate",default="S288")
 p.add_argument("--required-cpu",action="append",default=[]);p.add_argument("--output",type=Path)
 p.add_argument("--logs",type=Path,default=Path("evidence/logs"));p.add_argument("--strict",action="store_true")
 a=p.parse_args()
 if a.self_test:selftest();return 0
 require(a.repo and a.output and a.run,"missing run arguments")
 rows=[];summaries=[];seen=set()
 for spec in a.run:
  s,rid,head=spec.split(":");require(s in ("S279","S281","S283","S287","S288","S289") and s not in seen,"invalid/duplicate slice");seen.add(s)
  rr=get_run(a.repo,s,int(rid),head,a.logs)
  for x,*_ in rr:rows.extend(x)
  summaries.append(dict(slice=s,run=int(rid),head=head,jobs=len(rr),matrix_jobs=200 if s in ("S288","S289") else 50,oracle=sum(x[1] for x in rr),negative=sum(x[2] for x in rr),raw=sum(x[3] for x in rr)))
 require(a.candidate in seen,"missing candidate")
 result=aggregate(rows,a.candidate,(*CPU_REQUIRED,*a.required_cpu));result["verified_runs"]=summaries;result["score_rows"]=len(rows)
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+"\n")
 print("STRICT_CROSS_CPU_RESULT",json.dumps({k:result[k] for k in ("status","candidate_slice","global_release","required_cpus","family_results","verified_runs","score_rows")}))
 return 2 if a.strict and result["status"]!="PASS" else 0
if __name__=="__main__":raise SystemExit(main())
