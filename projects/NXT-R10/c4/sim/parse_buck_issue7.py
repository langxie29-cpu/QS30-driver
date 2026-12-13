"""Validate measurements in an ngspice switching transcript."""

def parse_switching_log(text: str) -> dict[str, float]:
    import math

    REQUIRED = ("startup_peak", "v_min", "v_max", "v_final", "i_max", "load_peak")
    MARKER = "Measurements for Transient Analysis"

    if not isinstance(text, str):
        raise ValueError("log text must be str")

    lines = text.splitlines()
    if not any(MARKER in line for line in lines):
        raise ValueError("missing 'Measurements for Transient Analysis' marker: not a transient measurement log")

    values: dict[str, float] = {}

    for lineno, line in enumerate(lines, 1):
        stripped = line.lstrip()
        if stripped.startswith("Error:"):
            raise ValueError("log contains explicit error line %d: %r" % (lineno, line.strip()))

        if "=" not in line:
            continue

        name, _, rest = line.partition("=")
        key = name.strip()
        if key not in REQUIRED:
            continue

        tokens = rest.split()
        if not tokens:
            raise ValueError("malformed measurement (no numeric token after '=') at line %d: %r" % (lineno, line.strip()))

        token = tokens[0]
        try:
            value = float(token)
        except ValueError:
            raise ValueError("malformed numeric token %r for %s at line %d" % (token, key, lineno)) from None

        if math.isnan(value) or math.isinf(value):
            raise ValueError("non-finite value %r for %s at line %d" % (token, key, lineno))

        if key in values:
            raise ValueError("duplicate assignment for %s at line %d" % (key, lineno))

        values[key] = value

    missing = [k for k in REQUIRED if k not in values]
    if missing:
        raise ValueError("missing required measurement(s): %s" % ", ".join(missing))

    return {k: values[k] for k in REQUIRED}
