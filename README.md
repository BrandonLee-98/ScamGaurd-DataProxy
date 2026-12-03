[⬅️ Back to Main Deep Learning Repo](https://github.com/BrandonLee-98/ITAI-2376-Deep-Learning)
<div align="center">

# 🛡️ ScamGuard AI
### Interactive Scam Detection Companion & Security Trainer for Seniors

[![Live App](https://img.shields.io/badge/Launch_Live_App-Streamlit_Cloud-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://scamguard-dataproxy.streamlit.app/)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![LangChain](https://img.shields.io/badge/LangChain-Tool_Calling_Agent-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)](https://www.langchain.com/)
[![OpenAI](https://img.shields.io/badge/OpenAI-gpt--4o--mini-412991?style=for-the-badge&logo=openai&logoColor=white)](https://openai.com/)
[![Course](https://img.shields.io/badge/Course-ITAI_2376--14562-0F2942?style=for-the-badge)](#team--rubric-contributions)

**Team Data Proxy** • Houston City College — Deep Learning Final AI Agent Project

</div>

---

## 🚀 Launch the Live Web Application

Experience **ScamGuard AI** directly in your browser—no local installation required:

👉 **[Launch ScamGuard AI Live Web App](https://scamguard-dataproxy.streamlit.app/)** (`https://scamguard-dataproxy.streamlit.app/`)

### Quick Guide to Exploring the App
* **🔍 Tab 1 — Check a Message or Link:** Paste any suspicious text, email, link, or phone number (or click a one-tap example) to watch the **LangChain Tool-Calling Agent** orchestrate weighted risk scoring (0–100) and live FTC/AARP threat checks.
* **🎯 Tab 2 — Practice Spotting Scams:** Train in a zero-risk simulation environment where an adaptive reinforcement loop scales difficulty from **Beginner** → **Intermediate** → **Advanced**.
* **💬 Tab 3 — Ask ScamGuard AI:** Chat naturally with the assistant while the **Intent Router** routes requests to the autonomous agent for either practice roleplay or real-world scam lookups.
* **🧩 Tab 4 — Agent Architecture & Safety:** View the interactive **Agent Blueprint**, Graphviz pipeline topology, and strict safety guardrails.
* **🔬 Sidebar — Professor X-Ray Mode:** Toggle **Professor X-Ray Mode** in the left sidebar to auto-expand live pipeline steppers, agent responsibilities, millisecond latency metrics, weighted risk score tables, LangChain `intermediate_steps` tool calls, and live memory snapshots.

---

## 💻 Local Setup & Installation

To run **ScamGuard AI** locally for development or grading:

```bash
# 1. Clone the repository
git clone https://github.com/BrandonLee-98/ScamGuard-DataProxy.git
cd ScamGuard-DataProxy

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment variables (copy .env.example to .env)
# OPENAI_API_KEY=your_openai_api_key_here
# SEARCH_API_KEY=your_tavily_api_key_here

# 4. Launch the Streamlit web app (Recommended)
streamlit run app.py

# Optional: Run the CLI simulation runner or verify core agent initialization
python -m src.simulation
python -m src.core
```

---

## 📖 Project Overview

**ScamGuard AI** is an adaptive, senior-friendly digital safety companion designed to help older adults recognize, verify, and protect themselves against financial fraud and social engineering. Rather than relying on a static single-prompt chatbot or rigid keyword scripts, the system centers on an **autonomous tool-calling AI agent** operating across two integrated modes:

1. **🔍 Real-World Verification Mode:** Evaluates suspicious texts, emails, URLs, and phone numbers using a calibrated **4-Tier Multi-Factor Weighted Risk Engine** (0–100 scale) paired with live FTC/AARP fraud advisories and agent-reconciled plain-English guidance.
2. **🎯 Interactive Simulation Mode:** Provides a safe, zero-risk practice environment where seniors build confidence spotting common scams while an adaptive reinforcement loop dynamically adjusts scenario difficulty.

---

## 🤖 AI Agent Architecture: Type, Pipeline Location & Responsibilities

This project demonstrates an **Agentic AI Pipeline** where an autonomous reasoning agent orchestrates external tools, memory, and safety guardrails.

### 1. What Kind of Agent Is Implemented?
* **Architecture Type:** **Tool-Calling Autonomous Agent** (OpenAI Function-Calling / ReAct-style *Reason → Act → Observe → Synthesize* loop) implemented via LangChain's `create_tool_calling_agent` and `AgentExecutor` (`src/core.py`).
* **Cognitive Model:** Powered by `gpt-4o-mini` (`temperature=0.3` for consistent, low-hallucination safety analysis) with `return_intermediate_steps=True` and an internal `agent_scratchpad`.
* **Hybrid Memory & Policy Pairing:** Combines short-term conversational state (`ConversationBufferMemory`) with a Pydantic-backed adaptive reinforcement policy (`UserSessionState` in `src/memory.py`).

### 2. Where Is the Agent Located in the Pipeline?
The **LangChain Tool-Calling Agent** serves as **Stage 3 (The Cognitive Orchestration Core)**—sandwiched *downstream* of deterministic input guardrails and intent routing (Stages 1–2), governing bidirectional tool invocations, and feeding reconciled outputs into memory and the accessible UI (Stages 4–5).

### 3. What Exactly Is the Agent Responsible For?

| Agent Responsibility | How It Works Under the Hood | Why It Requires an Agent (vs. Static Rules) |
| :--- | :--- | :--- |
| **1. Dynamic Tool Selection & Argument Generation** | Evaluates incoming user messages and decides autonomously whether to call `SafetyAnalyzer`, `ScamDatabaseLookup`, both tools, or answer directly from memory. | Different user inputs require different verification steps—a general question about Medicare scams needs FTC/AARP search, whereas a pasted SMS needs pattern + domain inspection. |
| **2. Multi-Step Scratchpad Reasoning (`intermediate_steps`)** | Executes iterative `AgentAction` tool calls, reads structured JSON/regex observations into `agent_scratchpad`, and chains findings before forming a final answer. | Allows the system to inspect raw tool outputs and verify threat context before speaking to the user. |
| **3. Semantic Context Reconciliation** | Weighs deterministic keyword/URL flags against the overall semantic intent of the message during Stage 3 synthesis. | Prevents false alarms on legitimate communications (e.g., recognizing that a routine Google Play Terms of Service update is safe despite containing the word `"update"`). |
| **4. Senior-Adapted Guidance & Stateful Roleplay** | Translates technical threat indicators into calm, jargon-free bullet points in Lookup Mode, or maintains multi-turn persona consistency via `ConversationBufferMemory` in Practice Mode. | Tailors tone, pacing, and pedagogical feedback to older adults without overwhelming them with cybersecurity jargon. |

---

## 🧰 External Tools Orchestrated by the Agent

| Tool Name | Source File | Purpose & Trigger | Error Handling & Fallback |
| :--- | :--- | :--- | :--- |
| **`ScamDatabaseLookup`** | `src/tools/scam_lookup.py` | Queries live **FTC & AARP** advisories via `tavily-python` when the agent needs external fraud intelligence. | Intercepts network timeouts, rate limits, or missing keys and falls back to `src/tools/scam_database.json`. |
| **`SafetyAnalyzer`** | `src/tools/safety_analyzer.py` | Extracts URLs, phone numbers, coercion tactics, and benign policy cues into a weighted 0–100 score across 4 risk tiers. | Catches malformed or empty inputs and returns a safe structured fallback response without crashing. |

---

## 📂 Repository Structure

```text
ScamGuard-DataProxy/
├── app.py                        # Senior-accessible Streamlit UI, Agent Blueprint & X-Ray inspector
├── requirements.txt              # Project dependencies
├── .env.example                  # Environment variable template
├── README.md                     # Agent architecture docs, setup instructions & team contributions
└── src/
    ├── core.py                   # LangChain Tool-Calling Agent (gpt-4o-mini), scratchpad trace & router
    ├── memory.py                 # Pydantic UserSessionState & adaptive difficulty scaling
    ├── simulation.py             # Multi-scenario interactive training runner
    ├── tools/
    │   ├── scam_lookup.py        # Tavily FTC/AARP search tool with JSON fallback
    │   ├── scam_database.json    # Offline structured senior scam knowledge base
    │   └── safety_analyzer.py    # Weighted multi-factor risk scorer & pattern extractor
    ├── tests/                    # Unit & integration validation scripts
    │   └── test_scamguard.ipynb  # Interactive Test Suite
    └── examples/
        └── ScamGuard_Scenario_Library.PDF # Scenario Library Reference
```

---

## 👥 Team & Rubric Contributions

**Course:** ITAI 2376-14562 • **Team Name:** Data Proxy

| Team Member | Design Contribution | Coding Implementation | Reflection & Testing |
| :--- | :--- | :--- | :--- |
| **Brandon Matias** | Designed end-to-end agent architecture, intent routing workflow, Professor X-Ray transparency UI, and senior-accessible Dark/Light layout. | Implemented `src/core.py`, `src/memory.py`, `src/simulation.py`, and the full `app.py` web interface with PII guardrails and weighted risk fusion. | Conducted end-to-end integration testing, false-positive calibration, and project reflection analysis. |
| **Elijah Raines** | Co-designed conversational intent flows and senior-friendly prompt tone guidelines. | Contributed to core agent configuration, prompt templates, and intent classification test cases. | Evaluated prompt routing accuracy and documented lessons learned on model temperature tuning. |
| **Jonah Joseph** | Designed external threat intelligence retrieval schema and offline fallback strategy. | Built and validated `src/tools/scam_lookup.py` and structured scam vectors in `src/tools/scam_database.json`. | Tested live Tavily API queries and simulated network failures to verify seamless JSON failover. |
| **Fifehanmi Ogedengbe** | Designed adaptive reinforcement learning progression tiers and senior training scenarios. | Contributed to adaptive difficulty thresholds, scenario libraries, and session scoring validation. | Assessed learner progression curves and documented insights on adaptive feedback design. |
| **Justin Davis** | Designed input sanitization rules, multi-factor threat weighting rules, and AI transparency standards. | Built and tested `src/tools/safety_analyzer.py` and boundary validation error handling. | Verified malformed input handling and reflected on safety-first guardrails for vulnerable users. |
