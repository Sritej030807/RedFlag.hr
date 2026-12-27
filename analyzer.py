import re
from urllib.parse import urlparse
from difflib import SequenceMatcher
import json
from datetime import datetime, timezone
from urllib.request import Request, urlopen
import os
from train_model import predict_scam_probability

MODEL_PATH = os.path.join(os.path.dirname(__file__), "model.json")
ML_MODEL = None
if os.path.exists(MODEL_PATH):
    with open(MODEL_PATH, mode="r", encoding="utf-8") as f:
        ML_MODEL = json.load(f)
OFFICIAL_BRANDS = {
    "google": {"google.com", "google.co.in", "withgoogle.com"},
    "microsoft": {"microsoft.com"},
    "amazon": {"amazon.com", "amazon.in", "amazon.jobs"},
    "infosys": {"infosys.com"},
    "tcs": {"tcs.com"},
    "wipro": {"wipro.com"},
    "accenture": {"accenture.com"},
    "cognizant": {"cognizant.com"},
    "deloitte": {"deloitte.com"},
    "apple": {"apple.com"},
    "meta": {"meta.com", "metacareers.com"},
    "flipkart": {"flipkart.com", "flipkartcareers.com"},
    "ibm": {"ibm.com"},
    "oracle": {"oracle.com"},
    "adobe": {"adobe.com"},
    "linkedin": {"linkedin.com"},
}

LEET_TABLE = str.maketrans({"0": "o", "1": "l", "3": "e", "4": "a", "5": "s", "@": "a"})

def find_impersonated_brand(host: str):
    """Return the brand name if `host` looks like a fake copy of an official company site."""
    normalized = host.translate(LEET_TABLE)
    parts = re.split(r"[^a-z0-9]+", normalized)
    # Drop empty pieces and the final ending (.com, .xyz, etc.)
    tokens = [p for p in parts[:-1] if p] if len(parts) > 1 else parts

    for brand, official_domains in OFFICIAL_BRANDS.items():
        # Safe if it IS the official site (or a real subdomain like careers.google.com)
        if any(host == d or host.endswith("." + d) for d in official_domains):
            continue

        # Exact brand word inside a fake domain (e.g. infosys-careers.xyz, google.com.fake.net)
        if brand in tokens:
            return brand

        # Fuzzy typo check for longer brand names (e.g. amazn-jobs.com, infosis-portal.com)
        if len(brand) >= 5:
            for token in tokens:
                if abs(len(token) - len(brand)) <= 1:
                    similarity = SequenceMatcher(None, token, brand).ratio()
                    if similarity >= 0.8:
                        return brand

    return None
# Two-part country endings so "careers.google.co.in" becomes "google.co.in" (not "co.in")
TWO_PART_TLDS = {
    "co.in", "org.in", "net.in", "ac.in",
    "co.uk", "org.uk", "com.au", "co.jp",
}


def get_base_domain(host: str) -> str:
    """Turn a subdomain like 'careers.google.com' into its registered domain 'google.com'."""
    parts = host.lower().strip(".").split(".")
    if len(parts) >= 3 and ".".join(parts[-2:]) in TWO_PART_TLDS:
        return ".".join(parts[-3:])
    if len(parts) >= 2:
        return ".".join(parts[-2:])
    return host.lower()


def get_domain_age_info(host: str):
    """Query the public RDAP registry for when a domain was created (free, no API key)."""
    if not host or re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", host):
        return None
    if host in FREE_EMAIL_DOMAINS or host in SHORTENER_DOMAINS:
        return None

    base_domain = get_base_domain(host)
    url = f"https://rdap.org/domain/{base_domain}"
    # Polite User-Agent header + 4-second timeout so a slow registry never freezes our app
    request = Request(url, headers={"User-Agent": "RedFlag.hr/1.0"})

    try:
        with urlopen(request, timeout=4) as response:
            data = json.loads(response.read().decode("utf-8"))

        for event in data.get("events", []):
            if event.get("eventAction") == "registration":
                raw_date = event.get("eventDate", "")
                created_at = datetime.fromisoformat(raw_date.replace("Z", "+00:00"))
                age_days = (datetime.now(timezone.utc) - created_at).days
                return {
                    "domain": base_domain,
                    "age_days": age_days,
                    "created": created_at.strftime("%Y-%m-%d"),
                }
    except Exception:
        # Offline, unregistered fake domain, or slow registry -> fail safely
        return None

    return None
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
    domain_checks=[]
    checked_age_domains=set()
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
        if domain not in FREE_EMAIL_DOMAINS:
            base = get_base_domain(domain)
            if base not in checked_age_domains:
                checked_age_domains.add(base)
                info = get_domain_age_info(base)
                if info:
                    domain_checks.append(info)
                    if info["age_days"] < 30:
                        add_flag(
                            flags,
                            "Brand-new sender domain",
                            "high",
                            35,
                            full_email,
                            f"Email domain '{info['domain']}' was registered only {info['age_days']} days ago ({info['created']}).",
                            )
                    elif info["age_days"] < 180:
                        add_flag(
                            flags,
                            "Young sender domain",
                            "medium",
                            15,
                            full_email,
                            f"Email domain '{info['domain']}' is only {info['age_days']} days old ({info['created']}). Verify before replying.",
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
        impersonated = find_impersonated_brand(host)
        if impersonated:
            add_flag(
                flags,
                "Brand lookalike domain",
                "high",
                35,
                url,
                f"Domain '{host}' mentions or mimics '{impersonated}' but is NOT an official {impersonated.title()} domain.",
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
            base = get_base_domain(host)
            if base not in checked_age_domains:
                checked_age_domains.add(base)
                info = get_domain_age_info(base)
                if info:
                    domain_checks.append(info)
                    if info["age_days"] < 30:
                        add_flag(
                            flags,
                            "Newly registered website",
                            "high",
                            35,
                            url,
                            f"Domain '{info['domain']}' was created only {info['age_days']} days ago ({info['created']}). Throwaway scam sites are often brand new.",
                        )
                    elif info["age_days"] < 180:
                        add_flag(
                            flags,
                            "Young website domain",
                            "medium",
                            15,
                            url,
                            f"Domain '{info['domain']}' is only {info['age_days']} days old ({info['created']}). Verify the company independently.",
                        )
    # Rule-based score from explicit traps (fees, OTP, lookalikes, new RDAP domains)
    rule_score = min(sum(flag["points"] for flag in flags), 100)

# ML probability score learned from 17,880 real job postings (0–100)
    ml_score = 0
    if ML_MODEL is not None:
        ml_score = round(predict_scam_probability(text, ML_MODEL) * 100)

# Safety-first hybrid score: highest signal wins so neither engine hides a real threat
    score = max(rule_score, ml_score)
    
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
        "domain_checks": domain_checks,
        "rule_score": rule_score,
        "ml_score": ml_score,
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