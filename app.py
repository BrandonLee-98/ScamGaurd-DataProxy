import os
import re
import time
import streamlit as st

# ---------------------------------------------------------------------------
# 1. PAGE CONFIGURATION (Must be the very first Streamlit command)
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="ScamGuard AI | Senior Digital Safety Companion",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# 2. SAFE MODULE IMPORTS & RESILIENT FALLBACKS
# ---------------------------------------------------------------------------
try:
    from src.core import initialize_scamguard_agent, classify_user_intent
    CORE_AVAILABLE = True
except Exception as core_err:
    CORE_AVAILABLE = False
    CORE_IMPORT_ERROR = str(core_err)

try:
    from src.tools.safety_analyzer import analyze_safety
except Exception:
    def analyze_safety(input_text: str) -> dict:
        if not isinstance(input_text, str) or not input_text.strip():
            return {
                "status": "error",
                "message": "Empty input.",
                "fallback": "Unable to verify input safely. Do not click links or share personal info.",
            }
        patterns = {
            "urls": r"http[s]?://[^\s]+",
            "phone_numbers": r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b",
            "urgency_keywords": r"\b(verify|update|suspended|urgent|prize|winner|bank|irs|arrest|warrant|gift card|wire)\b",
        }
        flags = []
        for pat in patterns.values():
            flags.extend(re.findall(pat, input_text, re.IGNORECASE))
        is_risky = len(flags) > 0
        return {
            "status": "success",
            "is_risky": is_risky,
            "flags_detected": list(set(flags)),
            "message": "Potential risk indicators found. Proceed with caution." if is_risky else "No immediate red flags detected.",
        }

try:
    from src.tools.scam_lookup import lookup_scam_database
except Exception:
    def lookup_scam_database(query: str) -> dict:
        return {
            "status": "fallback",
            "source": "local_backup",
            "data": "General Scam Advisory: Never share passwords, PINs, or send gift cards/wire transfers to urgent callers. Hang up and call official numbers independently.",
        }

try:
    from src.memory import UserSessionState
except Exception:
    class UserSessionState:
        def __init__(self):
            self.current_difficulty = "Beginner"
            self.score = 0
            self.total_attempts = 0
            self.hints_used = 0
            self.history = []

        def update_performance(self, passed: bool, hints_used: int = 0):
            self.total_attempts += 1
            self.hints_used += hints_used
            if passed:
                self.score += 1
            self.history.append({
                "attempt": self.total_attempts,
                "passed": passed,
                "hints_used": hints_used,
                "difficulty": self.current_difficulty,
            })
            if self.score >= 3 and self.current_difficulty == "Beginner":
                self.current_difficulty = "Intermediate"
            elif self.score >= 6 and self.current_difficulty == "Intermediate":
                self.current_difficulty = "Advanced"

        def get_summary(self):
            return {
                "difficulty": self.current_difficulty,
                "score": self.score,
                "attempts": self.total_attempts,
                "hints_used": self.hints_used,
            }

try:
    from src.simulation import SCENARIO_LIBRARY as BASE_SCENARIOS
except Exception:
    BASE_SCENARIOS = []

# Tiered scenarios supporting Beginner -> Intermediate -> Advanced progression
TRAINING_SCENARIOS = [
    {
        "id": 1,
        "difficulty": "Beginner",
        "category": "Grandchild / Family Emergency",
        "channel": "Phone Call Transcript",
        "message": "Hi Grandma/Grandpa, it's me! I'm in a terrible car accident and need you to wire $2,000 for bail right now. Please don't tell Mom or Dad!",
        "hints": [
            "Notice how the caller refuses to let you verify with other family members ('don't tell Mom or Dad').",
            "Scammers demand untraceable payment methods like wire transfers or gift cards during fake emergencies.",
        ],
        "red_flags": ["Secrecy request", "Immediate wire transfer demand", "High emotional panic"],
        "safe_choice": "Hang up immediately and call my grandchild or their parents using my saved phone number.",
        "distractors": [
            "Go to the store right away and wire the $2,000 so they stay safe.",
            "Stay on the line and give them my bank routing number to speed things up.",
        ],
        "explanation": "Legitimate emergencies never require secrecy from family or instant wire transfers. Always hang up and call your family's real phone number directly.",
    },
    {
        "id": 2,
        "difficulty": "Beginner",
        "category": "Bank Account Locked Phishing",
        "channel": "Text Message (SMS)",
        "message": "URGENT ALERT: Suspicious login detected on your Chase account. Click http://chase-security-verify.com/login to confirm your identity immediately or your account will be locked.",
        "hints": [
            "Look closely at the web address: 'chase-security-verify.com' is NOT the real 'chase.com' website.",
            "Banks do not threaten to lock your account through clickable text message links.",
        ],
        "red_flags": ["Fake lookalike URL", "Artificial urgency ('URGENT ALERT')", "Threat of account lock"],
        "safe_choice": "Do not click the link. Call the official phone number printed on the back of my bank card.",
        "distractors": [
            "Click the link and enter my username and password to unlock my account.",
            "Reply 'YES' to the text message with my debit card PIN.",
        ],
        "explanation": "Phishing texts use fake lookalike links to steal banking logins. Always use the official phone number on the back of your card.",
    },
    {
        "id": 3,
        "difficulty": "Beginner",
        "category": "IRS / Government Impersonation",
        "channel": "Voicemail / Phone Call",
        "message": "This is Officer Miller with the IRS. There is an active arrest warrant out for unpaid taxes. You must pay $1,500 via Apple Gift Cards within 2 hours to avoid police dispatch.",
        "hints": [
            "Government agencies like the IRS NEVER accept gift cards as payment.",
            "The IRS always contacts taxpayers by official postal mail first—never threatening immediate arrest over the phone.",
        ],
        "red_flags": ["Threat of immediate arrest", "Demand for Apple Gift Cards", "2-hour countdown pressure"],
        "safe_choice": "Hang up the phone. The IRS never demands gift cards or threatens immediate arrest by phone.",
        "distractors": [
            "Drive to the pharmacy, buy $1,500 in Apple Gift Cards, and read them the codes.",
            "Give the caller my Social Security Number so they can check my tax file.",
        ],
        "explanation": "Any caller demanding gift cards, cryptocurrency, or wire transfers on behalf of the government is 100% a scammer.",
    },
    {
        "id": 4,
        "difficulty": "Intermediate",
        "category": "Tech Support Pop-Up Warning",
        "channel": "Computer Browser Alert",
        "message": "WARNING: Windows Defender has detected a Trojan Virus! Your bank passwords are being stolen. Call Microsoft Support immediately at 1-888-555-0194. Do not restart your computer.",
        "hints": [
            "Real antivirus software never displays full-screen browser pop-ups with a toll-free phone number.",
            "Scammers tell you not to restart your computer so the fake browser window stays open.",
        ],
        "red_flags": ["Fake virus alarm", "Unverified 1-888 support number", "Instruction not to restart device"],
        "safe_choice": "Close the browser window or restart my computer. Never call phone numbers from pop-up warnings.",
        "distractors": [
            "Call 1-888-555-0194 and let the technician remotely connect to my computer.",
            "Pay the $299 'virus removal fee' with my credit card.",
        ],
        "explanation": "Tech support scammers use loud browser pop-ups to trick you into granting remote access to your computer.",
    },
    {
        "id": 5,
        "difficulty": "Intermediate",
        "category": "Medicare / Health Benefit Spoofing",
        "channel": "Phone Call",
        "message": "Hello, we are issuing new plastic Medicare cards with microchips this month. Please confirm your Medicare number and date of birth so we can mail yours free of charge.",
        "hints": [
            "Medicare does not issue 'new plastic microchip cards' and never calls out of the blue asking for your Medicare number.",
            "Your Medicare number is as sensitive as your Social Security Number.",
        ],
        "red_flags": ["Unsolicited call claiming card upgrade", "Request for Medicare ID and birth date"],
        "safe_choice": "Hang up without sharing any numbers. Call 1-800-MEDICARE directly if I ever have questions.",
        "distractors": [
            "Read my red, white, and blue Medicare card number over the phone.",
            "Provide my date of birth and home address to verify eligibility.",
        ],
        "explanation": "Scammers steal Medicare numbers to bill fake medical equipment. Medicare will never call asking for your ID number.",
    },
    {
        "id": 6,
        "difficulty": "Advanced",
        "category": "Sophisticated Package Delivery & Account Smishing",
        "channel": "Text Message (SMS)",
        "message": "USPS Notice: Your package delivery is paused due to an incomplete street number. Confirm your address and pay a $0.35 redelivery fee at https://usps-track-parcel-help.com/reschedule.",
        "hints": [
            "Notice the tiny fee ($0.35)—scammers ask for pennies just to capture your full credit card number and security code.",
            "The official U.S. Postal Service domain is only 'usps.com', not 'usps-track-parcel-help.com'.",
        ],
        "red_flags": ["Tiny $0.35 fee trap to harvest card info", "Deceptive domain name", "Unexpected delivery issue"],
        "safe_choice": "Delete the text message and check tracking directly on the official usps.com website.",
        "distractors": [
            "Enter my credit card to pay the $0.35 fee so my package arrives tomorrow.",
            "Click the link and type my home address and phone number.",
        ],
        "explanation": "Even a $0.35 payment form on a fake website gives criminals your entire credit card number to make thousands of dollars in charges.",
    },
]

