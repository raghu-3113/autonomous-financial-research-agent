"""Streamlit front end. Only the compiled, stateless graph is shared."""

import logging
import os
from datetime import date

import streamlit as st
from classifier.intent_classifier import COMPANIES
from memory.context_manager import remember
from tools.sec_tool import YEARS
from utils.llm import model_name
from workflow.graph_builder import build_graph

st.set_page_config(
    page_title="Financial Research Agent", page_icon=":material/finance:", layout="wide"
)
EXAMPLES = {
    "Apple · Supply chain": "What supply chain risks does Apple face?",
    "NVIDIA · Export controls": "What export control risks does NVIDIA disclose?",
    "Tesla · Revenue": "How did Tesla's revenue change in 2025?",
}


@st.cache_resource
def graph():
    return build_graph()


def choose(query):
    st.session_state.question = query
    st.session_state.pop("error", None)


def show_result(result):
    ticker = result["ticker"]
    docs = result["retrieved_docs"]
    metrics = result["evaluation"]
    if result.get("model_warning"):
        st.warning(f"{result['model_warning']} Showing the original excerpts.")
    if not docs:
        st.warning(result["final_response"])
    else:
        st.subheader(f"{COMPANIES[ticker]}  ·  {ticker}")
        if any("item" in d for d in docs):
            period = date.fromisoformat(next(d["date"] for d in docs if "item" in d))
            st.caption(f"Form 10-K   /   Fiscal year ended {period:%d %B %Y}")
        if metrics["verification_status"] == "Review unavailable":
            st.warning(f"Review unavailable. {result['verification_report']}")
        elif metrics["verification_status"] == "Review needed":
            st.warning("Review needed")
    for obs in result["observations"]:
        if obs["status"] != "success":
            st.info(
                f"{obs['tool'].replace('_', ' ').capitalize()} returned no evidence ({obs['status']})."
            )

    findings, evidence, checks = st.tabs(
        ["Findings", f"Evidence ({len(docs)})", "Workflow checks"]
    )
    with findings:
        if docs:
            st.caption(
                "Model synthesis"
                if result["generated"]
                else "Selected excerpts in order of relevance"
            )
            for i, line in enumerate(result["final_response"].splitlines()):
                if line.strip():
                    with st.container(border=True):
                        if not result["generated"]:
                            row = docs[i]
                            st.markdown(
                                f"**{row['title']}**"
                                if "item" in row
                                else f"**{row['title']}** · {row['date']}"
                            )
                        st.text(line)
    with evidence:
        for i, row in enumerate(docs, 1):
            with st.container(border=True):
                st.markdown(f"**[{i}] {row['title']}**")
                st.text(row["text"])
                st.link_button(
                    "Read 10-K on EDGAR" if "item" in row else "Open source",
                    row["url"],
                    icon=":material/open_in_new:",
                )
    with checks:
        st.write(result["plan"])
        st.text(result["verification_report"])
        st.dataframe(
            [
                {
                    "Source": o["tool"],
                    "Status": o["status"],
                    "Records": len(o["output"]),
                }
                for o in result["observations"]
            ],
            hide_index=True,
        )
        st.caption(
            f"Tool success {metrics['tool_success_rate']:g}% · Evidence coverage {metrics['observation_coverage']:g}% · {metrics['response_length']} words"
        )


st.session_state.setdefault("history", [])
st.session_state.setdefault("question", next(iter(EXAMPLES.values())))
with st.sidebar:
    st.subheader(":material/account_balance: Research desk")
    st.caption("FILING LIBRARY")
    for label, example in EXAMPLES.items():
        st.button(label, key=label, on_click=choose, args=(example,), width="stretch")
    st.divider()
    st.markdown("**Sources**")
    for symbol, years in YEARS.items():
        st.caption(f"{symbol} · FY{years[0]}–{years[-1]}")
    live = st.toggle(
        "Yahoo Finance",
        help="Send the ticker to Yahoo for news, prices or company information.",
    )
    available = bool(os.getenv("OPENROUTER_API_KEY", "").strip())
    model = st.toggle(
        "OpenRouter analysis",
        disabled=not available,
        help="Send the question and retrieved evidence for model synthesis and review. Provider charges may apply.",
    )
    if not available:
        st.caption("Add an OpenRouter key to enable model analysis.")
    elif model:
        if model_name() == "openrouter/free":
            st.caption("Free router · Rate limits apply")
        else:
            st.caption("Custom model · Charges may apply")
    if st.session_state.history:
        st.divider()
        st.markdown("**Recent questions**")
        for i, previous in enumerate(st.session_state.history):
            if st.button(
                f"{previous['ticker']} · {previous['intent'].replace('_', ' ')}",
                key=f"history{i}",
                help=previous["query"],
            ):
                choose(previous["query"])
                st.session_state.result = previous
        if st.button("Clear session", icon=":material/delete:"):
            for key in ("history", "question", "result", "error"):
                st.session_state.pop(key, None)
            st.rerun()

st.title("Financial research")
st.caption(
    "Ask about one company. Include a year such as FY2024 or use the latest available 10-K."
)
with st.form("research"):
    field, run = st.columns([4, 1], vertical_alignment="bottom")
    question = field.text_input("Research question", key="question", max_chars=500)
    submitted = run.form_submit_button(
        "Run research", icon=":material/search:", type="primary", width="stretch"
    )

if submitted or (
    "result" not in st.session_state
    and "error" not in st.session_state
    and not (live or model)
    and question == next(iter(EXAMPLES.values()))
):
    st.session_state.pop("result", None)
    st.session_state.pop("error", None)
    try:
        with st.spinner("Checking sources…"):
            result = graph().invoke(
                {"query": question, "live": live, "use_model": model}
            )
        st.session_state.result = result
        if submitted:
            st.session_state.history = remember(st.session_state.history, result)
            st.rerun()
    except ValueError as error:
        st.session_state.error = str(error)
    except Exception as error:  # noqa: BLE001 - isolate provider failures at the boundary
        logging.getLogger(__name__).error("Research failed (%s)", type(error).__name__)
        st.session_state.error = "Research could not finish. Retry with local filings."
if st.session_state.get("error"):
    st.error(st.session_state.error)
elif "result" in st.session_state:
    result = st.session_state.result
    if question != result["query"]:
        st.info("Run research to update the report for this question.")
    else:
        st.text("Report for “" + result["query"] + "”")
        with st.sidebar:
            st.download_button(
                "Download Markdown",
                result["report"],
                file_name=f"{result['ticker']}-research.md",
                mime="text/markdown",
                icon=":material/download:",
                width="stretch",
            )
        show_result(result)
st.caption(
    "For research only. Filing excerpts reflect the period shown. Market data may be delayed."
)
