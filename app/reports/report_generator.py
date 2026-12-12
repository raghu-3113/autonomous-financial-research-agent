from datetime import UTC, datetime


def generate_report(state, evaluation):
    """Build the download in memory. Keep user and provider strings in text blocks."""

    def block(value):
        return "\n".join("    " + line for line in str(value).splitlines())

    lines = [
        f"# {state['ticker']} research notes",
        datetime.now(UTC).isoformat(),
        "## Question",
        block(state["query"]),
        state["intent"],
        "## Plan",
        state["plan"],
        "## Model synthesis" if state["generated"] else "## Source excerpts",
        block(state["final_response"]),
        "## Evidence",
    ]
    for i, doc in enumerate(state["retrieved_docs"], 1):
        lines.extend(
            [
                f"### [{i}] {doc['title']}",
                block(doc["date"]),
                block(doc["url"]),
                block(doc["text"]),
            ]
        )
    lines.extend(["## Checks", block(state["verification_report"])])
    lines.extend(f"- {obs['tool']} ({obs['status']})" for obs in state["observations"])
    lines.extend(f"- {k.replace('_', ' ')} = {v}" for k, v in evaluation.items())
    return "\n\n".join(lines) + "\n"
