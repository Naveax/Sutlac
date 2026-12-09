#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
enum {IMAX=8192,INLINE_BUDGET=256,AMAX=4,SMAX=64,TMAX=64};
enum Op { ICON, LOAD, STORE, ADD, SUB, MUL, XOR, MOD, LT, EQ, NE, JZ, JMP, READ, WRITE, EXIT, CALL, RET, END_BODY, BCON, CAST, ALOAD, ASTORE, SHL64, SHR64 };
typedef struct {enum Op op;uint64_t arg;size_t span;} Ins;
typedef struct {size_t count;Ins code[TMAX];} Template;
static Template templates[3];
static struct {size_t argc;} funcs[3];
static void fail(const char *s){fprintf(stderr,"%s\n",s);exit(1);}
#include "inline_workspace.h"
/* Parent inline_body, with names isolated; byte-for-byte algorithm. */
static Ins old_expanded[IMAX];
static size_t old_remap[IMAX+1];
static unsigned char old_target[IMAX+1];
static size_t old_inline_body(Ins *body,size_t count,size_t *start){
    size_t out=0,d=0,extra=0;memset(old_target,0,sizeof(old_target));old_target[*start]=1;
    for(size_t i=0;i<count;i++)if(body[i].op==JZ||body[i].op==JMP)old_target[body[i].arg]=1;
    for(size_t i=0;i<count;){
        old_remap[i]=out;size_t consumed=0;
        for(size_t a=0;a<=AMAX&&i+a<count;a++){
            if(a&&(old_target[i+a]||(body[i+a-1].op!=ICON&&body[i+a-1].op!=BCON&&body[i+a-1].op!=LOAD)))break;
            Ins call=body[i+a];if(call.op!=CALL||funcs[call.arg].argc!=a)continue;
            Template *t=&templates[call.arg];if(!t->count)continue;
            size_t peak=0,depth=0;
            for(size_t k=0;k<t->count;k++){
                enum Op op=t->code[k].op;if(op==ICON||op==BCON||op==LOAD){depth++;if(depth>peak)peak=depth;}else if(op!=CAST)depth--;
            }
            if(d+peak>SMAX||out+t->count+count-i-a-1>IMAX)continue;
            size_t growth=t->count>a+1?t->count-a-1:0;
            if(extra+growth>INLINE_BUDGET)continue;
            extra+=growth;
            for(size_t k=0;k<t->count;k++){
                Ins x=t->code[k];if(x.op==LOAD)x=body[i+x.arg];x.span=call.span;old_expanded[out++]=x;
            }
            consumed=a+1;d++;break;
        }
        if(consumed){i+=consumed;continue;}
        Ins x=body[i++];old_expanded[out++]=x;
        switch(x.op){
        case ICON:case BCON:case LOAD:case READ:d++;break;
        case ADD:case SUB:case MUL:case XOR:case MOD:case LT:case EQ:case NE:d--;break;
        case CALL:d=d-funcs[x.arg].argc+1;break;
        case STORE:case WRITE:case EXIT:case RET:case JZ:d--;break;
        case ASTORE:d-=2;break;
        case JMP:case END_BODY:case CAST:case ALOAD:case SHL64:case SHR64:break;
        }
    }
    old_remap[count]=out;
    for(size_t i=0;i<out;i++)if(old_expanded[i].op==JZ||old_expanded[i].op==JMP)old_expanded[i].arg=old_remap[old_expanded[i].arg];
    *start=old_remap[*start];memcpy(body,old_expanded,out*sizeof(Ins));return out;
}
static uint32_t rng=0x8931abcd;
static uint32_t next(void){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;return rng;}
static Ins input[IMAX],a[IMAX],b[IMAX];
static uint64_t execute(const Ins *body,size_t n){
    uint64_t stack[SMAX],local=0,output=0;size_t d=0,pc=0,budget=n*2;
    while(pc<n&&budget--){Ins x=body[pc++];uint64_t rhs;
        switch(x.op){
        case ICON:stack[d++]=x.arg;break;
        case LOAD:assert(x.arg==0);stack[d++]=local;break;
        case STORE:assert(x.arg==0&&d==1);local=stack[--d];break;
        case ADD:rhs=stack[--d];stack[d-1]+=rhs;break;
        case MUL:rhs=stack[--d];stack[d-1]*=rhs;break;
        case XOR:rhs=stack[--d];stack[d-1]^=rhs;break;
        case CALL:if(x.arg==0)stack[d++]=7;else if(x.arg==1)stack[d-1]=stack[d-1]*3+1;else{rhs=stack[--d];stack[d-1]^=rhs;}break;
        case JMP:assert(!d&&x.arg<n);pc=(size_t)x.arg;break;
        case WRITE:assert(d==1);output=stack[--d];break;
        case EXIT:assert(d==1&&stack[0]==0);return output;
        default:abort();
        }
        assert(d<SMAX);
    }
    abort();
}
static size_t push(size_t n,enum Op op,uint64_t arg){assert(n<IMAX);input[n]=(Ins){op,arg,n*7};return n+1;}
static void compare(size_t n,size_t prefix){
    memcpy(a,input,n*sizeof(*a));memcpy(b,input,n*sizeof(*b));
    size_t x=prefix,y=prefix,an=old_inline_body(a,n,&x),bn=inline_body(b,n,&y);
    assert(an==bn&&x==y);
    for(size_t j=0;j<an;j++)assert(a[j].op==b[j].op&&a[j].arg==b[j].arg&&a[j].span==b[j].span);
    assert(execute(input,n)==execute(b,bn));
}
int main(void){
    funcs[0].argc=0;templates[0]=(Template){1,{{ICON,7,0}}};
    funcs[1].argc=1;templates[1]=(Template){5,{{LOAD,0,0},{ICON,3,0},{MUL,0,0},{ICON,1,0},{ADD,0,0}}};
    funcs[2].argc=2;templates[2]=(Template){3,{{LOAD,0,0},{LOAD,1,0},{XOR,0,0}}};
    unsigned checks=0;
    for(unsigned k=0;k<1000;k++){
        size_t n=0;n=push(n,ICON,next());n=push(n,STORE,0);size_t prefix=n;
        unsigned steps=1+next()%400;
        for(unsigned j=0;j<steps;j++){
            if(next()%7==0)n=push(n,JMP,n+1);
            unsigned f=next()%3;
            if(f)n=push(n,LOAD,0);
            if(f==2)n=push(n,ICON,next());
            n=push(n,CALL,f);n=push(n,STORE,0);
        }
        n=push(n,LOAD,0);n=push(n,WRITE,0);n=push(n,ICON,0);n=push(n,EXIT,0);
        compare(n,prefix);checks++;
    }
    /* Exact policy limit and expansion fallback at the edge. */
    size_t n=0;n=push(n,ICON,0);n=push(n,STORE,0);
    while(n+7<=IMAX){n=push(n,LOAD,0);n=push(n,CALL,1);n=push(n,STORE,0);}
    while(n+4<IMAX)n=push(n,JMP,n+1);
    n=push(n,LOAD,0);n=push(n,WRITE,0);n=push(n,ICON,0);n=push(n,EXIT,0);
    assert(n==IMAX);compare(n,2);checks++;
    printf("B01_INLINE_WORKSPACE %u PASS\n",checks);return 0;
}
