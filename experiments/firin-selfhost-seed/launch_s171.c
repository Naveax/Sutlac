/* Same-host independent native process startup measurement. Uses
 * posix_spawn + waitpid, input rewound outside timed boundary.
 * No shell, Python subprocess or child output collection in timing.
 * Child stdout /dev/null; correctness separately verified with pipes.
 * S171: capacity 16, allowing 11 paired controls/rivals. */
#define _POSIX_C_SOURCE 200809L
#include <spawn.h>
#include <sys/wait.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <errno.h>
extern char **environ;
enum { MAX_PROGRAMS=16 };
static uint64_t ns(void){
    struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))exit(2);
    return (uint64_t)t.tv_sec*1000000000u+(uint64_t)t.tv_nsec;
}
static uint64_t rng=UINT64_C(107107);
static unsigned pick(unsigned n){rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return (unsigned)(rng%n);}
int main(int argc,char **argv){
    if(argc<4||argc>MAX_PROGRAMS+2){fprintf(stderr,"launcher: expected 2..%d programs, got %d\n",MAX_PROGRAMS,argc-2);return 2;}
    int in=open(argv[1],O_RDONLY),out=open("/dev/null",O_WRONLY);
    if(in<0||out<0)return 2;
    unsigned count=(unsigned)(argc-2),order[MAX_PROGRAMS];
    posix_spawn_file_actions_t fa;
    if(posix_spawn_file_actions_init(&fa)||posix_spawn_file_actions_adddup2(&fa,in,0)||posix_spawn_file_actions_adddup2(&fa,out,1)||
       posix_spawn_file_actions_addclose(&fa,in)||posix_spawn_file_actions_addclose(&fa,out))return 2;
    for(unsigned k=0;k<106;k++){
        for(unsigned i=0;i<count;i++)order[i]=i;
        for(unsigned i=count;i>1;i--){unsigned j=pick(i),x=order[i-1];order[i-1]=order[j];order[j]=x;}
        for(unsigned i=0;i<count;i++){
            unsigned a=order[i];char *path=argv[a+2];char *child[]={path,NULL};
            if(lseek(in,0,SEEK_SET)<0)return 2;
            pid_t pid;int status;uint64_t start=ns();
            int rc=posix_spawn(&pid,path,&fa,NULL,child,environ);
            if(rc)return 3;
            while(waitpid(pid,&status,0)<0){if(errno!=EINTR)return 3;}
            uint64_t elapsed=ns()-start;
            if(!WIFEXITED(status)||WEXITSTATUS(status))return 4;
            if(k>=5)printf("%u %llu\n",a,(unsigned long long)elapsed);
        }
    }
    posix_spawn_file_actions_destroy(&fa);close(in);close(out);return 0;
}
