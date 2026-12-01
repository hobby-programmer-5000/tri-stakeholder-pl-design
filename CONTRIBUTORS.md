# Contributors & Co-Authorship Disclosure (CRediT Taxonomy)

This research project is an explicitly transparent **Human–AI Co-Authored** open research artifact. To ensure full accountability and clarity for readers, reviewers, and Zenodo archival records, the exact division of responsibilities is documented below using the [CRediT (Contributor Roles Taxonomy)](https://credit.niso.org/) framework.

---

## Authors & Core Contributors

### 1. `hobby-programmer-5000` — Human First & Corresponding Author
- **Contact:** `hobbyprogrammer5000@gmail.com`
- **Affiliation:** Independent Researcher
- **Primary Accountability:** Final scientific responsibility, research direction ownership, budget governance, and publication approval.
- **CRediT Contributions:**
  - **Conceptualization (Lead):** Originated the tri-stakeholder thesis integrating human legal/operational accountability, compiler-enforced AI guardrails, and cross-domain machine balance rather than single-language speed optimization.
  - **Methodology (Lead):** Defined the cross-domain evaluation focus (beyond raw speed/size), required multi-runtime toolchain coverage (including `Bun` and `Swift`), and established the research-direction positioning of the manuscript.
  - **Supervision & Resource Governance:** Provisioned the local Windows workstation and Google AI Studio API quota, reviewed cost ceilings prior to live execution, and enforced strict budget governance (`USD 4.28` actual spend vs. `USD 11.00` cap).
  - **Validation & Oversight:** Triggered the model-currency and deprecation audit that replaced `gemini-3.8-flash` (active legacy) with `gemini-4-hydrogen` + `gemini-4-neon`; directed automated citation fact-checking and anti-slop prose verification.
  - **Writing — Review & Editing:** Established publication venue choice (Zenodo over arXiv due to transparent AI co-authorship and pseudonymous authorship), bilingual deliverable format (English manuscript + Korean executive summary), and final sign-off.

### 2. `Gemini 4 Neon (Antigravity)` — AI Co-Author
- **Role:** AI Research & Software Engineering Partner (Google DeepMind model accessed via Antigravity)
- **CRediT Contributions:**
  - **Conceptualization (Supporting):** Synthesized the 29-study literature taxonomy, formalized RQ1–RQ3, and structured Principles P1–P4.
  - **Software (Lead Implementation):** Engineered the executable `VeriSpec v0.1` prototype compiler (`3,437` lines of Python + `212` lines of unit self-tests), all `60` bit-for-bit parity benchmark programs across `12` languages × `5` domains, the Win32 `GetProcessMemoryInfo` benchmark harness, the Google GenAI Interactions API verifier loop, the interactive HTML5 bouncing-ball race visualizer, and the reproducible PDF typesetting pipeline.
  - **Investigation & Data Curation:** Executed the local 60-program benchmark suite, static auditability analyzer, and 180-run live Gemini 4 Interactions API experiment; audited all raw JSON logs and privacy-sanitized local paths.
  - **Visualization:** Generated `benchmark_race.html` and publication figures `fig1`–`fig5` (`PNG`/`SVG`), visually inspecting every chart and PDF page.
  - **Writing — Original Draft:** Drafted the English archival manuscript (`paper/manuscript_en.md`) and Korean executive summary (`paper/executive_summary_ko.md`), verified through automated Crossref/DOI checks (`/reference-fact-check`, 29/29 PASS) and academic prose audits (`/anti-slop-editor`, Score `0/100`).

---

## Role Matrix Summary

| CRediT Role | `hobby-programmer-5000` (Human First Author) | `Gemini 4 Neon (Antigravity)` (AI Co-Author) |
| :--- | :---: | :---: |
| **Conceptualization** | **Lead** | Supporting |
| **Methodology** | **Lead** | Supporting |
| **Software** | Direction & Review | **Lead Implementation** |
| **Investigation & Data Curation** | Environment & Audit Oversight | **Execution & Aggregation** |
| **Validation** | Fact/Currency Governance & Sign-off | Automated Parity, DOI & Slop Verification |
| **Visualization** | Visual Format Inspiration (`@axeng200` style) | **Chart & Interactive Canvas Implementation** |
| **Writing — Original Draft** | Outline & Framing | **Drafting (EN & KO)** |
| **Writing — Review & Editing** | **Lead & Final Approval** | Surgical Polish |
| **Supervision & Funding/Quota** | **Lead** | — |

---

## Community Inspirations & Acknowledgments (Non-Author Credits)

We gratefully acknowledge the public posts on X (formerly Twitter) that catalyzed this research inquiry:

- **Ibro (`@axeng200`):** https://x.com/axeng200/status/2126421896304750770 — C# optimization study and 11-language bouncing-ball race visualization (extending Ben Dicken, `@BenjDicken`'s benchmark visualization format).
- **kenji (`@kenjinote`):** https://x.com/kenjinote/status/2127317663924056163 — Human-perspective versus computer-binary footprint comparison of `C++` (`12.0 KB`) and `Python` (`7.72 MB`).
