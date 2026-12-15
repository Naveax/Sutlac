"""S295 read-only exact campaign snapshot and strict observed S291 cross-CPU audit."""
import argparse,collections,concurrent.futures,hashlib,io,json,math,re,statistics,zipfile
from pathlib import Path
from audit_cross_cpu_s290 import api,require,median,cpu,CPU_REQUIRED,RIVALS
from generate_s291 import PLAN as PLAN291,geometry as geometry291
from generate_s292 import PLAN as PLAN292,FAMILIES as FAMILIES292
from generate_s293 import PACKS

ROOT=Path(__file__).resolve().parent
CAMPAIGN=json.loads((ROOT/"S295_CAMPAIGN_RUNS.json").read_text())
def expected(spec):
 cc=("gcc","clang")
 def matrix(name,lanes,suffix=""):
  return {f"{name} ({c}, {lane}){suffix}" for c in cc for lane in lanes}
 if spec["slice"]=="S291":
  return (matrix("preflight",["gate"])|matrix("performance_a",PLAN291[:125])|
   matrix("performance_b",PLAN291[125:])|matrix("regression_a",["reg-"+x for x in PLAN291[:125]])|
   matrix("regression_b",["reg-"+x for x in PLAN291[125:249]]))
 if spec["slice"]=="S292":
  out=set()
  for f in FAMILIES292:
   ls=[x for x in PLAN292 if x.startswith(f+"-")]
   out |= matrix("gate_"+f,["gate-"+f])|matrix("performance_"+f,ls)|matrix("regression_"+f,["reg-"+x for x in ls])
  return out
 n=242 if spec["package"]==12 else 250;half=n//2;s=" / native"
 return (matrix("preflight",[n-1],s)|matrix("performance_a",range(half),s)|matrix("performance_b",range(half,n),s)|
  matrix("regression_a",range(half),s)|matrix("regression_b",range(half,n-1),s))

def read_jobs(repo,spec):
 rid=spec["run"];obj=json.loads(api(f"repos/{repo}/actions/runs/{rid}"))
 require(obj["head_sha"]==spec["head"] and obj["event"]=="push" and obj["path"].split("@")[0]==spec["path"],"wrong run identity")
 want=expected(spec);require(len(want)==spec["jobs"],"plan denominator")
 jobs={};names=set();count=0
 for page in range(1,(spec["jobs"]+99)//100+1):
  batch=json.loads(api(f"repos/{repo}/actions/runs/{rid}/jobs?per_page=100&filter=latest&page={page}"))
  count=max(count,batch["total_count"])
  for j in batch["jobs"]:
   require(j["head_sha"]==spec["head"] and j["name"] in want and j["id"] not in jobs and j["name"] not in names,"wrong or duplicate job")
   jobs[j["id"]]=j;names.add(j["name"])
  if len(batch["jobs"])<100:break
 require(len(jobs)<=spec["jobs"] and count<=spec["jobs"],"job overflow")
 states=collections.Counter(j["conclusion"] or j["status"] for j in jobs.values())
 # A growing run may change between pages; never treat unmaterialized or unobserved as success.
 full=names==want
 if obj["status"]=="completed":require(full or obj["conclusion"]!="success","completed success has missing jobs")
 return dict(run=rid,head=spec["head"],slice=spec["slice"],package=spec.get("package"),configured=spec["jobs"],
  reported_total=count,observed=len(jobs),unobserved=spec["jobs"]-len(jobs),complete_inventory=full,
  states=dict(states),status=obj["status"],conclusion=obj["conclusion"]),jobs

def snapshot(repo):
 summaries=[]
 for spec in CAMPAIGN:
  row,_=read_jobs(repo,spec);summaries.append(row)
 total=collections.Counter()
 for row in summaries:total.update(row["states"])
 require(sum(x["configured"] for x in summaries)==15000,"campaign total")
 result=dict(configured=15000,observed=sum(x["observed"] for x in summaries),
  states=dict(total),unobserved=sum(x["unobserved"] for x in summaries),runs=summaries,
  scope="job status only; no native or performance acceptance from this report")
 print("STC_S295_CAMPAIGN",json.dumps({k:v for k,v in result.items() if k!="runs"}),flush=True)
 return result

def extract_s291(raw,j,spec):
 m=re.fullmatch(r"performance_[ab] \((gcc|clang), ([a-z0-9_-]+)\)",j["name"])
 require(m is not None and j["conclusion"]=="success","wrong performance job")
 cc,lane=m.groups();family,mode,g,widths,bits=geometry291(lane)
 marks={k:[] for k in ("FAMILY","SCORE","ACCEPT")}
 for line in raw.decode("utf-8").splitlines():
  line=re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]","",line)
  match=re.search(r"STC_S291_(FAMILY|SCORE|ACCEPT) (\{.*\})\s*$",line)
  if match:marks[match[1]].append(json.loads(match[2]))
 require([len(marks[k]) for k in marks]==[1,3,1],"missing evidence")
 meta=marks["FAMILY"][0];acc=marks["ACCEPT"][0]
 require((meta["family"],meta["mode"],meta["width"],meta["widths"],meta["period_bits"])==(family,mode,g,widths,bits),"wrong geometry")
 require(acc["lane"]==lane and acc["profiles"]==3 and acc["pure_STC"] and not acc["runtime_init"] and acc["oracle"]>0 and acc["negative"]>0,"bad correctness evidence")
 require(cpu(meta["cpu"])==cpu(acc["cpu"]),"cpu mismatch")
 ident=tuple(meta["variants"]["s291"][k] for k in ("source_blob","ir_sha256","elf_sha256","clock_sha256"))
 require(all(re.fullmatch(r"[0-9a-f]{"+str(n)+"}",v) for n,v in zip((40,64,64,64),ident)),"bad identity")
 require(all(re.fullmatch(r"[0-9a-f]{64}",meta["variants"][k]["elf_sha256"]) for k in RIVALS),"bad rival identity")
 rows=[];samples=0
 for x in marks["SCORE"]:
  require((x["family"],x["mode"],x["width"])==(family,mode,g) and cpu(x["cpu"])==cpu(meta["cpu"]),"wrong score")
  require(re.fullmatch(r"(?:[0-9a-f]{2})+",x["input"]) and re.fullmatch(r"[0-9a-f]{16}",x["checksum"]),"invalid input")
  med={k:median(v) for k,v in x["body"].items()};samples+=101*len(med)
  fast=min(RIVALS,key=lambda k:med[k])
  require(x["fastest"] in RIVALS and med[x["fastest"]]==med[fast],"wrong fastest rival")
  ratio=med[fast]/med["s291"]
  require(math.isclose(x["ratios"]["s291"],ratio,rel_tol=1e-12) and x["fivefold"]["s291"]==(ratio>=5),"bad score")
  rows.append(dict(slice="S291",lane=lane,cc=cc,job=j["id"],run=spec["run"],head=spec["head"],family=family,position=x["position"],input=x["input"],checksum=x["checksum"],cpu=cpu(x["cpu"]),cpu_name=x["cpu"],rival=fast,rival_ns=med[fast],stc_ns=med["s291"],identity=ident,paired_ns=med["s289"]))
 require({x["position"] for x in rows}=={3,4,5} and samples==acc["raw"],"score denominator")
 return rows,acc["oracle"],acc["negative"],samples

