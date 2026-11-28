// SPDX-License-Identifier: GPL-3.0-or-later
// Offline harness. Reuse the engine's deterministic scene renderer, frame ring,
// motion analysis and warp. Only the cache and final reconstruction need wiring.
#define main kedavra_standard_suite
#include "kfg_vktest.c"
#undef main
#include "kfg_post.h"

enum { SW=128, SH=80, DW=160, DH=100 };
typedef struct {
    engine fg;
    kfg_vk_image focus, cache[KFG_RING], result;
} lab;

static const kfg_vk_image *lookup(void *user,kfg_image_ref ref)
{
    lab *l=user;
    switch(ref.role) {
    case KFG_ROLE_POST_IN: return &l->focus;
    case KFG_ROLE_POST: return &l->cache[ref.ring];
    case KFG_ROLE_SMAA_EDGES: return &l->result;
    default: return resolve(&l->fg,ref);
    }
}

static void execute(lab *l,kfg_plan *plan,int frame,float phase)
{
    double ns[KFG_MAX_PASSES];
    kfg_vk *vk=l->fg.vk;
    kfg_vk_begin(vk);
    if(kfg_vk_record(vk,plan,lookup,l)||kfg_vk_submit_wait(vk)) exit(3);
    if(kfg_vk_pass_times(vk,ns,KFG_MAX_PASSES)!=plan->n) exit(4);
    for(unsigned i=0;i<plan->n;i++)
        printf("%d,%.5f,%s,%.6f\n",frame,phase,plan->pass[i].label,ns[i]*1e-6);
}

static kfg_pass *add(kfg_plan *plan,enum kfg_shader shader,kfg_image_ref dst,const char *name,
                     int w,int h,int local)
{
    kfg_pass *p=kfg_plan_add(plan,shader,dst,name);
    uint32_t size[2]={w,h};
    kfg_set_domain(p,size,local,local);
    p->params.src_size[0]=SW;
    p->params.src_size[1]=SH;
    return p;
}

static void write_image(const char *prefix,int frame,int k,const char *kind,const uint8_t *rgb,int w,int h)
{
    char path[4096];
    snprintf(path,sizeof(path),"%s-%02d-%d-%s.rgba",prefix,frame,k,kind);
    FILE *f=fopen(path,"wb");
    if(!f||fwrite(rgb,4,(size_t)w*h,f)!=(size_t)w*h||fclose(f)) exit(2);
}

