from typing import TypedDict


class AgentState(TypedDict, total=False):
    query: str
    ticker: str
    live: bool
    use_model: bool
    intent: str
    plan: str
    tools: list[str]
    observations: list[dict]
    retrieved_docs: list[dict]
    final_response: str
    generated: bool
    model_warning: str
    verification_report: str
    evaluation: dict
    report: str
