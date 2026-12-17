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
    enum { X = 1280, Y = 800 };
    static uint8_t input[X * Y * 4], output[X * Y * 4];
    kfg_vk vk;
    sr4_test_env env = {0};
    bool bench = false, native = false, use_focus = true, use_blade = true, blade_cycle = false;
    for (int i = 2; i < argc; ++i) {
        if (!strcmp(argv[i], "--benchmark")) bench = true;
        else if (!strcmp(argv[i], "--audit-reference")) return 2;
        else if (!strcmp(argv[i], "--light")) native = false;
        else if (!strcmp(argv[i], "--native")) native = true;
        else if (!strcmp(argv[i], "--blade-cycle")) blade_cycle = true;
        else if (!strcmp(argv[i], "--no-focus")) use_focus = false;
        else if (!strcmp(argv[i], "--no-blade")) use_blade = false;
        else return 2;
    }
    if (blade_cycle && (bench || !use_blade || (native && !use_focus))) return 2;
    if (native && (bench || (!use_focus && !use_blade))) return 2;
    const unsigned W = native ? X : 1024, H = native ? Y : 640;
    const size_t input_size = W * H * 4;
    if (argc < 2 || kfg_vk_init(&vk, argv[1], 0)) return 1;
    VkFormat fmt = kfg_vk_format(KFG_FORMAT_RGBA8);
    for (unsigned i = 0; i < 3; ++i)
        if (kfg_vk_image_create(&vk, &env.src[i], fmt, i ? X : W, i ? Y : H)) return 1;
    if (kfg_vk_image_create(&vk, &env.out, fmt, X, Y)) return 1;

    kfg_plan plan = {0};
    kfg_image_ref input_ref = kfg_ref(KFG_ROLE_COLOR, 0, 0);
    kfg_image_ref scaled = kfg_ref(KFG_ROLE_COLOR, 1, 0);
    kfg_image_ref focused = kfg_ref(KFG_ROLE_COLOR, 2, 0);
    kfg_image_ref final = kfg_ref(KFG_ROLE_OUTPUT, 0, 0);
    const char *names[4] = {0};
    if (native) {
        scaled = input_ref;
    } else {
        names[0] = "sr";
        kfg_pass *sr = kfg_plan_add(&plan, KFG_SHADER_SEP6,
                                    use_focus || use_blade ? scaled : final, "SR");
        sr->slots[0] = input_ref;
        sr->nslots = 1;
        sr->params.src_size[0] = W; sr->params.src_size[1] = H;
        sr->params.dst_size[0] = X; sr->params.dst_size[1] = Y;
        sr->params.level = 9; sr->params.flags = 3 | (2 << 8);
        sr->groups[0] = X / 10; sr->groups[1] = Y / 20;
    }
    if (use_focus) {
        kfg_post_cfg cfg;
        char error[128];
        kfg_plan focus;
        if (kfg_post_parse("detail=1", &cfg, error, sizeof(error)) ||
            kfg_plan_post(&focus, X, Y, &cfg, 0) < 0 || focus.n != 1) return 1;
        names[plan.n] = "focus";
        kfg_pass *filter = &plan.pass[plan.n++];
        *filter = focus.pass[0];
        filter->dst = use_blade ? focused : final;
        filter->slots[0] = scaled;
    }
    if (use_blade) {
        names[plan.n] = "blade";
        kfg_pass *blade = kfg_post_pass(&plan, KFG_SHADER_POST, final, "Blade", X, Y);
        blade->slots[0] = use_focus ? focused : scaled; blade->nslots = 1;
        blade->params.level = 7; blade->params.flags = (native ? 0 : 1) | (use_focus ? 2 : 0);
    }
    names[plan.n] = "stack";
    kfg_plan bypass=plan;
    if (blade_cycle) { --bypass.n; bypass.pass[bypass.n-1].dst=final; }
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
        } else if ((bytes = fread(input, 1, input_size, stdin)) != input_size) {
            break;
        }
        const kfg_plan *active = blade_cycle && !(frame&1u) ? &bypass : &plan;
        if (kfg_vk_upload_rgba8(&vk, &env.src[0], input)) return 1;
        kfg_vk_begin(&vk);
        if (kfg_vk_record(&vk, active, sr4_resolve, &env) || kfg_vk_submit_wait(&vk)) return 1;
        uint64_t ticks[6];
        if (vk.query_used != 2u * active->n || vkGetQueryPoolResults(vk.device, vk.queries, 0, vk.query_used, sizeof(ticks),
            ticks, sizeof(*ticks), VK_QUERY_RESULT_64_BIT | VK_QUERY_RESULT_WAIT_BIT) != VK_SUCCESS) return 1;
        double ms_per_tick = vk.timestamp_period_ns / 1e6;
        double total = (ticks[vk.query_used - 1] - ticks[0]) * ms_per_tick;
        if (bench) {
            if (frame >= WARMUP) {
                unsigned sample = frame - WARMUP;
                for (unsigned i = 0; i < plan.n; ++i)
                    timings[i][sample] = (ticks[2*i+1] - ticks[2*i]) * ms_per_tick;
                timings[plan.n][sample] = total;
            }
            continue;
        }
        fprintf(stderr, "%.3f\n", total);
        if (kfg_vk_download_rgba8(&vk, &env.out, output) ||
            fwrite(output, 1, sizeof(output), stdout) != sizeof(output)) return 1;
    }
    if (bench) {
        printf("{\"resolution\":\"1024x640-1280x800\",\"samples\":%d", SAMPLES);
        for (unsigned i = 0; i <= plan.n; ++i) {
            qsort(timings[i], SAMPLES, sizeof(double), compare_ms);
            printf(",\"%s\":{\"median_ms\":%.4f,\"p95_ms\":%.4f,\"p99_ms\":%.4f}", names[i],
                (timings[i][SAMPLES/2-1] + timings[i][SAMPLES/2]) / 2, timings[i][(95*SAMPLES+99)/100-1], timings[i][(99*SAMPLES+99)/100-1]);
        }
        puts("}");
    }
    for (unsigned i = 0; i < 3; ++i) kfg_vk_image_destroy(&vk, &env.src[i]);
    kfg_vk_image_destroy(&vk, &env.out);
    kfg_vk_destroy(&vk);
    return !bench && (bytes != 0 || ferror(stdin));
}
