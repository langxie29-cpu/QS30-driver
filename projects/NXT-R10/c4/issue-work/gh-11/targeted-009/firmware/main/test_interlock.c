#include <stdio.h>
#include <string.h>
#include "interlock.h"

static int fails = 0;
#define CHECK(c, msg) do { if (!(c)) { printf("FAIL %s (line %d)\n", msg, __LINE__); fails++; } } while (0)

static void step(Control *s, unsigned t, int btn, int permit, int ready, int req, int rst, int io)
{
    tick(s, t, btn, permit, ready, req, rst, io);
}

int main(void)
{
    Control s;
    memset(&s, 0, sizeof s);

    /* t=0 release */
    step(&s, 0, 0, 0, 0, 0, 0, 1);
    CHECK(s.run == 0 && s.arm == 0 && s.fault == 0, "t0 locked");

    /* t=1..30 pressed, early request held 0..60 must be rejected */
    for (unsigned t = 1; t <= 30; t++) {
        int permit = (t == 30) ? 1 : 0;
        step(&s, t, 1, permit, 0, 1, 0, 1);
        if (t < 30) CHECK(s.run == 0, "no run before permit");
        if (t < 30) CHECK(s.show == 0, "early request rejected");
    }
    CHECK(s.run == 1, "run at t=30");
    CHECK(s.arm == 0, "arm not yet at t=30");

    /* t=31..34 run, arm still low */
    for (unsigned t = 31; t <= 34; t++) {
        step(&s, t, 1, 0, 0, 1, 0, 1);
        CHECK(s.run == 1 && s.arm == 0, "run hold, arm low");
        CHECK(s.show == 0, "early request still rejected");
    }
    /* t=35 ARM high */
    step(&s, 35, 1, 0, 0, 1, 0, 1);
    CHECK(s.arm == 1, "arm high at t=35");
    CHECK(s.run == 1, "run still high");
    /* t=36 arm still high */
    step(&s, 36, 1, 0, 0, 1, 0, 1);
    CHECK(s.arm == 1, "arm high at t=36");
    /* t=37 arm falls */
    step(&s, 37, 1, 0, 0, 1, 0, 1);
    CHECK(s.arm == 0, "arm low at t=37");
    CHECK(s.run == 1, "run high at t=37");

    /* t=38..44 ready low, early request still rejected */
    for (unsigned t = 38; t <= 44; t++) {
        step(&s, t, 1, 0, 0, 1, 0, 1);
        CHECK(s.run == 1 && s.fault == 0, "waiting ready");
        CHECK(s.show == 0, "early request rejected while waiting");
    }
    /* t=45..60 READY high, early request held must be rejected */
    for (unsigned t = 45; t <= 60; t++) {
        step(&s, t, 1, 0, 1, 1, 0, 1);
        CHECK(s.fault == 0, "no fault during ready");
        CHECK(s.show == 0, "early request rejected during ready");
    }
    CHECK(s.run == 1, "run stable");
    /* t=61 request low */
    step(&s, 61, 1, 0, 1, 0, 0, 1);
    CHECK(s.show == 0, "show low after request low");
    /* t=62 new request 0->1 accepted */
    step(&s, 62, 1, 0, 1, 1, 0, 1);
    CHECK(s.show == 1, "show high on new request");
    /* t=63 READY drops -> fault */
    step(&s, 63, 1, 0, 0, 1, 0, 1);
    CHECK(s.fault == 1, "fault on ready loss");
    CHECK(s.run == 0 && s.arm == 0 && s.show == 0, "outputs low on fault");

    /* reset: release, press 20ms, safe_reset_event, ready low, io ok */
    step(&s, 64, 0, 0, 0, 0, 0, 1);
    CHECK(s.fault == 1, "still fault after release");
    for (unsigned t = 65; t <= 84; t++) {
        int rst = (t == 84) ? 1 : 0;
        step(&s, t, 1, 0, 0, 0, rst, 1);
    }
    CHECK(s.fault == 1, "19ms reject");
    step(&s, 85, 1, 0, 0, 0, 1, 1);
    CHECK(s.fault == 0, "fault cleared after reset sequence");
    CHECK(s.run == 0 && s.arm == 0 && s.show == 0, "no auto restart");
    /* must not restart without new press+permit */
    step(&s, 86, 1, 0, 0, 0, 0, 1);
    CHECK(s.run == 0, "no restart without permit");

    /* --- timeout test --- */
    {
        Control t2; memset(&t2, 0, sizeof t2);
        step(&t2, 0, 0, 0, 0, 0, 0, 1);
        for (unsigned t = 1; t <= 30; t++)
            step(&t2, t, 1, (t == 30), 0, 0, 0, 1);
        CHECK(t2.run == 1, "timeout: run");
        for (unsigned t = 31; t <= 40; t++)
            step(&t2, t, 1, 0, 0, 0, 0, 1);
        CHECK(t2.arm == 1 || t2.state == ST_ARM_WAIT || t2.state == ST_READY_WAIT, "timeout: arm issued");
        /* keep ready low past 180ms */
        for (unsigned t = 41; t <= 260; t++)
            step(&t2, t, 1, 0, 0, 0, 0, 1);
        CHECK(t2.fault == 1, "timeout fault");
        CHECK(t2.run == 0 && t2.arm == 0, "timeout outputs low");
    }

    /* --- stuck high ready test --- */
    {
        Control t3; memset(&t3, 0, sizeof t3);
        step(&t3, 0, 0, 0, 0, 0, 0, 1);
        step(&t3, 1, 1, 0, 1, 0, 0, 1); /* ready high before arm */
        CHECK(t3.fault == 1, "stuck high ready fault");
        CHECK(t3.run == 0 && t3.arm == 0, "stuck high outputs low");
    }

    /* --- io fault test --- */
    {
        Control t4; memset(&t4, 0, sizeof t4);
        step(&t4, 0, 0, 0, 0, 0, 0, 1);
        step(&t4, 1, 0, 0, 0, 0, 0, 0);
        CHECK(t4.fault == 1, "io fault");
    }

    /* --- tick gap > 20ms test --- */
    {
        Control t5; memset(&t5, 0, sizeof t5);
        step(&t5, 0, 0, 0, 0, 0, 0, 1);
        step(&t5, 25, 0, 0, 0, 0, 0, 1);
        CHECK(t5.fault == 1, "tick gap fault");
    }

    if (fails == 0) printf("ALL TESTS PASSED\n");
    else printf("%d FAILURES\n", fails);
    return fails ? 1 : 0;
}
