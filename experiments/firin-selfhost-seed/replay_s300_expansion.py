"""Distinct new correctness shards for S294/S296/S297/S298/S299/S300."""
import os,random,json
from test_stc_lea_muladd import source,pack
from replay_s246_generic import make
from replay_s242 import words_for,call
from replay_s240 import cpu
M=(1<<64)-1
def run_lane(lane,c,t,pows,gf2_oracle):
 stage=int(os.environ["STAGE"]);index=int(os.environ["INDEX"])
 assert stage in (294,296,297,298,299,300) and 0<=index<250
 shard=100000+index
 if stage==294:
  from replay_s294 import components,generated
  old,new=components(c,t);generated(c,t,shard,old,new)
 elif stage==296:
  from replay_s296 import emitter,verify
  verify(c,t,shard,emitter(c,t,old=True),emitter(c,t),emitter(c,t,True,True),emitter(c,t,True))
 elif stage in (298,300):
  if stage==298:
   from replay_s298 import generated
   name="rewrite_s298_cfg_local_cancel.stc"
  else:
   from replay_s300 import generated
   name="rewrite_s300_cfg_strength.stc"
  old=make(c,t,"identity",source("rewrite_s294_cfg_identity.stc"))
  new=make(c,t,"candidate-pass",source(name));generated(c,t,shard,old,new)
 elif stage==297:
  from replay_s297 import compile_pair,corpus_check,PLAN,geometry
  variant=PLAN[index%len(PLAN)];f,w,mode=geometry(variant)
  ordinary,paths,meta,inputs=compile_pair(c,t,f,variant)
  rng=random.Random(29700000+shard)
  rows=[words_for(f,n,rng) for n in (0,1,w-1,w,w+1,2*w-1,2*w,2*w+1,511,512,513,1023)]
  rows += [(rng.randrange(1024),rng.getrandbits(64),rng.getrandbits(64)) for _ in range(80)]
  checks,negative=corpus_check(f,ordinary,paths,rows,inputs)
  print("STC_EXPANSION_ACCEPT",json.dumps(dict(stage=stage,index=index,cpu=cpu(),variant=variant,oracle=checks,negative=negative,variants=meta)),flush=True)
 else:
  from replay_s299 import compile_pair,check,cap,bounded_oracle
  p=(index//72)%2;g=index%72
  f,w,mode,ordinary,paths,meta,inputs=compile_pair(c,t,p,g)
  rng=random.Random(29900000+shard)
  rows=[words_for(f,n,rng) for n in (0,1,w-1,w,w+1,cap(f)-1,cap(f),cap(f)+1,511,512,513,1023)]
  rows += [(rng.randrange(1024),rng.getrandbits(64)) for _ in range(80)]
  checks,negative=check(f,ordinary,paths,rows,inputs);wide=0
  for _ in range(32):
   n=rng.randrange(1<<63,1<<64);a=rng.getrandbits(64);data=pack(n,a);want=pack(bounded_oracle(f,n,a))
   assert call(ordinary["candidate"],data,False)==want and call(paths["candidate"],data,True)[0]==want
   wide+=2
  print("STC_EXPANSION_ACCEPT",json.dumps(dict(stage=stage,index=index,cpu=cpu(),family=f,oracle=checks,negative=negative,wide=wide,variants=meta)),flush=True)
