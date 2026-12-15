"""Read-only audit of one pinned successful S293 package01 performance job."""
import json,re,os,math,struct,hashlib
from pathlib import Path
from audit_cross_cpu_s290 import api,median,require,RIVALS
from generate_s293 import config,oracle
def main():
 rows=json.loads((Path(__file__).resolve().parent/"S295_EXPANSION_001_JOBS.json").read_text())
 require(len(rows)==len({r["id"] for r in rows})==500,"inventory")
 idx=int(os.environ["INDEX"]);require(0<=idx<500,"index")
 r=rows[idx];m=re.fullmatch(r"performance_[ab] \((gcc|clang), (\d+)\) / native",r["name"]);require(m is not None,"name")
 i=int(m[2]);family,width,mode=config(0,i)
 repo=os.environ["GITHUB_REPOSITORY"]
 raw=api(f"repos/{repo}/actions/jobs/{r['id']}/logs")
 marks={k:[] for k in ("FAMILY","RIVALS","SCORE","ACCEPT","UNCHANGED")}
 for line in raw.decode("utf-8").splitlines():
  z=re.search(r"STC_S293_(FAMILY|RIVALS|SCORE|ACCEPT|UNCHANGED) (\{.*\})\s*$",line)
  if z:marks[z[1]].append(json.loads(z[2]))
 require(len(marks["FAMILY"])==1,"family evidence")
 meta=marks["FAMILY"][0]
 require((meta["package"],meta["index"],meta["family"],meta["width"],meta["mode"])==(0,i,family,width,mode),"identity")
 for k in ("original","scalar","candidate"):
  require(re.fullmatch(r"[0-9a-f]{64}",meta["variants"][k]["elf_sha256"]),"elf identity")
 count=0
 if not meta["changed_elf"]:
  require(len(marks["UNCHANGED"])==1 and not marks["SCORE"] and not marks["ACCEPT"] and marks["UNCHANGED"][0]["raw"]==0,"unchanged evidence")
 else:
  require(len(marks["RIVALS"])==len(marks["ACCEPT"])==1 and len(marks["SCORE"])==3,"missing evidence")
  require({x["position"] for x in marks["SCORE"]}=={3,4,5},"positions")
  for x in marks["SCORE"]:
   require((x["package"],x["index"],x["family"],x["width"],x["mode"],x["cpu"])==(0,i,family,width,mode,meta["cpu"]),"score identity")
   data=bytes.fromhex(x["input"]);w=struct.unpack("<"+"Q"*(len(data)//8),data)
   require(struct.pack("<Q",oracle(family,w)).hex()==x["checksum"],"independent oracle")
   med={k:median(v) for k,v in x["body"].items()};count+=101*len(med)
   require(set(med)==set(RIVALS)|{"original","scalar","candidate"},"rivals")
   f=min(RIVALS,key=lambda k:med[k])
   require(x["fastest"] in RIVALS and med[x["fastest"]]==med[f],"fastest")
   for k in ("original","scalar","candidate"):
    ratio=med[f]/med[k];require(math.isclose(x["ratios"][k],ratio,rel_tol=1e-12) and x["fivefold"][k]==(ratio>=5),"ratio")
  require(count==marks["ACCEPT"][0]["raw"],"raw count")
 print("STC_S295_EXPANSION_ACCEPT",json.dumps(dict(source_run=49540471193,source_job=r["id"],source_head=r["head"],raw=count,log_sha256=hashlib.sha256(raw).hexdigest(),scope="individual read-only audit, no cross CPU acceptance")))
if __name__=="__main__":main()
