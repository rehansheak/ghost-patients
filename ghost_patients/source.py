"""
The question the numbers can't answer: where did this table come from?

Somebody careful can make up a table that passes every test in this project. They can't make up a hospital
that will answer the phone. So the risk of using a table comes from both: what the numbers show, and what
its page can tell you about who measured these people.
"""

QUESTIONS = {
    "who": "Does it name the people or the hospital who collected it?",
    "when": "Does it say where and when the people were measured?",
    "how": "Does it say how each column was measured, with units?",
    "permission": "Does it mention an ethics approval, consent, or a public survey?",
    "paper": "Did the people who collected it write about it themselves? Papers that only used the file don't count.",
    "original": "Can you get to the original source, and not only a copy?",
}
BAD = {"Looks generated", "Doesn't add up medically", "Some columns look generated", "Padded with invented rows"}


def risk(verdict: str, answers: dict[str, bool]) -> tuple[str, str]:
    """High, medium or low risk, and the reason. Anything not answered counts as no."""
    no = [q for q in QUESTIONS if not answers.get(q)]
    if verdict in BAD:
        return "High", "The numbers themselves have a problem. A good source can explain one, so ask them before you use it."
    if "who" in no:
        return "High", "Nobody is named, so there is nobody to ask. That matters more than how good the numbers look."
    if verdict == "Look closer":
        return "Medium", "The numbers show one strong sign. The people who collected it should be able to explain it."
    if len(no) >= 2:
        return "Medium", f"{len(no)} of {len(QUESTIONS)} questions have no answer yet."
    return "Low", "The numbers look normal and somebody stands behind them. Low is not zero: write to them if a lot depends on it."


def ask(verdict: str, read=input) -> str:
    """Ask the six questions in the terminal."""
    answers = {}
    for key, question in QUESTIONS.items():
        answers[key] = read(f"  {question} [y/n] ").strip().lower().startswith("y")
    level, why = risk(verdict, answers)
    return f"Risk of using it: {level}. {why}"