# ---------------------------------------------------------------------------
# 3. API KEY MANAGEMENT, WEIGHTED RISK SCORER & SAFETY GUARDRAILS
# ---------------------------------------------------------------------------
def sync_environment_keys():
    """Safely loads API keys from Streamlit secrets or environment variables."""
    for key_name in ["OPENAI_API_KEY", "SEARCH_API_KEY", "TAVILY_API_KEY"]:
        if not os.getenv(key_name):
            try:
                if key_name in st.secrets:
                    os.environ[key_name] = st.secrets[key_name]
            except Exception:
                pass
    if os.getenv("SEARCH_API_KEY") and not os.getenv("TAVILY_API_KEY"):
        os.environ["TAVILY_API_KEY"] = os.getenv("SEARCH_API_KEY")
    elif os.getenv("TAVILY_API_KEY") and not os.getenv("SEARCH_API_KEY"):
        os.environ["SEARCH_API_KEY"] = os.getenv("TAVILY_API_KEY")


def validate_and_screen_input(text: str) -> tuple[bool, str]:
    """
    Stage 1 Pre-Agent Safety & Boundary Enforcement:
    - Screens out empty inputs
    - Protects seniors from accidentally submitting real SSNs or credit card numbers
    - Refuses harmful or malicious requests before they reach the agent
    """
    if not text or not text.strip():
        return False, "Please enter a message, link, or question first."

    # 1. PII Protection: Detect SSN pattern (XXX-XX-XXXX)
    if re.search(r"\b\d{3}-\d{2}-\d{4}\b", text):
        return (
            False,
            "🛑 **Privacy Protection Alert:** It looks like your message contains a Social Security Number format (`XXX-XX-XXXX`). "
            "For your safety, ScamGuard AI blocked this message so your private numbers never leave your screen. Please remove sensitive numbers and try again.",
        )

    # 2. PII Protection: Detect 16-digit payment card pattern
    if re.search(r"\b(?:\d{4}[-\s]?){3}\d{4}\b", text):
        return (
            False,
            "🛑 **Privacy Protection Alert:** It looks like your message contains a 16-digit credit or debit card number. "
            "Never share card numbers online or with strangers. We blocked this submission to protect your privacy.",
        )

    # 3. Boundary Enforcement: Block requests to generate scams or malware
    harmful_phrases = ["write a phishing email", "create a scam", "hack into", "steal passwords", "generate malware"]
    if any(phrase in text.lower() for phrase in harmful_phrases):
        return (
            False,
            "⚠️ **Safety Boundary:** ScamGuard AI is strictly designed to protect and educate seniors against fraud. "
            "I cannot generate scam messages, phishing links, or harmful content.",
        )

    return True, "OK"


