// SPDX-License-Identifier: GPL-3.0-or-later
// Reuse Kedavra's Vulkan recorder, descriptor layout and one-input image resolver.
#define main posttest_main
#include "kfg_posttest.c"
#undef main

static int compare_times(const void *a, const void *b)
{
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

int main(int argc, char **argv)
{
    enum { W = 1280, H = 800, WARMUP = 4, SAMPLES = 21 };
    static uint8_t input[W * H * 4], output[W * H * 4];
    if (argc != 3 || (strcmp(argv[2], "--benchmark") && strcmp(argv[2], "0") &&
                      strcmp(argv[2], "1") && strcmp(argv[2], "2") && strcmp(argv[2], "3") && strcmp(argv[2], "--cycle"))) {
        fprintf(stderr, "Usage: %s <bench directory> <0|1|2|3|--benchmark|--cycle>\n", argv[0]);
        return 2;
    }
    const int benchmark = !strcmp(argv[2], "--benchmark");
    const int cycle = !strcmp(argv[2], "--cycle");
    kfg_vk vk;
    sr4_test_env env = {0};
    if (kfg_vk_init(&vk, argv[1], 0)) return 1;
    VkFormat fmt = kfg_vk_format(KFG_FORMAT_RGBA8);
    if (kfg_vk_image_create(&vk, &env.src[0], fmt, W, H) ||
        kfg_vk_image_create(&vk, &env.out, fmt, W, H)) return 1;

    kfg_plan plan = {0};
    kfg_pass *p = kfg_plan_add(&plan, KFG_SHADER_POST, kfg_ref(KFG_ROLE_OUTPUT, 0, 0), "Blade");
    p->nslots = 1;
    p->slots[0] = kfg_ref(KFG_ROLE_COLOR, 0, 0);
    p->params.dst_size[0] = p->params.src_size[0] = W;
    p->params.dst_size[1] = p->params.src_size[1] = H;
    p->params.flags = benchmark ? 3 : cycle ? 0 : atoi(argv[2]);
    p->params.level = 7;
    p->groups[0] = W / 8;
    p->groups[1] = H / 8;

    if (benchmark) {
        for (int i = 0; i < W * H; ++i) {
            uint8_t y = 96 + ((i % W + 3 * (i / W) + (i % W) % 7) % 61);
            input[4*i] = input[4*i+1] = input[4*i+2] = y;
            input[4*i+3] = 255;
        }
        if (kfg_vk_upload_rgba8(&vk, &env.src[0], input)) return 1;
    }
    double ms[SAMPLES];
    int status = 0;
    for (unsigned frame = 0; !benchmark || frame < WARMUP + SAMPLES; ++frame) {
        if (!benchmark) {
            size_t count = fread(input, 1, sizeof input, stdin);
            if (count != sizeof input) {
                status = count != 0 || ferror(stdin);
                break;
            }
            // Alternate bypass and dispatch on a resident Vulkan device.
            if (cycle && !(frame & 1u)) {
                if (fwrite(input, 1, sizeof input, stdout) != sizeof input) return 1;
                continue;
            }
            if (kfg_vk_upload_rgba8(&vk, &env.src[0], input)) return 1;
        }
        kfg_vk_begin(&vk);
        if (kfg_vk_record(&vk, &plan, sr4_resolve, &env) || kfg_vk_submit_wait(&vk)) return 1;
        if (benchmark || getenv("SR_TIMING")) {
            double ns;
            if (!kfg_vk_pass_times(&vk, &ns, 1)) {
                fprintf(stderr, "GPU timestamps unavailable\n");
                return 1;
            }
            if (!benchmark) fprintf(stderr, "%.3f\n", ns / 1e6);
            else if (frame >= WARMUP) ms[frame - WARMUP] = ns / 1e6;
        }
        if (!benchmark && (kfg_vk_download_rgba8(&vk, &env.out, output) ||
            fwrite(output, 1, sizeof output, stdout) != sizeof output)) return 1;
    }
    if (benchmark) {
        qsort(ms, SAMPLES, sizeof(double), compare_times);
        printf("Blade 1280x800, 4 warmups, 21 dispatches: median %.3f ms, p95 %.3f ms\n",
               ms[SAMPLES / 2], ms[19]);
    }
    kfg_vk_image_destroy(&vk, &env.src[0]);
    kfg_vk_image_destroy(&vk, &env.out);
    kfg_vk_destroy(&vk);
    return status;
}