def historical(repo):
 aid=16879815017;expected_digest="99ed14ff3d29cc3768c1ffd008510ec93150edd3458ae244dbd9323b8f853ca6"
 obj=json.loads(api(f"repos/{repo}/actions/artifacts/{aid}"))
 require(obj["workflow_run"]["id"]==49537441136 and not obj["expired"] and obj["digest"]=="sha256:"+expected_digest,"wrong historic artifact")
 raw=api(f"repos/{repo}/actions/artifacts/{aid}/zip")
 require(hashlib.sha256(raw).hexdigest()==expected_digest,"historic digest mismatch")
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  names=[n for n in z.namelist() if n.rsplit("/",1)[-1]=="cross-cpu.json"];require(len(names)==1,"wrong historical file")
  h=json.loads(z.read(names[0]))
 require(h["candidate_slice"]=="S288" and h["score_rows"]==750 and h["global_release"]=="NOT_EVALUATED","wrong historic audit")
 return [x["fastest_rival"] for x in h["profile_results"]],h["required_cpus"]

def evaluate(rows,history,required,complete):
 baseline={};inputs={};groups={}
 for x in history+rows:
  key=(x["family"],x["position"]);full=key+(x["input"],x["checksum"])
  require(key not in inputs or inputs[key]==full,"mismatched frozen input")
  inputs[key]=full
  if full not in baseline or x["rival_ns"]<baseline[full]["rival_ns"]:baseline[full]=x
 for x in rows:groups.setdefault((x["lane"],x["family"],x["position"],x["input"],x["checksum"]),[]).append(x)
 required={cpu(x) for x in required}|{x["cpu"] for x in rows}
 profiles=[]
 for (lane,*key),rr in sorted(groups.items()):
  key=tuple(key);fast=baseline[key];slow=max(rr,key=lambda x:x["stc_ns"])
  seen={x["cpu"] for x in rr};missing=sorted(required-seen);identity={tuple(x["identity"]) for x in rr}
  ratio=fast["rival_ns"]/slow["stc_ns"]
  status="FAIL" if ratio<5 else "INCOMPLETE" if missing or len(identity)!=1 or len(rr)!=2 or not complete else "PASS"
  profiles.append(dict(lane=lane,family=key[0],position=key[1],ratio=ratio,status=status,missing_cpus=missing,fastest_rival=fast,slowest_stc=slow,identity_count=len(identity)))
 lanes={}
 for row in profiles:lanes.setdefault(row["lane"],[]).append(row)
 choices=[]
 for lane,rr in lanes.items():
  states={x["status"] for x in rr}
  state="FAIL" if "FAIL" in states else "INCOMPLETE" if "INCOMPLETE" in states or len(rr)!=3 else "PASS"
  choices.append(dict(lane=lane,family=rr[0]["family"],status=state,worst_ratio=min(x["ratio"] for x in rr)))
 families=[]
 for family in sorted({x["family"] for x in choices}):
  rr=[x for x in choices if x["family"]==family];best=max(rr,key=lambda x:x["worst_ratio"])
  families.append(dict(family=family,best=best,choices=len(rr),status="PASS" if any(x["status"]=="PASS" for x in rr) else "FAIL" if complete and all(x["status"]=="FAIL" for x in rr) else "INCOMPLETE"))
 states={x["status"] for x in families}
 result="FAIL" if "FAIL" in states else "PASS" if complete and len(families)==3 and states=={"PASS"} else "INCOMPLETE"
 return dict(status=result,global_release="NOT_EVALUATED",complete=complete,required_cpus=sorted(required),families=families,profiles=profiles,choices=choices)

