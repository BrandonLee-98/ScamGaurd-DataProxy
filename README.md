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
* **🔍 Tab 1 — Check a Message or Link:** Paste any suspicious text, email, link, or phone number (or click a one-tap example) to run multi-factor weighted risk scoring and live FTC/AARP threat checks.
* **🎯 Tab 2 — Practice Spotting Scams:** Train in a zero-risk simulation environment where an adaptive reinforcement loop scales difficulty from **Beginner $\rightarrow$ Intermediate $\rightarrow$ Advanced**.
* **💬 Tab 3 — Ask ScamGuard AI:** Chat naturally with the assistant while the **Intent Router** automatically distinguishes between practice roleplay and real-world scam lookups.
* **🛡️ Tab 4 — Safety Rules & Architecture:** Inspect our safety charter, privacy guardrails, and an interactive system architecture flowchart.
* **🔬 Sidebar — Professor X-Ray Mode:** Toggle **Professor X-Ray Mode** in the left sidebar to auto-expand live pipeline steppers, millisecond latency metrics, weighted risk score tables, LangChain `intermediate_steps` tool calls, and live memory snapshots.

---

## 📖 Project Overview

**ScamGuard AI** is an adaptive, senior-friendly digital safety companion designed to help older adults recognize, verify, and protect themselves against financial fraud and social engineering. Built with accessibility, calm reassurance, and full algorithmic transparency at its core, the system operates across two integrated modes:

1. **🔍 Real-World Verification Mode:** Evaluates suspicious texts, emails, URLs, and phone numbers using a calibrated **4-Tier Multi-Factor Weighted Risk Engine** ($0\text{--}100$ scale) paired with live FTC/AARP fraud advisories and plain-English guidance.
2. **🎯 Interactive Simulation Mode:** Provides a safe, zero-risk practice environment where seniors build confidence spotting common scams while an adaptive reinforcement loop dynamically adjusts scenario difficulty.

---

## ✨ Key Features & Capabilities

* **👵 Senior-First Adaptive Dark & Light Mode UI (`app.py`):** High-contrast WCAG AAA layout engineered for seamless readability in both Dark and Light themes, featuring a one-click **Reading Comfort** toggle (`18px` Standard vs. `21px` Extra Large), tactile buttons, and one-click input clearing.
* **⚖️ 4-Tier Multi-Factor Weighted Risk Engine (`src/tools/safety_analyzer.py` & `app.py`):** Scores messages on a $0\text{--}100$ scale by weighing severe coercion demands, spoofed URLs, urgency pressure, multi-vector combinations, and benign policy context—classifying threats into **Low Risk ($0\text{--}19$)**, **Caution ($20\text{--}44$)**, **High Risk ($45\text{--}74$)**, and **Critical Threat ($75\text{--}100$)** to prevent false alarms on legitimate service updates.
* **🔬 Under-the-Hood Pipeline & X-Ray Transparency (`src/core.py` & `app.py`):** Exposes real-time `st.status` pipeline execution, LangChain `return_intermediate_steps=True` tool arguments/observations, stage-by-stage latency, weighted scoring breakdowns, and an embedded Graphviz architecture diagram.
* **🧭 Intelligent Intent Routing (`src/core.py`):** Automatically classifies user prompts into **Practice Mode** or **Real-World Lookup** and orchestrates tool execution via a LangChain `AgentExecutor` (`gpt-4o-mini`, `temperature=0.3`).
* **📈 Adaptive Reinforcement Learning (`src/memory.py` & `src/simulation.py`):** Uses a Pydantic-backed `UserSessionState` tracker to monitor accuracy, attempt history, and hint usage—automatically advancing learners from **Beginner $\rightarrow$ Intermediate $\rightarrow$ Advanced**.
* **🌐 Live Threat Intelligence + Offline Fallback (`src/tools/scam_lookup.py`):** Queries verified FTC and AARP scam alerts via the Tavily Search API, with automatic `try/except` failover to a curated local JSON database (`scam_database.json`) if offline or rate-limited.
* **🛑 Privacy & Safety Guardrails (`app.py`):** Automatically blocks accidental submissions containing Social Security Numbers (`XXX-XX-XXXX`) or 16-digit payment card numbers, refuses unsafe prompts, and explains every risk decision transparently.

