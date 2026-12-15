"""R3 corrected roll-up. Three strips, one labor charge per complete harness set."""
from decimal import Decimal, InvalidOperation, ROUND_CEILING

__all__ = ["cost"]

# Fixed build quantities for this harness.
WIRE_COUNT = 3            # 30-wide strips
HEADER_COUNT = 3          # headers
MATE_COUNT = 3            # IDC mates
RETAINER_COUNT = 3        # retention sets
TERM_COUNT = 162          # remote terminations
CARRIER_COUNT = 81        # remote carriers
ASSEMBLY_COUNT = 1        # complete 3-branch set

ZERO = Decimal(0)
ONE = Decimal(1)


def _dec(value, name):
    """Coerce ``value`` to a finite, non-negative ``Decimal``."""
    if isinstance(value, bool):
        raise TypeError("%s must be a number, not bool" % name)
    if isinstance(value, float):
        # Go through str() so binary float artifacts do not leak in.
        value = str(value)
    try:
        d = value if isinstance(value, Decimal) else Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        raise TypeError("%s must be decimal-compatible" % name)
    if not d.is_finite():
        raise ValueError("%s must be finite" % name)
    if d < ZERO:
        raise ValueError("%s must not be negative" % name)
    return d


def _pack(value):
    """Validate the pack size: positive whole number of metres."""
    if isinstance(value, bool):
        raise TypeError("pack must be a positive integer")
    d = _dec(value, "pack")
    if d != d.to_integral_value():
        raise ValueError("pack must be a whole number of metres")
    n = int(d)
    if n <= 0:
        raise ValueError("pack must be positive")
    return n


def cost(length, rate, header, mate, retainer, end, labor, carrier, pack):
    """Return ``(installed_total, first_cash_total)`` as Decimals.

    Parameters are all decimal-compatible (str / int / Decimal / float)
    and non-negative; ``pack`` is a positive integer number of metres.
    """
    length = _dec(length, "length")
    rate = _dec(rate, "rate")
    header = _dec(header, "header")
    mate = _dec(mate, "mate")
    retainer = _dec(retainer, "retainer")
    end = _dec(end, "end")
    labor = _dec(labor, "labor")
    carrier = _dec(carrier, "carrier")
    pack_n = _pack(pack)

    pack_d = Decimal(pack_n)

    metres_exact = length * Decimal(WIRE_COUNT)
    ribbon_installed = metres_exact * rate

    # First cash: ribbon is bought in whole pack multiples.
    packs_needed = (metres_exact / pack_d).to_integral_value(rounding=ROUND_CEILING)
    if packs_needed < ONE:
        packs_needed = ZERO
    metres_bought = packs_needed * pack_d
    ribbon_first = metres_bought * rate

    parts = (
        header * Decimal(HEADER_COUNT)
        + mate * Decimal(MATE_COUNT)
        + retainer * Decimal(RETAINER_COUNT)
        + end * Decimal(TERM_COUNT)
        + carrier * Decimal(CARRIER_COUNT)
        + labor * Decimal(ASSEMBLY_COUNT)
    )

    installed = ribbon_installed + parts
    first_cash = ribbon_first + parts
    return (installed, first_cash)
