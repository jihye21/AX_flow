import json
import os


def determine_required_approvers(run_dir):
    required = ["purchase_lead"]
    summary_path = os.path.join(run_dir, "summary.json")
    if not os.path.isfile(summary_path):
        return required

    with open(summary_path, "r", encoding="utf-8") as fh:
        summary = json.load(fh)

    if int(summary.get("shortfall_count", 0) or 0) > 0:
        return ["group_ceo"]

    for item in summary.get("shortfalls_sample", []):
        try:
            metric = str(item[1]).upper()
            value = int(item[2])
        except (IndexError, TypeError, ValueError):
            continue
        if "COVENANT" in metric and value < 3000000000:
            return ["group_ceo"]

    return required
