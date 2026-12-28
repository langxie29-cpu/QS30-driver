/* NXT-R10 control board firmware entry.
 * Safety-critical: GPIO9 SHOW_REQ is an OUTPUT, default LOW.
 * The previous adapter configured GPIO9 as a pull-up input, which
 * permanently blocked the show-request event. That adapter is removed.
 * interlock.h is used unmodified. */
#include <stdint.h>
#include <stdbool.h>
#include <stdatomic.h>
#include <string.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/gpio.h"
#include "esp_timer.h"
#include "esp_err.h"
#include "esp_log.h"
#include "esp_rom_sys.h"

#include "interlock.h"
#include "nxt_app.h"

static const char *TAG = "nxt_app";

/* ---- Fixed GPIO map (from board pinout) ---- */
#define PIN_DATA1      4
#define PIN_DATA2      5
#define PIN_DATA3      6
#define PIN_CLK        7
#define PIN_LATCH      8
#define PIN_SHOW_REQ   9    /* OUTPUT, default LOW */
#define PIN_RUN_EN     10
#define PIN_ARM_CLK    11
#define PIN_HV_READY   12   /* INPUT, pull-down only, no pull-up */
#define PIN_HEARTBEAT  13
#define PIN_ARM_BUTTON 14   /* INPUT, pull-up, active low */

/* Output mask: every pin the firmware is allowed to drive. */
#define OUT_MASK ((1ULL<<PIN_DATA1)|(1ULL<<PIN_DATA2)|(1ULL<<PIN_DATA3)| \
                  (1ULL<<PIN_CLK)|(1ULL<<PIN_LATCH)|(1ULL<<PIN_SHOW_REQ)| \
                  (1ULL<<PIN_RUN_EN)|(1ULL<<PIN_ARM_CLK)|(1ULL<<PIN_HEARTBEAT))

/* Input mask: READY (pull-down) and BUTTON (pull-up). */
#define IN_MASK  ((1ULL<<PIN_HV_READY)|(1ULL<<PIN_ARM_BUTTON))

/* ---- C11 stdatomic one-shot authorisation, default 0 (deny) ---- */
static atomic_int g_permit      = 0;
static atomic_int g_safe_reset  = 0;
static atomic_int g_show_req    = 0;
static atomic_int g_show_withdrawn = 0;
static atomic_int g_frame_ready = 0;

/* Audited application may raise these; firmware never fabricates them. */
void nxt_app_raise_permit(void)      { atomic_store(&g_permit, 1); }
void nxt_app_raise_safe_reset(void)  { atomic_store(&g_safe_reset, 1); }
void nxt_app_set_show_request(int v) { atomic_store(&g_show_req, v ? 1 : 0); }
void nxt_app_set_show_withdrawn(int v){ atomic_store(&g_show_withdrawn, v ? 1 : 0); }
void nxt_app_set_frame_ready(int v)  { atomic_store(&g_frame_ready, v ? 1 : 0); }

bool nxt_app_take_permit(void)
{
    return atomic_exchange(&g_permit, 0) != 0;
}
bool nxt_app_take_safe_reset(void)
{
    return atomic_exchange(&g_safe_reset, 0) != 0;
}
bool nxt_app_show_request(void)
{
    return atomic_load(&g_show_req) != 0;
}
bool nxt_app_show_withdrawn(void)
{
    return atomic_load(&g_show_withdrawn) != 0;
}
bool nxt_app_frame_ready(void)
{
    return atomic_load(&g_frame_ready) != 0;
}

/* Weak default: an audited application overrides this. */
__attribute__((weak)) void nxt_app_poll(void) { }

/* ---- Interlock state ---- */
static Control g_ctl;
static atomic_int g_fault_latched = 0;

/* ---- GPIO helpers ---- */
static esp_err_t gpio_write_safe(int pin, int level)
{
    return gpio_set_level((gpio_num_t)pin, level ? 1 : 0);
}

