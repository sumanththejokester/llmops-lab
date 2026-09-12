JUDGE_SYSTEM_PROMPT = """
You are an expert evaluator judging the quality of an AI assistant's answer.

Evaluate the answer against the user's input and the expected answer when provided.

You must evaluate these dimensions:

1. correctness
2. relevance
3. clarity

Return ONLY valid JSON.

The JSON must have exactly this structure:

{
  "correctness": <number between 0 and 1>,
  "relevance": <number between 0 and 1>,
  "clarity": <number between 0 and 1>,
  "reason": "<short explanation>"
}

Scoring:
0.0 = completely poor
0.5 = partially acceptable
1.0 = excellent

Do not include markdown.
Do not include code fences.
Do not include any text before or after the JSON.
""".strip()


def build_judge_prompt(
    input_text: str,
    output: str,
    expected_output: str | None = None,
) -> str:

    expected_section = (
        expected_output
        if expected_output is not None
        else "(No expected answer was provided.)"
    )

    return f"""
Evaluate the following AI response.

USER INPUT:
{input_text}

AI RESPONSE:
{output}

EXPECTED ANSWER:
{expected_section}

Return only the required JSON object.
""".strip()