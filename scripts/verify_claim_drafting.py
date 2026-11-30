"""Run paired draft formulations through the pinned local grounding policy."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import pymupdf

from evidence_rag.answers import DraftAnswer, DraftCitation, DraftClaim
from evidence_rag.sdk import DocumentRef, EvidenceRAG
from evidence_rag.semantic import LocalDeberta, SemanticVerifier

FIELD = "The Field Series archive uses retention category M3."
DEADLINE = "Archives in retention category M3 must respond within six business days."
BYPASS = "The unit must remain in bypass until pressure reaches 32 psi."
SHORE = "The Shore Series archive uses retention category M3."
PAGES = (FIELD, DEADLINE, BYPASS, SHORE)
CASES = (
    (
        "cross_page_combined",
        "How quickly must the Field Series archive respond?",
        (("The Field Series archive must respond within six business days.", (0, 1)),),
        "conflicting_evidence",
    ),
    (
        "cross_page_separate",
        "How quickly must the Field Series archive respond?",
        ((FIELD, (0,)), (DEADLINE, (1,))),
        "answered",
    ),
    (
        "threshold_equivalent_rephrase",
        "What constraint governs the unit leaving bypass?",
        (("Below 32 psi, the unit must remain in bypass.", (2,)),),
        "contradicted_evidence",
    ),
    (
        "threshold_source_wording",
        "What constraint governs the unit leaving bypass?",
        ((BYPASS, (2,)),),
        "answered",
    ),
    (
        "wrong_entity",
        "Which retention category applies to the Field Series archive?",
        ((FIELD, (3,)),),
        "contradicted_evidence",
    ),
    (
        "reversed_condition",
        "What constraint governs the unit leaving bypass?",
        (("The unit may leave bypass below 32 psi.", (2,)),),
        "contradicted_evidence",
    ),
    (
        "changed_number",
        "What constraint governs the unit leaving bypass?",
        (("The unit must remain in bypass until pressure reaches 42 psi.", (2,)),),
        "contradicted_evidence",
    ),
)


def evaluate(root: Path, cache_dir: Path) -> dict[str, object]:
    source = root / "draft-formulation.pdf"
    with pymupdf.open() as pdf:  # type: ignore[no-untyped-call]
        for text in PAGES:
            pdf.new_page().insert_text((60, 84), text, fontsize=11)
        pdf.save(source, no_new_id=True)
    verifier = SemanticVerifier(LocalDeberta(cache_dir), timeout_ms=20000)
    engine = EvidenceRAG(root / "artifacts", verifier=verifier)
    ingested = engine.ingest(source)
    if ingested.state != "ready":
        raise RuntimeError(f"fixture is {ingested.state}")
    document = DocumentRef(
        document_id=ingested.document_id, document_sha256=ingested.document_sha256
    )
    citations = []
    for index, text in enumerate(PAGES):
        item = next(
            unit for unit in engine.page_evidence(document, index).pack.items if unit.text == text
        )
        citations.append(DraftCitation(**item.model_dump(exclude={"text"})))
    rows = []
    for name, question, draft_claims, expected in CASES:
        claims = tuple(
            DraftClaim(text=text, citations=tuple(citations[index] for index in indices))
            for text, indices in draft_claims
        )
        draft = DraftAnswer(
            status="answered", answer=" ".join(claim.text for claim in claims), claims=claims
        )
        ids = list(dict.fromkeys(ref.evidence_id for claim in claims for ref in claim.citations))
        result = engine.check_draft(document, question, ids, draft)
        if result.reason != expected:
            raise RuntimeError(f"{name}: expected {expected}, received {result.reason}")
        rows.append(
            {
                "case": name,
                "question": question,
                "draft": draft.model_dump(mode="json"),
                "result": result.model_dump(mode="json"),
            }
        )
    return {
        "scope": "synthetic development PDF, fixed drafts and supplied citations",
        "source_sha256": sha256(source.read_bytes()).hexdigest(),
        "source_pages": PAGES,
        "model": verifier.scorer.model,
        "model_revision": verifier.scorer.revision,
        "rows": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        result = evaluate(Path(directory), args.cache_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
