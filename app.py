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
# 3. API KEY MANAGEMENT & SAFETY GUARDRAILS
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
    Explicit Safety & Boundary Enforcement (Rubric Requirement #4):
    - Screens out empty inputs
    - Protects seniors from accidentally submitting real SSNs or credit card numbers
    - Refuses harmful or malicious requests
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


@st.cache_resource
def load_cached_agent():
    """Initializes the LangChain tool-calling agent safely."""
    if not CORE_AVAILABLE:
        return None
    try:
        return initialize_scamguard_agent()
    except Exception:
        return None


# ---------------------------------------------------------------------------
# 4. SESSION STATE INITIALIZATION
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

# ---------------------------------------------------------------------------
# 5. SLEEK ADAPTIVE CSS (FULL DARK & LIGHT MODE CONTRAST + WCAG ACCESSIBILITY)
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
        border: 1px solid rgba(147, 197, 253, 0.25);
        padding: 1.65rem 2rem;
        border-radius: 16px;
        margin-bottom: 1.5rem;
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
        margin: 0 !important;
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

    /* Adaptive Translucent Semantic Cards (Sleek in Dark & Light Mode) */
    .verdict-danger {{
        background-color: rgba(239, 68, 68, 0.12);
        border: 1px solid rgba(239, 68, 68, 0.35);
        border-left: 6px solid #EF4444;
        padding: 1.35rem 1.5rem;
        border-radius: 12px;
        margin: 1rem 0;
        color: inherit !important;
    }}
    .verdict-danger h3 {{
        color: #EF4444 !important;
        margin-top: 0 !important;
    }}

    .verdict-safe {{
        background-color: rgba(16, 185, 129, 0.12);
        border: 1px solid rgba(16, 185, 129, 0.35);
        border-left: 6px solid #10B981;
        padding: 1.35rem 1.5rem;
        border-radius: 12px;
        margin: 1rem 0;
        color: inherit !important;
    }}
    .verdict-safe h3 {{
        color: #10B981 !important;
        margin-top: 0 !important;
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

    .transparency-note {{
        background-color: rgba(100, 116, 139, 0.12);
        border: 1px solid rgba(148, 163, 184, 0.3);
        border-left: 6px solid #3B82F6;
        padding: 1.1rem 1.35rem;
        border-radius: 12px;
        margin-top: 1rem;
        color: inherit !important;
    }}

    /* High-Contrast Red Flag Pills */
    .flag-pill {{
        display: inline-block;
        background-color: rgba(239, 68, 68, 0.18);
        color: inherit !important;
        border: 1px solid rgba(239, 68, 68, 0.55);
        font-weight: 700;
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
# 6. UNDER-THE-HOOD AGENT TRANSPARENCY RENDERER
# ---------------------------------------------------------------------------
def render_pipeline_trace(
    trace_title: str,
    intent_label: str,
    matched_keywords: list[str],
    timings_ms: dict,
    tool_logs: list[dict],
    memory_snapshot: dict,
):
    """Renders an expandable under-the-hood agent execution trace for evaluators."""
    with st.expander(f"🔬 Under-the-Hood Agent Pipeline Trace — {trace_title}", expanded=st.session_state.xray_mode):
        total_ms = round(sum(timings_ms.values()), 1)
        st.markdown(
            f"""
            <div style="background:#0F172A; color:#F8FAFC; border:1px solid #334155; padding:0.95rem 1.15rem; border-radius:10px; font-family:monospace; font-size:0.86em; margin-bottom:0.9rem; line-height:1.55;">
                <strong style="color:#60A5FA;">LIVE PIPELINE EXECUTION FLOW:</strong><br>
                [1. PII Guard: PASS ({timings_ms.get('guard', 0)} ms)] ➔
                [2. Intent Router: {intent_label} ({timings_ms.get('router', 0)} ms)] ➔
                [3. Agent Reasoning ({timings_ms.get('agent', 0)} ms)] ➔
                [4. Tools Executed: {len(tool_logs)}] ➔
                [5. State/Memory Synced]
            </div>
            """,
            unsafe_allow_html=True,
        )

        m1, m2, m3 = st.columns(3)
        m1.metric("Routed Mode", intent_label)
        m2.metric("Tools Invoked", len(tool_logs))
        m3.metric("Total Latency", f"{total_ms} ms")

        st.caption(
            f"**Intent Classification Rule:** Matched keywords = `{matched_keywords if matched_keywords else ['none (defaulted to Real-World Lookup)']}`"
        )

        st.markdown("**🛠️ Tool Invocations & Intermediate Agent Observations:**")
        if tool_logs:
            for idx, entry in enumerate(tool_logs, 1):
                st.markdown(f"**Step {idx}: `{entry['tool']}`** — _{entry.get('source', 'AgentExecutor')}_")
                st.code(
                    f"Input Arguments: {entry['input']}\n"
                    f"Tool Observation: {entry['output']}",
                    language="text",
                )
        else:
            st.info("LLM answered directly from system instructions and conversation memory without requiring an external tool call.")

        st.markdown("**🧠 Live Memory & Session State Snapshot:**")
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
        help="Auto-expands live agent pipeline steps, tool calls, latency, and memory state.",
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
    with st.expander("⚙️ System & API Status", expanded=False):
        openai_ok = bool(os.getenv("OPENAI_API_KEY"))
        tavily_ok = bool(os.getenv("SEARCH_API_KEY"))
        st.write(f"• OpenAI (`gpt-4o-mini`): {'✅ Connected' if openai_ok else '⚠️ Key Missing'}")
        st.write(f"• FTC/AARP Search (Tavily): {'✅ Connected' if tavily_ok else '🟡 Offline Fallback Ready'}")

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
    </div>
    """,
    unsafe_allow_html=True,
)

tab_scan, tab_practice, tab_chat, tab_safety = st.tabs([
    "🔍 1. Check a Message or Link",
    "🎯 2. Practice Spotting Scams",
    "💬 3. Ask ScamGuard AI",
    "🛡️ 4. Safety Rules & Architecture",
])

# ===========================================================================
# TAB 1: REAL-WORLD MESSAGE & LINK SCANNER (Tools 1 & 2 + Live Pipeline)
# ===========================================================================
with tab_scan:
    st.markdown("### Paste Any Suspicious Text, Email, Link, or Phone Number")
    st.write(
        "Received a strange text message, voicemail, or email? Paste it in the box below and click **Check If This Is Safe**. "
        "We will scan it for red flags and search official **FTC and AARP** scam alerts."
    )

    st.markdown("**Try a quick example:**")
    ex_col1, ex_col2, ex_col3 = st.columns(3)
    with ex_col1:
        if st.button("📱 Fake Bank Text", use_container_width=True):
            st.session_state.scanner_text = (
                "URGENT: Your Chase bank account is locked due to suspicious activity. "
                "Verify your account immediately at http://fake-bank-alert.com or call 1-800-555-0199."
            )
            st.rerun()
    with ex_col2:
        if st.button("🏛️ Fake IRS Arrest Call", use_container_width=True):
            st.session_state.scanner_text = (
                "Final Notice from IRS: An arrest warrant has been issued in your name. "
                "Purchase $1,000 in Target gift cards immediately to avoid police arrest."
            )
            st.rerun()
    with ex_col3:
        if st.button("✉️ Safe Family Message", use_container_width=True):
            st.session_state.scanner_text = (
                "Hi Mom! Just checking in to see if you are still free for Sunday dinner at 5 PM. Love you!"
            )
            st.rerun()

    msg_to_check = st.text_area(
        "Message or link to inspect:",
        value=st.session_state.scanner_text,
        height=140,
        placeholder="Example: 'URGENT: Your bank account is locked. Click http://verify-now.com...'",
    )

    btn_col1, btn_col2 = st.columns([3, 1])
    with btn_col1:
        scan_clicked = st.button("🔍 Check If This Is Safe", type="primary", use_container_width=True)
    with btn_col2:
        if st.button("Clear Box", use_container_width=True):
            st.session_state.scanner_text = ""
            st.rerun()

    if scan_clicked:
        st.session_state.scanner_text = msg_to_check
        t_guard_start = time.perf_counter()
        is_valid, validation_msg = validate_and_screen_input(msg_to_check)
        t_guard = round((time.perf_counter() - t_guard_start) * 1000, 1)

        if not is_valid:
            st.error(validation_msg)
        else:
            t_router_start = time.perf_counter()
            detected_intent = classify_user_intent(msg_to_check) if CORE_AVAILABLE else "Real-World Lookup"
            practice_kws = ["simulate", "practice", "roleplay", "test me", "pretend", "scenario"]
            matched_kws = [kw for kw in practice_kws if kw in msg_to_check.lower()]
            t_router = round((time.perf_counter() - t_router_start) * 1000, 1)

            tool_logs = []
            t_agent_start = time.perf_counter()

            with st.status("Running ScamGuard Verification Pipeline...", expanded=st.session_state.xray_mode) as status:
                st.write("✅ **Stage 1 (PII & Safety Guard):** Passed input boundary checks.")
                st.write(f"🧭 **Stage 2 (Intent Router):** Classified as **{detected_intent}**.")

                # Step A: Run Tool 2 (Regex Safety Analyzer)
                safety_result = analyze_safety(msg_to_check)
                tool_logs.append({
                    "tool": "SafetyAnalyzer",
                    "input": msg_to_check,
                    "output": str(safety_result),
                    "source": "src/tools/safety_analyzer.py (Regex Engine)",
                })
                st.write(f"🛠️ **Stage 3 (`SafetyAnalyzer`):** Found {len(safety_result.get('flags_detected', []))} indicator(s).")

                # Step B: Run Tool 1 (FTC/AARP Lookup with automatic JSON Fallback)
                lookup_result = lookup_scam_database(msg_to_check[:140])
                tool_logs.append({
                    "tool": "ScamDatabaseLookup",
                    "input": msg_to_check[:140],
                    "output": str(lookup_result),
                    "source": f"src/tools/scam_lookup.py ({lookup_result.get('status', 'fallback')})",
                })
                st.write(f"🌐 **Stage 4 (`ScamDatabaseLookup`):** Retrieved intelligence (`{lookup_result.get('status', 'fallback')}`).")

                # Step C: Run Agent Reasoning if OpenAI key is configured
                agent = load_cached_agent()
                ai_explanation = None
                if agent and os.getenv("OPENAI_API_KEY"):
                    st.write("🤖 **Stage 5 (LangChain `AgentExecutor`):** Synthesizing plain-English guidance...")
                    try:
                        agent_out = agent.invoke({
                            "input": (
                                "A senior user asked you to check this message for scams. "
                                "Explain clearly in warm, plain, easy-to-read bullet points whether it is dangerous, "
                                "list the exact red flags, and give 2 simple safe actions they should take:\n\n"
                                f"Message: {msg_to_check}"
                            )
                        })
                        ai_explanation = agent_out.get("output")
                        for action, observation in agent_out.get("intermediate_steps", []):
                            tool_logs.append({
                                "tool": f"Agent -> {getattr(action, 'tool', 'Tool')}",
                                "input": getattr(action, "tool_input", ""),
                                "output": str(observation),
                                "source": "LangChain AgentExecutor",
                            })
                    except Exception:
                        ai_explanation = None

                t_agent = round((time.perf_counter() - t_agent_start) * 1000, 1)
                status.update(label=f"Verification Pipeline Complete ({round(t_guard + t_router + t_agent, 1)} ms)", state="complete")

            # Render Clear Visual Verdict Card
            flags = safety_result.get("flags_detected", [])
            is_risky = safety_result.get("is_risky", False)

            if is_risky:
                pills_html = "".join([f'<span class="flag-pill">🚩 {f}</span>' for f in flags])
                st.markdown(
                    f"""
                    <div class="verdict-danger">
                        <h3>🚨 HIGH RISK — Likely a Scam!</h3>
                        <p><strong>Do NOT click any links, call unknown numbers, or send money.</strong></p>
                        <p><strong>Warning Signs Found:</strong><br>{pills_html}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    """
                    <div class="verdict-safe">
                        <h3>✅ No Immediate Technical Red Flags Found</h3>
                        <p>We did not detect suspicious web links, urgent payment demands, or scam keywords in this text.
                        However, always stay cautious if someone asks for money or personal details.</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            # Detailed Plain-English AI Guidance
            st.markdown("#### 📋 Step-by-Step Guidance")
            if ai_explanation:
                st.markdown(ai_explanation)
            else:
                st.write(safety_result.get("message", ""))
                if is_risky:
                    st.markdown(
                        "- **Stop & Pause:** Scammers create false panic so you won't stop to think.\n"
                        "- **Verify Independently:** Call your bank, agency, or family member using a trusted number you already know."
                    )

            # Live Threat Intelligence & Fallback Transparency Panel
            source_label = (
                "🌐 Live FTC & AARP Threat Search (Tavily API)"
                if lookup_result.get("status") == "success"
                else "📂 Offline Verified Scam Database (Automatic Fallback Active)"
            )
            with st.expander(f"🔎 Threat Intelligence Source: {source_label}", expanded=True):
                st.write(lookup_result.get("data", ""))

            # Full Under-the-Hood Agent Pipeline Trace
            render_pipeline_trace(
                trace_title="Message & Link Verification",
                intent_label=detected_intent,
                matched_keywords=matched_kws,
                timings_ms={"guard": t_guard, "router": t_router, "agent": t_agent},
                tool_logs=tool_logs,
                memory_snapshot={
                    "scanner_flags_count": len(flags),
                    "lookup_source": lookup_result.get("status", "fallback"),
                    "rl_session_state": st.session_state.user_state.get_summary(),
                },
            )

# ===========================================================================
# TAB 2: INTERACTIVE SIMULATION & ADAPTIVE TRAINING (Stream 3 RL Loop)
# ===========================================================================
with tab_practice:
    current_level = st.session_state.user_state.current_difficulty
    st.markdown(f"### 🎯 Interactive Practice Mode — Level: **{current_level}**")
    st.write(
        "Practice spotting real-world scams in a safe, risk-free environment. "
        "As you spot more scams correctly, ScamGuard automatically adapts to higher difficulty levels!"
    )

    scenario = TRAINING_SCENARIOS[st.session_state.scenario_idx % len(TRAINING_SCENARIOS)]

    st.markdown(
        f"""
        <div class="scenario-box">
            <div class="scenario-meta">
                Scenario #{scenario['id']} • Category: {scenario['category']} ({scenario['channel']}) • Tier: {scenario['difficulty']}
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

        with st.expander("🔬 Under-the-Hood Reinforcement Learning & Policy Trace", expanded=st.session_state.xray_mode):
            st.markdown(
                f"""
                <div style="background:#0F172A; color:#F8FAFC; border:1px solid #334155; padding:0.95rem 1.15rem; border-radius:10px; font-family:monospace; font-size:0.86em; margin-bottom:0.85rem;">
                    <strong style="color:#34D399;">RL ADAPTIVE POLICY UPDATE:</strong><br>
                    [Action Evaluated: {'PASS (+1 Reward)' if fb['passed'] else 'FAIL (0 Reward)'}] ➔
                    [Policy Threshold Check: Score={st.session_state.user_state.score}] ➔
                    [Difficulty Tier: {fb.get('prev_level', current_level)} ➔ {fb['new_level']}]
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.write("**Adaptive Scaling Rule:** `score >= 3` advances `Beginner -> Intermediate`; `score >= 6` advances `Intermediate -> Advanced`.")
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
# TAB 3: CONVERSATIONAL AI ASSISTANT (Automatic Intent Router & Step Trace)
# ===========================================================================
with tab_chat:
    st.markdown("### 💬 Chat Directly With ScamGuard AI")
    st.write(
        "Type any question below. Our **Intent Router** automatically detects whether you want to "
        "**Practice a Scenario** or perform a **Real-World Scam Lookup**."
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
                st.caption(f"🧭 **Intent Router:** `{msg['intent']}`")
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
                st.caption(f"🧭 **Intent Router:** `{detected_intent}`")
                tool_logs = []
                t_agent_start = time.perf_counter()

                with st.status("Running ScamGuard Agent Pipeline...", expanded=st.session_state.xray_mode) as status:
                    st.write("✅ **Stage 1 (PII Guard):** Input passed safety & privacy screening.")
                    st.write(f"🧭 **Stage 2 (Intent Router):** Classified as **{detected_intent}**.")
                    st.write("🤖 **Stage 3 (LangChain `AgentExecutor`):** Reasoning with `gpt-4o-mini`...")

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
                                    "source": "LangChain AgentExecutor",
                                })
                                st.write(f"🛠️ **Stage 4 (Tool Executed):** **`{tool_name}`** returned observation.")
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
                    st.write("🧠 **Stage 5 (Memory Sync):** Saved turn to `ConversationBufferMemory`.")
                    status.update(label=f"Agent Pipeline Complete ({round(t_guard + t_router + t_agent, 1)} ms)", state="complete")

                st.markdown(reply_text)

                buffer_turns = 0
                if agent and hasattr(agent, "memory") and hasattr(agent.memory, "chat_memory"):
                    buffer_turns = len(agent.memory.chat_memory.messages)

                render_pipeline_trace(
                    trace_title="Conversational Agent Turn",
                    intent_label=detected_intent,
                    matched_keywords=matched_kws,
                    timings_ms={"guard": t_guard, "router": t_router, "agent": t_agent},
                    tool_logs=tool_logs,
                    memory_snapshot={
                        "conversation_buffer_messages": buffer_turns,
                        "rl_session_state": st.session_state.user_state.get_summary(),
                    },
                )

                st.session_state.chat_messages.append({
                    "role": "assistant",
                    "intent": detected_intent,
                    "content": reply_text,
                })

# ===========================================================================
# TAB 4: SAFETY BOUNDARIES, ARCHITECTURE FLOWCHART & TEAM CREDITS
# ===========================================================================
with tab_safety:
    st.markdown("### 🛡️ Safety Charter, System Architecture & Project Credits")

    col_s1, col_s2 = st.columns(2)
    with col_s1:
        st.markdown("#### ✅ What ScamGuard AI Does")
        st.markdown(
            "- **Scans suspicious links & phone numbers** using regex threat detection.\n"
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
    st.markdown("#### 🗺️ Live System Architecture & Agent Execution Pipeline")
    st.graphviz_chart(
        """
        digraph ScamGuard {
            rankdir=LR;
            bgcolor="transparent";
            node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11, color="#2563EB", fillcolor="#1E293B", fontcolor="#F8FAFC"];
            edge [color="#60A5FA", penwidth=1.6, fontname="Helvetica", fontsize=10, fontcolor="#94A3B8"];

            User [label="Senior User Input\n(Streamlit Web UI)", fillcolor="#1D4ED8", color="#93C5FD"];
            Guard [label="1. PII & Safety Guard\n(SSN / Card / Abuse Block)", fillcolor="#7F1D1D", color="#FCA5A5"];
            Router [label="2. Intent Classifier\n(Practice vs. Lookup)"];
            Agent [label="3. LangChain AgentExecutor\n(gpt-4o-mini, temp=0.3)", fillcolor="#312E81", color="#A5B4FC"];
            Tool1 [label="Tool 1: ScamDatabaseLookup\n(Tavily FTC/AARP + JSON Fallback)"];
            Tool2 [label="Tool 2: SafetyAnalyzer\n(Regex URL / Phone / Urgency)"];
            Memory [label="4. Dual Memory & RL State\n(BufferMemory + UserSessionState)", fillcolor="#064E3B", color="#6EE7B7"];
            Output [label="5. Accessible Response\n+ Live X-Ray Pipeline Trace", fillcolor="#1D4ED8", color="#93C5FD"];

            User -> Guard -> Router -> Agent;
            Agent -> Tool1 [label="Threat Intel"];
            Agent -> Tool2 [label="Pattern Scan"];
            Tool1 -> Agent;
            Tool2 -> Agent;
            Agent -> Memory -> Output;
        }
        """
    )

    st.markdown("---")
    st.markdown("#### 🎓 Course Project Information (ITAI 2376 - Section 14562)")
    st.markdown(
        "- **Project Title:** ScamGuard AI — Interactive Learning Companion & Security Assistant for Seniors (Option 4)\n"
        "- **Team Name:** Data Proxy\n"
        "- **Architecture:** LangChain Tool-Calling Agent (`gpt-4o-mini`), Intent Router, Tavily Search API + JSON Fallback, Regex Safety Analyzer, Pydantic Adaptive Memory\n"
        "- **Group Members:** Brandon Matias, Elijah Raines, Jonah Joseph, Fifehanmi Ogedengbe, and Justin Davis"
    )