int main(int argc,char **argv)
{
    if(argc!=6){fprintf(stderr,"cached-motion spv scene multiplier r8 output-prefix\n");return 2;}
    const scene *sc=NULL;
    for(size_t i=0;i<sizeof(HARD)/sizeof(*HARD);i++) if(!strcmp(argv[2],HARD[i].name)) sc=&HARD[i];
    for(size_t i=0;i<sizeof(SCENES)/sizeof(*SCENES);i++) if(!strcmp(argv[2],SCENES[i].name)) sc=&SCENES[i];
    int mul=atoi(argv[3]);
    if(!sc||mul<1||mul>3) return 2;
    lab l={0};
    kfg_vk vk;
    VkFormat rgba=kfg_vk_format(KFG_FORMAT_RGBA8),cache=atoi(argv[4])?VK_FORMAT_R8_UNORM:rgba;
    if(kfg_vk_init(&vk,argv[1],false)||engine_init(&l.fg,&vk,SW,SH,rgba)) return 3;
    if(kfg_vk_image_create(&vk,&l.focus,rgba,SW,SH)||kfg_vk_image_create(&vk,&l.result,rgba,DW,DH)) return 3;
    for(int i=0;i<KFG_RING;i++) if(kfg_vk_image_create(&vk,&l.cache[i],cache,DW,DH)) return 3;
    uint8_t source[SW*SH*4],pixels[DW*DH*4];
    kfg_tuning tuning=kfg_default_tuning();
    for(int frame=0;frame<9;frame++){
        int b=frame%KFG_RING,a=(b+KFG_RING-1)%KFG_RING;
        render(sc,frame,DW,DH,pixels);
        // Integrate the native reference over the exact 5:4 source-pixel footprint.
        for(int y=0;y<SH;y++)for(int x=0;x<SW;x++){
            int left=x*5,top=y*5;
            unsigned sum[4]={0};
            for(int j=top/4;j<=(top+4)/4;j++) for(int i=left/4;i<=(left+4)/4;i++){
                int wx=fmin(left+5,(i+1)*4)-fmax(left,i*4);
                int wy=fmin(top+5,(j+1)*4)-fmax(top,j*4);
                for(int c=0;c<4;c++) sum[c]+=wx*wy*pixels[(j*DW+i)*4+c];
            }
            for(int c=0;c<4;c++) source[(y*SW+x)*4+c]=(sum[c]+12)/25;
        }
        if(kfg_vk_upload_rgba8(&vk,&l.fg.color[b],source)) return 3;
        kfg_plan plan={0};
        kfg_plan_analyze(&plan,SW,SH,a,b,b,frame>0,frame>1?a:-1,&tuning);
        execute(&l,&plan,frame,1);
        if(frame<3) continue;
        write_image(argv[5],frame,0,"source",source,SW,SH);
        for(int k=0;k<mul;k++){
            float phase=k?(float)k/mul:1.f;
            kfg_image_ref raw=kfg_ref(KFG_ROLE_COLOR,b,0);
            if(k){
                kfg_plan_generate(&plan,SW,SH,a,b,b,phase,0);
                execute(&l,&plan,frame,phase);
                raw=kfg_ref(KFG_ROLE_OUTPUT,0,0);
            }
            plan.n=0;
            kfg_image_ref focus=kfg_ref(KFG_ROLE_POST_IN,0,0);
            kfg_pass *p=add(&plan,KFG_SHADER_POST,focus,"Focus",SW,SH,8);
            p->nslots=1;p->slots[0]=raw;p->params.level=KFG_POST_SHARPEN;
            p->params.flags=KFG_SHARPEN_DETAIL;p->params.lambda=1;
            if(!k){
                p=add(&plan,KFG_SHADER_SR_INVERSE,kfg_ref(KFG_ROLE_POST,b,0),"cache",DW,DH,5);
                p->params.level=KFG_POST_SR_CACHE;p->params.t=1;p->nslots=12;p->nearest_mask=7u<<9;
                p->slots[0]=raw;p->slots[1]=focus;
                for(int i=0;i<4;i++){
                    int slot=(b+KFG_RING-i)%KFG_RING;
                    p->slots[2+i]=kfg_ref(KFG_ROLE_COLOR,slot,0);
                    if(i<3){
                        p->slots[6+i]=kfg_ref(KFG_ROLE_FLOW,slot,2);
                        p->slots[9+i]=kfg_ref(KFG_ROLE_STATS,slot,0);
                    }
                }
            }
            p=add(&plan,KFG_SHADER_SR_MERGE,kfg_ref(KFG_ROLE_SMAA_EDGES,0,0),"merge",DW,DH,8);
            p->params.t=phase;p->params.flags=k&&frame>3?3:1;p->nslots=8;p->nearest_mask=1u<<4;
            p->slots[0]=focus;p->slots[1]=kfg_ref(KFG_ROLE_POST,b,0);
            if(k&&frame>3) p->slots[2]=kfg_ref(KFG_ROLE_POST,a,0);
            p->slots[3]=kfg_ref(KFG_ROLE_PAIR_SELECT,b,0);p->slots[4]=kfg_ref(KFG_ROLE_STATS,b,0);
            p->slots[5]=kfg_ref(KFG_ROLE_COLOR,b,0);p->slots[6]=kfg_ref(KFG_ROLE_COLOR,a,0);p->slots[7]=raw;
            execute(&l,&plan,frame,phase);
            if(kfg_vk_download_rgba8(&vk,&l.result,pixels)) return 3;
            write_image(argv[5],frame,k,"output",pixels,DW,DH);
            render(sc,frame-1+(double)phase,DW,DH,pixels);
            write_image(argv[5],frame,k,"truth",pixels,DW,DH);
        }
    }
    for(int i=0;i<KFG_RING;i++) kfg_vk_image_destroy(&vk,&l.cache[i]);
    kfg_vk_image_destroy(&vk,&l.result);kfg_vk_image_destroy(&vk,&l.focus);
    engine_destroy(&l.fg);kfg_vk_destroy(&vk);
    return 0;
}
