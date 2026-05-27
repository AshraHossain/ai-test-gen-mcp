"""
AI-powered test analysis.
Prefers Anthropic Claude (structured tool_use output).
Falls back to Google Gemini when ANTHROPIC_API_KEY is absent.
"""

import os
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel, Field, field_validator

from generator.prompt_builder import build_system_prompt, build_user_prompt

load_dotenv()


# --------------------------------------------------------------------------- #
# Shared data models                                                            #
# --------------------------------------------------------------------------- #

class TestScenario(BaseModel):
    id: str = Field(description="Sequential ID, e.g. TC-001")
    name: str
    test_type: Literal[
        "positive", "negative", "edge", "security", "accessibility"
    ]
    priority: Literal["critical", "high", "medium", "low"]
    risk_area: str = Field(
        description="e.g. authentication, validation, navigation, security"
    )
    description: str
    steps: list[str]
    expected_result: str
    selector_hints: dict[str, str] = Field(
        default_factory=dict,
        description="CSS selector hints for key elements in this test",
    )

    @field_validator("test_type", mode="before")
    @classmethod
    def _norm_test_type(cls, v: str) -> str:
        valid = {
            "positive", "negative", "edge", "security", "accessibility"
        }
        if v in valid:
            return v
        _map = {
            "ui": "positive", "functional": "positive",
            "regression": "negative", "boundary": "edge",
            "performance": "edge", "smoke": "positive",
        }
        return _map.get(v, "negative")

    @field_validator("priority", mode="before")
    @classmethod
    def _norm_priority(cls, v: str) -> str:
        return v if v in {"critical", "high", "medium", "low"} else "medium"


class TestAnalysis(BaseModel):
    summary: str
    risk_level: Literal["critical", "high", "medium", "low"]
    scenarios: list[TestScenario]
    coverage_gaps: list[str]
    suggested_assertions: list[str] = Field(default_factory=list)


# --------------------------------------------------------------------------- #
# Tool schema for Claude tool_use                                                #
# --------------------------------------------------------------------------- #

_ANALYSIS_TOOL: dict = {
    "name": "report_test_analysis",
    "description": (
        "Submit structured test analysis with scenarios, gaps, and "
        "recommendations for SDET review."
    ),
    "input_schema": {
        "type": "object",
        "required": [
            "summary", "risk_level", "coverage_gaps", "scenarios"
        ],
        "properties": {
            "summary": {
                "type": "string",
                "description": (
                    "2-3 sentence risk summary of the page under test"
                ),
            },
            "risk_level": {
                "type": "string",
                "enum": ["critical", "high", "medium", "low"],
            },
            "coverage_gaps": {
                "type": "array",
                "items": {"type": "string"},
                "description": (
                    "Specific missing coverage areas the SDET should add"
                ),
            },
            "suggested_assertions": {
                "type": "array",
                "items": {"type": "string"},
            },
            "scenarios": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": [
                        "id", "name", "test_type", "priority",
                        "risk_area", "description", "steps",
                        "expected_result",
                    ],
                    "properties": {
                        "id": {"type": "string"},
                        "name": {"type": "string"},
                        "test_type": {
                            "type": "string",
                            "enum": [
                                "positive", "negative", "edge",
                                "security", "accessibility",
                            ],
                        },
                        "priority": {
                            "type": "string",
                            "enum": [
                                "critical", "high", "medium", "low"
                            ],
                        },
                        "risk_area": {"type": "string"},
                        "description": {"type": "string"},
                        "steps": {
                            "type": "array",
                            "items": {"type": "string"},
                        },
                        "expected_result": {"type": "string"},
                        "selector_hints": {
                            "type": "object",
                            "additionalProperties": {"type": "string"},
                            "description": (
                                "CSS/ARIA selector hints for key elements"
                            ),
                        },
                    },
                },
            },
        },
    },
}


# --------------------------------------------------------------------------- #
# Public entry point                                                             #
# --------------------------------------------------------------------------- #

def suggest_tests(context: dict) -> TestAnalysis:
    """Run AI analysis on captured page context, return structured result."""
    provider = os.getenv("LLM_PROVIDER", "anthropic").lower()

    if provider == "anthropic" and os.getenv("ANTHROPIC_API_KEY"):
        return _claude(context)

    if os.getenv("GOOGLE_API_KEY"):
        return _gemini(context)

    raise RuntimeError(
        "No LLM API key found.\n"
        "Set ANTHROPIC_API_KEY (recommended) or GOOGLE_API_KEY in .env"
    )


# --------------------------------------------------------------------------- #
# Claude implementation                                                          #
# --------------------------------------------------------------------------- #

def _claude(context: dict) -> TestAnalysis:
    import anthropic  # noqa: PLC0415

    client = anthropic.Anthropic()
    model = os.getenv("MODEL_NAME") or "claude-sonnet-4-6"

    response = client.messages.create(
        model=model,
        max_tokens=4096,
        system=build_system_prompt(),
        messages=[
            {"role": "user", "content": build_user_prompt(context)}
        ],
        tools=[_ANALYSIS_TOOL],
        tool_choice={"type": "any"},
    )

    for block in response.content:
        if (
            hasattr(block, "name")
            and block.name == "report_test_analysis"
        ):
            return TestAnalysis(**block.input)

    raise RuntimeError("Claude did not return structured analysis")


# --------------------------------------------------------------------------- #
# Gemini implementation                                                          #
# --------------------------------------------------------------------------- #

_GEMINI_SCHEMA_HINT = """
Return a JSON object with exactly this structure (no markdown fences):
{
  "summary": "2-3 sentence risk summary",
  "risk_level": "critical|high|medium|low",
  "coverage_gaps": ["gap 1", "gap 2"],
  "suggested_assertions": ["assertion 1"],
  "scenarios": [
    {
      "id": "TC-001",
      "name": "Scenario name",
      "test_type": "positive|negative|edge|security|accessibility",
      "priority": "critical|high|medium|low",
      "risk_area": "validation|authentication|navigation|security|ui",
      "description": "What this test verifies",
      "steps": ["Step 1", "Step 2"],
      "expected_result": "What should happen",
      "selector_hints": {}
    }
  ]
}"""


_GEMINI_FALLBACK_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-1.5-flash",
]


def _gemini(context: dict, _retries: int = 2) -> TestAnalysis:
    from google import genai  # noqa: PLC0415
    from google.genai import types  # noqa: PLC0415

    client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
    configured = os.getenv("MODEL_NAME") or "gemini-2.5-flash"
    # Build ordered model list: configured first, then remaining fallbacks
    remaining = [m for m in _GEMINI_FALLBACK_MODELS if m != configured]
    models_to_try = [configured] + remaining
    model = models_to_try[
        max(0, len(models_to_try) - 1 - _retries)
    ]

    prompt = (
        build_system_prompt()
        + "\n\n"
        + build_user_prompt(context)
        + _GEMINI_SCHEMA_HINT
    )

    try:
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
            ),
        )
        return TestAnalysis.model_validate_json(response.text)
    except Exception as exc:
        import time  # noqa: PLC0415
        msg = str(exc)
        exc_type = type(exc).__name__
        retryable = (
            "503" in msg
            or "UNAVAILABLE" in msg
            or "ValidationError" in exc_type
            or "json_invalid" in msg
            or "Invalid JSON" in msg
        )
        if _retries > 0 and retryable:
            print(f"  Gemini error ({msg[:60]}...), retrying in 6s...")
            time.sleep(6)
            return _gemini(context, _retries - 1)
        raise
