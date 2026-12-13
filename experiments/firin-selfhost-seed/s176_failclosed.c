#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <errno.h>
#include <assert.h>
#include <stddef.h>
#include <unistd.h>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <sys/syscall.h>
#include <linux/filter.h>
#include <linux/seccomp.h>
#include <linux/audit.h>
typedef uint64_t U;
extern U cold(U,U,U,unsigned),cold_state(U,U,U,unsigned),batch_cached(U,U,U,U,unsigned);
static U oracle(U n,U x,U a){U v=0;for(U i=0;i<n;i++,x+=a)v^=x;return v;}
static void filter(unsigned err){
 struct sock_filter b[]={BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,arch)),BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,AUDIT_ARCH_X86_64,1,0),BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_KILL_PROCESS),BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,nr)),BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,SYS_sched_getaffinity,0,1),BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ERRNO|err),BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ALLOW)};
 struct sock_fprog p={.len=sizeof b/sizeof*b,.filter=b};assert(!prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0));assert(!prctl(PR_SET_SECCOMP,SECCOMP_MODE_FILTER,&p));
}
int main(void){unsigned errors[]={EPERM,ENOSYS,EINVAL};unsigned total=0;for(unsigned j=0;j<3;j++){pid_t pid=fork();assert(pid>=0);if(!pid){unsigned e=errors[j];filter(e);unsigned char mask[128];errno=0;assert(syscall(SYS_sched_getaffinity,0,sizeof mask,mask)==-1&&errno==(int)e);unsigned checks=0;for(unsigned n=1024;n<=32768;n+=127){U a=0x9e3779b97f4a7c15ull;unsigned initial=0x100000-n;assert(cold_state(n,1,a,initial)==0x80000001u);assert(cold(n,1,a,initial)==oracle(n,1,a));assert(cold_state(n,1,a,initial-1)==0xfffffu);assert(batch_cached(n,1,a,3,initial)==(oracle(n,1,a)^oracle(n,2,a)^oracle(n,3,a)));checks+=4;}printf("S176_SECCOMP errno=%u cases=%u PASS\n",e,checks);fflush(stdout);_exit(0);}int status;assert(waitpid(pid,&status,0)==pid&&WIFEXITED(status)&&WEXITSTATUS(status)==0);total+=1000;}printf("S176_SECCOMP total=%u PASS\n",total);return 0;}
