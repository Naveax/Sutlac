/* B01.6c isolated stack-local scalar lowering. No optimizer admission.
 * Existing expression spill, syscall and outgoing argument slots are kept.
 * Main locals follow arrays; callee locals belong to their own frame. */
/* Whole-body register assignment. Four non-scratch SysV callee-saved
 * registers, stable across control flow; all other locals keep distinct
 * spill slots. No legacy optimizer and no lifetime-based reuse yet. */
#include "wide_liveness.h"
typedef struct { unsigned reg[VMAX],slot[VMAX],used,slots; } WideMap;
static WideMap wide_map(size_t argc){
    WideMap m={0};
    m.slots=(unsigned)nv;
    for(size_t v=0;v<nv;v++)m.slot[v]=(unsigned)v;
    if(!wide_reg_cache)return m;
    size_t score[VMAX]={0};
    uint32_t conflict[VMAX]={0};
    for(size_t i=0;i<ni;i++){
        if(ir[i].op==LOAD||ir[i].op==STORE){
            if(ir[i].arg>=nv)fail("wide map local");
            score[ir[i].arg]++;
        }
    }
    if(wide_live_alloc){
        if(!ni||ni>IMAX)fail("wide liveness body limit");
        WideLiveNode *nodes=calloc(ni,sizeof(*nodes));
        uint32_t *in=calloc(ni,sizeof(*in)),*out=calloc(ni,sizeof(*out));
        if(!nodes||!in||!out){free(nodes);free(in);free(out);fail("wide liveness allocation");}
        for(size_t i=0;i<ni;i++){
            Ins x=ir[i];
            nodes[i].next=i+1<ni?i+1:WL_NONE;
            nodes[i].branch=WL_NONE;
            if(x.op==LOAD)nodes[i].use=UINT32_C(1)<<x.arg;
            if(x.op==STORE)nodes[i].def=UINT32_C(1)<<x.arg;
            if(x.op==JMP||x.op==JZ)nodes[i].branch=x.arg;
            if(x.op==JMP||x.op==RET||x.op==EXIT||x.op==END_BODY)nodes[i].next=WL_NONE;
        }
        int ok=wide_liveness(nodes,ni,(unsigned)nv,(unsigned)argc,conflict,in,out);
        free(nodes);free(in);free(out);
        if(!ok)fail("wide liveness failed");
    }else{
        for(size_t v=0;v<nv;v++)conflict[v]=((UINT32_C(1)<<nv)-1)&~(UINT32_C(1)<<v);
    }
    uint32_t assigned=0;
    for(size_t k=0;k<nv;k++){
        size_t best=nv;
        for(size_t v=0;v<nv;v++)
            if(!(assigned&(UINT32_C(1)<<v))&&score[v]&&(best==nv||score[v]>score[best]))best=v;
        if(best==nv)break;
        assigned|=UINT32_C(1)<<best;
        unsigned forbidden=0;
        for(size_t v=0;v<nv;v++)
            if(m.reg[v]&&(conflict[best]&(UINT32_C(1)<<v)))forbidden|=1u<<(m.reg[v]-12);
        for(unsigned color=0;color<4;color++)if(!(forbidden&(1u<<color))){
            m.reg[best]=12+color;
            if(m.used<color+1)m.used=color+1;
            break;
        }
    }
    if(wide_live_alloc){
        m.slots=0;
        for(size_t v=0;v<nv;v++)if(!m.reg[v]){
            uint32_t forbidden=0;
            for(size_t k=0;k<v;k++)if(!m.reg[k]&&(conflict[v]&(UINT32_C(1)<<k)))forbidden|=UINT32_C(1)<<m.slot[k];
            unsigned color=0;
            while(forbidden&(UINT32_C(1)<<color))color++;
            m.slot[v]=color;
            if(m.slots<color+1)m.slots=color+1;
        }
        /* Independent allocation invariant: no interfering locals share a home. */
        for(size_t v=0;v<nv;v++)for(size_t k=0;k<v;k++)if(conflict[v]&(UINT32_C(1)<<k)){
            if((m.reg[v]&&m.reg[v]==m.reg[k])||(!m.reg[v]&&!m.reg[k]&&m.slot[v]==m.slot[k]))fail("wide home conflict");
        }
    }
    return m;
}
static size_t stack_frame_size(size_t base,size_t count){
    if(base<FRAME||count>VMAX||base>INT32_MAX-15||count>((size_t)INT32_MAX-base-15)/8)
        fail("stack local frame limit");
    return (base+count*8+15)&~(size_t)15;
}
/* Borrowed descriptors are supplied by the launcher. Exact eight-byte
 * operations; no implicit seek, retry, open, close, or ownership transfer.
 * Preserve all live expression registers across the Linux syscall. */
