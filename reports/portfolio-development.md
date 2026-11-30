# Verifier and SDK performance results

This development pass tests two changes independently. The verifier scores
duplicate citation text once and retains the result for every citation. The SDK
avoids copying evidence models when their indexed text stays the same.

## Verification on the pinned local model

The model revision and margin threshold are the same in both runs. The existing
12-item provisional development and validation audit yielded identical support
labels and margins before and after the change. Both runs matched all 11
definite labels. The provisional unit-conversion case remains unscored.

A separate synthetic stress test starts with the Atlas calibration sentence and
adds 12 repetitions of a benign log-template sentence to exercise the model's
input limit. Five equal passages represent distinct citations, such as repeated
text on separate pages.

| Claim | One passage | Five equal passages, old | Five equal passages, new |
| --- | --- | --- | --- |
| Atlas samples at 20 hertz during calibration | Supported | Truncated | Supported |
| Atlas samples at 200 hertz during calibration | Contradicted | Truncated | Contradicted |

The new verifier returned the same margin for one passage and five copies
(3.552 for support, 6.600 for contradiction). Unit tests cover citation alignment,
truncation and the contradiction veto when individual and joint assessments
disagree. These results establish the duplicate-citation behavior.

Reproduce the provisional audit with the [pinned cache setup](../docs/semantic_support.md).
The stress test uses `SemanticVerifier(LocalDeberta(cache_dir), timeout_ms=20000)`
to allow for the initial model load:

```python
from evidence_rag.semantic import LocalDeberta, SemanticVerifier

verifier = SemanticVerifier(LocalDeberta(cache_dir), timeout_ms=20000)
passage = (
    "The Atlas sensor samples at 20 hertz during calibration."
    + " The calibration log uses a standard template for recording observations." * 12
)
claims = (
    "The Atlas sensor samples at 20 hertz during calibration.",
    "The Atlas sensor samples at 200 hertz during calibration.",
)
inputs = [(claim, (passage,) * count, False) for claim in claims for count in (1, 5)]
results = verifier.assess(inputs)
```

## Drafting across pages and preserving conditions

Codex, OpenRouter, and OpenAI share the updated drafting instructions. The
bundled agent skill uses the same approach: keep the shared entity explicit,
give each link in a cross-page answer its own claim and citation, and preserve
source wording for qualifiers, thresholds, and negation. The verifier still
requires every claim to pass and keeps its contradiction veto.

The pinned verifier and normal SDK grounding policy assessed seven fixed drafts
against a generated four-page development PDF. The two rewritten answers passed
with resolvable source citations. The three deliberately incorrect controls
remained withheld.

| Development case | Initial draft | Revised draft |
| --- | --- | --- |
| Archive category on page 1, deadline on page 2 | One combined claim withheld for conflicting evidence | Two separately cited claims accepted |
| Unit stays in bypass until 32 psi | Equivalent below-threshold wording withheld as contradicted | Source wording accepted |
| Changed entity, reversed condition, changed number | All three withheld as contradicted | Same negative controls |

The test isolates how fixed drafts are checked. It does not measure how often a
live provider follows the instructions or how accurately retrieval finds the
right passages. The original held-out scores still stand. The [natural PDF
review packet](../datasets/eval/NATURAL_PDF_REVIEW.md) proposes new families
for a separately reviewed evaluation.

```sh
uv run --locked --all-extras python scripts/verify_claim_drafting.py --cache-dir tmp/hf-model-cache --output reports/generated/claim-drafting.json
```

[Raw drafting outcomes](runs/claim-drafting-development.json)

## Local SDK benchmark

The [benchmark script](../scripts/benchmark_local_sdk.py) generates fixed
synthetic technical PDFs and checks that every query retrieves the expected
calibration sentence on the final page. Each size uses five fresh engines and
artifact stores, followed by ten warm SDK queries per engine. Measurements are
wall time on Windows 11, CPython 3.12.9, 20 logical CPUs and concurrency 1.
The first query includes in-process index construction. OS file caches are
uncontrolled. Ingestion includes rendering and storing previews.

| Pages | Ingest p50 ms/page, after | First query p50 ms, after | Warm p50 ms, before / after | Warm p95 ms, before / after |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 128.47 | 2.93 | 3.98 / 2.05 | 4.43 / 5.01 |
| 10 | 78.47 | 13.45 | 4.09 / 7.30 | 13.77 / 10.76 |
| 40 | 68.17 | 40.47 | 21.55 / 19.50 | 38.89 / 39.87 |

A baseline profile attributed 0.350 of 0.837 seconds across 25 warm 40-page
queries to cache preparation, including 13,025 model copies. The change
removes those copies for plain BM25 and retains copies where heading context
changes indexed text. Cache fingerprints still reflect the full indexed
evidence, and each call continues to validate persisted artifacts. The warm
wall-time results vary across sizes and percentiles. A consistent end-to-end
speedup and memory impact remain unmeasured.

```sh
uv run --locked python scripts/benchmark_local_sdk.py --output reports/generated/local-sdk.json
```

[Baseline samples](runs/local-sdk-before.json) · [Updated samples](runs/local-sdk-after.json)
