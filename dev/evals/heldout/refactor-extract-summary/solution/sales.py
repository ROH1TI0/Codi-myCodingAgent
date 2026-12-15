def summarize(rows):
    """Count, total and average of the amounts in rows of (region, amount)."""
    count = len(rows)
    total = float(sum(amount for _, amount in rows))
    return {"count": count, "total": total, "average": total / count if count else 0.0}


def report(rows):
    """rows: list of (region, amount). Returns a printable summary."""
    summary = summarize(rows)
    lines = [
        f"Sales: {summary['count']}",
        f"Total: {summary['total']:.2f}",
        f"Average: {summary['average']:.2f}",
    ]
    regions = sorted({region for region, _ in rows})
    if regions:
        lines.append("Regions: " + ", ".join(regions))
    return "\n".join(lines)
