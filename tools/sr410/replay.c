// Compile with the pinned Kedavra engine include path and kfg_vk.c.
#define main posttest_main
#include "kfg_posttest.c"
#undef main

int main(int argc, char **argv)
{
#ifdef BLADE_TRAINING_CROP
    enum { W=192, H=128, X=240, Y=160 };
#else
    enum { W=1024, H=640, X=1280, Y=800 };
#endif
    static uint8_t input[W*H*4], output[X*Y*4];
    kfg_vk vk;
    sr4_test_env env={0};
    if (argc != 2 || kfg_vk_init(&vk,argv[1],0)) return 1;
    VkFormat fmt=kfg_vk_format(KFG_FORMAT_RGBA8);
    if (kfg_vk_image_create(&vk,&env.src[0],fmt,W,H) ||
        kfg_vk_image_create(&vk,&env.out,fmt,X,Y)) return 1;
    kfg_plan plan={0};
    kfg_pass *p=kfg_plan_add(&plan,KFG_SHADER_SR_MERGE,kfg_ref(KFG_ROLE_OUTPUT,0,0),"SR");
    p->nslots=1;
    p->slots[0]=kfg_ref(KFG_ROLE_COLOR,0,0);
    p->params.dst_size[0]=X; p->params.dst_size[1]=Y;
    p->params.src_size[0]=W; p->params.src_size[1]=H;
    p->params.flags=3|(2<<8); p->params.level=9;
    p->groups[0]=X/20; p->groups[1]=Y/20;
    size_t count;
    while ((count=fread(input,1,sizeof input,stdin))==sizeof input) {
        if (kfg_vk_upload_rgba8(&vk,&env.src[0],input)) return 1;
        kfg_vk_begin(&vk);
        if (kfg_vk_record(&vk,&plan,sr4_resolve,&env) || kfg_vk_submit_wait(&vk)) return 1;
        double ns;
        if (getenv("SR_TIMING") && kfg_vk_pass_times(&vk,&ns,1))
            fprintf(stderr,"%.3f\n",ns/1e6);
        if (kfg_vk_download_rgba8(&vk,&env.out,output) ||
            fwrite(output,1,sizeof output,stdout)!=sizeof output) return 1;
    }
    kfg_vk_image_destroy(&vk,&env.src[0]); kfg_vk_image_destroy(&vk,&env.out);
    kfg_vk_destroy(&vk);
    return count!=0 || ferror(stdin);
}
