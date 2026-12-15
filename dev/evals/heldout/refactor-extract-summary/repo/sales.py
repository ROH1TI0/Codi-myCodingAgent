def report(rows):
    """rows: list of (region, amount). Returns a printable summary."""
    count = 0
    total = 0.0
    for _, amount in rows:
        count += 1
        total += amount
    average = total / count if count else 0.0
    lines = [f"Sales: {count}", f"Total: {total:.2f}", f"Average: {average:.2f}"]
    regions = sorted({region for region, _ in rows})
    if regions:
        lines.append("Regions: " + ", ".join(regions))
    return "\n".join(lines)
