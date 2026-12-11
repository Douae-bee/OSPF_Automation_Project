import pandas as pd


def complete_cycles(data, routers):
    """Keep only cycles with exactly one valid result per expected router."""
    data = data.copy()
    data["Timestamp"] = pd.to_datetime(data["Timestamp"], errors="coerce")
    valid = []
    for timestamp, group in data.groupby("Timestamp"):
        if len(group) == len(routers) and set(group["Router"]) == set(routers) and group["Status"].isin(["PASS", "FAIL", "ERROR"]).all():
            valid.append(group)
    if not valid:
        return data.iloc[:0]
    return pd.concat(valid).sort_values("Timestamp", kind="stable")


def history(data):
    counts = data.groupby(["Timestamp", "Status"]).size().unstack(fill_value=0)
    counts = counts.reindex(columns=["PASS", "FAIL", "ERROR"], fill_value=0)
    counts["Score"] = 100 * counts["PASS"] / counts.sum(axis=1)
    return counts
