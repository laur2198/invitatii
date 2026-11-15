"""Servicii: planul de mese (sumarul ocupării)."""

# ---------------------------------------------------------------------------
# Seating helpers
# ---------------------------------------------------------------------------

def _compute_seating_summary(plan_data):
    plan_data = plan_data or {}
    tables = plan_data.get("tables") or []
    unassigned = plan_data.get("unassigned") or []
    total_capacity = sum(max(0, int(table.get("capacity") or 0)) for table in tables)
    assigned = sum(
        max(0, int(guest.get("count") or 0))
        for table in tables
        for guest in table.get("guests", [])
    )
    total_confirmed = assigned + sum(max(0, int(guest.get("count") or 0)) for guest in unassigned)
    effective_capacity = max(total_capacity, total_confirmed)
    free = max(effective_capacity - assigned, 0)
    return {
        "tables": len(tables),
        "total_capacity": effective_capacity,
        "occupied": assigned,
        "free": free,
        "confirmed": total_confirmed,
    }
