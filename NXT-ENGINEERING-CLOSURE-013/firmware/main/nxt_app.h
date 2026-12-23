#ifndef NXT_APP_H
#define NXT_APP_H
/* Application-facing interface for the NXT-R10 control board.
 * All authorisation inputs default to 0 (deny). Only an audited
 * application may raise them. No default-pass path exists. */
#include <stdint.h>
#include <stdbool.h>

#ifdef __cplusplus
extern "C" {
#endif

/* One-shot permit: consumed by the interlock on the tick that accepts it.
 * Default 0. Must be raised by an audited application only. */
bool nxt_app_take_permit(void);

/* One-shot safe-reset event: consumed by the interlock fault-recovery path.
 * Default 0. */
bool nxt_app_take_safe_reset(void);

/* Display request level (SHOW_REQ). Default 0. */
bool nxt_app_show_request(void);

/* True when the application has withdrawn the display request. */
bool nxt_app_show_withdrawn(void);

/* Real frame-ready indication from the application (HV_READY_LOCAL).
 * Default 0. Never synthesised by the firmware. */
bool nxt_app_frame_ready(void);

/* Audited application hook: may raise the one-shot permit / safe reset.
 * Implemented by the application layer; the firmware never fabricates it. */
void nxt_app_poll(void);

#ifdef __cplusplus
}
#endif
#endif
