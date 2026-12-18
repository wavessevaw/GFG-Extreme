// SPDX-License-Identifier: GPL-3.0-or-later
#define main original_benchmark
#include "kfg_vktest.c"
#undef main
#include "kfg_predict.h"
enum { W=1280,H=800,N=W*H*4 };
static uint8_t input[N];
static uint16_t staging[N];
static float ref[N],out[N],prev[N];
static int execute(engine *e,kfg_plan *p){
    double ns[KFG_MAX_PASSES]; uint32_t n=0;
    return run_plan(e,p,ns,&n) || n!=p->n;
}
static int check(kfg_vk *v, int transfer) {
    engine e;
    if(engine_init(&e,v,W,H,VK_FORMAT_R16G16B16A16_SFLOAT))return 1;
    kfg_tuning tune=kfg_default_tuning(); tune.transfer=transfer;
    int scenes[]={1,4,5};
    for(int k=0;k<3;++k){
        kfg_plan p;
        for(int i=0;i<2;++i){
            render(&SCENES[scenes[k]],i,W,H,input);
            to_hdr(input,ref,W*H,transfer);
            if(transfer==KFG_TRANSFER_SCRGB && k==1)ref[0]=-0.5f;
            if(upload_hdr(v,&e.color[i],ref,staging))return 2;
            kfg_predict_analyze(&p,W,H,0,i,i,-1,&tune);
            if(execute(&e,&p))return 3;
        }
        float stats[KFG_STATS_WIDTH*4];
        if(kfg_vk_download_rgba16f(v,&e.stats[1],stats))return 4;
        if((k==2)!=(stats[0]==1.f))return 5;
        for(int i=0;i<3;i++){
            const float horizon[]={1.f/3,.5f,2.f/3};
            kfg_predict_output(&p,W,H,0,1,horizon[i],transfer);
            if(p.n!=1||execute(&e,&p)||kfg_vk_download_rgba16f(v,&e.output,out))return 6;
            for(int j=0;j<N;j++)if(!isfinite(out[j]))return 7;
            int same=!memcmp(out,ref,sizeof out);
            if(same!=(k!=0) || (!k && i && !memcmp(out,prev,sizeof out)))return 8;
            memcpy(prev,out,sizeof out);
        }
        printf("PASS %s %s, 3 horizons\n",kfg_transfer_names[transfer],SCENES[scenes[k]].name);
    }
    engine_destroy(&e);return 0;
}
int main(int argc,char **argv){
    kfg_vk v;
    if(argc!=2||kfg_vk_init(&v,argv[1],0))return 10;
    int rc=check(&v,KFG_TRANSFER_PQ);
    if(!rc)rc=check(&v,KFG_TRANSFER_SCRGB);
    kfg_vk_destroy(&v);return rc;
}
