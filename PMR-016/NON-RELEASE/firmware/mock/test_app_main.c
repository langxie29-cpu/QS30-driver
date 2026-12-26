/* Independent mock harness for the real app_main.c.
 * Includes the unmodified firmware translation unit directly. */
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdbool.h>

#include "driver/gpio.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

/* ---- mock state ---- */
static int g_level[64];
static int g_dir[64];          /* 0 none, 1 input, 2 output */
static int g_pullup[64];
static int g_pulldown[64];
static int g_cfg_calls = 0;
static int g_set_calls = 0;
static int g_fail_set = 0;
static uint64_t g_now_us = 0;
static TaskFunction_t g_task_fn = NULL;
static int g_task_created = 0;
static int g_delay_calls = 0;
static int g_arm_high_edges = 0;
static int g_arm_prev = 0;
static int g_show_high_edges = 0;
static int g_show_prev = 0;
static int g_run_high_edges = 0;
static int g_run_prev = 0;
static int g_arm_high_ticks = 0;
static int g_show_high_ticks = 0;
static int g_run_high_ticks = 0;
static int g_tick_count = 0;

esp_err_t gpio_config(const gpio_config_t *cfg)
{
    g_cfg_calls++;
    for (int p = 0; p < 64; p++) {
        if (cfg->pin_bit_mask & (1ULL << p)) {
            g_dir[p] = (cfg->mode == GPIO_MODE_OUTPUT) ? 2 :
                       (cfg->mode == GPIO_MODE_INPUT) ? 1 : 0;
            g_pullup[p] = (cfg->pull_up_en == GPIO_PULLUP_ENABLE) ? 1 : 0;
            g_pulldown[p] = (cfg->pull_down_en == GPIO_PULLDOWN_ENABLE) ? 1 : 0;
        }
    }
    return ESP_OK;
}

esp_err_t gpio_set_level(gpio_num_t pin, uint32_t level)
{
    g_set_calls++;
    if (g_fail_set) return ESP_FAIL;
    if (pin < 0 || pin >= 64) return ESP_FAIL;
    g_level[pin] = level ? 1 : 0;
    return ESP_OK;
}

int gpio_get_level(gpio_num_t pin)
{
    if (pin < 0 || pin >= 64) return 0;
    return g_level[pin];
}

uint64_t esp_timer_get_time(void) { return g_now_us; }
void esp_rom_delay_us(uint32_t us) { g_now_us += us; }

BaseType_t xTaskCreate(TaskFunction_t fn, const char *name,
                       uint32_t stack, void *arg, unsigned prio, void *handle)
{
    (void)name; (void)stack; (void)prio; (void)handle;
    g_task_fn = fn;
    g_task_created = 1;
    (void)arg;
    return pdPASS;
}

void vTaskDelay(uint32_t ticks)
{
    g_delay_calls++;
    g_now_us += (uint64_t)ticks * 1000ULL;
}

/* ---- include the real firmware translation unit ---- */
#include "../main/app_main.c"

/* ---- test helpers ---- */
static int fails = 0;
static void check(int cond, const char *msg)
{
    if (!cond) { printf("FAIL: %s\n", msg); fails++; }
    else { printf("ok: %s\n", msg); }
}

static void run_ticks(int n)
{
    for (int i = 0; i < n; i++) {
        g_now_us += 1000ULL;
        service_one_tick((unsigned)(g_now_us / 1000ULL));
        g_tick_count++;
        int arm = g_level[PIN_ARM_CLK];
        int show = g_level[PIN_SHOW_REQ];
        int run = g_level[PIN_RUN_EN];
        if (arm && !g_arm_prev) g_arm_high_edges++;
        if (show && !g_show_prev) g_show_high_edges++;
        if (run && !g_run_prev) g_run_high_edges++;
        g_arm_prev = arm; g_show_prev = show; g_run_prev = run;
        if (arm) g_arm_high_ticks++;
        if (show) g_show_high_ticks++;
        if (run) g_run_high_ticks++;
    }
}

