import re


def citations_valid(answer: str, count: int) -> bool:
    lines = [line.strip() for line in answer.splitlines() if line.strip()]
    return bool(lines) and all(
        (match := re.fullmatch(r"[^\[\]]+\s\[([1-9][0-9]{0,2})\]", line))
        and int(match.group(1)) <= count
        for line in lines
    )
