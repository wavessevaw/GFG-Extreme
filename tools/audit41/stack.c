// SPDX-License-Identifier: GPL-3.0-or-later
// Replay the shipping three SDR dispatches in one command buffer with resident images.
#define main posttest_main
#include "kfg_posttest.c"
#undef main

static int compare_ms(const void *a, const void *b)
{
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

int main(int argc, char **argv)
{
    enum { W = 1024, H = 640, X = 1280, Y = 800 };
    static uint8_t input[W * H * 4], output[X * Y * 4];
    kfg_vk vk;
    sr4_test_env env = {0};
    int bench=0, light=0;
    if (argc < 2) return 1;
    for (int i=2;i<argc;i++) {
        if (!strcmp(argv[i],"--benchmark")) bench=1;
        else if (!strcmp(argv[i],"--light")) light=1;
        else return 1;
    }
    if (kfg_vk_init(&vk, argv[1], 0)) return 1;
    VkFormat fmt = kfg_vk_format(KFG_FORMAT_RGBA8);
    for (unsigned i = 0; i < 3; ++i)
        if (kfg_vk_image_create(&vk, &env.src[i], fmt, i ? X : W, i ? Y : H)) return 1;
    if (kfg_vk_image_create(&vk, &env.out, fmt, X, Y)) return 1;

    kfg_plan plan = {0};
    kfg_image_ref input_ref = kfg_ref(KFG_ROLE_COLOR, 0, 0);
    kfg_image_ref scaled = kfg_ref(KFG_ROLE_COLOR, 1, 0);
    kfg_image_ref focused = kfg_ref(KFG_ROLE_COLOR, 2, 0);
    kfg_pass *sr = kfg_plan_add(&plan, light ? KFG_SHADER_SEP6 : KFG_SHADER_SR_MERGE, scaled, "SR");
    sr->slots[0] = input_ref;
    sr->nslots = 1;
    sr->params.src_size[0] = W; sr->params.src_size[1] = H;
    sr->params.dst_size[0] = X; sr->params.dst_size[1] = Y;
    sr->params.level = 9; sr->params.flags = 3 | (2 << 8);
    sr->groups[0] = X / (light ? 10 : 20); sr->groups[1] = Y / 20;
    kfg_post_cfg cfg;
    char error[128];
    kfg_plan focus;
    if (kfg_post_parse("detail=1", &cfg, error, sizeof(error)) ||
        kfg_plan_post(&focus, X, Y, &cfg, 0) < 0 || focus.n != 1) return 1;
    kfg_pass *filter = &plan.pass[plan.n++];
    *filter = focus.pass[0];
    filter->dst = focused;
    filter->slots[0] = scaled;
    kfg_pass *blade = kfg_post_pass(&plan, KFG_SHADER_POST, kfg_ref(KFG_ROLE_OUTPUT, 0, 0), "Blade", X, Y);
    blade->slots[0] = focused; blade->nslots = 1;
    blade->params.level = 7; blade->params.flags = 3;

    enum { WARMUP = 3, SAMPLES = 20 };
    double timings[4][SAMPLES];
    size_t bytes = 0;
    for (unsigned frame = 0; !bench || frame < WARMUP + SAMPLES; ++frame) {
        if (bench) {
            for (unsigned i = 0; i < W * H; ++i) {
                unsigned x = i % W + frame, y = i / W;
                uint8_t c = ((x * 3 + y / 2) ^ (x / 8 + y * 5)) & 127;
                input[i*4] = 45 + c; input[i*4+1] = 66 + c;
                input[i*4+2] = 33 + c; input[i*4+3] = 255;
            }
        } else if ((bytes = fread(input, 1, sizeof(input), stdin)) != sizeof(input)) {
            break;
        }
        if (kfg_vk_upload_rgba8(&vk, &env.src[0], input)) return 1;
        kfg_vk_begin(&vk);
        if (kfg_vk_record(&vk, &plan, sr4_resolve, &env) || kfg_vk_submit_wait(&vk)) return 1;
        uint64_t ticks[6];
        if (vk.query_used != 6 || vkGetQueryPoolResults(vk.device, vk.queries, 0, 6, sizeof(ticks),
            ticks, sizeof(*ticks), VK_QUERY_RESULT_64_BIT | VK_QUERY_RESULT_WAIT_BIT) != VK_SUCCESS) return 1;
        double ms_per_tick = vk.timestamp_period_ns / 1e6;
        double total = (ticks[5] - ticks[0]) * ms_per_tick;
        if (bench) {
            if (frame >= WARMUP) {
                unsigned sample = frame - WARMUP;
                for (unsigned i = 0; i < 3; ++i)
                    timings[i][sample] = (ticks[2*i+1] - ticks[2*i]) * ms_per_tick;
                timings[3][sample] = total;
            }
            continue;
        }
        fprintf(stderr, "%.3f\n", total);
        if (kfg_vk_download_rgba8(&vk, &env.out, output) ||
            fwrite(output, 1, sizeof(output), stdout) != sizeof(output)) return 1;
    }
    if (bench) {
        const char *names[] = {"sr", "focus", "blade", "stack"};
        printf("{\"resolution\":\"1024x640-1280x800\",\"samples\":%d", SAMPLES);
        for (unsigned i = 0; i < 4; ++i) {
            qsort(timings[i], SAMPLES, sizeof(double), compare_ms);
            printf(",\"%s\":{\"median_ms\":%.4f,\"p95_ms\":%.4f}", names[i],
                (timings[i][9] + timings[i][10]) / 2, timings[i][18]);
        }
        puts("}");
    }
    for (unsigned i = 0; i < 3; ++i) kfg_vk_image_destroy(&vk, &env.src[i]);
    kfg_vk_image_destroy(&vk, &env.out);
    kfg_vk_destroy(&vk);
    return !bench && (bytes != 0 || ferror(stdin));
}
