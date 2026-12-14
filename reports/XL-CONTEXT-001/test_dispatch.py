from runtime_tasks import *
from engine import get
s=development()
verify=json.loads(get(PREFIX+"focused-test")["spec"])["verify"]
assert verify==s["verify"]
data=Path(__file__).with_name("test_feedback.py").read_text()
job=task("verified-test","runtime",s["paths"],s["owned"],"set -eu\ncat >test_feedback.py <<'PYEND'\n"+data+"PYEND\npython3 -B -m unittest -v test_feedback",verify,deps=["runtime"])
print(dispatch("independent-regression",ROOT,git(["rev-parse","HEAD"],repo=ROOT).decode().strip(),[job]))
