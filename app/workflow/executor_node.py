import logging

from tools.tool_registry import TOOLS

logger = logging.getLogger(__name__)


def executor_node(state):
    observations = []
    docs = []
    for name in state["tools"]:
        extra = {
            "sec_filings": (state["query"], state["intent"]),
            "company_news": (state["intent"],),
        }.get(name, ())
        try:
            rows = TOOLS[name](state["ticker"], *extra)
            status = "success" if rows else "empty"
        except Exception as error:  # noqa: BLE001 - isolate provider failures at the boundary
            logger.warning("%s unavailable (%s)", name, type(error).__name__)
            rows, status = [], "failed"
        observations.append({"tool": name, "status": status, "output": rows})
        docs.extend(rows)
    return {"observations": observations, "retrieved_docs": docs}
