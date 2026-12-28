// Host-only timing probe. Include the test doubles and the unmodified application.
#define main original_test_entry
#include "mock/test_injection.c"
#undef main
int main(int argc, char **argv) {
    if (argc!=2) return 2;
    unsigned gap = atoi(argv[1]);
    g_level[PIN_ARM_BUTTON]=1;
    app_main();
    unsigned start=0;
    for (unsigned t=0;t<=40;++t) {
        g_level[PIN_ARM_BUTTON]= t<5;
        if(t==30) nxt_app_raise_permit();
        g_now_us = t*1000ULL;
        service_one_tick(t);
        if (g_level[PIN_ARM_CLK]) { start=t;break; }
    }
    if(!start) return 3;
    g_now_us=(start+1)*1000ULL;
    service_one_tick(start+1);
    if(!g_level[PIN_ARM_CLK])return 4;
    g_now_us=(start+1+gap)*1000ULL;
    service_one_tick(start+1+gap);
    printf("gap_ms=%u rise_ms=%u sample_ms=%u ARM=%d width_ms=%u fault=%d RUN=%d\n",gap,start,start+1+gap,g_level[PIN_ARM_CLK],1+gap,g_ctl.fault,g_level[PIN_RUN_EN]);
    return 0;
}
