"""Pick the baseline's overlap threshold on the development quotes only."""

from tenderreview.cases import case_names, load_inputs, load_truth
from tenderreview.review import review_baseline
from tenderreview.verdicts import DEFECTS

for step in range(1, 13):
    threshold = step / 20
    found = alarms = planted = 0
    for name in case_names("dev"):
        defects = load_truth(name)["defects"]
        verdicts, _ = review_baseline(*load_inputs(name), threshold=threshold)
        flagged = {c for c, v in verdicts.items() if v["status"] in DEFECTS}
        planted += len(defects)
        found += len(flagged & defects.keys())
        alarms += len(flagged - defects.keys())
    f1 = 2 * found / (planted + found + alarms)
    print(f"{threshold:.2f}  found {found}/{planted}  false alarms {alarms}  F1 {f1:.3f}")