---

## 🏗️ System Architecture

```text
┌────────────────────┐      ┌──────────────────────┐      ┌───────────────────────────┐
│   Senior User UI   │─────▶│  PII & Safety Guard  │─────▶│     Intent Classifier     │
│  (Dark/Light WCAG) │      │  (SSN / Card Block)  │      │  Practice vs. Lookup      │
└────────────────────┘      └──────────────────────┘      └─────────────┬─────────────┘
                                                                        │
                       ┌────────────────────────────────────────────────┴────────────────┐
                       ▼                                                                 ▼
        ┌─────────────────────────────┐                                   ┌─────────────────────────────┐
        │   Real-World Lookup Loop    │                                   │   Adaptive Simulation Loop  │
        │  • SafetyAnalyzer (Weighted)│                                   │  • Tiered Scam Scenarios    │
        │  • ScamDatabaseLookup (API) │                                   │  • UserSessionState (RL)    │
        │  • JSON Offline Fallback    │                                   │  • Dynamic Difficulty Scale │
        └──────────────┬──────────────┘                                   └──────────────┬──────────────┘
                       └────────────────────────────────┬────────────────────────────────┘
                                                        ▼
                                       ┌─────────────────────────────────┐
                                       │  gpt-4o-mini + Dual Memory      │
                                       │  4-Tier Verdict & X-Ray Trace   │
                                       └─────────────────────────────────┘
```

| Architectural Stage | Module | Responsibility |
| :--- | :--- | :--- |
| **1. Input & Privacy Guard** | `app.py` | Screens out empty inputs, blocks accidental SSNs or 16-digit card numbers, and enforces safety boundaries. |
| **2. Intent Classification** | `src/core.py` | Routes queries via `classify_user_intent()` into **Practice Mode** or **Real-World Lookup**. |
| **3. Reasoning & Tools** | `src/core.py`, `src/tools/` | Executes `create_tool_calling_agent` with `gpt-4o-mini` (`return_intermediate_steps=True`) to invoke tools and weigh risk signals ($0\text{--}100$). |
| **4. Dual Memory System** | `src/memory.py`, `src/core.py` | Tracks short-term chat history (`ConversationBufferMemory`) and long-term learner progression (`UserSessionState`). |
| **5. Accessible Output & X-Ray** | `app.py`, `src/simulation.py` | Renders 4-tier visual verdicts, plain-English guidance, and expandable under-the-hood pipeline traces. |

---

## 🧰 External Tool Integration

| Tool Name | Source File | Purpose & Trigger | Error Handling & Fallback |
| :--- | :--- | :--- | :--- |
| **`ScamDatabaseLookup`** | `src/tools/scam_lookup.py` | Queries live **FTC & AARP** advisories via `tavily-python` when verifying real-world scam claims. | Intercepts network timeouts, rate limits, or missing keys and falls back to `src/tools/scam_database.json`. |
| **`SafetyAnalyzer`** | `src/tools/safety_analyzer.py` | Extracts URLs, phone numbers, coercion tactics, and benign policy cues into a weighted $0\text{--}100$ score across 4 risk tiers. | Catches malformed or empty inputs and returns a safe structured fallback response without crashing. |

---

## 📂 Repository Structure

```text
scamguard-itai2376-dataproxy/
├── app.py                        # Senior-accessible Streamlit UI, 4-tier verdicts & X-Ray inspector
├── requirements.txt              # Project dependencies
├── .env.example                  # Environment variable template
├── README.md                     # Project documentation, live app link & team contributions
└── src/
    ├── __init__.py
    ├── core.py                   # gpt-4o-mini tool-calling agent, intermediate step tracing & intent router
    ├── memory.py                 # Pydantic UserSessionState & adaptive difficulty scaling
    ├── simulation.py             # Multi-scenario interactive training runner
    ├── tools/
    │   ├── __init__.py
    │   ├── scam_lookup.py        # Tavily FTC/AARP search tool with JSON fallback
    │   ├── scam_database.json    # Offline structured senior scam knowledge base
    │   └── safety_analyzer.py    # Weighted multi-factor risk scorer & pattern extractor
    ├── safety/
    │   └── __init__.py
    └── tests/                    # Unit & integration validation scripts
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