int main(void)
{
    memset(g_level, 0, sizeof(g_level));
    memset(g_dir, 0, sizeof(g_dir));
    memset(g_pullup, 0, sizeof(g_pullup));
    memset(g_pulldown, 0, sizeof(g_pulldown));

    /* Button idle high (pull-up), READY low (pull-down). */
    g_level[PIN_ARM_BUTTON] = 1;
    g_level[PIN_HV_READY] = 0;

    app_main();

    /* 1. GPIO9 is an OUTPUT and defaults LOW. */
    check(g_dir[PIN_SHOW_REQ] == 2, "GPIO9 configured as OUTPUT");
    check(g_level[PIN_SHOW_REQ] == 0, "GPIO9 default LOW");
    check(g_pullup[PIN_SHOW_REQ] == 0 && g_pulldown[PIN_SHOW_REQ] == 0,
          "GPIO9 has no pull-up/pull-down");

    /* 2. GPIO12 is INPUT with pull-down only. */
    check(g_dir[PIN_HV_READY] == 1, "GPIO12 configured as INPUT");
    check(g_pulldown[PIN_HV_READY] == 1, "GPIO12 pull-down enabled");
    check(g_pullup[PIN_HV_READY] == 0, "GPIO12 pull-up disabled");

    /* 3. Button is INPUT with pull-up. */
    check(g_dir[PIN_ARM_BUTTON] == 1, "GPIO14 configured as INPUT");
    check(g_pullup[PIN_ARM_BUTTON] == 1, "GPIO14 pull-up enabled");

    /* 4. Task created, no auto-start. */
    check(g_task_created == 1, "tick task created");
    check(g_level[PIN_RUN_EN] == 0 && g_level[PIN_ARM_CLK] == 0 &&
          g_level[PIN_SHOW_REQ] == 0, "all safety outputs low after boot");

    /* 5. No permit -> no start even with button held. */
    g_level[PIN_ARM_BUTTON] = 0;
    run_ticks(40);
    check(g_level[PIN_RUN_EN] == 0, "no permit: RUN stays low");
    check(g_arm_high_edges == 0, "no permit: no ARM pulse");
    g_level[PIN_ARM_BUTTON] = 1;
    run_ticks(5);

    /* 6. Manual authorisation: permit + button press -> RUN, single ARM pulse.
     * Permit is raised only after the button has been held past debounce (>20ms). */
    g_level[PIN_ARM_BUTTON] = 0;
    run_ticks(25);
    nxt_app_raise_permit();
    run_ticks(10);
    check(g_level[PIN_RUN_EN] == 1, "permit+press: RUN high");
    check(g_arm_high_edges == 1, "exactly one ARM pulse");
    check(g_arm_high_ticks >= 1 && g_arm_high_ticks <= 3,
          "ARM pulse width bounded");
    g_level[PIN_ARM_BUTTON] = 1;

    /* 7. READY low: SHOW request refused even with frame_ready=1. */
    nxt_app_set_frame_ready(1);
    nxt_app_set_show_request(1);
    run_ticks(30);
    check(g_level[PIN_SHOW_REQ] == 0, "READY low: SHOW refused");
    check(g_level[PIN_RUN_EN] == 1, "READY low: RUN still high");

    /* 8. READY high sustained but old request not withdrawn -> SHOW stays low. */
    g_level[PIN_HV_READY] = 1;
    run_ticks(30);
    check(g_level[PIN_SHOW_REQ] == 0, "early request not withdrawn: SHOW stays low");

    /* 9. Withdraw then new request allowed. */
    nxt_app_set_show_request(0);
    nxt_app_set_show_withdrawn(1);
    run_ticks(5);
    check(g_level[PIN_SHOW_REQ] == 0, "request withdrawn: SHOW low");
    nxt_app_set_show_withdrawn(0);
    nxt_app_set_show_request(1);
    run_ticks(5);
    check(g_level[PIN_SHOW_REQ] == 1, "new request after withdraw: SHOW high");

    /* 9b. frame_ready drop then recover with same request: SHOW must stay low
     * (inhibit latched until request withdrawn). */
    nxt_app_set_frame_ready(0);
    run_ticks(5);
    check(g_level[PIN_SHOW_REQ] == 0, "frame_ready drop: SHOW low");
    nxt_app_set_frame_ready(1);
    run_ticks(5);
    check(g_level[PIN_SHOW_REQ] == 0, "frame_ready recover, old request: SHOW stays low");
    /* 9c. withdraw then new request: SHOW high again. */
    nxt_app_set_show_request(0);
    nxt_app_set_show_withdrawn(1);
    run_ticks(5);
    check(g_level[PIN_SHOW_REQ] == 0, "withdraw after inhibit: SHOW low");
    nxt_app_set_show_withdrawn(0);
    nxt_app_set_show_request(1);
    run_ticks(5);
    check(g_level[PIN_SHOW_REQ] == 1, "re-request after inhibit: SHOW high");

    /* 10. READY drop -> load removed, fault latched. */
    g_level[PIN_HV_READY] = 0;
    run_ticks(5);
    check(g_level[PIN_SHOW_REQ] == 0, "READY drop: SHOW low");
    check(g_level[PIN_RUN_EN] == 0, "READY drop: RUN low");
    check(g_level[PIN_ARM_CLK] == 0, "READY drop: ARM low");
    check(g_ctl.fault == 1, "READY drop: fault latched");

    /* 11. Fault stays latched without reset. */
    run_ticks(20);
    check(g_ctl.fault == 1 && g_level[PIN_RUN_EN] == 0,
          "fault remains latched, no auto restart");

    printf("SUMMARY: fails=%d ticks=%d arm_edges=%d show_edges=%d run_edges=%d\n",
           fails, g_tick_count, g_arm_high_edges, g_show_high_edges,
           g_run_high_edges);
    return fails ? 1 : 0;
}
