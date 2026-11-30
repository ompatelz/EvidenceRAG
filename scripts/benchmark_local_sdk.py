"""Benchmark local SDK ingestion and BM25 retrieval on synthetic technical PDFs."""

import argparse
import hashlib
import json
import math
import os
import platform
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

import pymupdf

from evidence_rag.sdk import EvidenceRAG, SearchRequest

QUESTION = "What is the calibration sampling rate of the Atlas sensor?"


def create_pdf(path: Path, pages: int) -> str:
    with pymupdf.open() as document:  # type: ignore[no-untyped-call]
        for index in range(pages):
            page = document.new_page()
            page.insert_text((72, 72), f"Equipment maintenance record {index + 1}")
            for row in range(12):
                page.insert_text(
                    (72, 110 + 24 * row),
                    f"Inspection position {row + 1}. Archive the completed maintenance log.",
                )
            if index == pages - 1:
                page.insert_text(
                    (72, 440), "The Atlas sensor samples at 20 hertz during calibration."
                )
        document.save(path, no_new_id=True)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize(samples: list[float]) -> dict[str, float | list[float]]:
    ordered = sorted(samples)
    return {
        "p50_ms": median(ordered),
        "p95_ms": ordered[math.ceil(len(ordered) * 0.95) - 1],
        "samples_ms": samples,
    }


def measure(root: Path, pages: int, repeats: int, warm_count: int) -> dict[str, object]:
    pdf = root / f"technical-{pages}.pdf"
    digest = create_pdf(pdf, pages)
    ingest_ms: list[float] = []
    first_ms: list[float] = []
    warm_ms: list[float] = []
    warm_bm25_ms: list[float] = []
    for trial in range(repeats):
        rag = EvidenceRAG(artifact_root=root / f"artifacts-{pages}-{trial}")
        start = perf_counter_ns()
        ingested = rag.ingest(pdf)
        ingest_ms.append((perf_counter_ns() - start) / 1_000_000)
        if ingested.state != "ready":
            raise RuntimeError(f"{pages}-page fixture was not ready: {ingested.state}")
        request = SearchRequest(
            document_id=ingested.document_id,
            document_sha256=ingested.document_sha256,
            question=QUESTION,
        )
        for query in range(warm_count + 1):
            start = perf_counter_ns()
            outcome = rag.search(request)
            elapsed_ms = (perf_counter_ns() - start) / 1_000_000
            if not any(
                item.page_index == pages - 1 and "20 hertz" in item.text
                for item in outcome.pack.items
            ):
                raise RuntimeError(f"the {pages}-page fixture lost its expected evidence")
            if query == 0:
                first_ms.append(elapsed_ms)
            else:
                warm_ms.append(elapsed_ms)
                warm_bm25_ms.append(outcome.timings_ms["bm25"])

    return {
        "pages": pages,
        "pdf_sha256": digest,
        "ingestion_ms_per_page": summarize([sample / pages for sample in ingest_ms]),
        "first_query": summarize(first_ms),
        "warm_query": summarize(warm_ms),
        "warm_bm25_stage": summarize(warm_bm25_ms),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--warm-queries", type=int, default=10)
    args = parser.parse_args()
    if args.repeats < 1 or args.warm_queries < 1:
        parser.error("repeats and warm-queries must be positive")
    with TemporaryDirectory() as directory:
        workloads = [
            measure(Path(directory), pages, args.repeats, args.warm_queries)
            for pages in (1, 10, 40)
        ]
    report = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "cpu": os.environ.get("PROCESSOR_IDENTIFIER") or platform.processor(),
        "logical_cpus": os.cpu_count(),
        "concurrency": 1,
        "repeats": args.repeats,
        "warm_queries_per_repeat": args.warm_queries,
        "workloads": workloads,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
