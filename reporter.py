import hashlib
from datetime import datetime, timezone
from urllib.parse import quote


def build_report_id(text: str, timestamp: str) -> str:
    """Create a short, unique reference ID like RF-20261227-A1B2C3."""
    digest = hashlib.sha256(f"{timestamp}:{text}".encode("utf-8")).hexdigest()[:6].upper()
    date_part = timestamp[:10].replace("-", "")
    return f"RF-{date_part}-{digest}"


def build_evidence_report(text: str, sender_email: str, analysis: dict) -> dict:
    """Generate structured, review-ready scam reports from an analysis result."""
    now = datetime.now(timezone.utc)
    timestamp = now.strftime("%Y-%m-%d %H:%M UTC")
    report_id = build_report_id(text, now.isoformat())

    score = analysis.get("score", 0)
    ml_score = analysis.get("ml_score", 0)
    rule_score = analysis.get("rule_score", 0)
    verdict = analysis.get("verdict", "Low Risk")
    red_flags = analysis.get("red_flags", [])
    links = analysis.get("links_found", [])
    domain_checks = analysis.get("domain_checks", [])

    # Format bullet lists cleanly for all report templates
    if red_flags:
        flags_lines = "\n".join(
            f"- {f['title']} (matched: \"{f['match']}\") — {f['reason']}"
            for f in red_flags
        )
    else:
        flags_lines = "- No specific rule-based flags triggered (flagged by ML text analysis)."

    links_lines = "\n".join(f"- {u}" for u in links) if links else "- None extracted"
    domain_lines = (
        "\n".join(
            f"- {d['domain']} (registered {d['created']}, {d['age_days']} days old)"
            for d in domain_checks
        )
        if domain_checks
        else "- No public RDAP age records found"
    )
    sender_display = sender_email.strip() or "Not provided"

    # 1. College Placement Cell Alert Email (+ pre-filled mailto: link)
    subject = f"[Alert] Possible Fake Internship Offer ({verdict} - {report_id})"
    placement_body = f"""Hello Placement Cell Team,

I received an internship/job offer that appears suspicious and wanted to flag it so other students stay safe.

Report ID: {report_id}
Detected Risk: {verdict} ({score}/100 — ML: {ml_score}/100, Security Rules: {rule_score}/100)
Sender Email: {sender_display}
Timestamp: {timestamp}

Suspicious Links:
{links_lines}

Signals Detected:
{flags_lines}

Live Domain Registry Checks (RDAP):
{domain_lines}

Original Message Excerpt:
\"\"\"
{text.strip()[:800]}
\"\"\"

Could you please verify whether this recruiter is affiliated with our campus and warn classmates if not?

(Drafted with RedFlag.hr — please review details before sending.)"""

    mailto_url = f"mailto:?subject={quote(subject)}&body={quote(placement_body)}"

    # 2. Cybercrime Portal Complaint Summary (cybercrime.gov.in / 1930)
    cybercrime_summary = f"""CYBERCRIME COMPLAINT SUMMARY — {report_id}
Portal (India): https://cybercrime.gov.in  |  Financial Fraud Helpline: 1930
Date/Time: {timestamp}
Category: Suspected Job / Internship Recruitment Fraud
Risk Score: {score}/100 ({verdict}) [ML Score: {ml_score}/100 | Rule Score: {rule_score}/100]
Suspected Sender: {sender_display}

Suspected URLs / Portals:
{links_lines}

Detected Fraud Indicators:
{flags_lines}

Domain Age Evidence (RDAP):
{domain_lines}

Message Evidence:
{text.strip()}

Note: Attach screenshots, payment receipts (if any money was sent), and phone numbers/UPI IDs before submitting."""

    # 3. Domain / Hosting Abuse Report (only when links or young/lookalike domains exist)
    abuse_report = None
    suspicious_domains = [
        f["match"] for f in red_flags
        if any(k in f["title"].lower() for k in ("domain", "website", "ip address", "lookalike"))
    ]
    if links or suspicious_domains:
        targets = "\n".join(f"- {t}" for t in dict.fromkeys(suspicious_domains + links))
        abuse_report = f"""Subject: Abuse Report — Suspected Recruitment Phishing ({report_id})

Hello Abuse / Trust & Safety Team,

I would like to report suspected fake internship/recruitment phishing activity involving the following domain(s) or URL(s):
{targets}

Automated Triage Summary (RedFlag.hr):
- Risk Level: {verdict} ({score}/100)
- Observed Sender: {sender_display}
- Timestamp: {timestamp}

Domain Age (RDAP):
{domain_lines}

Indicators Observed:
{flags_lines}

Please investigate and review these domain(s) under your Acceptable Use Policy.

(Prepared for manual review before submission.)"""

    # Full combined downloadable dossier (.txt)
    parts = [
        f"REDFLAG.HR — EVIDENCE DOSSIER ({report_id})",
        "=" * 55,
        f"Generated: {timestamp}",
        f"Verdict: {verdict} ({score}/100 | ML: {ml_score}/100 | Rules: {rule_score}/100)",
        "Disclaimer: Automated triage output. Verify details manually before filing.",
        "",
        "--- 1. CYBERCRIME COMPLAINT SUMMARY ---",
        cybercrime_summary,
        "",
        "--- 2. COLLEGE PLACEMENT CELL EMAIL ---",
        f"Subject: {subject}",
        placement_body,
    ]
    if abuse_report:
        parts.extend(["", "--- 3. DOMAIN / HOSTING ABUSE REPORT ---", abuse_report])

    return {
        "report_id": report_id,
        "generated_at": timestamp,
        "verdict": verdict,
        "score": score,
        "placement_subject": subject,
        "placement_body": placement_body,
        "mailto_url": mailto_url,
        "cybercrime_summary": cybercrime_summary,
        "abuse_report": abuse_report,
        "full_dossier_text": "\n".join(parts),
    }