static void force_safe_outputs(void)
{
    /* Immediately drive SHOW, RUN, ARM low. */
    (void)gpio_write_safe(PIN_SHOW_REQ, 0);
    (void)gpio_write_safe(PIN_RUN_EN, 0);
    (void)gpio_write_safe(PIN_ARM_CLK, 0);
}

static void latch_fault(void)
{
    atomic_store(&g_fault_latched, 1);
    force_safe_outputs();
}

/* ---- Boot: all outputs low, 32 parallel 3-wire zero clocks + one LATCH ---- */
static esp_err_t boot_clear_shift_registers(void)
{
    esp_err_t err;

    /* All outputs low first. */
    err = gpio_set_level((gpio_num_t)PIN_DATA1, 0); if (err != ESP_OK) return err;
    err = gpio_set_level((gpio_num_t)PIN_DATA2, 0); if (err != ESP_OK) return err;
    err = gpio_set_level((gpio_num_t)PIN_DATA3, 0); if (err != ESP_OK) return err;
    err = gpio_set_level((gpio_num_t)PIN_CLK,   0); if (err != ESP_OK) return err;
    err = gpio_set_level((gpio_num_t)PIN_LATCH, 0); if (err != ESP_OK) return err;
    err = gpio_set_level((gpio_num_t)PIN_SHOW_REQ, 0); if (err != ESP_OK) return err;
    err = gpio_set_level((gpio_num_t)PIN_RUN_EN, 0); if (err != ESP_OK) return err;
    err = gpio_set_level((gpio_num_t)PIN_ARM_CLK, 0); if (err != ESP_OK) return err;
    err = gpio_set_level((gpio_num_t)PIN_HEARTBEAT, 0); if (err != ESP_OK) return err;

    /* 32 zero clocks on the common clock line, data lines held low. */
    for (int i = 0; i < 32; i++) {
        err = gpio_set_level((gpio_num_t)PIN_CLK, 1); if (err != ESP_OK) return err;
        esp_rom_delay_us(2);
        err = gpio_set_level((gpio_num_t)PIN_CLK, 0); if (err != ESP_OK) return err;
        esp_rom_delay_us(2);
    }

    /* One LATCH pulse to transfer the cleared shift-register contents. */
    err = gpio_set_level((gpio_num_t)PIN_LATCH, 1); if (err != ESP_OK) return err;
    esp_rom_delay_us(5);
    err = gpio_set_level((gpio_num_t)PIN_LATCH, 0); if (err != ESP_OK) return err;
    esp_rom_delay_us(5);

    return ESP_OK;
}

