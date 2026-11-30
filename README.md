# EvidenceRAG

**Ask a question about a technical PDF and open the exact source behind the answer.**

EvidenceRAG is a local Python toolkit for PDF retrieval and grounded answers. Upload a
PDF in the browser, search its text and tables, and click a citation to open the
original page or highlighted region. The same evidence tools are available through
a Python SDK, a JSON CLI, and a local MCP server.

[Quickstart](#quickstart) · [Agent integration](#use-evidencerag-in-an-agent) · [Evaluation](#evaluation) · [Releases](https://github.com/ompatelz/EvidenceRAG/releases)

[![CI](https://github.com/ompatelz/EvidenceRAG/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/ompatelz/EvidenceRAG/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB)](pyproject.toml)
[![AGPL-3.0-only](https://img.shields.io/badge/license-AGPL--3.0--only-blue)](LICENSE)

![EvidenceRAG demo showing PDF ingestion, a highlighted source citation, and an unsupported question being withheld](docs/demo-evidence/walkthrough.gif)

*21-second walkthrough from inspector screenshots. The Atlas fixture supplies a fixed 20 Hz answer.* [Static screenshot](docs/demo-evidence/cited.png)

## Quickstart

Install [uv](https://docs.astral.sh/uv/). The browser demo uses Python 3.12 and
BM25. It needs no API key or model weights.

```sh
git clone https://github.com/ompatelz/EvidenceRAG.git
cd EvidenceRAG
uv sync --locked --no-dev --python 3.12
```

Start the local server in **PowerShell**:

```powershell
$env:EVIDENCERAG_DEMO_ANSWERS = 'true'
uv run --locked --no-dev uvicorn evidence_rag.api:create_app --factory --host 127.0.0.1 --no-access-log
```

Or in **Bash**:

```sh
EVIDENCERAG_DEMO_ANSWERS=true uv run --locked --no-dev uvicorn evidence_rag.api:create_app --factory --host 127.0.0.1 --no-access-log
```

1. Open the [local inspector](http://127.0.0.1:8000/inspector).
2. Select `datasets/fixtures/atlas-narrative.pdf`, confirm permission, and ingest it.
3. Select **Use an Atlas example question** and run **BM25**. Open the citation on
   the **20 hertz** answer to see the highlighted source.
4. Ask **“What is the calibration sampling rate on Neptune?”** to see the
   insufficient-evidence outcome.

For your own PDFs, search and inspect evidence with the default settings. To
generate answers, configure [Codex CLI, OpenRouter, or the OpenAI API](docs/live_answers.md).
Live generation requires consent for each query before sending the question,
selected excerpts, and evidence IDs to the provider. Local citation and support
checks apply to the returned draft.

[Full demo walkthrough](docs/demo.md) · [Inspector guide](docs/inspector.md) · [Docker and rollback](docs/release.md)

## How it works

1. **Ingest.** PyMuPDF extracts text and page-local tables and renders page
   previews. Evidence and previews are scoped to the PDF's exact SHA-256 version.
2. **Retrieve.** BM25, dense retrieval, hybrid reciprocal rank fusion, or an
   optional reranker selects a bounded evidence pack. The optional methods use
   pinned, locally cached models. [Model setup](docs/dense_baseline.md)
3. **Check.** Each material claim must cite evidence in the pack. The checker
   resolves citations to the original source and applies table rules and
   configured semantic support checks. A draft can be withheld when support is
   insufficient, conflicting, or unavailable.
4. **Inspect.** Follow a citation to the original page. The inspector highlights
   precise regions when available and labels page-level citations.

[Architecture](docs/architecture.md) · [Answer contract](docs/answer_contract.md) · [Abstention policy](docs/abstention.md)

## Use EvidenceRAG in an agent

| Interface | Entry point |
| --- | --- |
| Python SDK | `from evidence_rag.sdk import EvidenceRAG` |
| JSON CLI | `uv run --locked --no-dev evidence-rag --help` |
| Local MCP | `evidence-rag mcp`, with the optional transport installed |
| Bundled agent skill | `evidence-rag export-skill ./evidence-rag-agent` |

The SDK, CLI, and MCP let your agent retrieve evidence and submit its own draft
for checks. The SDK and MCP also support bounded recovery sessions that keep the
question and document version fixed while the agent searches for missing evidence.
Source-backed arithmetic returns calculation receipts with citations.

[Installation, Python examples, and MCP configuration](docs/agent_integration.md) · [Recovery sessions](docs/recovery_sessions.md) · [Source arithmetic](docs/source_calculations.md)

## Evaluation

**Retrieval.** The owner reviewed 36 questions across seven synthetic PDF families.
On the same 11 eligible validation questions, dense retrieval and hybrid with
reranking tied at 0.842 nDCG@5. [Reviewed rankings and raw runs](reports/reviewed-answer-benchmark/README.md)

| Method | Validation nDCG@5 |
| --- | ---: |
| BM25 | 0.797 |
| Dense | 0.842 |
| Hybrid RRF | 0.808 |
| Hybrid + reranker | 0.842 |

**Held-out answers.** A single Codex run on six owner-reviewed questions across
two additional synthetic PDF families retrieved all gold evidence for **4/4
answerable questions**. It produced **2/4 correct final answers** and withheld
both unanswerable questions. The verifier also withheld two answerable drafts:
one needed evidence across pages, and the other rephrased a threshold from an
operating instruction. The owner reviewed the input labels, and an agent checked
the generated claims against the source. [Held-out report and raw outcomes](reports/reserved-final-evaluation.md)

These small synthetic runs measure behavior on the documented fixtures. Broader
live-answer results and human-reviewed evaluation on naturally authored
documents are still open. [Evaluation protocol](docs/evaluation_protocol.md) · [Project status](docs/PROJECT_STATUS.md)

[Drafting and verifier diagnostics and local SDK benchmark](reports/portfolio-development.md) · [Natural PDF review packet](datasets/eval/NATURAL_PDF_REVIEW.md)

## Scope

EvidenceRAG v0.5.0 is a single-user, single-process alpha. Run it on loopback.
Local search uses stored PDFs and derived evidence. OCR is opt-in and needs local
language data. Agents can receive source page images for visual interpretation.
Native chart and diagram verification, multi-page table linking, shared-host
authentication, and durable distributed ingestion are outside the alpha scope.

## Development

With Node.js installed, run the full local quality gate from the checkout:

```sh
uv sync --locked --all-extras --dev --python 3.12
uv run --locked python scripts/quality_gate.py
```

The gate runs Python and inspector tests, linting, type checks, fixture validation,
and evaluation smoke checks. [CI workflow](.github/workflows/ci.yml)

## License

The application is [AGPL-3.0-only](LICENSE). Repository-owned fixtures are
[CC0-1.0](datasets/LICENSE-FIXTURES.txt). See the [notices](NOTICE) and the
[distribution guide](docs/release.md#distribution).
