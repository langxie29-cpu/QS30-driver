"""Area/cost roll-up for the NXT-R10 GH-8 assembly."""

# Board envelope areas in mm2.
CTRL_AREA = 80 * 60      # 4800
DRV_AREA = 100 * 80      # 8000
PANEL_AREA = 100 * 70    # 7000
PWR_AREA = 130 * 100     # 13000

# Installed quantities per assembled unit.
INSTALLED_QTY = {"CTRL": 1, "DRV": 3, "PANEL": 1}
# Assembled quantities that do not depend on the PWR count.
FIXED_ASSEMBLED = {"CTRL": 1, "DRV": 5, "PANEL": 1}

# Each of the four shapes is purchased as a lot of 5 bare boards.
LOT_SIZE = 5


def areas(pwr):
    """Return installed/assembled/paid areas in integer mm2.

    pwr -- number of PWR assemblies (1, 2 or 5).
    CTRL and PANEL are assembled once, DRV five times, and every one of
    the four shapes is purchased as a lot of 5 bare boards.
    """
    if pwr not in (1, 2, 5):
        raise ValueError("pwr must be 1, 2 or 5, got %r" % (pwr,))

    installed = (
        INSTALLED_QTY["CTRL"] * CTRL_AREA
        + INSTALLED_QTY["DRV"] * DRV_AREA
        + INSTALLED_QTY["PANEL"] * PANEL_AREA
        + 1 * PWR_AREA
    )

    assembled = (
        FIXED_ASSEMBLED["CTRL"] * CTRL_AREA
        + FIXED_ASSEMBLED["DRV"] * DRV_AREA
        + FIXED_ASSEMBLED["PANEL"] * PANEL_AREA
        + pwr * PWR_AREA
    )

    paid = LOT_SIZE * (CTRL_AREA + DRV_AREA + PANEL_AREA + PWR_AREA)

    return {"installed": int(installed), "assembled": int(assembled), "paid": int(paid)}


