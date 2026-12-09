/* B01.6c isolated stack-local scalar lowering. No optimizer admission.
 * Existing expression spill, syscall and outgoing argument slots are kept.
 * Main locals follow arrays; callee locals belong to their own frame. */
/* Whole-body register assignment. Four non-scratch SysV callee-saved
 * registers, stable across control flow; all other locals keep distinct
 * spill slots. No legacy optimizer and no lifetime-based reuse yet. */
typedef struct { unsigned reg[VMAX]; unsigned used; } WideMap;
static WideMap wide_map(void){
    WideMap m={{0},0};
    if(!wide_reg_cache)return m;
    size_t score[VMAX]={0};
    for(size_t i=0;i<ni;i++){
        if(ir[i].op==LOAD||ir[i].op==STORE){
            if(ir[i].arg>=nv)fail("wide map local");
            score[ir[i].arg]++;
        }
    }
    for(unsigned k=0;k<4;k++){
        size_t best=nv;
        for(size_t v=0;v<nv;v++)
            if(!m.reg[v]&&score[v]&&(best==nv||score[v]>score[best]))best=v;
        if(best==nv)break;
        m.reg[best]=12+k;m.used++;
    }
    return m;
}
static size_t stack_frame_size(size_t base,size_t count){
    if(base<FRAME||count>VMAX||base>INT32_MAX-15||count>((size_t)INT32_MAX-base-15)/8)
        fail("stack local frame limit");
    return (base+count*8+15)&~(size_t)15;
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
        case LOAD:if(map->reg[x.arg])put(d++,map->reg[x.arg]);else{stackmem(0x8b,11,base+x.arg*8);put(d++,11);}break;
        case STORE:--d;if(map->reg[x.arg])mov(map->reg[x.arg],get(d,11));else stackmem(0x89,get(d,11),base+x.arg*8);break;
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
        case READ:syscall_io(0,d);stackmem(0x8b,11,520);put(d++,11);break;
        case WRITE:r=get(--d,11);stackmem(0x89,r,520);syscall_io(1,d);break;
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
    size_t base=FRAME+elements*8,frame=stack_frame_size(base,nv);
    OP(0x48,0x81,0xec);imm(frame,4);
    if(elements){OP(0x48,0x8d,0xbc,0x24);imm(FRAME,4);constant(0,0);constant(1,elements);OP(0xfc,0xf3,0x48,0xab);}
    WideMap map=wide_map();
    generate_stack_body(base,frame,&map,0);
    for(size_t f=0;f<nfunc;f++){
        Function *fn=&funcs[f];fn->entry=n;
        ir=fn->body;ni=fn->count;nv=fn->nlocals;prefix=fn->prefix;
        map=wide_map();
        size_t save_base=FRAME+nv*8;
        frame=stack_frame_size(FRAME,nv);
        if(wide_reg_cache){
            /* Incoming rsp is 8 mod 16 after call; align to 16 before nested calls. */
            frame=((save_base+map.used*8+15)&~(size_t)15)+8;
        }
        OP(0x48,0x81,0xec);imm(frame,4);
        for(unsigned k=0;k<map.used;k++)stackmem(0x89,12+k,save_base+k*8);
        for(size_t j=0;j<fn->argc;j++){
            stackmem(0x8b,11,frame+8+528+j*8);
            if(map.reg[j])mov(map.reg[j],11);else stackmem(0x89,11,FRAME+j*8);
        }
        generate_stack_body(FRAME,frame,&map,save_base);
    }
    for(size_t i=0;i<ncalls;i++){
        if(calls[i].target>=nfunc||calls[i].fast)fail("invalid stack call fixup");
        patch_near(calls[i].at,funcs[calls[i].target].entry);
    }
}
