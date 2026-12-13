SEVERITIES = ("info", "warning", "error", "blocking")


def make_issue(severity, message, code=None):
    if severity not in SEVERITIES:
        raise ValueError(f"severity غير معروف: {severity}")
    return {"severity": severity, "code": code, "message": message}


def count_severities(issues):
    counts = {s: 0 for s in SEVERITIES}
    for issue in issues:
        counts[issue["severity"]] += 1
    return counts
