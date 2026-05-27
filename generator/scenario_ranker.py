"""
Risk-weighted scenario ranking.

Works on structured TestScenario objects from suggest_tests.
Scores are additive: priority base + risk-area boost + test-type boost
+ name-signal boost. Higher score = run first.
"""

_PRIORITY_BASE = {
    "critical": 100,
    "high": 70,
    "medium": 40,
    "low": 10,
}

_RISK_AREA_BOOST = {
    "authentication": 15,
    "auth": 15,
    "authorization": 15,
    "security": 14,
    "payment": 14,
    "validation": 8,
    "error": 7,
    "navigation": 5,
    "accessibility": 4,
    "ui": 2,
}

_TEST_TYPE_BOOST = {
    "security": 12,
    "negative": 8,
    "edge": 5,
    "accessibility": 4,
    "positive": 2,
}

# Name fragments that indicate higher production risk
_HIGH_RISK_SIGNALS = [
    "sql", "inject", "xss", "script", "csrf", "exploit",
    "bypass", "skip", "without", "missing", "no ",
]
_MEDIUM_RISK_SIGNALS = [
    "empty", "blank", "null", "none", "invalid",
    "mismatch", "boundary", "limit",
]


def rank_scenarios(scenarios: list) -> list:
    """Return scenarios sorted by computed risk score, highest first."""
    scored = []
    for scenario in scenarios:
        score = _PRIORITY_BASE.get(scenario.priority, 40)

        risk_lower = scenario.risk_area.lower()
        for area, boost in _RISK_AREA_BOOST.items():
            if area in risk_lower:
                score += boost
                break

        score += _TEST_TYPE_BOOST.get(scenario.test_type, 0)

        name_lower = (scenario.name + " " + scenario.description).lower()
        if any(sig in name_lower for sig in _HIGH_RISK_SIGNALS):
            score += 20
        elif any(sig in name_lower for sig in _MEDIUM_RISK_SIGNALS):
            score += 8

        scored.append((score, scenario))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [s for _, s in scored]
