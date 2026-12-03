// SPDX-License-Identifier: GPL-3.0-or-later
#define main engine_suite_main
#include "kfg_vktest.c"
#undef main
int main(int argc, char **argv)
{
#ifdef FULL_FRAME
    enum { W=1024, H=640, N=W*H*4 };
#else
    enum { W=320, H=200, N=W*H*4 };
#endif
    static uint8_t a[N], b[N], out[N];
    kfg_vk vk;
    engine e;
    if ((argc!=2 && argc!=3) || kfg_vk_init(&vk,argv[1],0) || engine_init(&e,&vk,W,H,VK_FORMAT_R8G8B8A8_UNORM)) return 1;
    kfg_tuning tune=kfg_default_tuning();
    while (fread(a,1,N,stdin)==N) {
        if (fread(b,1,N,stdin)!=N || kfg_vk_upload_rgba8(&vk,&e.color[0],a) ||
            kfg_vk_upload_rgba8(&vk,&e.color[1],b)) return 1;
        kfg_plan p;
        kfg_plan_analyze(&p,W,H,1,0,0,0,-1,&tune);
        if (run_plan(&e,&p,NULL,NULL)) return 1;
        kfg_plan_analyze(&p,W,H,0,1,1,1,-1,&tune);
        if (run_plan(&e,&p,NULL,NULL)) return 1;
        float st[KFG_STATS_WIDTH*4];
        if (kfg_vk_download_rgba16f(&vk,&e.stats[1],st)) return 1;
        kfg_plan_generate(&p,W,H,0,1,1,.5f,0);
        if (run_plan(&e,&p,NULL,NULL) || kfg_vk_download_rgba8(&vk,&e.output,out)) return 1;
        if (argc==3 && fwrite(out,1,N,stdout)!=N) return 1;
        fprintf(argc==3?stderr:stdout,"cut=%.0f identical=%d mc=%.4f zero=%.4f\n",st[0],!memcmp(out,a,N),st[2],st[3]);
    }
    engine_destroy(&e); kfg_vk_destroy(&vk);
    return ferror(stdin);
}
