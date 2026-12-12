def evaluate_workflow(state, status):
    observations = state["observations"]
    count = len(observations)
    successes = sum(obs["status"] == "success" for obs in observations)
    covered = sum(
        obs["status"] == "success" and bool(obs["output"]) for obs in observations
    )
    return {
        "tool_count": count,
        "tool_success_rate": round(100 * successes / count, 2) if count else 0,
        "observation_coverage": round(100 * covered / count, 2) if count else 0,
        "source_count": len(state["retrieved_docs"]),
        "response_length": len(state["final_response"].split()),
        "verification_status": status,
    }
