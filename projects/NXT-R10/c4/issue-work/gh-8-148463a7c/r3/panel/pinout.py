"""Pinout mapping for the NXT-R10 panel zones.

assign(i) returns a dict mapping each integer pin 1..30 to a list of
(ref, device_pin) tuples, for zone index i in 0..2.
"""


def assign(i):
    """Return the pinout for zone index *i*.

    Pins 1..23  -> D(23*i+pin) cathode (device pin 1)
    Pin  24     -> D(70+i) cathode (device pin 1)
    Pins 25, 26 -> anodes (device pin 2) of all 24 of those D devices
    Pin  27     -> S(3*i+1..3*i+3) device pin 2
    Pins 28..30 -> S(3*i+1..3*i+3) device pin 1, respectively
    """
    if isinstance(i, bool) or not isinstance(i, int) or i not in (0, 1, 2):
        raise ValueError("zone index must be an integer in 0..2, got %r" % (i,))

    mapping = {}

    # Pins 1..23: LEDs D(23*i+pin), cathode on device pin 1.
    for pin in range(1, 24):
        mapping[pin] = [("D%d" % (23 * i + pin), 1)]

    # Pin 24: LED D(70+i), cathode on device pin 1.
    mapping[24] = [("D%d" % (70 + i), 1)]

    # Anodes of all 24 LEDs of this zone, shared by pins 25 and 26.
    leds = ["D%d" % (23 * i + pin) for pin in range(1, 24)] + ["D%d" % (70 + i)]
    anodes = [(ref, 2) for ref in leds]
    mapping[25] = list(anodes)
    mapping[26] = list(anodes)

    # Pins 27..30: switches S(3*i+1..3*i+3).
    switches = ["S%d" % (3 * i + k) for k in (1, 2, 3)]
    mapping[27] = [(ref, 2) for ref in switches]
    mapping[28] = [(switches[0], 1)]
    mapping[29] = [(switches[1], 1)]
    mapping[30] = [(switches[2], 1)]

    return mapping
