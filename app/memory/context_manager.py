"""History is owned by the caller, scoped to one Streamlit session."""


def remember(history, result):
    return [result, *(old for old in history if old["query"] != result["query"])][:5]
