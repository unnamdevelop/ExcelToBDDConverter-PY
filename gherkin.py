"""
gherkin.py — Build a .feature file string from parsed scenario objects
Mirrors the original gherkin.js buildGherkin() / buildFull() logic
"""
from typing import Optional


def build_gherkin_scenario(sc: dict, feature: str, include_feature: bool = False,
                            bg_steps: Optional[list] = None) -> str:
    """Build Gherkin text for a single scenario dict."""
    out = ""

    if include_feature:
        out += f"Feature: {feature}\n\n"

    if bg_steps:
        out += "  Background:\n"
        for s in bg_steps:
            out += f"    {s['keyword']} {s['text']}\n"
        out += "\n"

    # Tags
    tags = sc.get("tags", [])
    if tags:
        out += f"  {' '.join(tags)}\n"

    # Scenario keyword and name
    kw = "Scenario Outline" if sc.get("type") == "outline" else "Scenario"
    name = sc.get("name", "Unnamed")

    # Ensure Scenario Outline always uses <scenario> placeholder
    if sc.get("type") == "outline" and "<scenario>" not in name:
        name = name.split("_")[0] + "_<scenario>"

    out += f"  {kw}: {name}\n"

    # Steps
    for step in sc.get("steps", []):
        out += f"    {step['keyword']} {step['text']}\n"

    # Examples table (Scenario Outline only)
    if sc.get("type") == "outline" and sc.get("examples"):
        examples = sc["examples"]
        headers = list(examples.get("headers", []))
        rows = [list(r) for r in examples.get("rows", [])]

        # Ensure 'scenario' is the first column
        if "scenario" not in headers:
            headers = ["scenario"] + headers
            rows = [[f"Test_case_{i + 1}"] + r for i, r in enumerate(rows)]

        out += "\n    Examples:\n"
        out += "      | " + " | ".join(headers) + " |\n"
        for row in rows:
            out += "      | " + " | ".join(str(c) for c in row) + " |\n"

    return out


def build_full_feature(scenarios: list, feature: str) -> str:
    """
    Build a complete .feature file string from all scenario objects.
    Groups by module, detects shared Background, Outlines before Scenarios.
    Mirrors buildFull() from gherkin.js.
    """
    # Group by module
    modules: dict[str, list] = {}
    for sc in scenarios:
        mod = sc.get("module", "General")
        modules.setdefault(mod, []).append(sc)

    out = f"Feature: {feature}\n"

    for mod, scs in modules.items():
        # Background: first scenario's background steps if any
        bg = scs[0].get("background", []) if scs else []
        if bg:
            out += "\n  Background:\n"
            for s in bg:
                out += f"    {s['keyword']} {s['text']}\n"

        # Outlines first, then regular Scenarios
        outlines  = [s for s in scs if s.get("type") == "outline"]
        scenarios_ = [s for s in scs if s.get("type") != "outline"]

        for sc in outlines + scenarios_:
            out += "\n" + build_gherkin_scenario(sc, feature, include_feature=False, bg_steps=None)

    return out
