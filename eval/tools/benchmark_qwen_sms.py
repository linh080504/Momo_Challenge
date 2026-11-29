"""Benchmark the PayPause API on a reproducible VSMS sample using Qwen without training."""

import argparse
import hashlib
import json
import random
import sys
import tempfile
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from app.analyzer.providers.llm import PROMPT_VERSION, QWEN_MODEL
from app.config import Settings
from app.main import create_app

LEVELS = ("low", "uncertain", "medium", "high")
LABELS = ("legit", "scam")


def read_sample(path, count, seed):
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    by_label = {label: [row for row in rows if row["label"] == label] for label in LABELS}
    if not 2 <= count <= len(rows):
        raise ValueError("Số mẫu phải nằm trong số dòng của tập giữ lại.")
    positives = min(count // 2, len(by_label["scam"]))
    negatives = min(count - positives, len(by_label["legit"]))
    rng = random.Random(seed)
    sample = rng.sample(by_label["scam"], count - negatives) + rng.sample(by_label["legit"], negatives)
    rng.shuffle(sample)
    return sample


def predict(client, row):
    started = time.perf_counter()
    base = {"id": row["id"], "label": row["label"]}
    try:
        response = client.post("/v1/analyze", json={"text": row["text"]})
        if response.status_code != 200:
            return {**base, "error": f"http_{response.status_code}"}
        result = response.json()
    except (ValueError, RuntimeError):
        return {**base, "error": "invalid_response"}
    return {
        **base, "risk": result["risk_level"], "score": result["risk_score"],
        "model": result["model"], "explanation": bool(result.get("qwen_explanation")),
        "degraded": result["degraded"], "latency_ms": round((time.perf_counter() - started) * 1000, 2),
    }


def metrics(matrix, positive):
    tp = sum(matrix["scam"][level] for level in positive)
    fp = sum(matrix["legit"][level] for level in positive)
    fn = sum(matrix["scam"].values()) - tp
    tn = sum(matrix["legit"].values()) - fp

    def ratio(numerator, denominator):
        return round(numerator / denominator, 6) if denominator else None

    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "accuracy": ratio(tp + tn, tp + fp + fn + tn),
            "precision": ratio(tp, tp + fp), "recall": ratio(tp, tp + fn),
            "false_positive_rate": ratio(fp, fp + tn), "f1": ratio(2 * tp, 2 * tp + fp + fn)}


def summarize(results):
    valid = [row for row in results if "error" not in row]
    matrix = {label: {level: sum(row["label"] == label and row["risk"] == level for row in valid)
                      for level in LEVELS} for label in LABELS}
    timings = sorted(row["latency_ms"] for row in valid)
    return {
        "successful": len(valid), "errors": dict(Counter(row["error"] for row in results if "error" in row)),
        "actual_models": dict(Counter(row["model"] for row in valid)),
        "model_explanations": sum(row["explanation"] for row in valid),
        "degraded": sum(row["degraded"] for row in valid),
        "p50_ms": timings[(len(timings) + 1) // 2 - 1] if timings else None,
        "p95_ms": timings[(len(timings) * 95 + 99) // 100 - 1] if timings else None,
        "risk_by_label": matrix,
        "medium_or_high": metrics(matrix, {"medium", "high"}),
        "uncertain_or_medium_or_high": metrics(matrix, {"uncertain", "medium", "high"}),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Tập vsms_test.jsonl đã lọc trùng")
    parser.add_argument("output", type=Path)
    parser.add_argument("--count", type=int, default=300)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--mode", choices=("qwen", "rules"), default="qwen")
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers phải lớn hơn 0")
    sample = read_sample(args.input, args.count, args.seed)
    args.output.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    use_qwen = args.mode == "qwen"
    with tempfile.TemporaryDirectory() as directory:
        settings = Settings(
            database_url=f"sqlite:///{(Path(directory) / 'eval.sqlite3').as_posix()}",
            demo_user_email="", demo_user_password="", demo_ops_email="", demo_ops_password="",
            content_models_enabled=use_qwen, analysis_per_minute=len(sample), llm_calls_per_day=len(sample),
            fraud_url_model_path="", safe_browsing_key="", rdap_lookups_per_hour=0,
        )
        if use_qwen and not settings.dashscope_api_key.get_secret_value().strip():
            parser.error("Thiếu DASHSCOPE_API_KEY")
        with (
            (args.output / f"{args.mode}-rows.jsonl").open("x", encoding="utf-8") as journal,
            TestClient(create_app(settings), raise_server_exceptions=False) as client,
            ThreadPoolExecutor(args.workers) as pool,
        ):
            pending = [pool.submit(predict, client, row) for row in sample]
            results = []
            for completed in as_completed(pending):
                result = completed.result()
                results.append(result)
                journal.write(json.dumps(result, ensure_ascii=False) + "\n")
                journal.flush()
                if len(results) % 30 == 0 or len(results) == len(sample):
                    print(f"{args.mode}: {len(results)}/{len(sample)}", flush=True)
    report = {
        "mode": args.mode, "requested_model": QWEN_MODEL if use_qwen else "rules",
        "prompt_version": PROMPT_VERSION if use_qwen else "rules-v1",
        "sample_count": len(sample), "seed": args.seed, "workers": args.workers,
        "source_sha256": hashlib.sha256(args.input.read_bytes()).hexdigest(),
        "sample_ids_sha256": hashlib.sha256("\n".join(row["id"] for row in sample).encode()).hexdigest(),
        "label_counts": dict(Counter(row["label"] for row in sample)),
        "duration_seconds": round(time.perf_counter() - started, 2),
        **summarize(results),
    }
    (args.output / f"{args.mode}-summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
