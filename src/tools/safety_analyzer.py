import re


def analyze_safety(input_text: str) -> dict:
    """
    Weighted Multi-Factor Safety Analyzer Utility (Stream 4).
    Inspects input text for URLs, phone numbers, urgency/coercion cues,
    and benign policy language, returning a 0-100 risk score and multi-level tier.
    """
    try:
        if not isinstance(input_text, str) or not input_text.strip():
            return {
                "status": "error",
                "is_risky": False,
                "risk_score": 0,
                "risk_level": "LOW RISK",
                "flags_detected": [],
                "weighted_factors": [],
                "message": "Empty input.",
                "fallback": "Unable to verify input safely. Do not click links, call unknown numbers, or share personal information.",
            }

        text = input_text.strip()
        text_lower = text.lower()
        score = 0
        weighted_factors = []
        flags_detected = []

        # 1. Critical Coercion & Untraceable Payment Demands (+45 pts each)
        critical_patterns = [
            (r"\b(?:apple\s+|target\s+|google\s+play\s+)?gift\s*cards?\b", "Gift card payment demand", 45),
            (r"\b(?:wire\s+transfer|western\s+union|moneygram|bitcoin|cryptocurrency|crypto)\b", "Untraceable payment demand", 45),
            (r"\b(?:arrest\s+warrant|warrant|police\s+dispatch|under\s+arrest|jail)\b", "Threat of arrest / legal coercion", 45),
            (r"\b(?:social\s+security|ssn|routing\s+number|debit\s+card\s+pin|remote\s+access)\b", "Sensitive credential / remote access request", 45),
        ]
        for pat, label, weight in critical_patterns:
            matches = re.findall(pat, text_lower)
            if matches:
                matched_str = matches[0]
                score += weight
                flags_detected.append(matched_str)
                weighted_factors.append({"indicator": matched_str, "category": label, "points": f"+{weight}"})

        # 2. URLs & Lookalike Phishing Domains (+35 to +50 pts)
        urls = re.findall(r"http[s]?://[^\s<>\"\']+", text, re.IGNORECASE)
        suspicious_url_found = False
        for url in urls:
            url_l = url.lower()
            is_spoofed = (
                url_l.startswith("http://")
                or any(tok in url_l for tok in ["verify", "secure", "login", "alert", "track-parcel", "account-", "signin", "reschedule"])
                or url_l.count("-") >= 2
            )
            pts = 50 if is_spoofed else 30
            if is_spoofed:
                suspicious_url_found = True
            score += pts
            flags_detected.append(url)
            weighted_factors.append({
                "indicator": url,
                "category": "High-risk / lookalike URL" if is_spoofed else "External web link",
                "points": f"+{pts}",
            })

        # 3. Account Lockout, Malware Scare & High-Pressure Urgency (+25 pts each)
        high_urgency_patterns = [
            (r"\b(?:account\s+(?:is\s+|will\s+be\s+)?(?:locked|suspended|closed)|suspended)\b", "Account lockout threat", 25),
            (r"\b(?:trojan|virus|infected|hacked|compromised|unauthorized\s+login)\b", "Fake security / malware alarm", 25),
            (r"\b(?:within\s+\d+\s+hours?|final\s+notice|act\s+now|immediately|urgent(?:\s+alert)?)\b", "Artificial time pressure", 25),
            (r"\b(?:don\'t\s+tell|do\s+not\s+tell|keep\s+this\s+secret)\b", "Secrecy / isolation tactic", 30),
        ]
        urgency_hit = False
        for pat, label, weight in high_urgency_patterns:
            matches = re.findall(pat, text_lower)
            if matches:
                urgency_hit = True
                matched_str = matches[0]
                score += weight
                flags_detected.append(matched_str)
                weighted_factors.append({"indicator": matched_str, "category": label, "points": f"+{weight}"})

        # 4. Phone Numbers (+15 pts standalone, +25 pts when paired with urgency)
        phones = re.findall(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b", text)
        for ph in set(phones):
            pts = 25 if (urgency_hit or suspicious_url_found) else 15
            score += pts
            flags_detected.append(ph)
            weighted_factors.append({"indicator": ph, "category": "Callback phone number", "points": f"+{pts}"})

        # 5. Multi-Vector Combination Bonus (+20 pts when lure + action channel combine)
        if (urls or phones) and urgency_hit:
            score += 20
            weighted_factors.append({
                "indicator": "Link/Phone + Urgency Combination",
                "category": "Multi-indicator phishing synergy",
                "points": "+20",
            })

        # 6. Low-Weight Everyday Words (+6 pts each, capped at +12 pts total)
        weak_words = re.findall(r"\b(update|updated|verify|confirm|bank|account|prize|winner|package|delivery)\b", text_lower)
        unique_weak = [w for w in dict.fromkeys(weak_words) if w not in [f.lower() for f in flags_detected]]
        weak_pts_added = 0
        for w in unique_weak:
            if weak_pts_added < 12:
                score += 6
                weak_pts_added += 6
                flags_detected.append(w)
                weighted_factors.append({"indicator": w, "category": "Common contextual keyword (low weight)", "points": "+6"})

        # 7. Benign Policy / Informational Notice Adjustment (-12 pts if no critical coercion)
        benign_cues = [
            "terms of service",
            "privacy policy",
            "won\'t affect",
            "no action required",
            "no action is required",
            "at a glance",
            "thank you for using",
        ]
        if any(cue in text_lower for cue in benign_cues) and score < 45:
            reduction = min(score, 12)
            if reduction > 0:
                score -= reduction
                weighted_factors.append({
                    "indicator": "Routine policy/service notice phrasing",
                    "category": "Benign context adjustment",
                    "points": f"-{reduction}",
                })

        risk_score = max(0, min(100, score))

        if risk_score >= 75:
            risk_level = "CRITICAL THREAT"
            is_risky = True
            summary_msg = "Critical scam pattern detected. Do not respond, click links, or send money."
        elif risk_score >= 45:
            risk_level = "HIGH RISK"
            is_risky = True
            summary_msg = "High-risk phishing or social engineering indicators detected. Proceed with extreme caution."
        elif risk_score >= 20:
            risk_level = "CAUTION"
            is_risky = True
            summary_msg = "Moderate caution warranted. Verify independently before clicking links or calling numbers."
        else:
            risk_level = "LOW RISK"
            is_risky = False
            summary_msg = "Low risk — no strong scam patterns detected."

        return {
            "status": "success",
            "is_risky": is_risky,
            "risk_score": risk_score,
            "risk_level": risk_level,
            "flags_detected": list(dict.fromkeys(flags_detected)),
            "weighted_factors": weighted_factors,
            "message": summary_msg,
        }
    except Exception:
        return {
            "status": "error",
            "is_risky": True,
            "risk_score": 50,
            "risk_level": "CAUTION",
            "flags_detected": [],
            "weighted_factors": [],
            "message": "Unable to verify input safely. Do not click links, call unknown numbers, or share personal information.",
        }