static void wide_syscall_io(unsigned writing,size_t d,uint64_t fd){
    if(!fd){syscall_io(writing,d);return;}
    if(!FIRIN_BORROWED_FD||fd<3||fd>1023||optimize)fail("invalid descriptor lowering");
    for(size_t i=0;i<d&&i<5;i++)stackmem(0x89,scratch[i],480+i*8);
    constant(0,writing?1:0);constant(7,fd);
    OP(0x48,0x8d,0xb4,0x24);imm(520,4);
    constant(2,8);OP(0x0f,0x05);
    OP(0x48,0x83,0xf8,8,0x74,12);constant(0,60);constant(7,74);OP(0x0f,0x05);
    for(size_t i=0;i<d&&i<5;i++)stackmem(0x8b,scratch[i],480+i*8);
}
static void generate_stack_body(size_t base,size_t frame,const WideMap *map,size_t save_base){
    if(optimize||np||offsets||fixes||fix_capacity)fail("stack backend custody");
    offsets=firin_offsets_new(ni);if(!offsets)fail("stack offset allocation failed");
    size_t d=0;nf=0;
    for(size_t i=0;i<ni;i++){
        Ins x=ir[i];offsets[i]=n;pos=x.span;unsigned r,l;
        switch(x.op){
        case BCON:case ICON:if(d<5)constant(scratch[d],x.arg);else{constant(11,x.arg);put(d,11);}d++;break;
        case CALL:d-=funcs[x.arg].argc;emit_call(x.arg,d);d++;break;
        case SHL64:case SHR64:r=get(d-1,11);v108_shift(r,(unsigned)x.arg,x.op==SHR64);put(d-1,r);break;
        case CAST:if(narrow_type((enum Type)x.arg)){r=get(d-1,11);normalize(r,(enum Type)x.arg);put(d-1,r);}break;
        case ALOAD:mov(11,get(d-1,11));array_guard(11,x.arg);arraymem(0x8b,11,11,x.arg);put(d-1,11);break;
        case ASTORE:array_guard(0,x.arg);arraymem(0x89,1,0,x.arg);d=0;break;
        case MOD:d-=2;emit_remainder(d);d++;break;
        case LOAD:if(map->reg[x.arg])put(d++,map->reg[x.arg]);else{stackmem(0x8b,11,base+map->slot[x.arg]*8);put(d++,11);}break;
        case STORE:--d;if(map->reg[x.arg])mov(map->reg[x.arg],get(d,11));else stackmem(0x89,get(d,11),base+map->slot[x.arg]*8);break;
        case ADD:case SUB:case XOR:case MUL:case LT:case EQ:case NE:
            r=get(--d,11);int spilled=d-1>=5;
            if(spilled){stackmem(0x89,0,472);l=get(d-1,0);}else l=scratch[d-1];
            if(x.op<LT&&narrow_type((enum Type)x.arg)){
                /* 32-bit integer instructions zero-extend the result.
                 * For u8/u16 truncate the low bits once afterward. */
                if(x.op==MUL){if(l>=8||r>=8)emit(0x40|((l>>3)<<2)|(r>>3));OP(0x0f,0xaf);emit(0xc0|((l&7)<<3)|(r&7));}
                else {if(l>=8||r>=8)emit(0x40|((r>>3)<<2)|(l>>3));emit(x.op==ADD?0x01:x.op==SUB?0x29:0x31);emit(0xc0|((r&7)<<3)|(l&7));}
                if(x.arg!=U32)normalize(l,(enum Type)x.arg);
            }else if(x.op==MUL){rex(l,r);OP(0x0f,0xaf);emit(0xc0|((l&7)<<3)|(r&7));}
            else if(x.op==ADD||x.op==SUB||x.op==XOR)rr(x.op==ADD?0x01:x.op==SUB?0x29:0x31,l,r);
            else {rr(0x39,l,r);emit(0x40|(l>>3));OP(0x0f);emit(x.op==LT?0x92:x.op==EQ?0x94:0x95);emit(0xc0|(l&7));rex(l,l);OP(0x0f,0xb6);emit(0xc0|((l&7)<<3)|(l&7));}
            if(spilled){put(d-1,l);stackmem(0x8b,0,472);}
            break;
        case JZ:r=get(--d,11);rr(0x85,r,r);jump(0x84,x.arg);break;
        case JMP:jump(0,x.arg);break;
        case READ:wide_syscall_io(0,d,x.arg);stackmem(0x8b,11,520);put(d++,11);break;
        case WRITE:r=get(--d,11);stackmem(0x89,r,520);wide_syscall_io(1,d,x.arg);break;
        case EXIT:mov(7,get(--d,11));constant(0,60);OP(0x0f,0x05);break;
        case END_BODY:OP(0x0f,0x0b);break; /* unreachable defensive trap */
        case RET:mov(0,get(--d,11));for(unsigned k=0;k<map->used;k++)stackmem(0x8b,12+k,save_base+k*8);OP(0x48,0x81,0xc4);imm(frame,4);emit(0xc3);break;
        }
    }
    offsets[ni]=n;
    for(size_t i=0;i<nf;i++){
        size_t dest;
        if(!firin_offset_get(offsets,ni,fixes[i].target,n,&dest))fail("unmapped stack branch");
        patch_near(fixes[i].at,dest);
    }
    free(offsets);offsets=NULL;free(fixes);fixes=NULL;nf=fix_capacity=0;
}
static void generate_stack_module(void){
    if(optimize||bench_kernel||dump_ssa||np)fail("stack backend requires scalar mode");
    WideMap map=wide_map(0);
    size_t base=FRAME+elements*8,frame=stack_frame_size(base,map.slots);
    OP(0x48,0x81,0xec);imm(frame,4);
    if(elements){OP(0x48,0x8d,0xbc,0x24);imm(FRAME,4);constant(0,0);constant(1,elements);OP(0xfc,0xf3,0x48,0xab);}
    generate_stack_body(base,frame,&map,0);
    for(size_t f=0;f<nfunc;f++){
        Function *fn=&funcs[f];fn->entry=n;
        ir=fn->body;ni=fn->count;nv=fn->nlocals;prefix=fn->prefix;
        map=wide_map(fn->argc);
        size_t save_base=FRAME+map.slots*8;
        frame=stack_frame_size(FRAME,map.slots);
        if(wide_reg_cache){
            /* Incoming rsp is 8 mod 16 after call; align to 16 before nested calls. */
            frame=((save_base+map.used*8+15)&~(size_t)15)+8;
        }
        OP(0x48,0x81,0xec);imm(frame,4);
        for(unsigned k=0;k<map.used;k++)stackmem(0x89,12+k,save_base+k*8);
        for(size_t j=0;j<fn->argc;j++){
            stackmem(0x8b,11,frame+8+ARG_BASE+j*8);
            if(map.reg[j])mov(map.reg[j],11);else stackmem(0x89,11,FRAME+map.slot[j]*8);
        }
        generate_stack_body(FRAME,frame,&map,save_base);
    }
    for(size_t i=0;i<ncalls;i++){
        if(calls[i].target>=nfunc||calls[i].fast)fail("invalid stack call fixup");
        patch_near(calls[i].at,funcs[calls[i].target].entry);
    }
}
