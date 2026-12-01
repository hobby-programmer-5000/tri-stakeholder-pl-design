# Tri-Stakeholder Programming Language Design (`tri-stakeholder-pl-design`)

**Co-Designing Programming Languages for Humans, AI Agents, and Machines: Empirical Foundations for Domain-Balanced, Auditable, and Compiler-Verified Software**

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24711531.svg)](https://doi.org/10.5281/zenodo.24711531)
[![Code License: MIT](https://img.shields.io/badge/Code%20License-MIT-blue.svg)](LICENSE)
[![Paper & Data License: CC BY 4.0](https://img.shields.io/badge/Paper%20%26%20Data-CC%20BY%204.0-lightgrey.svg)](LICENSE-CC-BY-4.0.md)

> **Published Archival Preprint (Zenodo DOI):**
> - **Version 1.0.0 DOI:** https://doi.org/10.5281/zenodo.24711531 *(All-Versions Concept DOI: https://doi.org/10.5281/zenodo.24711530)*
> - **English Archival Manuscript (14 pp., OOPSLA/ICSE format):** [paper/manuscript_en.pdf](paper/manuscript_en.pdf) | [paper/manuscript_en.md](paper/manuscript_en.md)
> - **Korean Executive Summary (4 pp.):** [paper/executive_summary_ko.pdf](paper/executive_summary_ko.pdf) | [paper/executive_summary_ko.md](paper/executive_summary_ko.md)
> - **Interactive 12-Language × 5-Domain Bouncing-Ball Race:** [visualizations/benchmark_race.html](visualizations/benchmark_race.html)

![Tri-Stakeholder Design Space Pareto Analysis](visualizations/fig5_tri_stakeholder_pareto.png)

---

## Overview & Key Empirical Results

As large language models (LLMs) generate more production code, a common argument contends that human authoring ergonomics no longer matter and that software should default solely to the fastest low-level native languages. This study tests a broader **tri-stakeholder research direction** jointly balancing **Human Accountability/Auditability**, **AI Compiler-Verified Synthesis**, and **Cross-Domain Machine Performance** through an executable reference prototype (`VeriSpec v0.1`).

- **RQ1 (Cross-Domain Performance Balance, 12 Languages × 5 Domains = 60 Programs):** Four different languages win across the five domains (`Rust` Compute, `C` Data Structures, `Go` Streaming I/O & Finance, `Zig` Concurrency). With all bounds, effect, and contract checks active, `VeriSpec v0.1` achieves a `1.97×` warm geometric-mean slowdown (`1.38×` cold CLI)—beating `C#` (`2.08×`), `Swift` (`2.09×`), `Java 25` (`2.60×`), `Bun` (`4.06×`), `Node.js` (`4.83×`), and `Python 3.15` (`56.98×`)—while tying `C` for lowest average peak RSS (`8.19 MB`) with `69.6 KB` native binaries.
- **RQ2 (Human Auditability Surface):** `VeriSpec` reaches `100.0%` on our 7-criterion static guardrail rubric (vs. `57.1%` `Rust`, `50.0%` `Swift`, `7.1%` `C`/`C++`). Compiler-emitted **Human Audit Cards** narrow human review scope by `57.9%` (`8` effectful/parallel functions out of `19`) while verifying every function stays within Crichton et al.'s (2021) seven-variable working-memory threshold (`2`–`5` mutable locals).
- **RQ3 (Live Google GenAI Interactions API — 180 Runs on `Gemini 4 Hydrogen` & `Gemini 4 Neon`):** Supplying only a 720-token grammar brief for zero-shot `VeriSpec v0.1`, both frontier tiers achieved `100.0%` Compile@1 and `100.0%` Pass@1 across hidden edge-case tests (`30/30`, `0.0%` silent-bug escape), while revealing a quantified **`2.73×` In-Context Verification Reasoning-Token Tax** (`4,217.9` vs. `1,544.3` mainstream mean output+thinking tokens; total evaluated API spend `USD 4.28`).

---

## Authors, Contributors & AI Transparency

This work is transparently co-authored by a human independent researcher and an AI system. See [CONTRIBUTORS.md](CONTRIBUTORS.md) and Section 8 of the manuscript for full [CRediT](https://credit.niso.org/) role documentation.

| Contributor | Role | Key Responsibilities |
| :--- | :--- | :--- |
| **`hobby-programmer-5000`** (`hobbyprogrammer5000@gmail.com`) | **First & Corresponding Author (Human)** | Primary conceptualization (tri-stakeholder thesis), research scope & domain framing, hardware/API budget governance, model-deprecation audit (`gemini-3.8-flash` removal), editorial oversight & final approval |
| **`Gemini 4 Neon (Antigravity)`** | **Co-Author (AI Partner)** | 29-study literature synthesis, `VeriSpec v0.1` compiler (`3,437` LOC + `212` LOC tests), 60 benchmark implementations, 180-run API harness, interactive/static visualizations, English & Korean manuscript drafting under automated `/reference-fact-check` & `/anti-slop-editor` gates |

---

## Repository Structure

```text
tri-stakeholder-pl-design/
├── paper/
│   ├── manuscript_en.pdf / .md                # Full English archival paper (14 pp., 29 verified DOIs)
│   ├── executive_summary_ko.pdf / .md         # Korean executive summary companion (4 pp.)
│   └── build_pdfs.py                          # Reproducible headless Chrome/Edge academic PDF builder
├── verispec/                                  # VeriSpec v0.1 prototype compiler (lexer, parser, checker, audit card, C11 backend)
├── benchmarks/
│   ├── SPEC.md                                # Bit-for-bit identical 5-domain specifications
│   ├── generate_data.py                       # Deterministic log (13.28 MB) & ledger (3.54 MB) generator
│   ├── langs/                                 # 12 languages × 5 domains = 60 standard-library implementations
│   ├── run_benchmarks.py                      # Controlled harness (build, cold/warm time, Win32 Peak RSS, checksums)
│   ├── analyze_auditability.py                # Static complexity, token footprint, and guardrail rubric analyzer
│   ├── audits/                                # Compiler-emitted Human Audit Cards (*.audit.md / *.audit.json)
│   └── results/                               # Raw JSON benchmark & auditability datasets
├── experiments/
│   ├── ai_verifier_loop.py                    # Google GenAI Interactions API compiler-feedback repair harness
│   ├── summarize_ai_results.py                # Aggregation & Pareto figure generator
│   └── results/                               # Raw 180-run Interactions API logs & summary JSON
├── visualizations/
│   ├── build_visualizations.py                # Generates interactive bouncing-ball race HTML + PNG/SVG charts
│   ├── benchmark_race.html                    # Interactive 12-language × 5-domain race visualizer
│   └── fig1..fig5 (*.png, *.svg)              # Publication-ready figures
├── docs/
│   ├── 01_literature_and_language_survey.md   # 29-reference DOI-verified preliminary survey (KO)
│   └── 02_research_blueprint_and_cost_plan.md # Experimental design & API budget plan
├── CONTRIBUTORS.md                            # Detailed CRediT co-authorship & role breakdown
├── CITATION.cff                               # GitHub native citation metadata
├── .zenodo.json                               # Official Zenodo-GitHub archival metadata
├── ZENODO_PUBLISH_GUIDE.md                    # Step-by-step Zenodo DOI publication checklist
├── LICENSE                                    # MIT License (source code)
└── LICENSE-CC-BY-4.0.md                       # CC BY 4.0 License (manuscript, figures, datasets)
```

---

## Reproduction Commands

```powershell
# 1. Verify VeriSpec v0.1 prototype compiler self-tests
$env:PYTHONPATH = "."
python -m verispec.test_verispec

# 2. Generate deterministic datasets (D3 logs, D5 ledger)
python benchmarks/generate_data.py

# 3. Run 12-language x 5-domain local benchmark suite
python -u benchmarks/run_benchmarks.py --build-runs 3 --cold-runs 5 --warm-reps 5

# 4. Run static auditability metrics & build interactive + static visualizations
python benchmarks/analyze_auditability.py
python visualizations/build_visualizations.py

# 5. Dry-run (0 USD) or execute Google GenAI Interactions API experiment
python experiments/ai_verifier_loop.py --models gemini-4-hydrogen gemini-4-neon --reps 3
# (Add --execute --max-usd 11.0 with GEMINI_API_KEY set to run live)
python experiments/summarize_ai_results.py

# 6. Rebuild typeset archival PDFs (requires Chrome or Edge)
python paper/build_pdfs.py
```

---

## Citation

```bibtex
@misc{hobby_programmer_5000_2026_tri_stakeholder_pl,
  author       = {hobby-programmer-5000 and {Gemini 4 Neon (Antigravity)}},
  title        = {{Co-Designing Programming Languages for Humans, AI Agents, and Machines: Empirical Foundations for Domain-Balanced, Auditable, and Compiler-Verified Software}},
  year         = 2026,
  month        = dec,
  publisher    = {Zenodo},
  version      = {1.0.0},
  doi          = {10.5281/zenodo.24711531},
  url          = {https://doi.org/10.5281/zenodo.24711531}
}
```

## Dual Licensing

| Scope | License | Link |
| :--- | :--- | :--- |
| **Source Code** (`verispec/`, `benchmarks/langs/`, scripts, `benchmark_race.html`) | **MIT License** | [LICENSE](LICENSE) |
| **Manuscripts, Figures & Datasets** (`paper/`, `docs/`, `fig1`–`fig5`, JSON logs, audit cards) | **CC BY 4.0** | [LICENSE-CC-BY-4.0.md](LICENSE-CC-BY-4.0.md) |

---

## Acknowledgments & Inspiration

This research direction originated from two public community posts on X (formerly Twitter):

- **Ibro (`@axeng200`):** https://x.com/axeng200/status/2126421896304750770 — C# optimization study and 11-language horizontal bouncing-ball race visualization (extending Ben Dicken, `@BenjDicken`'s benchmark visualization format).
- **kenji (`@kenjinote`):** https://x.com/kenjinote/status/2127317663924056163 — Human-perspective versus computer-binary comparison of `C++` (`12.0 KB`) and `Python` (`7.72 MB`).
