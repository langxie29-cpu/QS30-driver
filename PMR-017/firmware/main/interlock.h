#ifndef NXT_INTERLOCK_H
#define NXT_INTERLOCK_H
/* Single C99 interlock state machine. Control must be zero-initialised. */
#include <stdint.h>

typedef struct {
    int run, arm, show, fault;
    int state;
    int seen_release;
    int press_ms;          /* ms of continuous press, -1 = not pressing */
    int arm_issued;
    unsigned arm_t0;
    int arm_high;
    unsigned arm_high_t0;
    int ready_ok;
    unsigned ready_t0;
    int request_latched;   /* request 0->1 accepted after stable */
    int stable;
    unsigned last_ms;
    int have_last;
    int reset_press_ms;
    int reset_seen_release;
} Control;

enum {
    ST_LOCKED = 0,
    ST_PRESSED,
    ST_RUN,
    ST_ARM_WAIT,
    ST_READY_WAIT,
    ST_STABLE,
    ST_FAULT
};

#define IL_TICK_MAX_MS      20u
#define IL_PRESS_MIN_MS     20u
#define IL_ARM_DELAY_MS     5u
#define IL_ARM_WIDTH_MS     2u
#define IL_READY_MIN_MS     10u
#define IL_READY_TIMEOUT_MS 180u
#define IL_RESET_PRESS_MS   20u

static inline void il_fault(Control *s)
{
    s->state = ST_FAULT;
    s->run = 0; s->arm = 0; s->show = 0; s->fault = 1;
    s->arm_issued = 0; s->arm_high = 0;
    s->ready_ok = 0; s->stable = 0;
    s->request_latched = 0;
    s->press_ms = -1;
    s->reset_press_ms = -1;
    s->reset_seen_release = 0;
}

static inline void tick(Control *s, unsigned now_ms, int button_pressed,
                        int permit_event, int ready, int request,
                        int safe_reset_event, int io_ok)
{
    unsigned dt;

    /* io fault latches immediately */
    if (!io_ok) { il_fault(s); s->last_ms = now_ms; s->have_last = 1; return; }

    if (!s->have_last) { s->last_ms = now_ms; s->have_last = 1; dt = 0; }
    else {
        if (now_ms < s->last_ms) { il_fault(s); s->last_ms = now_ms; return; }
        dt = now_ms - s->last_ms;
        s->last_ms = now_ms;
        if (dt > IL_TICK_MAX_MS) { il_fault(s); return; }
    }

    /* fault state: only reset path */
    if (s->state == ST_FAULT) {
        s->run = 0; s->arm = 0; s->show = 0; s->fault = 1;
        if (!button_pressed) {
            s->reset_seen_release = 1;
            s->reset_press_ms = -1;
        } else if (s->reset_seen_release) {
            if (s->reset_press_ms < 0) s->reset_press_ms = 0;
            else s->reset_press_ms += (int)dt;
            if (s->reset_press_ms >= (int)IL_RESET_PRESS_MS &&
                safe_reset_event && !ready) {
                /* back to locked, no auto restart */
                s->state = ST_LOCKED;
                s->fault = 0; s->run = 0; s->arm = 0; s->show = 0;
                s->seen_release = 0;
                s->press_ms = -1;
                s->arm_issued = 0; s->arm_high = 0;
                s->ready_ok = 0; s->stable = 0;
                s->request_latched = 0;
                s->reset_press_ms = -1;
                s->reset_seen_release = 0;
            }
        }
        return;
    }

    /* READY high before ARM issued is a fault */
    if (ready && !s->arm_issued) { il_fault(s); return; }

    switch (s->state) {
    case ST_LOCKED:
        s->run = 0; s->arm = 0; s->show = 0; s->fault = 0;
        if (!button_pressed) {
            s->seen_release = 1;
            s->press_ms = -1;
        } else if (s->seen_release) {
            if (s->press_ms < 0) s->press_ms = 0;
            else s->press_ms += (int)dt;
            if (s->press_ms >= (int)IL_PRESS_MIN_MS && permit_event) {
                s->state = ST_RUN;
                s->run = 1;
                s->arm = 0;
                s->arm_issued = 0;
                s->arm_high = 0;
                s->arm_t0 = now_ms;
                s->ready_ok = 0;
                s->stable = 0;
                s->request_latched = 0;
            }
        }
        break;

    case ST_RUN:
        s->run = 1; s->arm = 0; s->show = 0;
        if (!s->arm_issued) {
            if (now_ms - s->arm_t0 >= IL_ARM_DELAY_MS) {
                s->arm = 1;
                s->arm_high = 1;
                s->arm_high_t0 = now_ms;
                s->arm_issued = 1;
                s->state = ST_ARM_WAIT;
            }
        }
        break;

    case ST_ARM_WAIT:
        s->run = 1;
        if (s->arm_high) {
            /* Late service can only shut down now, never bound the past high time. */
            if (now_ms - s->arm_high_t0 > IL_ARM_WIDTH_MS) { il_fault(s); return; }
            if (now_ms - s->arm_high_t0 >= IL_ARM_WIDTH_MS) {
                s->arm = 0;
                s->arm_high = 0;
                s->state = ST_READY_WAIT;
                s->ready_ok = 0;
                s->arm_t0 = now_ms; /* reuse as wait start */
            }
        }
        break;

    case ST_READY_WAIT:
        s->run = 1; s->arm = 0;
        if (ready) {
            if (!s->ready_ok) { s->ready_ok = 1; s->ready_t0 = now_ms; }
            else if (now_ms - s->ready_t0 >= IL_READY_MIN_MS) {
                s->state = ST_STABLE;
                s->stable = 1;
                s->request_latched = !!request;
                s->show = 0;
            }
        } else {
            s->ready_ok = 0;
        }
        if (now_ms - s->arm_t0 > IL_READY_TIMEOUT_MS) { il_fault(s); return; }
        break;

    case ST_STABLE:
        s->run = 1; s->arm = 0;
        if (!ready) { il_fault(s); return; }
        if (request && !s->request_latched) {
            s->request_latched = 1;
            s->show = 1;
        }
        if (!request) {
            s->request_latched = 0;
            s->show = 0;
        }
        break;

    default:
        il_fault(s);
        break;
    }
}

#endif
