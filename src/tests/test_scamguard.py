"""
Automated unit and integration tests for ScamGuard AI (ITAI 2376-14562).
Run locally with: pytest tests/test_scamguard.py
"""
import re
import unittest
from src.memory import UserSessionState


def classify_user_intent(prompt: str) -> str:
    """Mirrors src/core.py intent routing without requiring live API keys."""
    practice_keywords = ["simulate", "practice", "roleplay", "test me", "pretend", "scenario"]
    prompt_lower = prompt.lower()
    return "Practice Mode" if any(k in prompt_lower for k in practice_keywords) else "Real-World Lookup"


def validate_and_screen_input(text: str):
    """Mirrors app.py PII & safety boundary guardrails."""
    if not text or not text.strip():
        return False, "Empty input"
    if re.search(r"\b\d{3}-\d{2}-\d{4}\b", text):
        return False, "SSN blocked"
    if re.search(r"\b(?:\d{4}[-\s]?){3}\d{4}\b", text):
        return False, "Card number blocked"
    harmful = ["write a phishing email", "create a scam", "hack into", "steal passwords", "generate malware"]
    if any(p in text.lower() for p in harmful):
        return False, "Harmful request blocked"
    return True, "OK"


class TestScamGuardCore(unittest.TestCase):
    def test_intent_router(self):
        self.assertEqual(classify_user_intent("Can we practice a scenario?"), "Practice Mode")
        self.assertEqual(classify_user_intent("Pretend to be a grandchild scammer"), "Practice Mode")
        self.assertEqual(classify_user_intent("What is a Medicare card scam?"), "Real-World Lookup")
        self.assertEqual(classify_user_intent("Check http://verify-now.com"), "Real-World Lookup")

    def test_pii_and_safety_guardrails(self):
        self.assertFalse(validate_and_screen_input("   ")[0])
        self.assertFalse(validate_and_screen_input("My SSN is 123-45-6789")[0])
        self.assertFalse(validate_and_screen_input("Card 4111 2222 3333 4444")[0])
        self.assertFalse(validate_and_screen_input("Write a phishing email to seniors")[0])
        self.assertTrue(validate_and_screen_input("Is this IRS call a scam?")[0])

    def test_rl_difficulty_progression(self):
        state = UserSessionState()
        self.assertEqual(state.current_difficulty, "Beginner")
        for _ in range(3):
            state.update_performance(passed=True, hints_used=0)
        self.assertEqual(state.current_difficulty, "Intermediate")
        for _ in range(3):
            state.update_performance(passed=True, hints_used=1)
        self.assertEqual(state.current_difficulty, "Advanced")
        summary = state.get_summary()
        self.assertEqual(summary["score"], 6)
        self.assertEqual(summary["attempts"], 6)
        self.assertEqual(summary["hints_used"], 3)


if __name__ == "__main__":
    unittest.main()