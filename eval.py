import json
import time
import urllib.error
import urllib.request
from pathlib import Path

ASK_URL = "http://127.0.0.1:8000/ask"
QUESTIONS_PATH = Path("eval_questions.json")
RESULTS_PATH = Path("eval_results.json")
SLEEP_SECONDS = 2
MAX_RETRIES = 5


def post_ask(question: str) -> dict:
    payload = json.dumps({"question": question}).encode("utf-8")
    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):
        request = urllib.request.Request(
            ASK_URL,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code == 429 and attempt < MAX_RETRIES:
                wait = SLEEP_SECONDS * attempt
                print(f"  429 received, retrying in {wait}s (attempt {attempt}/{MAX_RETRIES})")
                time.sleep(wait)
                continue
            raise
        except urllib.error.URLError as exc:
            last_error = exc
            if attempt < MAX_RETRIES:
                wait = SLEEP_SECONDS * attempt
                print(f"  request failed ({exc}), retrying in {wait}s")
                time.sleep(wait)
                continue
            raise

    raise RuntimeError(f"Failed to get a response for question: {question}") from last_error


def source_includes_file(sources: list, expected_source: str) -> bool:
    expected = expected_source.lower()
    for source in sources or []:
        file_name = str(source.get("file", "")).lower()
        if expected in file_name:
            return True
    return False


def evaluate_in_scope(item: dict, result: dict) -> dict:
    answer = str(result.get("answer", ""))
    sources = result.get("sources") or []
    keywords = item.get("expected_keywords") or []
    keyword_hit = any(keyword.lower() in answer.lower() for keyword in keywords)
    citation_hit = source_includes_file(sources, item.get("expected_source", "dummy.pdf"))
    passed = keyword_hit and citation_hit
    return {
        "keyword_hit": keyword_hit,
        "citation_hit": citation_hit,
        "passed": passed,
    }


def evaluate_out_of_scope(result: dict) -> dict:
    answer = str(result.get("answer", ""))
    sources = result.get("sources") or []
    idk = "i don't know" in answer.lower()
    empty_sources = len(sources) == 0
    passed = idk or empty_sources
    return {
        "idk": idk,
        "empty_sources": empty_sources,
        "passed": passed,
    }


def main() -> None:
    questions = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    results = []
    in_scope_hits = 0
    in_scope_total = 0
    out_of_scope_hits = 0
    out_of_scope_total = 0

    for index, item in enumerate(questions, start=1):
        question = item["question"]
        qtype = item["type"]
        print(f"[{index}/{len(questions)}] ({qtype}) {question}")

        api_result = post_ask(question)
        record = {
            "question": question,
            "type": qtype,
            "answer": api_result.get("answer"),
            "sources": api_result.get("sources"),
        }

        if qtype == "in_scope":
            in_scope_total += 1
            checks = evaluate_in_scope(item, api_result)
            record.update(checks)
            if checks["passed"]:
                in_scope_hits += 1
            print(
                f"  keyword_hit={checks['keyword_hit']} citation_hit={checks['citation_hit']} passed={checks['passed']}"
            )
        else:
            out_of_scope_total += 1
            checks = evaluate_out_of_scope(api_result)
            record.update(checks)
            if checks["passed"]:
                out_of_scope_hits += 1
            print(
                f"  idk={checks['idk']} empty_sources={checks['empty_sources']} passed={checks['passed']}"
            )

        results.append(record)

        if index < len(questions):
            time.sleep(SLEEP_SECONDS)

    total_hits = in_scope_hits + out_of_scope_hits
    total_questions = in_scope_total + out_of_scope_total
    summary = {
        "in_scope_citation_hit_rate": f"{in_scope_hits}/{in_scope_total}",
        "out_of_scope_fallback_rate": f"{out_of_scope_hits}/{out_of_scope_total}",
        "total": f"{total_hits}/{total_questions}",
        "results": results,
    }
    RESULTS_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print()
    print(f"In-scope citation hit rate: {in_scope_hits}/{in_scope_total}")
    print(f"Out-of-scope fallback rate: {out_of_scope_hits}/{out_of_scope_total}")
    print(f"Total: {total_hits}/{total_questions}")


if __name__ == "__main__":
    main()
