"""LED zone load model: two equal parallel feeds, common at the far end.

Topology (per zone):
  - 24 LEDs, each returned through its own constant-current sink channel.
  - Supply reaches the zone over TWO equal parallel feed legs; each leg has
    one contact plus its own lead resistance, and both legs join at the far
    end.  A balanced zone therefore splits its load equally over both legs.
  - A single-feed fault leaves one leg carrying all 24 channels.
  - The sink return path carries one channel current.
  - Each of the 3 zones has independent keys, tau = R*C = 10k * 10nF.

Resistance model per leg:
    R_leg = length_m * ohms_m + contact_ohm      (one contact plus the lead)

Current accounting:
    zone_ma  = 24 * ma
    total_ma = 3 * zone_ma

Drops (mV, i.e. mA * ohm numerically):
    drop_mv             = (zone_ma / 2) * R_leg + 1 * ma * R_leg
                        = 13 * ma * R_leg
      balanced supply feed carries 12 channels, sink return carries 1.
    single_feed_drop_mv = zone_ma * R_leg + 1 * ma * R_leg
                        = 25 * ma * R_leg
      one feed faulted so the remaining leg carries all 24 channels, plus
      the single-channel sink return.

key_tau_us = R_key * C_key * 1e6 = 100 us (zone-independent).

Pure stdlib; estimate() is a pure function.
"""

CHANNELS_PER_ZONE = 24
CHANNELS_PER_FEED = 12
ZONES = 3
RETURN_CHANNELS = 1

KEY_R_OHM = 10_000.0
KEY_C_FARAD = 10e-9

_KEYS = ("zone_ma", "total_ma", "drop_mv", "single_feed_drop_mv", "key_tau_us")


def _check(name, value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("%s must be a real number" % name)
    v = float(value)
    if v != v or v in (float("inf"), float("-inf")) or v < 0.0:
        raise ValueError("%s must be a finite nonnegative number" % name)
    return v


def estimate(ma, length_m, ohms_m, contact_ohm):
    """Estimate per-zone load, supply drops and key tau.

    Parameters
    ----------
    ma : float
        Constant current per LED channel, in milliamps (>= 0).
    length_m : float
        Length of each feed lead, in metres (>= 0).
    ohms_m : float
        Feed conductor resistance, in ohms per metre (>= 0).
    contact_ohm : float
        Contact resistance, in ohms, one contact per feed leg (>= 0).

    Returns
    -------
    dict
        zone_ma, total_ma, drop_mv, single_feed_drop_mv, key_tau_us.
    """
    ma = _check("ma", ma)
    length_m = _check("length_m", length_m)
    ohms_m = _check("ohms_m", ohms_m)
    contact_ohm = _check("contact_ohm", contact_ohm)

    # One contact plus the lead, per feed leg.
    r_leg = length_m * ohms_m + contact_ohm

    zone_ma = ma * CHANNELS_PER_ZONE
    total_ma = zone_ma * ZONES

    # Balanced: each of the two parallel feeds carries half the zone load,
    # the sink return carries one channel.
    drop_mv = (ma * CHANNELS_PER_FEED + ma * RETURN_CHANNELS) * r_leg

    # Single-feed fault: the surviving feed carries all 24 channels.
    single_feed_drop_mv = (
        ma * CHANNELS_PER_ZONE + ma * RETURN_CHANNELS
    ) * r_leg

    key_tau_us = KEY_R_OHM * KEY_C_FARAD * 1e6

    return {
        "zone_ma": zone_ma,
        "total_ma": total_ma,
        "drop_mv": drop_mv,
        "single_feed_drop_mv": single_feed_drop_mv,
        "key_tau_us": key_tau_us,
    }


def main():
    """Worked cases: 0.3 m and 0.6 m leads, 2.65 mA/channel."""
    cases = (
        ("0.3m", 2.65, 0.3, 0.22, 0.05),
        ("0.6m", 2.65, 0.6, 0.22, 0.05),
    )
    for name, ma, length_m, ohms_m, contact_ohm in cases:
        r = estimate(ma, length_m, ohms_m, contact_ohm)
        print(
            "%s: zone_ma=%.2f total_ma=%.2f drop_mv=%.4f "
            "single_feed_drop_mv=%.4f key_tau_us=%.3f"
            % (
                name,
                r["zone_ma"],
                r["total_ma"],
                r["drop_mv"],
                r["single_feed_drop_mv"],
                r["key_tau_us"],
            )
        )


if __name__ == "__main__":
    main()