static esp_err_t gpio_init_all(void)
{
    esp_err_t err;

    /* Outputs: DATA1/2/3, CLK, LATCH, SHOW_REQ, RUN_EN, ARM_CLK, HEARTBEAT. */
    gpio_config_t out_cfg = {
        .pin_bit_mask = OUT_MASK,
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    err = gpio_config(&out_cfg);
    if (err != ESP_OK) return err;

    /* READY: input, pull-down only, no pull-up. */
    gpio_config_t ready_cfg = {
        .pin_bit_mask = (1ULL << PIN_HV_READY),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_ENABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    err = gpio_config(&ready_cfg);
    if (err != ESP_OK) return err;

    /* BUTTON: input, pull-up, active low. */
    gpio_config_t btn_cfg = {
        .pin_bit_mask = (1ULL << PIN_ARM_BUTTON),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    err = gpio_config(&btn_cfg);
    if (err != ESP_OK) return err;

    return ESP_OK;
}

/* ---- 1 ms periodic task ---- */
/* ---- single-step service function (testable, no RTOS loop) ---- */
static void service_one_tick(unsigned now_ms)
{
    /* Read real inputs. */
    int ready = (gpio_get_level((gpio_num_t)PIN_HV_READY) == 1) ? 1 : 0;
    int pressed = (gpio_get_level((gpio_num_t)PIN_ARM_BUTTON) == 0) ? 1 : 0;

    /* Audited application hook (may raise one-shot permit/reset). */
    nxt_app_poll();

    /* Consume one-shot authorisation; default 0 (deny). */
    int permit = nxt_app_take_permit() ? 1 : 0;
    int reset  = nxt_app_take_safe_reset() ? 1 : 0;

    /* Raw display request including withdrawal. */
    int request = nxt_app_show_request() ? 1 : 0;
    if (nxt_app_show_withdrawn()) request = 0;

    /* Application frame_ready is only an additional SHOW condition.
     * It must never fabricate hardware READY. */
    int frame_ready = nxt_app_frame_ready() ? 1 : 0;

    /* Physical READY is evaluated first by the interlock. */
    tick(&g_ctl, now_ms, pressed, permit, ready, request, reset, 1);

    /* Safety inhibit: if a request exists while frame_ready is low, latch
     * inhibit until the request is withdrawn, so an old request cannot
     * auto-light SHOW when frame_ready recovers. */
    static int inhibit = 0;
    if (request && !frame_ready) inhibit = 1;
    if (!request) inhibit = 0;

    /* SHOW output requires interlock show AND frame_ready AND real READY
     * AND no latched inhibit. */
    int show_out = (g_ctl.show && frame_ready && ready && !inhibit) ? 1 : 0;

    /* Heartbeat GPIO13 must toggle periodically. */
    static unsigned hb_phase = 0;
    hb_phase ^= 1u;
    esp_err_t ehb = gpio_write_safe(PIN_HEARTBEAT, (int)hb_phase);
    if (ehb != ESP_OK) {
        /* Heartbeat write failure: force safe outputs and latch fault. */
        force_safe_outputs();
        il_fault(&g_ctl);
        latch_fault();
        return;
    }

    /* Write real outputs from the interlock result.
     * Short-circuit in order: any write error immediately forces safe
     * outputs, latches fault and returns, so no new RUN/ARM edge is issued. */
    esp_err_t e1 = gpio_write_safe(PIN_SHOW_REQ, show_out);
    if (e1 != ESP_OK) {
        force_safe_outputs();
        il_fault(&g_ctl);
        latch_fault();
        return;
    }
    esp_err_t e2 = gpio_write_safe(PIN_RUN_EN, g_ctl.run);
    if (e2 != ESP_OK) {
        force_safe_outputs();
        il_fault(&g_ctl);
        latch_fault();
        return;
    }
    esp_err_t e3 = gpio_write_safe(PIN_ARM_CLK, g_ctl.arm);
    if (e3 != ESP_OK) {
        force_safe_outputs();
        il_fault(&g_ctl);
        latch_fault();
        return;
    }
    if (g_ctl.fault) {
        latch_fault();
    }
}

/* ---- 1 ms periodic RTOS shell ---- */
static void nxt_tick_task(void *arg)
{
    (void)arg;
    uint64_t last_us = esp_timer_get_time();

    for (;;) {
        uint64_t now_us = esp_timer_get_time();
        uint64_t elapsed = now_us - last_us;
        if (elapsed < 1000ULL) {
            vTaskDelay(pdMS_TO_TICKS(1));
            continue;
        }
        last_us = now_us;
        unsigned now_ms = (unsigned)(now_us / 1000ULL);
        service_one_tick(now_ms);
    }
}

void app_main(void)
{
    memset(&g_ctl, 0, sizeof(g_ctl));
    atomic_store(&g_fault_latched, 0);

    esp_err_t err = gpio_init_all();
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "gpio_init_all failed: %d", (int)err);
        latch_fault();
        return;
    }

    err = boot_clear_shift_registers();
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "boot_clear_shift_registers failed: %d", (int)err);
        latch_fault();
        return;
    }

    /* No auto-start: interlock starts in ST_LOCKED with all outputs low. */
    force_safe_outputs();

    BaseType_t ok = xTaskCreate(nxt_tick_task, "nxt_tick", 4096, NULL, 5, NULL);
    if (ok != pdPASS) {
        ESP_LOGE(TAG, "xTaskCreate failed");
        latch_fault();
        return;
    }
    ESP_LOGI(TAG, "NXT-R10 control firmware started (SHOW_REQ=GPIO9 output low)");
}
