import re
from urllib.parse import urlparse

FREE_EMAIL_DOMAINS = {
    "gmail.com", "yahoo.com", "outlook.com", "hotmail.com",
    "protonmail.com", "ymail.com", "rediffmail.com",
}

SHORTENER_DOMAINS = {
    "bit.ly", "tinyurl.com", "rb.gy", "is.gd", "shorturl.at",
    "cutt.ly",
}

RISKY_TLDS = (".xyz", ".top", ".click", ".buzz", ".vip", ".icu",
                ".loan", ".tk", ".gq")

PHRASE_RULES = [
    (
        "Upfront fee or payment trap",
        "high",
        35,
        r"(registration|training|security|joining|kit|laptop|processing|verification)\s+(fee|fees|deposit|charges?|amount)|pay\s+(?:₹|rs\.?|inr|\$)\s*\d+",
        "Legitimate employers never ask students to pay money to join an internship or job",
    ),
    ( "Too-good-to-be-true selection",
        "high",
        25,
        r"(no interview|without (an )?interview|direct selection|100%\s*(job|placement)\s*guarantee|guaranteed placement|selected without (any )?test)",
        "Real companies screen candidates through an interview, task, or assessment.",
    ),
    (
        "Sensitive personal info requested",
        "high",
        35,
        r"\b(otp|cvv|bank password|atm pin|debit card|credit card number|aadhaar copy|pan card copy)\b",
        "Never share OTPs, card details, bank passwords, or ID copies before official verification.",
    ),
    (
        "Pressure or extreme urgency",
        "medium",
        15,
        r"(within\s+\d+\s+hours?|offer expires today|limited seats? left|act now|pay today|last chance|confirm immediately|urgent(ly)? respond)",
        "Scammers create panic so you rush in before checking the company properly.",
    ),
    (
        "Off-platform chat redirect",
        "medium",
        15,
        r"(contact|message|reply|join|dm)\s+(us\s+|hr\s+|me\s+)?(on\s+)?(whatsapp|telegram|instagram)",
        "Moving hiring conversations strictly to WhatsApp or Telegram makes scams harder to trace.",
    ),
    (
        "Unrealistic easy-money promise",
        "medium",
        20,
        r"(earn\s+(?:₹|rs\.?|inr|\$)\s*[\d,]+\s*(per|/)\s*(day|week)|work\s+(just\s+)?\d\s*hours?\s*(a\s+)?day)",
        "Promises of high pay for minimal daily hours are a classic fake-job hook.",
    ),
]

def add_flag(flags: list, title: str, severity: str, points: int, match:str, reason:str):
    """Helper to record one red flag cleanly"""
    flags.append({
        "title": title,
        "severity": severity,
        "points": points,
        "match": match,
        "reason": reason,
    })
    
def analyze_offer(text: str, sender_email: str = "") -> dict:
    """Inspect an internship/job offer message and return a risk report."""
    combined_text = f"{sender_email}\n{text}".strip()
    flags = []
    
    for title, severity, points, pattern, reason in PHRASE_RULES:
        found = re.search(pattern, text, re.IGNORECASE)
        if found:
            add_flag(flags, title, severity, points, found.group(0), reason)
            
    email_matches = re.finditer(
        r"[a-zA-Z0-9._%+-]+@([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})",
        combined_text,
    )
    checked_domains = set()
    for match in email_matches:
        full_email = match.group(0)
        domain = match.group(1).lower()
        if domain in FREE_EMAIL_DOMAINS and domain not in checked_domains:
            checked_domains.add(domain)
            add_flag(
                flags,
                "Personal email used for hiring",
                "medium",
                20,
                full_email,
                f"Uses a free @{domain} address. Official HR emails usually match the company's owm website domain.",
            )
    raw_urls = re.findall(r"https?://[^\s<>\"'\)\],]+", text)
    links_found = []
    for raw_url in raw_urls:
        url = raw_url.rstrip(".,;:)")
        links_found.append(url)
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
        
        if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", host):
            add_flag(
                flags,
                "Raw IP address link",
                "high",
                30,
                url,
                "Real companies use named websites, not raw numbers like 123.45.67.89.",
            )
        elif host in SHORTENER_DOMAINS:
            add_flag(
                flags,
                "Shortened link hides destination",
                "medium",
                15,
                url,
                "Shortened links disguise the real website until you click them.",
            )
        elif host.endswith(RISKY_TLDS):
            add_flag(
                flags,
                "Suspicious website ending",
                "high",
                25,
                url,
                f"The domain '{host}' uses an ending commonly abused by fake career portals.",
            )

        if parsed.scheme == "http":
            add_flag(
                flags,
                "Unencrypted HTTP link",
                "low",
                10,
                url,
                "Uses http:// instead of secure https://. Real portals protect your data with HTTPS.",
            )
    score = min(sum(flag["points"] for flag in flags), 100)
    
    if score >= 60:
        verdict = "High Risk"
        next_steps = [
            "Do NOT pay any fee, share OTPs, or click links in this message.",
            "Search the company's official website directly on Google and check its Careers page.",
            "Report or block the sender and warn classmates in your placement group.",
        ]
    elif score >= 25:
        verdict = "Suspicious"
        next_steps = [
            "Pause before replying or submitting personal documents.",
            "Ask the recruiter to confirm from an official company email domain.",
            "Verify the recruiter's profile on LinkedIn and check if your college placement cell knows them.",
        ]
    else:
        verdict = "Low Risk"
        next_steps = [
            "No common scam patterns showed up, though you should still stay cautious.",
            "Double-check the sender's domain spelling and confirm interview details on the company site.",
            "Never pay money later in the process even if the first email looked clean.",
        ]
    return {
        "score": score,
        "verdict": verdict,
        "red_flags": flags,
        "links_found": links_found,
        "next_steps": next_steps,
    }
if __name__ == "__main__":
    fake_offer = """
    Congratulations! Direct selection with NO INTERVIEW for Software Intern!
    Earn ₹15,000 per week. Pay ₹999 registration fee within 2 hours to confirm.
    Apply here: https://infosys-careers-portal.xyz/join
    Contact HR on WhatsApp: hr.infosys.jobs@gmail.com
    """
    real_offer = """
    Hi John, thanks for applying to Acme Software.
    We would like to invite you to a 45-minute technical interview next Tuesday.
    Job details: https://careers.acme-software.com/internships
    Best regards, Priya — recruiting@acme-software.com
    """
    
    print("=== FAKE OFFER TEST ===")
    print(analyze_offer(fake_offer))
    print("\n=== REAL OFFER TEST ===")
    print(analyze_offer(real_offer))