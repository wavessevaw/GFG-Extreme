// SPDX-License-Identifier: GPL-3.0-or-later
// Native 1280x800 RGBA8 sequence on stdin; generated outputs on stdout.
// Vulkan timestamps do not include uploads, downloads or file I/O.
#define main kfg_original_test
#include "kfg_vktest.c"
#undef main
static double timed(engine *e, kfg_plan *p) {
    double ns[KFG_MAX_PASSES], sum=0;
    uint32_t n=0;
    if (run_plan(e,p,ns,&n) || n!=p->n) abort();
    for (uint32_t j=0;j<n;++j) sum+=ns[j];
    return sum/1e6;
}
int main(int argc, char **argv) {
    if (argc != 2) return 2;
    const unsigned w=1280,h=800;
    unsigned char *pixels=malloc(w*h*4);
    kfg_vk vk;
    engine e;
    if (!pixels || kfg_vk_init(&vk,argv[1],0) || !vk.timestamps ||
        engine_init(&e,&vk,w,h,VK_FORMAT_R8G8B8A8_UNORM)) return 3;
    unsigned hold=0;
    uint64_t prev=0;
    fprintf(stderr,"pair,variable,analysis_ms,x2_ms,x3a_ms,x3b_ms\n");
    for (unsigned f=0;fread(pixels,1,w*h*4,stdin)==w*h*4;++f) {
        unsigned b=f%KFG_RING,a=(f+KFG_RING-1)%KFG_RING;
        if (kfg_vk_upload_rgba8(&vk,&e.color[b],pixels)) abort();
        kfg_tuning tune=kfg_default_tuning();
        // Marks must match the two-tick gaps in the selected input stream.
        uint64_t dt=(f==10||f==23) ? 57142857u : 28571429u;
        if (f>1) {
            tune.camera_ratio=kfg_camera_ratio(prev,dt);
            tune.variable_interval=kfg_variable_interval(prev,dt);
            hold=kfg_response_hold(prev,dt,hold);
            if (hold) tune.interval_ratio=(float)dt/(float)prev;
        }
        prev=dt;
        kfg_plan p;
        kfg_plan_analyze(&p,w,h,a,b,b,f>0,f>1?(int)a:-1,&tune);
        double an=timed(&e,&p);
        if (!f) continue;
        double costs[3];
        const float phase[3]={0.5f,1.0f/3.0f,2.0f/3.0f};
        for (int j=0;j<3;++j) {
            kfg_plan_generate(&p,w,h,a,b,b,phase[j],hold?KFG_FLAG_VARIABLE_INTERVAL:0);
            costs[j]=timed(&e,&p);
            if (kfg_vk_download_rgba8(&vk,&e.output,pixels) || fwrite(pixels,1,w*h*4,stdout)!=w*h*4) abort();
        }
        fprintf(stderr,"%u,%d,%.6f,%.6f,%.6f,%.6f\n",f,tune.variable_interval,an,costs[0],costs[1],costs[2]);
    }
    engine_destroy(&e);
    kfg_vk_destroy(&vk);
    free(pixels);
    return 0;
}
