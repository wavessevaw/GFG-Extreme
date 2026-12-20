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
static int check(kfg_vk *v, int transfer, int wide) {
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
            if(wide){
                p.pass[0].params.flags|=KFG_FLAG_LONG_PAIR;
                p.pass[0].params.lambda=horizon[i];
            }
            if(p.n!=1||execute(&e,&p)||kfg_vk_download_rgba16f(v,&e.output,out))return 6;
            for(int j=0;j<N;j++)if(!isfinite(out[j]))return 7;
            int same=!memcmp(out,ref,sizeof out);
            if(same!=(k!=0) || (!k && i && !memcmp(out,prev,sizeof out)))return 8;
            memcpy(prev,out,sizeof out);
        }
        // Correct against an arriving endpoint. Also exercise the exact
        // change witness used by the DRM path. Never sample its own target.
        if(k!=2){
            render(&SCENES[scenes[k]],2,W,H,input);
            to_hdr(input,ref,W*H,transfer);
            if(transfer==KFG_TRANSFER_SCRGB && k==1)ref[0]=-0.5f;
            if(upload_hdr(v,&e.color[2],ref,staging))return 11;
            for(int j=0;j<3;j++){
                if(j==2) {
                    kfg_predict_analyze(&p,W,H,1,2,1,1,&tune);
                    if(execute(&e,&p))return 12;
                    kfg_settle_output(&p,W,H,1,2,2.f/3,transfer);
                } else kfg_bridge_output(&p,W,H,1,2,j?.5f:1.f/3,1.f,transfer);
                if(wide)p.pass[p.n-1].params.flags|=KFG_FLAG_LONG_PAIR;
                if(execute(&e,&p)||kfg_vk_download_rgba16f(v,&e.output,out))return 13;
                for(int q=0;q<N;q++)if(!isfinite(out[q]))return 14;
                if((memcmp(out,ref,sizeof out)==0)!=(k==1))return 15;
                p.n=0;
                kfg_pass *x=kfg_plan_add(&p,KFG_SHADER_STATS,kfg_ref(KFG_ROLE_STATS,0,0),"witness");
                x->slots[0]=kfg_ref(KFG_ROLE_OUTPUT,0,0);
                x->slots[1]=kfg_ref(KFG_ROLE_COLOR,1,0);
                x->slots[2]=kfg_ref(KFG_ROLE_COLOR,2,0);
                x->nslots=3;
                x->params.flags=KFG_FLAG_WITNESS;
                x->params.full_size[0]=W;x->params.full_size[1]=H;
                x->params.dst_size[0]=x->params.dst_size[1]=1;
                x->groups[0]=x->groups[1]=1;
                if(execute(&e,&p)||kfg_vk_download_rgba16f(v,&e.stats[0],stats))return 16;
                if(stats[3]!=1.f||stats[0]!=(k==0?1.f:0.f)||stats[1]!=(k==0?1.f:0.f))return 17;
            }
            printf("PASS %s %s bridge, settle, witness\n",kfg_transfer_names[transfer],SCENES[scenes[k]].name);
        }
        printf("PASS %s %s, 3 horizons\n",kfg_transfer_names[transfer],SCENES[scenes[k]].name);
    }
    engine_destroy(&e);return 0;
}
int main(int argc,char **argv){
    kfg_vk v;
    if(argc!=2||kfg_vk_init(&v,argv[1],0))return 10;
    int rc=0;
    for(int wide=0;wide<=1 && !rc;wide++){
        printf("Long pair %d\n",wide);
        rc=check(&v,KFG_TRANSFER_PQ,wide);
        if(!rc)rc=check(&v,KFG_TRANSFER_SCRGB,wide);
    }
    kfg_vk_destroy(&v);return rc;
}
