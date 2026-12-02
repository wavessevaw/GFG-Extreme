#define main vktest_main
#include "kfg_vktest.c"
#undef main
int main(int argc, char **argv)
{
    if (argc!=3) return 1;
    int w=atoi(argv[1]), h=w*5/8;
    if (w!=1024 && w!=1280) return 1;
    scene s={"courtyard", S_COURTYARD, 0, 0, true, false};
    size_t bytes=(size_t)w*h*4;
    uint8_t *pixels=malloc(bytes);
    if (!pixels) return 1;
    render(&s,atof(argv[2]),w,h,pixels);
    int status=fwrite(pixels,1,bytes,stdout)!=bytes;
    free(pixels);
    return status;
}
