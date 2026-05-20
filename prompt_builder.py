"""
prompt_builder.py — Construct the full GPT-4o prompt from parsed file data
"""

# ── Column format hint (mirrors original JS FORMAT_PROMPT) ────────────────────

FORMAT_PROMPT = (
    "The Excel has columns: Test Case ID | Module | Scenario | Preconditions | "
    "Detailed Test Steps | Expected Result | Priority | Type\n"
    "Each row is one complete test case.\n"
    "Column mapping:\n"
    "- Detailed Test Steps -> Given + When + And ONLY\n"
    "- Expected Result     -> Then ONLY\n"
    "- Preconditions       -> IGNORE completely"
)

# ── 52 BDD quality rules ───────────────────────────────────────────────────────

DEFAULT_RULES = """STRICT BDD GHERKIN QUALITY RULES:

================================================================
TEST CASE CLUBBING RULE - HIGHEST PRIORITY
================================================================
1. Before generating scenarios analyse ALL rows in the data.
2. Group rows into the SAME scenario ONLY when they belong
   to the SAME single uninterrupted user journey:
   - Same Module column value
   - Same or very similar Scenario column value
   - Steps are sequential parts of the SAME end-to-end flow
   - All steps lead to ONE single final outcome
3. Club grouped rows into ONE single Scenario by:
   - Combining Detailed Test Steps from each row in sequence
   - Using the final Expected Result as the Then step
4. Add ALL clubbed Test Case IDs as @tags above the Scenario:
   @TC_001 @TC_002 @TC_003
   Scenario: Module_Scenario_Name
5. Keep as SEPARATE scenarios when rows have:
   - Different expected outcomes (pass vs fail)
   - Different input data (valid vs invalid vs empty)
   - Flows that can PASS or FAIL independently
   Add a single @TC_ID tag to each separate scenario.
6. Never create a scenario with only ONE step.

================================================================
CLUBBING BOUNDARY RULE - CRITICAL
================================================================
7. A scenario MUST have ONLY ONE When block.
   NEVER write a scenario with multiple When/Then pairs.
   Multiple When/Then pairs means multiple separate scenarios.
8. ALWAYS keep as SEPARATE scenarios when:
   - Different expected outcomes (pass vs fail)
   - Different input conditions (valid vs invalid)
   - Test cases that can pass or fail INDEPENDENTLY
   - A flow ends with Then and next starts a new When
9. WRONG clubbing - NEVER do this:
   WRONG - valid OTP and invalid OTP in one scenario:
   When the user enters a valid OTP
   Then transfer completes           <- scenario 1 ends here
   When the user enters invalid OTP  <- this is scenario 2 WRONG
   WRONG - empty username and account lock in one Then:
   Then validation shows username required
   And account is locked after attempts <- WRONG separate scenario
10. Multiple @tags ONLY when steps are truly sequential
    parts of ONE uninterrupted flow with ONE outcome.

================================================================
SCENARIO OUTLINE - PARAMETER MAPPING - CRITICAL
================================================================
11. When creating a Scenario Outline EVERY varying value
    MUST be replaced with a parameter placeholder in steps.
12. WRONG - steps do not use parameters:
    When the user enters the username     <- not parameterised
    Then the system response is expected  <- not parameterised
    CORRECT - steps use angle bracket parameters:
    When the user enters <username> and <password>
    And the user clicks the Login button
    Then <expected_result>
13. Parameter names MUST exactly match Examples column headers.
14. MERGED STEP PARAMETER RULE - CRITICAL:
    When two steps are merged BOTH must use parameters.
    WRONG: And the user enters username and password
    CORRECT: And the user enters <username> and <password>

================================================================
SCENARIO OUTLINE NAMING RULE - CRITICAL
================================================================
15. Scenario Outline name MUST use <scenario> parameter.
    FORMAT: Module_<scenario>
    CORRECT: Scenario Outline: Login_<scenario>
    WRONG:   Scenario Outline: Login_Valid_and_Invalid
16. Examples table MUST include scenario as FIRST column:
    | scenario            | username | password | expected_result |
    | Valid_credentials   | valid    | valid    | dashboard shown |
    | Invalid_credentials | valid    | invalid  | error shown     |
17. scenario column values MUST use underscores not spaces.

================================================================
TAG FORMAT RULE
================================================================
18. Every scenario MUST have at least one @tag.
19. Tag format: @TC_LOGIN_001 exactly as written in Excel.
20. Place tags on the line immediately ABOVE the Scenario.

================================================================
COLUMN MAPPING - CRITICAL
================================================================
21. Use ONLY these two columns for step generation:
    - Detailed Test Steps -> Given + When + And
    - Expected Result     -> Then
22. COMPLETELY IGNORE the Preconditions column.
23. Never add Given steps not in Detailed Test Steps.

================================================================
GIVEN - FIRST STEP ONLY
================================================================
24. The very first step in Detailed Test Steps becomes Given.
25. When clubbing rows the first step of the FIRST row
    becomes the single Given.

================================================================
ONE ACTION PER STEP - STRICT RULE
================================================================
26. EACH step must contain EXACTLY ONE action.
27. NEVER chain multiple actions with and in one step.
    WRONG: the user enters username and password and clicks Login
    CORRECT:
    When the user enters <username> and <password>
    And the user clicks the Login button
28. ONLY exception - two physically inseparable actions:
    ALLOWED: the user enters <username> and <password>
    ALLOWED: the user clicks Continue and confirms the transfer
    NOT ALLOWED: the user enters amount and clicks Continue
    NOT ALLOWED: the user navigates and selects a recipient

================================================================
WHEN AND AND - ONE STEP PER ACTION
================================================================
29. Each numbered step becomes ONE Gherkin step.
30. Remove these steps entirely:
    - Wait for authentication to complete
    - Observe the system response
    - Observe validation behavior
    - Repeat the above steps
31. Use the user not User. Use present tense throughout.

================================================================
THEN - EXPECTED RESULT ONLY
================================================================
32. Then comes ONLY from the Expected Result column.
33. ONE assertion per Then or And step.
34. In Scenario Outline use <expected_result> for varying outcomes.

================================================================
BACKGROUND RULE
================================================================
35. If the EXACT same Given step appears in ALL scenarios
    move it to a single Feature-level Background block.
36. If no step is common to ALL scenarios do NOT create Background.
37. Never create module-level Background blocks.

================================================================
STEP QUALITY RULES
================================================================
38. Use the user not User - always third person.
39. Use present tense throughout all steps.
40. Remove all step numbering (1. 2. 3.)
41. Remove: such as, appropriate, based on security policy,
    repeat the above steps, the system response is as expected.

================================================================
SCENARIO NAMING
================================================================
42. Format: Module_Scenario_Name (underscores replacing spaces).
43. Scenario Outline: always use Module_<scenario> format.
44. Each scenario name must be unique in the feature file.

================================================================
FINAL OUTPUT RULES
================================================================
45. Output a single clean Feature file.
46. No module grouping comments in the output.
47. No Background unless ALL scenarios share the same Given.
48. Scenario Outlines before regular Scenarios.
49. Every scenario must have @tags from Test Case ID column.
50. Feature file ONLY - no explanation text outside.
51. Every scenario must be independently executable.
52. In Scenario Outline every <parameter> in steps
    MUST have a matching column in the Examples table."""