def assess_weighted_risk(text: str, raw_safety: dict, ai_explanation: str | None = None) -> dict:
    """
    Multi-Level Weighted Risk Scoring & Agent Context Fusion Engine:
    Weighs severity across coercion demands, spoofed URLs, urgency tactics,
    everyday low-weight keywords (like 'update'), benign policy language,
    and the LangChain Agent's contextual assessment into 4 calibrated tiers:
      - LOW RISK (0-19)
      - CAUTION (20-44)
      - HIGH RISK (45-74)
      - CRITICAL THREAT (75-100)
    """
    text_lower = text.lower()
    score = 0
    breakdown = []
    detected_flags = list(raw_safety.get("flags_detected", []))

    # 1. Critical Coercion & Untraceable Payment Demands (+45 pts each)
    critical_rules = [
        (r"\b(?:apple\s+|target\s+|google\s+play\s+)?gift\s*cards?\b", "Gift card payment demand", 45),
        (r"\b(?:wire\s+transfer|western\s+union|moneygram|bitcoin|cryptocurrency|crypto)\b", "Untraceable payment demand", 45),
        (r"\b(?:arrest\s+warrant|warrant|police\s+dispatch|under\s+arrest|jail)\b", "Arrest / legal threat", 45),
        (r"\b(?:social\s+security|ssn|routing\s+number|debit\s+card\s+pin|remote\s+access)\b", "Credential / remote access request", 45),
    ]
    for pat, label, weight in critical_rules:
        matches = re.findall(pat, text_lower)
        if matches:
            score += weight
            if matches[0] not in [f.lower() for f in detected_flags]:
                detected_flags.append(matches[0])
            breakdown.append({"indicator": matches[0], "category": label, "weight": f"+{weight} pts"})

    # 2. URLs & Lookalike Phishing Domains (+30 to +50 pts)
    urls = re.findall(r"http[s]?://[^\s<>\"\']+", text, re.IGNORECASE)
    suspicious_url = False
    for url in urls:
        u_low = url.lower()
        is_spoofed = (
            u_low.startswith("http://")
            or any(tok in u_low for tok in ["verify", "secure", "login", "alert", "track-parcel", "account-", "signin", "reschedule"])
            or u_low.count("-") >= 2
        )
        pts = 50 if is_spoofed else 30
        if is_spoofed:
            suspicious_url = True
        score += pts
        if url not in detected_flags:
            detected_flags.append(url)
        breakdown.append({
            "indicator": url,
            "category": "Spoofed / unencrypted URL" if is_spoofed else "External link (verify domain)",
            "weight": f"+{pts} pts",
        })

    # 3. Account Lockout, Malware Scare & High-Pressure Urgency (+25 pts each)
    urgency_rules = [
        (r"\b(?:account\s+(?:is\s+|will\s+be\s+)?(?:locked|suspended|closed)|suspended)\b", "Account lockout threat", 25),
        (r"\b(?:trojan|virus|infected|hacked|compromised|unauthorized\s+login)\b", "Fake malware / security alarm", 25),
        (r"\b(?:within\s+\d+\s+hours?|final\s+notice|act\s+now|immediately|urgent(?:\s+alert)?)\b", "Artificial time pressure", 25),
        (r"\b(?:don\'t\s+tell|do\s+not\s+tell|keep\s+this\s+secret)\b", "Secrecy / isolation tactic", 30),
    ]
    urgency_hit = False
    for pat, label, weight in urgency_rules:
        matches = re.findall(pat, text_lower)
        if matches:
            urgency_hit = True
            score += weight
            if matches[0] not in [f.lower() for f in detected_flags]:
                detected_flags.append(matches[0])
            breakdown.append({"indicator": matches[0], "category": label, "weight": f"+{weight} pts"})

    # 4. Phone Numbers (+15 pts standalone, +25 pts when paired with urgency/URL)
    phones = re.findall(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b", text)
    for ph in dict.fromkeys(phones):
        pts = 25 if (urgency_hit or suspicious_url) else 15
        score += pts
        if ph not in detected_flags:
            detected_flags.append(ph)
        breakdown.append({"indicator": ph, "category": "Callback phone number", "weight": f"+{pts} pts"})

    # 5. Multi-Vector Combination Bonus (+20 pts when lure + action link/phone combine)
    if (urls or phones) and urgency_hit:
        score += 20
        breakdown.append({
            "indicator": "Urgency + Link/Phone Synergy",
            "category": "Multi-vector phishing combination",
            "weight": "+20 pts",
        })

    # 6. Low-Weight Everyday Words (+6 pts each, capped at +12 pts total)
    weak_matches = re.findall(r"\b(update|updated|verify|confirm|bank|account|prize|winner|package|delivery)\b", text_lower)
    accounted_lower = {item["indicator"].lower() for item in breakdown}
    weak_pts = 0
    for w in dict.fromkeys(weak_matches):
        if w not in accounted_lower and weak_pts < 12:
            score += 6
            weak_pts += 6
            if w not in [f.lower() for f in detected_flags]:
                detected_flags.append(w)
            breakdown.append({
                "indicator": w,
                "category": "Everyday contextual word (low weight)",
                "weight": "+6 pts",
            })

    # 7. Benign Informational / Policy Notice Offset (-12 pts if no severe scam signals)
    benign_phrases = [
        "terms of service",
        "privacy policy",
        "won't affect",
        "no action required",
        "no action is required",
        "at a glance",
        "thank you for using",
    ]
    if any(bp in text_lower for bp in benign_phrases) and score < 45:
        offset = min(score, 12)
        if offset > 0:
            score -= offset
            breakdown.append({
                "indicator": "Routine policy/service phrasing",
                "category": "Benign context adjustment",
                "weight": f"-{offset} pts",
            })

    # 8. Agent Contextual Reconciliation (Agent overrules low-weight keyword false alarms)
    if ai_explanation and score < 45:
        ai_low = ai_explanation.lower()
        legit_cues = [
            "appears to be legitimate",
            "seems to be an official communication",
            "is legitimate",
            "not a scam",
            "does not appear to be a scam",
        ]
        if any(lc in ai_low for lc in legit_cues):
            if score >= 20:
                breakdown.append({
                    "indicator": "LangChain Agent Context Reconciliation",
                    "category": "Agent verified benign context",
                    "weight": f"-{score - 12} pts",
                })
                score = 12

    final_score = max(0, min(100, score))

    if final_score >= 75:
        tier = "CRITICAL THREAT"
        headline = "🛑 CRITICAL THREAT — Confirmed Scam Pattern!"
        css_class = "verdict-critical"
        action_summary = "Do NOT reply, click any links, call numbers, or send money/gift cards."
    elif final_score >= 45:
        tier = "HIGH RISK"
        headline = "🚨 HIGH RISK — Likely a Scam!"
        css_class = "verdict-danger"
        action_summary = "Do NOT click any links, call unknown numbers, or share personal details."
    elif final_score >= 20:
        tier = "CAUTION"
        headline = "⚠️ CAUTION — Verify Before Acting"
        css_class = "verdict-caution"
        action_summary = "This message contains links, numbers, or cues worth double-checking via an official source first."
    else:
        tier = "LOW RISK"
        headline = "✅ LOW RISK — Appears Safe"
        css_class = "verdict-safe"
        action_summary = "No strong scam indicators were found. Standard everyday words alone are not a threat."

    return {
        "risk_score": final_score,
        "risk_tier": tier,
        "headline": headline,
        "css_class": css_class,
        "action_summary": action_summary,
        "flags_detected": detected_flags,
        "breakdown": breakdown,
    }


@st.cache_resource
def load_cached_agent():
    """Initializes the LangChain Tool-Calling Agent safely."""
    if not CORE_AVAILABLE:
        return None
    try:
        return initialize_scamguard_agent()
    except Exception:
        return None


# ---------------------------------------------------------------------------
# 4. SESSION STATE INITIALIZATION & WIDGET CALLBACKS
# ---------------------------------------------------------------------------
sync_environment_keys()

if "user_state" not in st.session_state:
    st.session_state.user_state = UserSessionState()

if "font_scale" not in st.session_state:
    st.session_state.font_scale = "Standard (18px)"

if "xray_mode" not in st.session_state:
    st.session_state.xray_mode = False

if "scenario_idx" not in st.session_state:
    st.session_state.scenario_idx = 0

if "current_hints_shown" not in st.session_state:
    st.session_state.current_hints_shown = 0

if "scenario_feedback" not in st.session_state:
    st.session_state.scenario_feedback = None

if "scanner_text" not in st.session_state:
    st.session_state.scanner_text = ""

if "last_scan_result" not in st.session_state:
    st.session_state.last_scan_result = None

if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = [
        {
            "role": "assistant",
            "intent": "System Ready",
            "content": (
                "Hello! I am **ScamGuard AI**, your personal digital safety companion. "
                "You can ask me to check a suspicious text or email, or ask to practice spotting common scams safely!"
            ),
        }
    ]


def set_scanner_example(sample_text: str):
    """Callback to populate the scanner text area and reset stale output."""
    st.session_state.scanner_text = sample_text
    st.session_state.last_scan_result = None


def clear_scanner_box():
    """Callback to clear BOTH the text area widget and displayed scan results."""
    st.session_state.scanner_text = ""
    st.session_state.last_scan_result = None


# ---------------------------------------------------------------------------
# 5. SLEEK ADAPTIVE CSS (FULL DARK & LIGHT MODE CONTRAST + AGENT SPOTLIGHT)
# ---------------------------------------------------------------------------
base_px = "21px" if st.session_state.font_scale == "Extra Large (21px)" else "18px"
heading_px = "34px" if st.session_state.font_scale == "Extra Large (21px)" else "30px"

st.markdown(
    f"""
    <style>
    /* Senior-Accessible Typography (Respects Streamlit Dark & Light Mode Text Colors) */
    html, body, [class*="css"],
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li,
    [data-testid="stWidgetLabel"] p {{
        font-size: {base_px} !important;
        line-height: 1.65 !important;
    }}

    /* Sleek Hero Banner */
    .main-header {{
        background: linear-gradient(135deg, #0B192C 0%, #1E3A8A 55%, #2563EB 100%);
        border: 1px solid rgba(147, 197, 253, 0.28);
        padding: 1.65rem 2rem;
        border-radius: 16px;
        margin-bottom: 1.25rem;
        box-shadow: 0 8px 24px rgba(15, 23, 42, 0.18);
    }}
    .main-header h1 {{
        color: #FFFFFF !important;
        font-size: {heading_px} !important;
        margin: 0 0 0.35rem 0 !important;
        font-weight: 800 !important;
        letter-spacing: -0.01em;
    }}
    .main-header p {{
        color: #E2E8F0 !important;
        font-size: {base_px} !important;
        margin: 0 0 0.75rem 0 !important;
    }}
    .agent-hero-badge {{
        display: inline-block;
        background: rgba(15, 23, 42, 0.55);
        color: #93C5FD !important;
        border: 1px solid rgba(147, 197, 253, 0.45);
        padding: 0.3rem 0.85rem;
        border-radius: 999px;
        font-size: 0.82em !important;
        font-weight: 700;
        letter-spacing: 0.01em;
    }}

    /* Agent Blueprint Cards (Showcases Type, Pipeline Position & Responsibilities) */
    .agent-card {{
        background-color: rgba(37, 99, 235, 0.09);
        border: 1px solid rgba(59, 130, 246, 0.32);
        border-top: 5px solid #3B82F6;
        border-radius: 14px;
        padding: 1.25rem 1.35rem;
        height: 100%;
        margin-bottom: 0.75rem;
    }}
    .agent-card h4 {{
        color: #60A5FA !important;
        margin-top: 0 !important;
        margin-bottom: 0.5rem !important;
    }}
    .pipeline-strip {{
        background-color: rgba(15, 23, 42, 0.88);
        color: #F8FAFC !important;
        border: 1px solid rgba(96, 165, 250, 0.35);
        border-radius: 12px;
        padding: 0.9rem 1.15rem;
        margin-bottom: 1.1rem;
        font-size: 0.88em !important;
    }}
    .pipeline-node {{
        display: inline-block;
        padding: 0.25rem 0.65rem;
        border-radius: 8px;
        background: #1E293B;
        border: 1px solid #475569;
        color: #E2E8F0 !important;
        font-weight: 600;
        margin: 0.15rem 0;
    }}
    .pipeline-node-agent {{
        display: inline-block;
        padding: 0.28rem 0.75rem;
        border-radius: 8px;
        background: linear-gradient(135deg, #2563EB 0%, #4F46E5 100%);
        border: 1px solid #93C5FD;
        color: #FFFFFF !important;
        font-weight: 800;
        box-shadow: 0 0 12px rgba(59, 130, 246, 0.45);
        margin: 0.15rem 0;
    }}

    /* Sleek Tactile Buttons — High Contrast in Both Light & Dark Themes */
    .stButton > button {{
        min-height: 52px !important;
        font-size: {base_px} !important;
        font-weight: 600 !important;
        border-radius: 12px !important;
        padding: 0.6rem 1.2rem !important;
        background-color: var(--secondary-background-color) !important;
        color: var(--text-color) !important;
        border: 1px solid rgba(148, 163, 184, 0.35) !important;
        transition: all 0.15s ease-in-out;
    }}
    .stButton > button:hover {{
        border-color: #3B82F6 !important;
        box-shadow: 0 2px 10px rgba(59, 130, 246, 0.18);
    }}
    .stButton > button[kind="primary"] {{
        background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%) !important;
        color: #FFFFFF !important;
        border: 1px solid #3B82F6 !important;
        box-shadow: 0 4px 12px rgba(37, 99, 235, 0.28);
    }}
    .stButton > button[kind="primary"]:hover {{
        background: linear-gradient(135deg, #1D4ED8 0%, #1E40AF 100%) !important;
    }}

    /* Readable Text Areas & Inputs */
    textarea, input[type="text"], input[type="password"] {{
        font-size: {base_px} !important;
        line-height: 1.55 !important;
        border-radius: 12px !important;
        border: 1.5px solid rgba(148, 163, 184, 0.4) !important;
    }}

    /* 4-Tier Adaptive Translucent Semantic Cards (Sleek in Dark & Light Mode) */
    .verdict-critical {{
        background-color: rgba(220, 38, 38, 0.16);
        border: 1px solid rgba(248, 113, 113, 0.45);
        border-left: 7px solid #DC2626;
        padding: 1.35rem 1.5rem;
        border-radius: 12px;
        margin: 1rem 0;
        color: inherit !important;
    }}
    .verdict-critical h3 {{
        color: #F87171 !important;
        margin-top: 0 !important;
    }}

    .verdict-danger {{
        background-color: rgba(239, 68, 68, 0.12);
        border: 1px solid rgba(239, 68, 68, 0.35);
        border-left: 7px solid #EF4444;
        padding: 1.35rem 1.5rem;
        border-radius: 12px;
        margin: 1rem 0;
        color: inherit !important;
    }}
    .verdict-danger h3 {{
        color: #EF4444 !important;
        margin-top: 0 !important;
    }}

    .verdict-caution {{
        background-color: rgba(245, 158, 11, 0.13);
        border: 1px solid rgba(245, 158, 11, 0.40);
        border-left: 7px solid #F59E0B;
        padding: 1.35rem 1.5rem;
        border-radius: 12px;
        margin: 1rem 0;
        color: inherit !important;
    }}
    .verdict-caution h3 {{
        color: #F59E0B !important;
        margin-top: 0 !important;
    }}

    .verdict-safe {{
        background-color: rgba(16, 185, 129, 0.12);
        border: 1px solid rgba(16, 185, 129, 0.35);
        border-left: 7px solid #10B981;
        padding: 1.35rem 1.5rem;
        border-radius: 12px;
        margin: 1rem 0;
        color: inherit !important;
    }}
    .verdict-safe h3 {{
        color: #10B981 !important;
        margin-top: 0 !important;
    }}

    .risk-badge {{
        display: inline-block;
        padding: 0.2rem 0.7rem;
        border-radius: 8px;
        font-size: 0.8em !important;
        font-weight: 700;
        background-color: rgba(148, 163, 184, 0.18);
        border: 1px solid rgba(148, 163, 184, 0.35);
        margin-bottom: 0.5rem;
    }}

    .scenario-box {{
        background-color: rgba(245, 158, 11, 0.11);
        border: 1px solid rgba(245, 158, 11, 0.35);
        border-left: 6px solid #F59E0B;
        padding: 1.35rem 1.5rem;
        border-radius: 12px;
        margin: 1rem 0;
        color: inherit !important;
    }}
    .scenario-meta {{
        font-weight: 700;
        color: #F59E0B !important;
        margin-bottom: 0.45rem;
    }}

    /* High-Contrast Indicator Pills */
    .flag-pill {{
        display: inline-block;
        background-color: rgba(239, 68, 68, 0.16);
        color: inherit !important;
        border: 1px solid rgba(239, 68, 68, 0.5);
        font-weight: 700;
        padding: 0.25rem 0.75rem;
        border-radius: 999px;
        margin: 0.25rem 0.4rem 0.25rem 0;
    }}
    .flag-pill-muted {{
        display: inline-block;
        background-color: rgba(148, 163, 184, 0.16);
        color: inherit !important;
        border: 1px solid rgba(148, 163, 184, 0.4);
        font-weight: 600;
        padding: 0.25rem 0.75rem;
        border-radius: 999px;
        margin: 0.25rem 0.4rem 0.25rem 0;
    }}

    /* Navigation Tabs */
    button[data-baseweb="tab"] {{
        font-size: {base_px} !important;
        font-weight: 700 !important;
        padding: 0.85rem 1.15rem !important;
        color: inherit !important;
    }}

    /* Sidebar Stat Card */
    .stat-card {{
        background-color: rgba(59, 130, 246, 0.10);
        border: 1px solid rgba(59, 130, 246, 0.28);
        border-radius: 12px;
        padding: 0.75rem 1rem;
        margin-bottom: 0.6rem;
    }}
    .stat-label {{
        font-size: 0.82em !important;
        opacity: 0.85;
        margin-bottom: 0.1rem;
    }}
    .stat-value {{
        font-size: 1.35em !important;
        font-weight: 800 !important;
        color: #3B82F6 !important;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# 6. AGENT PIPELINE POSITION BAR & UNDER-THE-HOOD TRANSPARENCY RENDERER
# ---------------------------------------------------------------------------
def render_pipeline_location_banner(active_stage_label: str):
    """Displays where the LangChain Tool-Calling Agent sits in the 5-stage pipeline."""
    st.markdown(
        f"""
        <div class="pipeline-strip">
            <div style="font-size:0.84em; color:#93C5FD; font-weight:700; margin-bottom:0.35rem;">
                🤖 PIPELINE TOPOLOGY — WHERE THE AUTONOMOUS AGENT OPERATES ({active_stage_label})
            </div>
            <span class="pipeline-node">1. PII &amp; Safety Guard</span> &rarr;
            <span class="pipeline-node">2. Intent Classifier</span> &rarr;
            <span class="pipeline-node-agent">3. LangChain Tool-Calling Agent (Core Brain)</span> &harr;
            <span class="pipeline-node">Tools (SafetyAnalyzer + ScamLookup)</span> &rarr;
            <span class="pipeline-node">4. Dual Memory &amp; RL</span> &rarr;
            <span class="pipeline-node">5. Senior Output</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_pipeline_trace(
    trace_title: str,
    intent_label: str,
    matched_keywords: list[str],
    timings_ms: dict,
    tool_logs: list[dict],
    memory_snapshot: dict,
    agent_responsibilities: list[str],
    risk_assessment: dict | None = None,
):
    """Renders an expandable under-the-hood agent execution trace for evaluators."""
    with st.expander(f"🔬 Under-the-Hood Agent Pipeline & Reasoning Trace — {trace_title}", expanded=st.session_state.xray_mode):
        total_ms = round(sum(timings_ms.values()), 1)
        st.markdown(
            f"""
            <div style="background:#0F172A; color:#F8FAFC; border:1px solid #334155; padding:0.95rem 1.15rem; border-radius:10px; font-family:monospace; font-size:0.86em; margin-bottom:0.9rem; line-height:1.6;">
                <strong style="color:#60A5FA;">AGENT TYPE:</strong> LangChain Tool-Calling Agent (<code>create_tool_calling_agent</code> + <code>AgentExecutor</code> | LLM: <code>gpt-4o-mini</code>, <code>temp=0.3</code>)<br>
                <strong style="color:#34D399;">PIPELINE POSITION:</strong> Stage 3 (Post-Guardrail &amp; Post-Routing Cognitive Orchestration Hub)<br>
                <strong style="color:#FBBF24;">EXECUTION TRACE:</strong>
                [1. PII Guard: {timings_ms.get('guard', 0)} ms] &rarr;
                [2. Intent Router: {intent_label} ({timings_ms.get('router', 0)} ms)] &rarr;
                [3. Agent Scratchpad Loop ({timings_ms.get('agent', 0)} ms)] &rarr;
                [4. Tool Calls: {len(tool_logs)}] &rarr;
                [5. Memory Synced]
            </div>
            """,
            unsafe_allow_html=True,
        )

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Agent Architecture", "Tool-Calling ReAct")
        m2.metric("Routed Mode", intent_label)
        m3.metric("Tools Orchestrated", len(tool_logs))
        m4.metric("Pipeline Latency", f"{total_ms} ms")

        st.markdown("**🎯 Exact Responsibilities Executed by the Agent in This Turn:**")
        for resp in agent_responsibilities:
            st.markdown(f"- {resp}")

        st.caption(
            f"**Stage 2 Intent Classification Rule:** Matched keywords = `{matched_keywords if matched_keywords else ['none (defaulted to Real-World Lookup)']}`"
        )

        if risk_assessment:
            st.markdown("**⚖️ Multi-Factor Weighted Risk Scoring Breakdown (0–100 Scale):**")
            st.caption(
                "Thresholds: `0–19 = LOW RISK` | `20–44 = CAUTION` | `45–74 = HIGH RISK` | `75–100 = CRITICAL THREAT`"
            )
            if risk_assessment.get("breakdown"):
                st.table(risk_assessment["breakdown"])
            else:
                st.write("No weighted risk indicators triggered (`Score: 0 / 100`).")

        st.markdown("**🛠️ Stage 3–4 Agent Scratchpad: Tool Calls & Intermediate Observations:**")
        if tool_logs:
            for idx, entry in enumerate(tool_logs, 1):
                st.markdown(f"**Step {idx}: `{entry['tool']}`** — _{entry.get('source', 'AgentExecutor')}_")
                st.code(
                    f"Agent Action Input: {entry['input']}\n"
                    f"Tool Observation Returned to Agent: {entry['output']}",
                    language="text",
                )
        else:
            st.info("Agent decided via `agent_scratchpad` that no external tool call was required and answered directly from system instructions and `ConversationBufferMemory`.")

        st.markdown("**🧠 Stage 4 Live Memory & Session State Snapshot:**")
        st.json(memory_snapshot)


# ---------------------------------------------------------------------------
# 7. SIDEBAR: LEARNER PROGRESS, ACCESSIBILITY, X-RAY MODE & SYSTEM STATUS
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## 🛡️ ScamGuard Hub")
    st.caption("Senior Digital Safety & Training")

    # Accessibility Font Size Toggle
    st.markdown("### 👁️ Reading Comfort")
    st.radio(
        "Choose text size:",
        options=["Standard (18px)", "Extra Large (21px)"],
        key="font_scale",
    )

    # Professor X-Ray Mode Toggle (Auto-expands pipeline traces)
    st.markdown("### 🔬 Transparency Inspector")
    st.toggle(
        "Professor X-Ray Mode",
        key="xray_mode",
        help="Auto-expands live agent pipeline steps, agent responsibilities, tool calls, and memory state.",
    )

    st.markdown("---")

    # Adaptive Learning Progress Dashboard (Stream 3 Memory Integration)
    st.markdown("### 🏆 Your Training Progress")
    summary = st.session_state.user_state.get_summary()
    level = summary["difficulty"]

    if level == "Beginner":
        progress_val = min(summary["score"] / 3.0, 1.0)
        next_goal = f"{max(0, 3 - summary['score'])} more correct to reach Intermediate"
    elif level == "Intermediate":
        progress_val = min((summary["score"] - 3) / 3.0, 1.0)
        next_goal = f"{max(0, 6 - summary['score'])} more correct to reach Advanced"
    else:
        progress_val = 1.0
        next_goal = "Master Level Achieved!"

    st.info(f"**Skill Level:** {level}")
    st.progress(progress_val)
    st.caption(next_goal)

    # Full-width sleek stat cards (never truncates at 21px font size)
    st.markdown(
        f"""
        <div class="stat-card">
            <div class="stat-label">Scams Spotted</div>
            <div class="stat-value">{summary['score']}</div>
        </div>
        <div class="stat-card">
            <div class="stat-label">Practice Rounds</div>
            <div class="stat-value">{summary['attempts']}</div>
        </div>
        <div class="stat-card">
            <div class="stat-label">Hints Used</div>
            <div class="stat-value">{summary['hints_used']}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("🔄 Reset Practice Score", use_container_width=True):
        st.session_state.user_state = UserSessionState()
        st.session_state.scenario_idx = 0
        st.session_state.current_hints_shown = 0
        st.session_state.scenario_feedback = None
        st.rerun()

    st.markdown("---")

    # Optional API Key Fallback Panel
    with st.expander("⚙️ Agent & API Status", expanded=False):
        openai_ok = bool(os.getenv("OPENAI_API_KEY"))
        tavily_ok = bool(os.getenv("SEARCH_API_KEY"))
        st.write("• Agent Type: `LangChain Tool-Calling Agent`")
        st.write(f"• LLM Brain (`gpt-4o-mini`): {'✅ Connected' if openai_ok else '⚠️ Key Missing'}")
        st.write(f"• FTC/AARP Tool (Tavily): {'✅ Connected' if tavily_ok else '🟡 Offline JSON Ready'}")

        if not openai_ok:
            manual_openai = st.text_input("Enter OpenAI API Key:", type="password")
            if manual_openai:
                os.environ["OPENAI_API_KEY"] = manual_openai
                st.cache_resource.clear()
                st.rerun()

        if not tavily_ok:
            manual_tavily = st.text_input("Enter Tavily API Key (Optional):", type="password")
            if manual_tavily:
                os.environ["SEARCH_API_KEY"] = manual_tavily
                os.environ["TAVILY_API_KEY"] = manual_tavily
                st.rerun()

# ---------------------------------------------------------------------------
# 8. MAIN BANNER & PRIMARY NAVIGATION TABS
# ---------------------------------------------------------------------------
st.markdown(
    """
    <div class="main-header">
        <h1>🛡️ ScamGuard AI</h1>
        <p>Your Friendly Security Companion — Check Suspicious Messages or Practice Spotting Scams Safely</p>
        <div class="agent-hero-badge">🤖 Powered by a LangChain Tool-Calling Autonomous Agent (gpt-4o-mini &bull; Multi-Tool Scratchpad &bull; Dual Memory)</div>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_scan, tab_practice, tab_chat, tab_safety = st.tabs([
    "🔍 1. Check a Message or Link",
    "🎯 2. Practice Spotting Scams",
    "💬 3. Ask ScamGuard AI",
    "🤖 4. Agent Architecture & Safety",
])

# ===========================================================================
# TAB 1: REAL-WORLD MESSAGE & LINK SCANNER (Weighted Multi-Level Scoring)
# ===========================================================================
with tab_scan:
    render_pipeline_location_banner("Real-World Verification Pipeline")
    st.markdown("### Paste Any Suspicious Text, Email, Link, or Phone Number")
    st.write(
        "Received a strange text message, voicemail, or email? Paste it in the box below and click **Check If This Is Safe**. "
        "Our **LangChain Tool-Calling Agent** orchestrates pattern extraction, searches official **FTC and AARP** scam alerts, and weighs context before giving plain-English guidance."
    )

    st.markdown("**Try a quick example:**")
    ex_col1, ex_col2, ex_col3 = st.columns(3)
    with ex_col1:
        st.button(
            "📱 Fake Bank Text",
            use_container_width=True,
            on_click=set_scanner_example,
            args=(
                "URGENT: Your Chase bank account is locked due to suspicious activity. "
                "Verify your account immediately at http://fake-bank-alert.com or call 1-800-555-0199.",
            ),
        )
    with ex_col2:
        st.button(
            "🏛️ Fake IRS Arrest Call",
            use_container_width=True,
            on_click=set_scanner_example,
            args=(
                "Final Notice from IRS: An arrest warrant has been issued in your name. "
                "Purchase $1,000 in Target gift cards immediately to avoid police arrest.",
            ),
        )
    with ex_col3:
        st.button(
            "✉️ Safe Family Message",
            use_container_width=True,
            on_click=set_scanner_example,
            args=(
                "Hi Mom! Just checking in to see if you are still free for Sunday dinner at 5 PM. Love you!",
            ),
        )

    # Directly bound to st.session_state.scanner_text via key="scanner_text"
    msg_to_check = st.text_area(
        "Message or link to inspect:",
        key="scanner_text",
        height=140,
        placeholder="Example: 'URGENT: Your bank account is locked. Click http://verify-now.com...'",
    )

    btn_col1, btn_col2 = st.columns([3, 1])
    with btn_col1:
        scan_clicked = st.button("🔍 Check If This Is Safe", type="primary", use_container_width=True)
    with btn_col2:
        st.button("Clear Box", use_container_width=True, on_click=clear_scanner_box)

    if scan_clicked:
        t_guard_start = time.perf_counter()
        is_valid, validation_msg = validate_and_screen_input(msg_to_check)
        t_guard = round((time.perf_counter() - t_guard_start) * 1000, 1)

        if not is_valid:
            st.session_state.last_scan_result = None
            st.error(validation_msg)
        else:
            t_router_start = time.perf_counter()
            detected_intent = classify_user_intent(msg_to_check) if CORE_AVAILABLE else "Real-World Lookup"
            practice_kws = ["simulate", "practice", "roleplay", "test me", "pretend", "scenario"]
            matched_kws = [kw for kw in practice_kws if kw in msg_to_check.lower()]
            t_router = round((time.perf_counter() - t_router_start) * 1000, 1)

            tool_logs = []
            t_agent_start = time.perf_counter()

            with st.status("Running 5-Stage Agent Verification Pipeline...", expanded=st.session_state.xray_mode) as status:
                st.write("✅ **Stage 1 (Pre-Agent PII & Safety Guard):** Passed SSN/card/abuse boundary screening.")
                st.write(f"🧭 **Stage 2 (Intent Router):** Routed input to **{detected_intent}**.")

                # Step A: Tool 2 (Safety Analyzer)
                safety_result = analyze_safety(msg_to_check)
                tool_logs.append({
                    "tool": "SafetyAnalyzer (Pre-Scan Evidence)",
                    "input": msg_to_check,
                    "output": str(safety_result),
                    "source": "src/tools/safety_analyzer.py",
                })
                st.write(f"🛠️ **Stage 3a (Tool Evidence — `SafetyAnalyzer`):** Extracted {len(safety_result.get('flags_detected', []))} indicator(s).")

                # Step B: Tool 1 (FTC/AARP Lookup with automatic JSON Fallback)
                lookup_result = lookup_scam_database(msg_to_check[:140])
                tool_logs.append({
                    "tool": "ScamDatabaseLookup (Threat Intelligence)",
                    "input": msg_to_check[:140],
                    "output": str(lookup_result),
                    "source": f"src/tools/scam_lookup.py ({lookup_result.get('status', 'fallback')})",
                })
                st.write(f"🌐 **Stage 3b (Tool Evidence — `ScamDatabaseLookup`):** Retrieved intelligence (`{lookup_result.get('status', 'fallback')}`).")

                # Step C: Stage 3 Core — LangChain Tool-Calling Agent Reasoning
                agent = load_cached_agent()
                ai_explanation = None
                agent_invoked_tools = []
                if agent and os.getenv("OPENAI_API_KEY"):
                    st.write("🤖 **Stage 3c (LangChain Tool-Calling Agent — `AgentExecutor`):** Executing scratchpad reasoning & context synthesis...")
                    try:
                        agent_out = agent.invoke({
                            "input": (
                                "A senior user asked you to check this message for scams. "
                                "Weigh all context carefully—distinguish between routine policy/service updates and genuine phishing or coercion. "
                                "Explain clearly in warm, plain, easy-to-read bullet points whether it is dangerous, "
                                "list any red flags, and give 2 simple safe actions they should take:\n\n"
                                f"Message: {msg_to_check}"
                            )
                        })
                        ai_explanation = agent_out.get("output")
                        for action, observation in agent_out.get("intermediate_steps", []):
                            t_name = getattr(action, "tool", "Tool")
                            agent_invoked_tools.append(t_name)
                            tool_logs.append({
                                "tool": f"AgentAutonomousCall -> {t_name}",
                                "input": getattr(action, "tool_input", ""),
                                "output": str(observation),
                                "source": "LangChain AgentExecutor (agent_scratchpad)",
                            })
                    except Exception:
                        ai_explanation = None

                # Step D: Weighted Risk Fusion with Agent Context Reconciliation
                weighted_risk = assess_weighted_risk(msg_to_check, safety_result, ai_explanation)
                st.write(
                    f"⚖️ **Stage 4–5 (Context Reconciliation & Verdict):** Score **{weighted_risk['risk_score']}/100** "
                    f"&rarr; Tier **{weighted_risk['risk_tier']}**."
                )

                t_agent = round((time.perf_counter() - t_agent_start) * 1000, 1)
                status.update(
                    label=f"Agent Pipeline Complete — {weighted_risk['risk_tier']} ({round(t_guard + t_router + t_agent, 1)} ms)",
                    state="complete",
                )

            responsibilities_executed = [
                "**Autonomous Tool Orchestration:** Evaluated message signals using `SafetyAnalyzer` and `ScamDatabaseLookup` (plus dynamic `AgentExecutor` tool calls: "
                + (f"`{', '.join(agent_invoked_tools)}`" if agent_invoked_tools else "answered directly from gathered evidence") + ").",
                "**Semantic Context Reconciliation:** Weighed syntactic cues against overall message intent to prevent false positives on legitimate service notices.",
                "**Senior-Adapted Output Synthesis:** Translated technical threat indicators into calm, plain-English action steps without jargon.",
                "**Conversational State Persistence:** Recorded the verification turn into `ConversationBufferMemory` for follow-up questions.",
            ]

            st.session_state.last_scan_result = {
                "weighted_risk": weighted_risk,
                "safety_result": safety_result,
                "lookup_result": lookup_result,
                "ai_explanation": ai_explanation,
                "detected_intent": detected_intent,
                "matched_kws": matched_kws,
                "timings_ms": {"guard": t_guard, "router": t_router, "agent": t_agent},
                "tool_logs": tool_logs,
                "responsibilities": responsibilities_executed,
            }

    # Render Persisted Scan Verdict (Clears cleanly when Clear Box is clicked)
    if st.session_state.last_scan_result:
        scan_data = st.session_state.last_scan_result
        wr = scan_data["weighted_risk"]
        flags = wr["flags_detected"]
        tier = wr["risk_tier"]

        pill_cls = "flag-pill" if tier in ("HIGH RISK", "CRITICAL THREAT") else "flag-pill-muted"
        pills_html = "".join([f'<span class="{pill_cls}">🔎 {f}</span>' for f in flags])
        indicators_block = (
            f"<p><strong>Keywords &amp; Signals Evaluated:</strong><br>{pills_html}</p>"
            if flags
            else "<p>No suspicious links, phone numbers, or pressure keywords detected.</p>"
        )

        st.markdown(
            f"""
            <div class="{wr['css_class']}">
                <div class="risk-badge">Risk Level: {tier} &bull; Weighted Score: {wr['risk_score']} / 100</div>
                <h3>{wr['headline']}</h3>
                <p><strong>{wr['action_summary']}</strong></p>
                {indicators_block}
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Detailed Plain-English AI Guidance
        st.markdown("#### 📋 Step-by-Step Guidance (Synthesized by ScamGuard Agent)")
        if scan_data["ai_explanation"]:
            st.markdown(scan_data["ai_explanation"])
        else:
            st.write(scan_data["safety_result"].get("message", ""))
            if tier in ("HIGH RISK", "CRITICAL THREAT", "CAUTION"):
                st.markdown(
                    "- **Stop & Pause:** Never rush when a message mentions urgency, links, or account changes.\n"
                    "- **Verify Independently:** Open your browser or call the official number on the back of your bank card instead of using links in the message."
                )

        # Live Threat Intelligence & Fallback Transparency Panel
        lookup_result = scan_data["lookup_result"]
        source_label = (
            "🌐 Live FTC & AARP Threat Search (Tavily API)"
            if lookup_result.get("status") == "success"
            else "📂 Offline Verified Scam Database (Automatic Fallback Active)"
        )
        with st.expander(f"🔎 Threat Intelligence Tool Output: {source_label}", expanded=True):
            st.write(lookup_result.get("data", ""))

        # Full Under-the-Hood Agent Pipeline Trace
        render_pipeline_trace(
            trace_title="Message & Link Verification",
            intent_label=scan_data["detected_intent"],
            matched_keywords=scan_data["matched_kws"],
            timings_ms=scan_data["timings_ms"],
            tool_logs=scan_data["tool_logs"],
            memory_snapshot={
                "agent_type": "LangChain Tool-Calling Agent (gpt-4o-mini)",
                "pipeline_stage": "Stage 3 (Cognitive Orchestration Core)",
                "weighted_risk_score": wr["risk_score"],
                "risk_tier": wr["risk_tier"],
                "lookup_source": lookup_result.get("status", "fallback"),
                "rl_session_state": st.session_state.user_state.get_summary(),
            },
            agent_responsibilities=scan_data["responsibilities"],
            risk_assessment=wr,
        )

# ===========================================================================
# TAB 2: INTERACTIVE SIMULATION & ADAPTIVE TRAINING (Stream 3 RL Loop)
# ===========================================================================
with tab_practice:
    render_pipeline_location_banner("Adaptive Pedagogical Training Loop")
    current_level = st.session_state.user_state.current_difficulty
    st.markdown(f"### 🎯 Interactive Practice Mode — Level: **{current_level}**")
    st.write(
        "Practice spotting real-world scams in a safe, risk-free environment. "
        "Here, the agent pairs with our **Adaptive Reinforcement Learning (`UserSessionState`)** policy to track your accuracy and automatically scale difficulty."
    )

    scenario = TRAINING_SCENARIOS[st.session_state.scenario_idx % len(TRAINING_SCENARIOS)]

    st.markdown(
        f"""
        <div class="scenario-box">
            <div class="scenario-meta">
                Scenario #{scenario['id']} &bull; Category: {scenario['category']} ({scenario['channel']}) &bull; Tier: {scenario['difficulty']}
            </div>
            <p style="font-size:1.12em; font-weight:600; margin:0;">"{scenario['message']}"</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Hint Button (Tracks hints_used in UserSessionState)
    hint_col1, hint_col2 = st.columns([2, 3])
    with hint_col1:
        if st.button("💡 Need a Hint?", use_container_width=True):
            if st.session_state.current_hints_shown < len(scenario["hints"]):
                st.session_state.current_hints_shown += 1
                st.session_state.user_state.hints_used += 1
                st.rerun()
            else:
                st.info("You have viewed all available hints for this scenario!")

    if st.session_state.current_hints_shown > 0:
        for h_idx in range(st.session_state.current_hints_shown):
            st.warning(f"**Hint {h_idx + 1}:** {scenario['hints'][h_idx]}")

    # Senior-Friendly Multiple Choice Response Options
    st.markdown("#### What is the safest action to take?")
    options = [scenario["safe_choice"]] + scenario["distractors"]
    shift = scenario["id"] % len(options)
    ordered_options = options[shift:] + options[:shift]

    selected_action = st.radio(
        "Choose your response below:",
        options=ordered_options,
        key=f"radio_scenario_{scenario['id']}",
    )

    if st.button("✅ Submit My Answer", type="primary", use_container_width=True):
        prev_level = st.session_state.user_state.current_difficulty
        is_correct = (selected_action == scenario["safe_choice"])

        # Update Reinforcement Learning / Adaptive Difficulty State
        st.session_state.user_state.update_performance(passed=is_correct, hints_used=0)
        new_level = st.session_state.user_state.current_difficulty

        st.session_state.scenario_feedback = {
            "passed": is_correct,
            "leveled_up": is_correct and (new_level != prev_level),
            "prev_level": prev_level,
            "new_level": new_level,
            "safe_choice": scenario["safe_choice"],
            "explanation": scenario["explanation"],
            "red_flags": scenario["red_flags"],
        }

    # Render Feedback, Reward Reinforcement & RL Policy Trace
    if st.session_state.scenario_feedback:
        fb = st.session_state.scenario_feedback
        if fb["passed"]:
            if fb["leveled_up"]:
                st.balloons()
                st.success(f"🎉 **LEVEL UP!** You advanced to **{fb['new_level']}** difficulty!")
            st.markdown(
                f"""
                <div class="verdict-safe">
                    <h3>🌟 Great Job! You Spotted the Scam!</h3>
                    <p>{fb['explanation']}</p>
                    <p><strong>Key Red Flags You Caught:</strong> {', '.join(fb['red_flags'])}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f"""
                <div class="verdict-danger">
                    <h3>🛡️ Careful — That Choice Would Put You at Risk</h3>
                    <p><strong>Safest Action:</strong> {fb['safe_choice']}</p>
                    <p>{fb['explanation']}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with st.expander("🔬 Under-the-Hood Reinforcement Learning & Agent Adaptation Trace", expanded=st.session_state.xray_mode):
            st.markdown(
                f"""
                <div style="background:#0F172A; color:#F8FAFC; border:1px solid #334155; padding:0.95rem 1.15rem; border-radius:10px; font-family:monospace; font-size:0.86em; margin-bottom:0.85rem;">
                    <strong style="color:#34D399;">RL ADAPTIVE POLICY &amp; AGENT STATE UPDATE:</strong><br>
                    [User Action Evaluated: {'PASS (+1 Reward)' if fb['passed'] else 'FAIL (0 Reward)'}] &rarr;
                    [Threshold Policy Check: Score={st.session_state.user_state.score}] &rarr;
                    [Difficulty Tier: {fb.get('prev_level', current_level)} &rarr; {fb['new_level']}]
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.write("**Agent Pedagogical Responsibility:** Evaluates user responses, logs hint reliance, and updates `UserSessionState` (`score >= 3` advances `Beginner -> Intermediate`; `score >= 6` advances `Intermediate -> Advanced`).")
            st.json({
                "session_summary": st.session_state.user_state.get_summary(),
                "recent_history": st.session_state.user_state.history[-3:],
            })

        if st.button("➡️ Next Training Scenario", type="primary", use_container_width=True):
            st.session_state.scenario_idx += 1
            st.session_state.current_hints_shown = 0
            st.session_state.scenario_feedback = None
            st.rerun()

# ===========================================================================
# TAB 3: CONVERSATIONAL AI ASSISTANT (Autonomous Agent Reasoning Loop)
# ===========================================================================
with tab_chat:
    render_pipeline_location_banner("Autonomous Conversational & Roleplay Agent")
    st.markdown("### 💬 Chat Directly With ScamGuard AI")
    st.write(
        "Type any question below. **Stage 2 (Intent Router)** classifies your request, and **Stage 3 (LangChain Tool-Calling Agent)** autonomously decides whether to invoke tools, look up live FTC/AARP alerts, or run a safe practice roleplay."
    )

    q_col1, q_col2 = st.columns(2)
    quick_prompt = None
    with q_col1:
        if st.button("🎭 'Pretend to be a grandchild scammer'", use_container_width=True):
            quick_prompt = "Can we practice a scenario where someone pretends to be my grandchild?"
    with q_col2:
        if st.button("🔎 'What is a Medicare card scam?'", use_container_width=True):
            quick_prompt = "Can you explain how Medicare card scams work and how to stay safe?"

    for msg in st.session_state.chat_messages:
        with st.chat_message(msg["role"]):
            if msg.get("intent"):
                st.caption(f"🧭 **Stage 2 Intent Router:** `{msg['intent']}` | 🤖 **Stage 3 Agent:** `LangChain Tool-Calling Agent`")
            st.markdown(msg["content"])

    typed_prompt = st.chat_input("Ask a safety question or type 'Practice a scam scenario'...")
    active_prompt = quick_prompt or typed_prompt

    if active_prompt:
        t_guard_start = time.perf_counter()
        ok, screen_msg = validate_and_screen_input(active_prompt)
        t_guard = round((time.perf_counter() - t_guard_start) * 1000, 1)

        if not ok:
            st.error(screen_msg)
        else:
            t_router_start = time.perf_counter()
            detected_intent = classify_user_intent(active_prompt) if CORE_AVAILABLE else (
                "Practice Mode" if any(k in active_prompt.lower() for k in ["practice", "simulate", "pretend", "scenario"]) else "Real-World Lookup"
            )
            practice_kws = ["simulate", "practice", "roleplay", "test me", "pretend", "scenario"]
            matched_kws = [kw for kw in practice_kws if kw in active_prompt.lower()]
            t_router = round((time.perf_counter() - t_router_start) * 1000, 1)

            st.session_state.chat_messages.append({"role": "user", "content": active_prompt})
            with st.chat_message("user"):
                st.markdown(active_prompt)

            with st.chat_message("assistant"):
                st.caption(f"🧭 **Stage 2 Intent Router:** `{detected_intent}` | 🤖 **Stage 3 Agent:** `LangChain Tool-Calling Agent`")
                tool_logs = []
                t_agent_start = time.perf_counter()

                with st.status("Running ScamGuard Autonomous Agent Pipeline...", expanded=st.session_state.xray_mode) as status:
                    st.write("✅ **Stage 1 (PII Guard):** Input passed safety & privacy screening.")
                    st.write(f"🧭 **Stage 2 (Intent Router):** Classified as **{detected_intent}**.")
                    st.write("🤖 **Stage 3 (LangChain `AgentExecutor` — `gpt-4o-mini`):** Reasoning over `chat_history` & `agent_scratchpad`...")

                    agent = load_cached_agent()
                    if agent and os.getenv("OPENAI_API_KEY"):
                        try:
                            res = agent.invoke({"input": active_prompt})
                            reply_text = res.get("output", "I'm ready to help you stay safe online.")

                            # Extract exact LangChain intermediate tool calls
                            for action, observation in res.get("intermediate_steps", []):
                                tool_name = getattr(action, "tool", "UnknownTool")
                                tool_logs.append({
                                    "tool": tool_name,
                                    "input": getattr(action, "tool_input", ""),
                                    "output": str(observation),
                                    "source": "LangChain AgentExecutor (Autonomous Tool Selection)",
                                })
                                st.write(f"🛠️ **Stage 3b (Autonomous Tool Call):** Agent selected **`{tool_name}`** and ingested observation.")
                        except Exception as err:
                            fallback_data = lookup_scam_database(active_prompt)
                            tool_logs.append({
                                "tool": "ScamDatabaseLookup (Fallback)",
                                "input": active_prompt,
                                "output": str(fallback_data),
                                "source": f"Exception Fallback ({type(err).__name__})",
                            })
                            reply_text = (
                                f"I used my offline safety database to help you:\n\n{fallback_data.get('data')}"
                            )
                    else:
                        fallback_data = lookup_scam_database(active_prompt)
                        tool_logs.append({
                            "tool": "ScamDatabaseLookup (Offline Mode)",
                            "input": active_prompt,
                            "output": str(fallback_data),
                            "source": "Offline Local JSON",
                        })
                        reply_text = (
                            f"**[{detected_intent}]** Here is verified safety guidance:\n\n{fallback_data.get('data')}"
                        )

                    t_agent = round((time.perf_counter() - t_agent_start) * 1000, 1)
                    st.write("🧠 **Stage 4 (Memory Sync):** Saved turn to `ConversationBufferMemory`.")
                    status.update(label=f"Agent Pipeline Complete ({round(t_guard + t_router + t_agent, 1)} ms)", state="complete")

                st.markdown(reply_text)

                buffer_turns = 0
                if agent and hasattr(agent, "memory") and hasattr(agent.memory, "chat_memory"):
                    buffer_turns = len(agent.memory.chat_memory.messages)

                chat_responsibilities = [
                    f"**Dynamic Mode Execution ({detected_intent}):** Adapted persona between calm security advisor and interactive scam roleplay trainer.",
                    "**Autonomous Tool Routing:** Evaluated whether external threat intelligence (`ScamDatabaseLookup` / `SafetyAnalyzer`) was needed ("
                    + (f"invoked `{', '.join([t['tool'] for t in tool_logs])}`" if tool_logs else "answered directly from memory without extra latency") + ").",
                    "**Multi-Turn Context Retention:** Appended user input and agent response to `ConversationBufferMemory` (`chat_history`).",
                ]

                render_pipeline_trace(
                    trace_title="Conversational Agent Turn",
                    intent_label=detected_intent,
                    matched_keywords=matched_kws,
                    timings_ms={"guard": t_guard, "router": t_router, "agent": t_agent},
                    tool_logs=tool_logs,
                    memory_snapshot={
                        "agent_type": "LangChain Tool-Calling Agent (gpt-4o-mini)",
                        "pipeline_stage": "Stage 3 (Cognitive Orchestration Core)",
                        "conversation_buffer_messages": buffer_turns,
                        "rl_session_state": st.session_state.user_state.get_summary(),
                    },
                    agent_responsibilities=chat_responsibilities,
                )

                st.session_state.chat_messages.append({
                    "role": "assistant",
                    "intent": detected_intent,
                    "content": reply_text,
                })

# ===========================================================================
# TAB 4: AGENT ARCHITECTURE BLUEPRINT, FLOWCHART & SAFETY CHARTER
# ===========================================================================
with tab_safety:
    st.markdown("### 🤖 AI Agent Architecture Blueprint & System Pipeline")
    st.write(
        "ScamGuard AI is engineered around an **autonomous tool-calling agent architecture** rather than a static prompt wrapper or rigid rule script. "
        "Below is the exact breakdown of **what agent is implemented**, **where it sits in the pipeline**, and **what it is responsible for**."
    )

    # 3-Column Agent Blueprint Answering the Professor's 3 Core Questions
    b_col1, b_col2, b_col3 = st.columns(3)
    with b_col1:
        st.markdown(
            """
            <div class="agent-card">
                <h4>1. What Kind of Agent?</h4>
                <p><strong>Tool-Calling Autonomous Agent (ReAct-Style Loop)</strong></p>
                <ul>
                    <li><strong>Framework:</strong> LangChain <code>create_tool_calling_agent</code> + <code>AgentExecutor</code></li>
                    <li><strong>Reasoning LLM:</strong> OpenAI <code>gpt-4o-mini</code> (<code>temperature=0.3</code>)</li>
                    <li><strong>Loop Pattern:</strong> Iterative <em>Reason &rarr; Tool Action &rarr; Observation &rarr; Synthesize</em> via <code>agent_scratchpad</code></li>
                    <li><strong>Memory:</strong> Hybrid <code>ConversationBufferMemory</code> + Pydantic <code>UserSessionState</code></li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with b_col2:
        st.markdown(
            """
            <div class="agent-card">
                <h4>2. Where in the Pipeline?</h4>
                <p><strong>Stage 3: Cognitive Orchestration Core</strong></p>
                <ul>
                    <li><strong>Upstream (Stages 1–2):</strong> Sits <em>after</em> deterministic PII/safety guardrails and intent classification.</li>
                    <li><strong>Lateral (Tools):</strong> Governs bidirectional calls to <code>SafetyAnalyzer</code> and <code>ScamDatabaseLookup</code>.</li>
                    <li><strong>Downstream (Stages 4–5):</strong> Feeds reconciled findings into dual memory and accessible 4-tier UI verdicts.</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with b_col3:
        st.markdown(
            """
            <div class="agent-card">
                <h4>3. Agent Responsibilities</h4>
                <p><strong>4 Core Autonomous Duties</strong></p>
                <ul>
                    <li><strong>Dynamic Tool Selection:</strong> Decides which tools to invoke and with what arguments.</li>
                    <li><strong>Multi-Step Evidence Fusion:</strong> Combines regex patterns, FTC/AARP search data, and chat history.</li>
                    <li><strong>False-Positive Reconciliation:</strong> Distinguishes benign policy updates from genuine phishing coercion.</li>
                    <li><strong>Senior-Friendly Coaching:</strong> Delivers calm, jargon-free guidance or adaptive roleplay.</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("#### 🗺️ End-to-End Agent Execution Pipeline Flowchart")
    st.graphviz_chart(
        """
        digraph ScamGuard {
            rankdir=LR;
            bgcolor="transparent";
            node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11, color="#2563EB", fillcolor="#1E293B", fontcolor="#F8FAFC"];
            edge [color="#60A5FA", penwidth=1.6, fontname="Helvetica", fontsize=10, fontcolor="#94A3B8"];

            User [label="Senior User Input\n(Streamlit Web UI)", fillcolor="#0F2942", color="#93C5FD"];
            Guard [label="STAGE 1: PII & Safety Guard\n(Blocks SSN / Card / Abuse)", fillcolor="#7F1D1D", color="#FCA5A5"];
            Router [label="STAGE 2: Intent Classifier\n(Practice vs. Lookup)"];
            Agent [label="STAGE 3: LangChain Tool-Calling Agent\n(create_tool_calling_agent | gpt-4o-mini)\n[Autonomous Scratchpad & Context Core]", fillcolor="#1D4ED8", color="#93C5FD", penwidth=2.5];
            Tool1 [label="TOOL A: ScamDatabaseLookup\n(Tavily FTC/AARP + JSON Fallback)", fillcolor="#312E81", color="#A5B4FC"];
            Tool2 [label="TOOL B: SafetyAnalyzer\n(Weighted Multi-Factor Scorer 0-100)", fillcolor="#312E81", color="#A5B4FC"];
            Memory [label="STAGE 4: Dual Memory & RL Policy\n(BufferMemory + UserSessionState)", fillcolor="#064E3B", color="#6EE7B7"];
            Output [label="STAGE 5: 4-Tier Verdict & Guidance\n+ Live X-Ray Pipeline Trace", fillcolor="#0F2942", color="#93C5FD"];

            User -> Guard [label="Raw Input"];
            Guard -> Router [label="Screened"];
            Router -> Agent [label="Routed Intent"];
            Agent -> Tool1 [label="Action: Query"];
            Tool1 -> Agent [label="Observation"];
            Agent -> Tool2 [label="Action: Scan"];
            Tool2 -> Agent [label="Observation"];
            Agent -> Memory [label="State Sync"];
            Memory -> Output [label="Reconciled Output"];
        }
        """
    )

    st.markdown("---")
    st.markdown("### 🛡️ Safety Charter & Strict Operational Boundaries")
    col_s1, col_s2 = st.columns(2)
    with col_s1:
        st.markdown("#### ✅ What ScamGuard AI Does")
        st.markdown(
            "- **Weighs multiple threat signals** into 4 calibrated tiers (`Low Risk`, `Caution`, `High Risk`, `Critical Threat`).\n"
            "- **Searches live FTC & AARP scam advisories** with automatic offline JSON fallback.\n"
            "- **Provides safe roleplay training** that adapts difficulty as your confidence grows.\n"
            "- **Exposes live agent reasoning & tool calls** via Professor X-Ray Mode."
        )
    with col_s2:
        st.markdown("#### 🚫 Strict Safety Boundaries")
        st.markdown(
            "- **Never asks for personal secrets:** Never type real Social Security Numbers, passwords, or bank PINs.\n"
            "- **Automatic PII Blocking:** Blocks messages containing SSN or credit card formats before processing.\n"
            "- **Not a substitute for 911 or your bank:** Always call official numbers on the back of your card for real account freezes."
        )

    st.markdown("---")
    st.markdown("#### 🎓 Course Project Information (ITAI 2376 - Section 14562)")
    st.markdown(
        "- **Project Title:** ScamGuard AI — Interactive Learning Companion & Security Assistant for Seniors (Option 4)\n"
        "- **Team Name:** Data Proxy\n"
        "- **Agent Stack:** LangChain Tool-Calling Agent (`gpt-4o-mini`), Intent Router, Tavily Search API + JSON Fallback, Weighted Safety Analyzer, Pydantic Adaptive Memory\n"
        "- **Group Members:** Brandon Matias, Elijah Raines, Jonah Joseph, Fifehanmi Ogedengbe, and Justin Davis"
    )
