"""Rule-based PA checker. Pure Python, no external calls, synthetic data only."""

OK_OUTCOMES = {"failed", "intolerant", "contraindicated"}


def evaluate(case: dict, criteria_db: dict) -> dict:
    crit = criteria_db.get(case["drug"].lower())
    if not crit:
        return {"case": case, "crit": None, "checks": [], "missing_docs": [],
                "status": "NO CRITERIA", "action": "No criteria on file. Route to pharmacist."}
    checks, missing = [], []

    def add(name, status, detail):
        checks.append({"name": name, "status": status, "detail": detail})

    # Age
    ok = case["age"] >= crit["min_age"]
    add("Age", "MET" if ok else "NOT MET", f"{case['age']} yrs (min {crit['min_age']})")

    # Diagnosis
    ok = any(case["dx"].upper().startswith(p) for p in crit["dx_prefixes"])
    add("Diagnosis", "MET" if ok else "NOT MET",
        f"{case['dx']} vs. {crit['indication']} ({', '.join(crit['dx_prefixes'])}*)")

    # Specialty
    if crit["specialties"]:
        ok = case["specialty"].lower() in crit["specialties"]
        add("Prescriber specialty", "MET" if ok else "NOT MET",
            f"{case['specialty']} (required: {', '.join(crit['specialties'])})")

    # Step therapy
    for step in crit["step_therapy"]:
        tried = [t for t in case["prior_therapies"] if t["drug"].lower() in step["drugs"]]
        good = [t for t in tried if t["days"] >= step["min_days"] and t["outcome"] in OK_OUTCOMES]
        if good:
            t = good[0]
            add(step["label"], "MET", f"{t['drug']} x {t['days']}d, {t['outcome']}")
        elif tried:
            t = tried[0]
            add(step["label"], "NOT MET", f"{t['drug']} x {t['days']}d ({t['outcome']}); need {step['min_days']}+ days")
        else:
            add(step["label"], "NOT MET", f"No trial of {'/'.join(step['drugs'])} documented")

    # Lab threshold
    lab = crit.get("lab")
    if lab:
        val = case["labs"].get(lab["field"])
        if val is None:
            add(lab["label"], "MISSING", "No value on request")
        else:
            ok = val >= lab["min"]
            add(lab["label"], "MET" if ok else "NOT MET", f"{val} {lab['unit']} (need >= {lab['min']})")

    # Exclusions
    clash = [m for m in case["concurrent_meds"] if m.lower() in crit["exclusions"]]
    add("No excluded concurrent drug", "NOT MET" if clash else "MET",
        f"Concurrent: {', '.join(clash)}" if clash else "None found")

    # Documents
    for key, label in crit["required_docs"].items():
        if key not in case["documents"]:
            missing.append(label)

    unmet = [c for c in checks if c["status"] == "NOT MET"]
    gaps = missing or any(c["status"] == "MISSING" for c in checks)
    if unmet:
        status = "CRITERIA NOT MET"
        action = "Route to pharmacist review. Likely denial unless prescriber supplies new information."
    elif gaps:
        status = "PEND - MISSING DOCUMENTATION"
        action = "Send fax/portal request to prescriber for the items below. Clock paused."
    else:
        status = "READY FOR CLINICAL REVIEW"
        action = "All criteria appear met. Route to pharmacist for final determination."
    return {"case": case, "crit": crit, "checks": checks, "missing_docs": missing,
            "status": status, "action": action}


def render_markdown(r: dict) -> str:
    c, crit = r["case"], r["crit"]
    if not crit:
        return f"# PA {c['case_id']}\n{r['action']}"
    icon = {"MET": "✅", "NOT MET": "❌", "MISSING": "⚠️"}
    lines = [
        f"# PA Summary: {c['case_id']}",
        f"**Member:** {c['member']} (age {c['age']})  |  **Drug:** {crit['display']}  |  **Dx:** {c['dx']}  |  **Prescriber:** {c['specialty']}",
        "", f"## Status: {r['status']}", f"**Next step:** {r['action']}", "",
        "## Criteria check", "| | Criterion | Finding |", "|---|---|---|",
    ]
    lines += [f"| {icon[k['status']]} | {k['name']} | {k['detail']} |" for k in r["checks"]]
    lines += ["", "## Missing documents"]
    lines += [f"- {d}" for d in r["missing_docs"]] or ["- None"]
    lines += ["", f"*{crit['source_note']} Synthetic demo data; decision support only, not a coverage determination.*"]
    return "\n".join(lines)