def audit(repo,cache,limit):
 spec=CAMPAIGN[0];summary,jobs=read_jobs(repo,spec);require(summary["complete_inventory"],"S291 incomplete job inventory")
 candidates=sorted((j for j in jobs.values() if j["conclusion"]=="success" and j["name"].startswith("performance_")),key=lambda j:j["name"])
 require(len(candidates)<=500,"performance denominator")
 cache.mkdir(parents=True,exist_ok=True)
 def one(j):
  path=cache/f'{spec["run"]}-{j["id"]}.log'
  raw=path.read_bytes() if path.exists() else api(f'repos/{repo}/actions/jobs/{j["id"]}/logs')
  if not path.exists():path.write_bytes(raw)
  return extract_s291(raw,j,spec)
 with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:reports=list(ex.map(one,candidates[:limit]))
 rows=[row for report in reports for row in report[0]]
 hist,cpus=historical(repo)
 complete=len(reports)==500 and summary["conclusion"]=="success"
 result=evaluate(rows,hist,[*CPU_REQUIRED,*cpus],complete)
 result.update(verified_performance_jobs=len(reports),score_rows=len(rows),oracle=sum(x[1] for x in reports),negative=sum(x[2] for x in reports),raw=sum(x[3] for x in reports),
  same_cpu_geo=math.exp(sum(math.log(x["rival_ns"]/x["stc_ns"]) for x in rows)/len(rows)) if rows else None,
  paired_geo=math.exp(sum(math.log(x["paired_ns"]/x["stc_ns"]) for x in rows)/len(rows)) if rows else None,
  wins=sum(x["rival_ns"]>x["stc_ns"] for x in rows),ties=sum(x["rival_ns"]==x["stc_ns"] for x in rows),losses=sum(x["rival_ns"]<x["stc_ns"] for x in rows))
 print("STC_S295_S291_AUDIT",json.dumps({k:v for k,v in result.items() if k not in ("profiles","choices")}),flush=True)
 return result

def selftest():
 require(sum(len(expected(s)) for s in CAMPAIGN)==15000,"plan count")
 require(all(len(expected(s))==s["jobs"] for s in CAMPAIGN),"per-run count")
 # Synthetic strict bounds: faster historic baseline, slow CPU, missing coverage, mixed identity.
 row=dict(lane="a",family="f",position=3,input="00",checksum="11",cpu="a",rival_ns=100,stc_ns=10,identity=("x",))
 other=dict(row,cpu="b",stc_ns=20)
 result=evaluate([row,other],[],["a","b"],True);require(result["profiles"][0]["status"]=="PASS","boundary")
 require(evaluate([row,other],[],["a","b","c"],True)["profiles"][0]["status"]=="INCOMPLETE","missing")
 require(evaluate([row,other],[dict(row,rival_ns=99)],["a","b"],True)["profiles"][0]["status"]=="FAIL","historical")
 require(evaluate([row,dict(other,identity=("z",))],[],["a","b"],True)["profiles"][0]["status"]=="INCOMPLETE","identity")
 print("STC_S295_SELFTEST 6/6 PASS")
def main():
 p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true");p.add_argument("--repo")
 p.add_argument("--mode",choices=("snapshot","s291"),default="snapshot");p.add_argument("--output",type=Path)
 p.add_argument("--logs",type=Path,default=Path("evidence/logs"));p.add_argument("--max-logs",type=int,default=500)
 a=p.parse_args()
 if a.self_test:selftest();return
 require(a.repo and a.output and 0<=a.max_logs<=500,"bad arguments")
 result=snapshot(a.repo) if a.mode=="snapshot" else audit(a.repo,a.logs,a.max_logs)
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+"\n")
if __name__=="__main__":main()
