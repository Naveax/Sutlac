# B01 IR dependency inventory

Generated from the B01.3 candidate source, for migration planning. Not a proof that every index is bounded: transitive derived limits and pointer consumers still need review. Keep IMAX=8192 until these consumers are migrated and native verification is green.

```text
16: enum { SOURCE_LIMIT=16*1024*1024, IMAX=8192, CMAX=262144, HDR=176, VMAX=9, SMAX=64, FMAX=16, AMAX=4, FRAME=560, CALLEE_FRAME=640, ARRAYMAX=4, ELEMENTMAX=4096 };
85: static unsigned char v99_in_loop[IMAX];
87: static struct { size_t at, target; int fast; } calls[IMAX]; static size_t ncalls;
89: static size_t len,pos,ni,n,nv,offsets[IMAX+1];
90: static struct { size_t at,target; } fixes[IMAX];
104: static uint64_t mod_bound[IMAX];
126: ir_check_result(firin_ir_append(owner,capacity,&ni,IMAX,(Ins){op,a,pos}));
129: /* Preserve legacy optimizer workspace and zero tail until its IMAX
133: ir_check_result(firin_ir_reserve(&main_ir,&main_ir_capacity,IMAX,IMAX));
135: ir_check_result(firin_ir_reserve(&funcs[f].body,&funcs[f].body_capacity,IMAX,IMAX));
194: loop_start[loop_depth]=start;loop_break[loop_depth++]=IMAX;
196: size_t k=loop_break[--loop_depth];while(k!=IMAX){size_t next=ir[k].arg;ir[k].arg=ni;k=next;}}
243: unsigned char seen[IMAX]={0};size_t todo[IMAX],tail=0;
255: static void verify_body(size_t argc,size_t limit,int function,const enum Type *types,enum Type result){enum Type st[SMAX];size_t d=0;unsigned init=(1u<<argc)-1;unsigned char boundary[IMAX]={0};
319: static Ins expanded[IMAX];
320: static size_t remap[IMAX+1];
321: static unsigned char target[IMAX+1];
358: if(d+peak>SMAX||out+t->count+count-i-a-1>IMAX)continue;
547: enum { SSA_EFFECT=5, SSA_VOID=6, SSA_SLOTS=VMAX+1, SSA_MAX=IMAX*(VMAX+3)+VMAX+4 };
554: static SSABlock sb[IMAX+1];
555: static SSAValue sv[SSA_MAX];
556: static unsigned sl[IMAX+1],sq[IMAX+1],sn,sc;
557: static unsigned char leader[IMAX+1];
564: enum { LIVE_USE_MAX=SSA_MAX*(AMAX+2)+2*(IMAX+1)*SSA_SLOTS,
568: static LiveUse lu[LIVE_USE_MAX];
569: static LivePred lp[2*(IMAX+1)+1];
570: static unsigned lu_head[SSA_MAX],lp_head[IMAX+1],ssa_live_in[IMAX+1],ssa_live_out[IMAX+1];
571: static unsigned live_queue[IMAX+1],live_in_count[IMAX+1],live_out_count[IMAX+1];
580: static AllocInterval ai[SSA_MAX];
581: static unsigned alloc_order[SSA_MAX];
622: if(lu_count+1>=LIVE_USE_MAX)fail("liveness use limit");
669: if(sn+1>=SSA_MAX)fail("SSA value limit");
861: static void jump(unsigned condition,size_t target){if(nf>=IMAX)fail("branch fixup limit");if(condition){emit(0x0f);emit(condition);}else emit(0xe9);fixes[nf].at=n;fixes[nf++].target=target;imm(0,4);}
1045: if(ncalls==IMAX)fail("call fixup limit");
1195: static unsigned char proven_index[IMAX];
1728: static unsigned live_in[IMAX],live_out[IMAX];
1729: static size_t dead_span[IMAX];
1827: static size_t const_span[IMAX];
1828: static uint64_t const_value[IMAX];
2225: static unsigned char hoist_at[IMAX];
2270: static size_t cse_first[IMAX];
2271: static unsigned char cse_at[IMAX];
3843: static unsigned char fusion_entry[IMAX];
5885: static NativeSSA native_ssa[IMAX];
5886: static enum Op native_ops[IMAX];
5887: static uint64_t native_imms[IMAX];
5896: static unsigned char native_known[IMAX+1];
5897: static uint64_t native_literal[IMAX+1];
5909: static VirtualAccess virtual_access[IMAX];
5920: static unsigned reuse_def[IMAX+1];
5921: static unsigned char reuse_live[IMAX+1];
5960: static unsigned identity_uses[IMAX+1];
6036: enum { V95_TERMS=256,V95_NODES=32,V95_ATOMS=4,V95_SYNTH=64,V95_SYNTH_BASE=IMAX+1 };
6042: static unsigned v95_region[IMAX];
6249: static unsigned char v91_remat[IMAX+1];
6250: static unsigned v91_uses[IMAX+1],v91_slot_end[IMAX+1];
6251: static unsigned v91_hint_l[IMAX+1],v91_hint_r[IMAX+1];
6253: static unsigned native_order[IMAX];
6328: if(sn+1>=SSA_MAX)fail("native SSA value limit");
6534: static unsigned cost_depth[IMAX+1];
6623: static unsigned v92_base[IMAX],v92_best[IMAX],v92_remaining[IMAX+1],v92_ready[IMAX+1];
6624: static unsigned v92_seen[IMAX+1],v92_pos[IMAX],v92_region[IMAX];
7133: static V96Facts v96_in[IMAX];
7134: static unsigned char v96_leader[IMAX],v96_reach[IMAX],v96_queued[IMAX],v96_drop[IMAX],v96_replace[IMAX];
7135: static unsigned v96_end[IMAX],v96_queue[IMAX+1],v96_map[IMAX+1];
7136: static uint64_t v96_literal[IMAX];
7137: static Ins v96_output[IMAX];
7141: unsigned next=(v96_tail+1)%(IMAX+1);
7227: int delta[IMAX+1]={0},active=0;
7251: unsigned at=v96_queue[v96_head];v96_head=(v96_head+1)%(IMAX+1);v96_queued[at]=0;
```
