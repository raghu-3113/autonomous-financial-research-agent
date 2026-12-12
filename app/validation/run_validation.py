from classifier.intent_classifier import classify_query
from tools.tool_router import select_tools

from validation.challenge_suite import CHALLENGES


def main():
    failures = 0
    for case in CHALLENGES:
        intent = classify_query(case["query"])
        passed = intent == case["type"] and bool(select_tools(intent, live=True))
        print(case["id"], intent, "OK" if passed else "FAIL")
        failures += int(not passed)
    raise SystemExit(bool(failures))


if __name__ == "__main__":
    main()
