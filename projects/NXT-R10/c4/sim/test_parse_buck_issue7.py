import re
import sys
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec

entry=sys.argv[1]
spec=spec_from_file_location("parse_buck_issue7",entry)
mod=module_from_spec(spec)
spec.loader.exec_module(mod)
path=Path("projects/NXT-R10/c4/evidence/vendor-buck/c4-exact-cold.log")
sample=path.read_text()
actual=mod.parse_switching_log(sample)
assert actual=={"startup_peak":4.205951,"v_min":4.194472,"v_max":5.136125,"v_final":4.984747,
                "i_max":1.449632,"load_peak":0.8008732},actual
checks=[sample.replace("v_final","missing_final"), re.sub(r"(?m)^v_final\s*=\s*\S+", "v_final = NaN",sample),
        sample+"\nv_min = 4.5\n",sample+"\nError: simulation failed\n",
        "\n".join(line for line in sample.splitlines() if "Measurements for Transient Analysis" not in line)]
assert all(x!=sample for x in checks)
for bad in checks:
    try:
        mod.parse_switching_log(bad)
    except ValueError:
        continue
    raise AssertionError("Invalid, incomplete, duplicate or interrupted result accepted")
print("DeepSeek Buck parser verified on actual cold start and five negative inputs")
