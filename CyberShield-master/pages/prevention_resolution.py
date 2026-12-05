"""
pages/prevention_resolution.py
--------------------------------
CyberShield Analytics — Prevention & Resolution

Static reference page with safety tips and corrective actions for the
five most common attack types seen in the Karnataka dataset:

  1. Phishing
  2. Fake Bank SMS
  3. UPI Fraud
  4. Job Fraud
  5. Shopping Fraud
"""

import streamlit as st
from ui_helpers import inject_css, page_header, sidebar_nav_header

inject_css()

# ── Page-specific supplementary styles ───────────────────────────────────────
st.markdown(
    """
    <style>
        .main { background-color: #0d1b2a; }

        /* Attack card wrapper */
        .attack-card {
            background: #112240;
            border: 1px solid #1e3a5f;
            border-radius: 12px;
            padding: 24px 28px;
            margin-bottom: 20px;
        }
        .attack-title {
            font-size: 1.1rem;
            font-weight: 700;
            color: #e2e8f0;
            margin: 0 0 4px 0;
        }
        .attack-subtitle {
            font-size: 0.78rem;
            color: #475569;
            margin: 0 0 16px 0;
            letter-spacing: 0.04em;
        }

        /* Section labels inside a card */
        .card-section {
            font-size: 0.7rem;
            color: #475569;
            letter-spacing: 0.1em;
            text-transform: uppercase;
            margin: 14px 0 6px 0;
        }

        /* Pill tags for how the attack works */
        .pill {
            display: inline-block;
            background: #1e3a5f;
            color: #94a3b8;
            border-radius: 20px;
            padding: 3px 10px;
            font-size: 0.74rem;
            margin: 2px 4px 2px 0;
        }

        /* Prevention / corrective list items */
        .tip-item {
            display: flex;
            align-items: flex-start;
            gap: 10px;
            margin-bottom: 7px;
            font-size: 0.84rem;
            color: #cbd5e1;
            line-height: 1.55;
        }
        .tip-icon { flex-shrink: 0; }

        /* Emergency contact box */
        .contact-box {
            background: #0a1628;
            border: 1px solid #1e3a5f;
            border-left: 4px solid #3b82f6;
            border-radius: 8px;
            padding: 16px 20px;
            margin-top: 8px;
        }
        .contact-row {
            display: flex;
            align-items: center;
            gap: 12px;
            margin-bottom: 8px;
            font-size: 0.84rem;
            color: #94a3b8;
        }
        .contact-label { color: #475569; font-size: 0.72rem; }
        .contact-value { color: #e2e8f0; font-weight: 600; }

        /* Sidebar */
        [data-testid="stSidebar"] {
            background-color: #0a1628;
            border-right: 1px solid #1e3a5f;
        }
        .sec-label {
            color: #475569;
            font-size: 0.7rem;
            letter-spacing: 0.1em;
            text-transform: uppercase;
            margin: 0 0 2px 0;
        }
        #MainMenu { visibility: hidden; }
        footer    { visibility: hidden; }
        header    { visibility: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ══════════════════════════════════════════════════════════════════════════════
# Content data — all five attack types
# ══════════════════════════════════════════════════════════════════════════════

ATTACKS = [
    {
        "id":       "phishing",
        "icon":     "🎣",
        "title":    "Phishing",
        "tagline":  "Fake links and pages designed to steal your credentials",
        "accent":   "#ef4444",
        "methods":  [
            "Fake login pages",
            "Delivery message links",
            "Suspicious email links",
            "Impersonation emails",
        ],
        "how_it_works": (
            "Attackers send messages pretending to be banks, delivery services, "
            "or government bodies. The link leads to a convincing fake website "
            "that records your username, password, or OTP the moment you type it."
        ),
        "warning_signs": [
            "URL looks slightly wrong (e.g. 'sbi-secure.in' instead of 'sbi.co.in')",
            "Message creates urgency — 'Your account will be blocked in 24 hours'",
            "Email asks you to click a link to verify your details",
            "Unexpected OTP arrives when you have not initiated any transaction",
        ],
        "prevention": [
            "Always type bank or government URLs directly in the browser — never click links in SMS or email.",
            "Look for the padlock (HTTPS) but remember that fake sites can also have HTTPS.",
            "Enable two-factor authentication (2FA) on all important accounts.",
            "Use a password manager — it will not auto-fill credentials on fake sites.",
            "Verify any urgent message by calling the official helpline directly.",
        ],
        "if_victimised": [
            "Change your password immediately on every account that uses the same credentials.",
            "Call your bank's 24×7 helpline and ask them to block your account / card.",
            "Report to the National Cyber Crime Helpline: 1930.",
            "File a complaint at cybercrime.gov.in with screenshots and message details.",
            "Inform your contacts if your email was compromised so they are not targeted next.",
        ],
    },
    {
        "id":       "fake_bank_sms",
        "icon":     "📱",
        "title":    "Fake Bank SMS",
        "tagline":  "SMS messages impersonating banks to trigger panic and extract OTPs",
        "accent":   "#f59e0b",
        "methods":  [
            "KYC update messages",
            "Fake account alerts",
            "Fake transaction messages",
        ],
        "how_it_works": (
            "Fraudsters send SMS messages that look identical to genuine bank alerts, "
            "warning you of a blocked account, failed KYC, or suspicious transaction. "
            "They include a phone number or link. When you respond, they collect "
            "your account number, card details, or OTP."
        ),
        "warning_signs": [
            "Message asks you to call a number that is NOT on the back of your card",
            "SMS asks you to 'update KYC' by clicking a link or calling immediately",
            "Message threatens to freeze or close your account within hours",
            "No corresponding alert in your official banking app",
        ],
        "prevention": [
            "Never call numbers provided inside an SMS — always use the number on your bank card or official website.",
            "Banks will NEVER ask for your full card number, CVV, or OTP over SMS or phone.",
            "Register for official alerts through your bank's app so you can compare messages.",
            "Block and report suspicious sender IDs to your telecom provider.",
            "Keep your mobile number updated with your bank to avoid missing genuine alerts.",
        ],
        "if_victimised": [
            "Call your bank's official fraud helpline immediately — do not use the number in the SMS.",
            "Request an emergency card block and account freeze if any details were shared.",
            "Dial 1930 (National Cyber Crime Helpline) within the first hour — faster reporting increases fund-recovery chances.",
            "File a complaint at cybercrime.gov.in and attach the original SMS.",
            "Monitor your account statements daily for the next 30 days.",
        ],
    },
    {
        "id":       "upi_fraud",
        "icon":     "💸",
        "title":    "UPI Fraud",
        "tagline":  "Deceptive payment requests and fake QR codes that drain your UPI account",
        "accent":   "#6366f1",
        "methods":  [
            "QR payment deception",
            "Fake payment requests",
            "Impersonated support",
        ],
        "how_it_works": (
            "Fraudsters send 'collect requests' on UPI apps, impersonate customer "
            "support of popular apps, or share QR codes that deduct money rather "
            "than deposit it. A key trick: they ask you to 'enter your PIN to "
            "receive money' — entering your PIN authorises a payment TO them."
        ),
        "warning_signs": [
            "Someone asks you to 'enter your UPI PIN' to receive money — this is always fraud",
            "An unknown contact shares a QR code for a refund or prize",
            "Caller claims to be from NPCI, Google Pay, or PhonePe support",
            "You receive a collect request from an unknown VPA (UPI ID)",
        ],
        "prevention": [
            "Remember: you NEVER need to enter your PIN to receive money on UPI.",
            "Do not scan QR codes from unknown sources — a QR code can only initiate a payment FROM you.",
            "NPCI and UPI apps do not have outbound customer-support calls — hang up.",
            "Set a daily UPI transaction limit in your banking app.",
            "Check the recipient's name on the UPI confirmation screen before every payment.",
        ],
        "if_victimised": [
            "Screenshot the transaction reference number and fraudulent UPI ID immediately.",
            "Report the fraud UPI ID on the NPCI dispute portal or your UPI app's report feature.",
            "Call 1930 within the first hour — time is critical for transaction reversal.",
            "Contact your bank's fraud team to raise a chargeback request.",
            "File a complaint at cybercrime.gov.in with transaction ID, amount, and date.",
        ],
    },
    {
        "id":       "job_fraud",
        "icon":     "💼",
        "title":    "Job Fraud",
        "tagline":  "Fake job offers used to collect registration fees and personal data",
        "accent":   "#10b981",
        "methods":  [
            "Fake recruitment offers",
            "Work-from-home scams",
        ],
        "how_it_works": (
            "Fraudsters post or message fake job openings for well-known companies. "
            "After a 'phone interview', they ask for a registration fee, training "
            "deposit, or ID documents. Once paid, the recruiter disappears. "
            "Stolen documents may be used for further identity fraud."
        ),
        "warning_signs": [
            "Job offer arrives via WhatsApp or SMS without you applying anywhere",
            "Company name is a slight misspelling of a real firm",
            "Interview happens entirely on WhatsApp or Telegram — no video call",
            "You are asked to pay a fee before receiving your offer letter",
            "Salary offer is unusually high for the role described",
        ],
        "prevention": [
            "Apply for jobs only through official company websites or verified portals (Naukri, LinkedIn, etc.).",
            "Verify any recruiter's email domain — it must match the company's official website.",
            "Legitimate employers NEVER ask for payment before or during the hiring process.",
            "Do not share Aadhaar, PAN, or bank details until you have a signed, verified offer letter.",
            "Search the company name + 'fraud' or 'scam' online before proceeding.",
        ],
        "if_victimised": [
            "Stop all communication with the fraudster immediately.",
            "If you shared ID documents, file a police complaint to prevent misuse of your identity.",
            "Report the job posting to the platform (LinkedIn, Telegram, etc.) for removal.",
            "Call 1930 if money was transferred and report on cybercrime.gov.in.",
            "Alert your bank if you shared account details so they can watch for suspicious activity.",
        ],
    },
    {
        "id":       "shopping_fraud",
        "icon":     "🛒",
        "title":    "Shopping Fraud",
        "tagline":  "Fake online shops and discount traps that take your money without delivering goods",
        "accent":   "#06b6d4",
        "methods":  [
            "Fake discount offers",
            "Fake shopping websites",
            "Non-delivery after payment",
        ],
        "how_it_works": (
            "Fraudsters create lookalike e-commerce sites or social-media shop pages "
            "offering heavy discounts. After payment, the product never arrives or a "
            "cheap counterfeit is sent. The site disappears once enough money is collected."
        ),
        "warning_signs": [
            "Website URL doesn't match the brand name you searched for",
            "No physical address, phone number, or return policy listed",
            "Only UPI or bank transfer accepted — no COD or card option",
            "Deal seems too good to be true (80–90% discount on branded goods)",
            "No reviews, or all reviews are very recent and identical",
        ],
        "prevention": [
            "Shop only on well-known, verified platforms or the brand's official website.",
            "Check the website's domain registration date at whois.domaintools.com — fake sites are often days old.",
            "Prefer Cash on Delivery (COD) for first-time purchases from new sellers.",
            "Use a credit card rather than UPI/NEFT for online purchases — card disputes are easier to reverse.",
            "Screenshot the product listing, price, and seller name before checkout.",
        ],
        "if_victimised": [
            "Take screenshots of the website, product listing, payment confirmation, and all chats.",
            "Raise a dispute with your bank or card provider for a chargeback within 30 days.",
            "Report the fake website to the Cyber Crime cell: cybercrime.gov.in.",
            "Report the social media page or ad to the platform (Meta, Instagram, etc.).",
            "Call 1930 and provide the payment reference and site URL.",
        ],
    },
]

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    sidebar_nav_header("Prevention & Safety Tips")
    st.divider()

    st.markdown("<p class='sec-label'>Jump to Attack Type</p>", unsafe_allow_html=True)
    for atk in ATTACKS:
        st.markdown(
            f"<a href='#{atk['id']}' style='display:block;padding:5px 8px;border-radius:6px;"
            f"color:#94a3b8;font-size:0.82rem;text-decoration:none;"
            f"margin-bottom:2px;border:1px solid transparent;' "
            f"onmouseover=\"this.style.borderColor='#1e3a5f'\" "
            f"onmouseout=\"this.style.borderColor='transparent'\">"
            f"{atk['icon']}&nbsp; {atk['title']}</a>",
            unsafe_allow_html=True,
        )

    st.divider()

    # Emergency contacts box in sidebar
    st.markdown("<p class='sec-label'>Emergency Contacts</p>", unsafe_allow_html=True)
    st.markdown(
        """
        <div style='font-size:0.82rem;line-height:1.9;color:#94a3b8;'>
            🚨 <b style='color:#e2e8f0;'>1930</b> — National Cyber Crime Helpline<br>
            🌐 <b style='color:#e2e8f0;'>cybercrime.gov.in</b> — Online complaint<br>
            📞 <b style='color:#e2e8f0;'>100</b> — Police (immediate danger)<br>
            🏦 Call your <b style='color:#e2e8f0;'>bank 24×7 helpline</b> for card/UPI block
        </div>
        """,
        unsafe_allow_html=True,
    )

# ── Page header ───────────────────────────────────────────────────────────────
page_header("Prevention & Safety Tips",
            "Safety tips and corrective actions for the most common cyberattacks in Karnataka")
st.divider()

# Quick-action banner
st.markdown(
    """
    <div style='background:#0a1628;border:1px solid #1e3a5f;border-left:4px solid #3b82f6;
    border-radius:8px;padding:14px 20px;margin-bottom:20px;'>
        <span style='color:#3b82f6;font-weight:700;font-size:0.95rem;'>
        🚨 If you are a victim right now:
        </span>
        <span style='color:#94a3b8;font-size:0.84rem;'>
        &nbsp; Call <b style='color:#e2e8f0;'>1930</b> (National Cyber Crime Helpline) ·
        File online at <b style='color:#e2e8f0;'>cybercrime.gov.in</b> ·
        Call your <b style='color:#e2e8f0;'>bank immediately</b> to block your account
        </span>
    </div>
    """,
    unsafe_allow_html=True,
)

# ══════════════════════════════════════════════════════════════════════════════
# Render each attack card
# ══════════════════════════════════════════════════════════════════════════════

def _pills(items: list[str]) -> str:
    return "".join(f"<span class='pill'>{i}</span>" for i in items)


def _tip_list(icon: str, items: list[str]) -> str:
    rows = "".join(
        f"<div class='tip-item'>"
        f"<span class='tip-icon'>{icon}</span>"
        f"<span>{item}</span>"
        f"</div>"
        for item in items
    )
    return rows


for atk in ATTACKS:
    # Anchor for sidebar jump links
    st.markdown(f"<div id='{atk['id']}'></div>", unsafe_allow_html=True)

    with st.expander(
        f"{atk['icon']}  {atk['title']}  —  {atk['tagline']}",
        expanded=True,
    ):
        # Attack methods pills
        st.markdown(
            f"<p class='card-section'>Common methods</p>"
            f"{_pills(atk['methods'])}",
            unsafe_allow_html=True,
        )

        # How it works
        st.markdown(
            f"<p class='card-section'>How it works</p>"
            f"<p style='color:#94a3b8;font-size:0.84rem;line-height:1.6;margin:0;'>"
            f"{atk['how_it_works']}</p>",
            unsafe_allow_html=True,
        )

        st.markdown("<br>", unsafe_allow_html=True)

        col_prev, col_corr = st.columns(2, gap="large")

        # ── Prevention column ─────────────────────────────────────────────────
        with col_prev:
            st.markdown(
                f"<p style='font-size:0.78rem;font-weight:700;color:{atk['accent']};"
                f"letter-spacing:0.06em;text-transform:uppercase;margin-bottom:8px;'>"
                f"🔒 Warning Signs</p>",
                unsafe_allow_html=True,
            )
            st.markdown(
                _tip_list("🔴", atk["warning_signs"]),
                unsafe_allow_html=True,
            )

            st.markdown(
                f"<p style='font-size:0.78rem;font-weight:700;color:{atk['accent']};"
                f"letter-spacing:0.06em;text-transform:uppercase;margin:16px 0 8px;'>"
                f"✅ Prevention Tips</p>",
                unsafe_allow_html=True,
            )
            st.markdown(
                _tip_list("✔", atk["prevention"]),
                unsafe_allow_html=True,
            )

        # ── Corrective actions column ─────────────────────────────────────────
        with col_corr:
            st.markdown(
                f"<p style='font-size:0.78rem;font-weight:700;color:{atk['accent']};"
                f"letter-spacing:0.06em;text-transform:uppercase;margin-bottom:8px;'>"
                f"🚨 If You Are a Victim — Do This Now</p>",
                unsafe_allow_html=True,
            )
            for i, action in enumerate(atk["if_victimised"], 1):
                st.markdown(
                    f"<div class='tip-item'>"
                    f"<span class='tip-icon' style='color:{atk['accent']};font-weight:700;"
                    f"min-width:20px;text-align:center;'>{i}.</span>"
                    f"<span>{action}</span>"
                    f"</div>",
                    unsafe_allow_html=True,
                )

    st.markdown("<br>", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# Emergency contacts full panel
# ══════════════════════════════════════════════════════════════════════════════
st.divider()
st.markdown(
    "<p style='color:#475569;font-size:0.7rem;letter-spacing:0.1em;"
    "text-transform:uppercase;margin-bottom:12px;'>📞 Important Helplines</p>",
    unsafe_allow_html=True,
)

contacts = [
    ("🚨", "1930",             "National Cyber Crime Helpline",    "Free · 24×7 · All India"),
    ("🌐", "cybercrime.gov.in","Online Complaint Portal",          "Report with evidence & get a complaint number"),
    ("📞", "100",              "Police Emergency",                  "For immediate physical danger"),
    ("🏦", "Bank helpline",    "Block account / card / UPI",        "Find the number on the back of your card"),
    ("🆔", "1800-300-1947",    "Aadhaar Helpline (UIDAI)",          "If Aadhaar data was misused"),
]

c_cols = st.columns(len(contacts), gap="small")
for col, (icon, value, label, note) in zip(c_cols, contacts):
    col.markdown(
        f"<div style='background:#112240;border:1px solid #1e3a5f;border-radius:10px;"
        f"padding:16px 14px;text-align:center;'>"
        f"<div style='font-size:1.4rem;'>{icon}</div>"
        f"<div style='color:#e2e8f0;font-weight:700;font-size:0.95rem;margin:6px 0 2px;'>{value}</div>"
        f"<div style='color:#94a3b8;font-size:0.76rem;'>{label}</div>"
        f"<div style='color:#334155;font-size:0.68rem;margin-top:4px;'>{note}</div>"
        f"</div>",
        unsafe_allow_html=True,
    )

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown(
    "<div style='text-align:center;margin-top:40px;padding-top:14px;"
    "border-top:1px solid #1e3a5f;color:#334155;font-size:0.7rem;'>"
    "CyberShield Analytics · Prevention &amp; Resolution Guide · Karnataka · 2026"
    "</div>",
    unsafe_allow_html=True,
)