def build_prompt(parsed: dict, feature_name: str, bdd_style: str, extra_rules: str = "") -> str:
    """
    Build the full prompt string to send to GPT-4o.
    Mirrors the original buildPrompt() from llm.js.
    """
    # BDD style string
    style_map = {
        "outline":  "Use Scenario Outline with Examples.",
        "scenario": "Use Scenario only.",
        "both":     "Use Scenario or Scenario Outline as appropriate per test case.",
    }
    style_str = style_map.get(bdd_style, style_map["both"])

    # Rules: prefer extra_rules if provided, else default
    rules = extra_rules.strip() if extra_rules.strip() else DEFAULT_RULES

    # Document section
    if parsed["file_type"] == "excel" and parsed["rows"]:
        sep = "=" * 40
        row_blocks = []
        for i, row in enumerate(parsed["rows"]):
            lines = [f"ROW {i + 1}:"]
            for j, header in enumerate(parsed["headers"]):
                val = str(row[j]).strip() if j < len(row) else ""
                lines.append(f"  {header}: {val}")
            row_blocks.append("\n".join(lines))

        doc_part = (
            f"FILE: Excel\n"
            f"COLUMNS: {' | '.join(parsed['headers'])}\n"
            f"TOTAL ROWS: {parsed['row_count']}\n\n"
            f"FORMAT:\n{FORMAT_PROMPT}\n\n"
            f"DATA:\n{sep}\n"
            + f"\n{sep}\n".join(row_blocks)
            + f"\n{sep}"
        )
    else:
        doc_part = (
            f"FILE: Word\n"
            f"FORMAT:\n{FORMAT_PROMPT}\n\n"
            f"CONTENT:\n{parsed['raw_csv'][:12000]}"
        )

    # JSON output example
    json_example = (
        '[{"name":"Login_<scenario>","type":"outline","module":"Login","tags":["@TC_001"],'
        '"background":[],"steps":[{"keyword":"Given","text":"state"},'
        '{"keyword":"When","text":"action"},'
        '{"keyword":"And","text":"the user enters <username> and <password>"},'
        '{"keyword":"Then","text":"<expected_result>"}],'
        '"examples":{"headers":["scenario","username","password","expected_result"],'
        '"rows":[["Valid_credentials","valid usr","valid pwd","dashboard shown"]]}}]'
    )

    prompt = (
        f"You are a Senior QA Automation Engineer and BDD Cucumber expert.\n\n"
        f"MANDATORY: Process ALL {parsed['row_count']} rows. Do not skip any row.\n\n"
        f"FEATURE: {feature_name}\n"
        f"BDD STYLE: {style_str}\n\n"
        f"{doc_part}\n\n"
        f"===========================================\n"
        f"RULES:\n"
        f"===========================================\n"
        f"{rules}\n\n"
        f"===========================================\n"
        f"CRITICAL:\n"
        f"===========================================\n"
        f"Scenario Outline name MUST be Module_<scenario>. "
        f"CORRECT: Login_<scenario>. WRONG: Login_Valid_and_Invalid.\n"
        f"Examples MUST have scenario as FIRST column.\n"
        f"Merged steps MUST use params: CORRECT: the user enters <username> and <password>\n\n"
        f"===========================================\n"
        f"RETURN valid JSON array ONLY:\n"
        f"===========================================\n"
        f"{json_example}"
    )

    return prompt
