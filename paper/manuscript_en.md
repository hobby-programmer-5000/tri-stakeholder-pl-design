# Co-Designing Programming Languages for Humans, AI Agents, and Machines: Empirical Foundations for Domain-Balanced, Auditable, and Compiler-Verified Software

**Authors:**
`hobby-programmer-5000`^1 (Corresponding Author, `hobbyprogrammer5000@gmail.com`), `Gemini 4 Neon (Antigravity)`^2 (AI Co-Author)

^1 Independent Researcher
^2 AI Research and Software Engineering Partner (Google DeepMind model accessed via Antigravity)

**Target Archival Venue:** Zenodo Open Research Archive (prepared to ACM SIGPLAN OOPSLA / IEEE-ACM ICSE archival standards; see Section 8 for full AI Co-Authorship and Transparency Disclosure)
**Date:** December 1, 2026

---

## Abstract

Programming language design has historically balanced machine execution efficiency against human authoring ergonomics. As large language models (LLMs) increasingly generate and refactor production code, a prominent counter-argument contends that authoring cost approaches zero and that software should default exclusively to the fastest, lowest-level native languages. This view overlooks a third constraint: humans remain legally and operationally accountable for reviewing, approving, and maintaining AI-generated code, while machines execute heterogeneous workloads where no single language dominates every domain.

This paper proposes a tri-stakeholder research direction for programming language design that treats human auditability, compiler-enforced AI verification, and balanced cross-domain machine efficiency as joint first-class objectives. Grounded in a systematic literature synthesis of 29 peer-reviewed studies across program comprehension, code review, AI code synthesis, formal contracts, and runtime performance, we derive four design principles: (1) strict static verification oracles with machine-readable diagnostics for AI self-repair, (2) declarative side-effect and contract surfaces paired with compiler-emitted Human Audit Cards aligned to human working-memory limits, (3) domain-adaptive native lowering that avoids catastrophic slowdowns across heterogeneous workloads, and (4) explicit separation of verified safe code from unchecked escape hatches.

To test whether these guarantees can coexist with competitive multi-domain performance, we implement an executable research prototype (`VeriSpec v0.1`) featuring transitive call-graph effect checking, Design-by-Contract runtime enforcement, checked fixed-point arithmetic, statically race-free `parallel_for` concurrency, and automatic audit manifest emission. We evaluate `VeriSpec` against 11 mainstream languages (`C`, `C++`, `Rust`, `Zig`, `C#`, `Go`, `Swift`, `Java 25`, `Node.js`, `Bun`, and `Python 3.15`) across five deterministic domains (`Compute`, `Data Structures`, `Streaming I/O`, `Multi-Core Concurrency`, and `Auditable Finance`) with bit-for-bit checksum verification, alongside an interactive bouncing-ball race visualizer. Empirically, no baseline language wins every domain (`Rust` leads Compute, `C` leads Data Structures, `Go` leads Streaming I/O and Finance, and `Zig` leads Concurrency). With all bounds, effect, and contract checks enabled, `VeriSpec` attains a 5-domain warm geometric-mean slowdown of `1.97×` (cold CLI `1.38×`), outperforming `C#` (`2.08×`), `Swift` (`2.09×`), `Java 25` (`2.60×`), `Bun` (`4.06×`), `Node.js` (`4.83×`), and `Python 3.15` (`56.98×`), while tying `C` for lowest average peak memory (`8.19 MB`) and compact native binaries (`69.6 KB`). In a 180-run live Google GenAI Interactions API evaluation (`Gemini 4 Hydrogen` and `Gemini 4 Neon`, `thinking_level="medium"`, `USD 4.28` cumulative API spend across six languages and five tasks), all six languages (including zero-shot `VeriSpec`, provided solely through a 720-token in-context grammar brief) achieved `100.0%` first-pass compilation, `100.0%` hidden-test pass rate, and `0.0%` silent-bug escape (`1.00` mean turns), refuting the objection that frontier LLMs cannot synthesize novel strictly verified languages. Quantitatively, however, zero-shot `VeriSpec` incurred a `4.45×` input-token premium (`927.4` vs. `208.6` mainstream mean) and a `2.73×` output-plus-thinking reasoning-token tax (`4,217.9` vs. `1,544.3` mean tokens; `USD 0.051` vs. `USD 0.018` per run). Rather than advocating adoption of a single prototype language, these results provide quantitative evidence that compiler-enforced auditability, zero-shot LLM synthesizability, and balanced cross-domain execution are jointly achievable design targets for next-generation languages.

---

## 1. Introduction and Problem Definition

For six decades, programming language adoption reflected a two-way trade-off between machine efficiency and human productivity. Systems languages such as `C` and `C++` exposed hardware control at the expense of memory safety and developer effort, whereas dynamically typed scripting languages such as `Python` and `JavaScript` minimized authoring friction at the cost of substantial runtime and energy overhead (Pereira et al., 2021).

Recent advances in LLM-driven software engineering challenge this two-way framing. Public engineering debates now question whether human-facing syntactic ergonomics still matter when AI agents can draft implementations in low-level compiled languages at negligible marginal typing cost. Two contrasting intuitions have emerged in the developer community. One view argues that binary footprint and machine execution efficiency should dominate once humans stop typing boilerplate manually. A second view argues that static languages with modern tooling and strong compilers are more effective targets for AI optimization loops.

Both positions leave a critical gap. Removing human typing effort does not remove human accountability. Engineers, security auditors, and organizations remain responsible when AI-generated software leaks memory, miscalculates financial rounding, introduces subtle race conditions, or triggers regulatory failure. Empirical studies show that AI code assistants shift human effort from authoring to verification (Liang et al., 2024; Mozannar et al., 2024) and can induce dangerous overconfidence in insecure code (Pearce et al., 2022; Perry et al., 2023). Concurrently, benchmarks spanning multiple domains demonstrate that single-workload speed rankings fail to capture cross-domain trade-offs: a language tuned for tight numerical kernels can lag on text streaming, build latency, or memory footprint.

### Problem Statement

We formalize the contemporary language design challenge as a **tri-stakeholder co-design problem** among three distinct actors whose bottlenecks conflict under current mainstream languages:

1. **The Human Accountable Reviewer** faces severe short-term working-memory bounds when mentally tracing program state (Crichton et al., 2021) and high comprehension overhead during code review (Bacchelli & Bird, 2013).
2. **The AI Generator and Compiler Loop** produces plausible but subtly buggy implementations across diverse languages (Cassano et al., 2023; Liu et al., 2023; Pan et al., 2024) unless constrained by strict, deterministic static oracles (Mündler et al., 2025).
3. **The Execution Machine** imposes concrete penalties across compilation latency, cold-start overhead, JIT warmup instability (Barrett et al., 2017), garbage-collection memory amplification (Hertz & Berger, 2005), and cross-domain throughput variance.

Our research objective is to define and quantitatively test a **language design direction**, not to promote a production competitor to established ecosystems. Specifically, we investigate three research questions:

* **RQ1 (Cross-Domain Performance Balance):** Can a language enforcing static effect tracking, Design-by-Contract checks, strict numeric types, and compile-time race freedom achieve balanced, competitive build time, execution time, peak memory, and binary size across five heterogeneous domains without specializing for a single microbenchmark?
* **RQ2 (Human Auditability Surface):** How does embedding explicit domain profiles, effect declarations, contracts, and working-memory diagnostics into the compiler change the static verification surface exposed to a human reviewer?
* **RQ3 (AI Compiler-Feedback Convergence):** Across two tiers of current frontier LLMs (`Gemini 4 Hydrogen` and `Gemini 4 Neon`), how do strict compiler oracles and structured JSON diagnostics affect first-pass compilation, compiler-guided repair convergence, and silent-bug escape rates relative to mainstream languages?

---

## 2. Related Work

We organize prior literature along four thematic lines and clarify the specific gap addressed by this study.

### 2.1 Human Cognitive Limits and Code Review Bottlenecks

Controlled cognitive experiments establish hard bounds on human program comprehension. Crichton et al. (2021) demonstrated that programmers tracing concrete program executions reliably retain roughly seven variable-value associations in working memory before association-swapping errors increase sharply. In industrial code review, Bacchelli & Bird (2013) found that understanding change intent and context, rather than mechanical bug spotting, constitutes the primary obstacle for reviewers. Large-scale empirical studies corroborate that smaller, well-scoped review units improve defect detection (Rigby & Bird, 2013), whereas insufficient review coverage directly predicts higher post-release defect rates (McIntosh et al., 2016).

AI coding assistants alter rather than eliminate these human bottlenecks. Mozannar et al. (2024) modeled developer sessions using the 12-state CUPS taxonomy and quantified substantial hidden time spent verifying, editing, and recovering from AI code suggestions. Liang et al. (2024) surveyed developers at scale and identified verification burden and intent mismatch as leading usability barriers. In security-critical tasks, Perry et al. (2023) observed that participants assisted by an LLM produced significantly less secure code than unaided controls while expressing stronger confidence that their solutions were secure.

Empirical studies of static type systems reveal nuanced benefits for human maintainability. Hanenberg et al. (2014) found statistically significant maintainability gains from static typing when using undocumented APIs and fixing type-related defects. Gao et al. (2017) retrofitted Flow and TypeScript onto historical JavaScript bugs that had survived review and testing, detecting roughly 15% of public defects statically. Conversely, Berger et al. (2019) reproduced and reanalyzed earlier GitHub defect studies and found that causal language-to-defect effect sizes in mined repositories are small and heavily confounded. Fulton et al. (2021) studied organizational adoption of `Rust`, confirming that compile-time memory safety lowers downstream debugging cost while ownership and lifetime complexity create steep human learning barriers. Unlike studies focusing strictly on static typing or manual Rust ergonomics, our work targets explicit effect and contract audit artifacts tailored to human reviewers supervising AI-authored code.

### 2.2 AI Code Synthesis Failures and Verification-Guided Loops

Evaluations across languages reveal uneven LLM reliability. Cassano et al. (2023) translated coding benchmarks across more than 18 languages (`MultiPL-E`) and documented sharp accuracy drops outside high-resource training distributions. Pearce et al. (2022) measured high rates of CWE security weaknesses in Copilot completions across 89 security scenarios. Liu et al. (2023) introduced `EvalPlus` to show that augmenting shallow test suites exposes large proportions of hidden edge-case defects in LLM solutions previously judged correct. At repository scale, Jimenez et al. (2023) (`SWE-bench`) highlighted persistent failure modes across multi-file dependencies, while Pan et al. (2024) cataloged compilation, runtime, and semantic errors introduced when LLMs translate code across language semantics.

Embedding formal or type-theoretic checkers inside generation loops substantially mitigates these failures. Mündler et al. (2025) applied type-constrained decoding at PLDI 2025 to eliminate wide classes of syntactic and type errors during token generation. Drawing on Bertrand Meyer's Design by Contract (Meyer, 1992) and Rustan Leino's automated verifier `Dafny` (Leino, 2010), Misu et al. (2024) demonstrated LLM synthesis paired with SMT-backed verification of `Dafny` methods. For side-effect isolation, Leijen (2017) established efficient compilation strategies for row-typed algebraic effects in `Koka`.

Most recently, three language proposals directly target LLM workflows: `Pel` (Mohammadi, 2025) introduces a minimal capability-controlled syntax for orchestrating AI agents; `Quasar` (Mell et al., 2025) separates internal logic from external LLM tool calls via effect annotations to enable access control and parallelization; and `Djinnlang` (Henniger et al., 2026) places an LLM and `Dafny` verifier inside a specification-driven compiler. While these pioneering systems address agent orchestration or specification synthesis, they do not evaluate balanced cross-domain native execution (compute, data structures, streaming I/O, multi-core concurrency, and auditable finance) alongside automated human-review cognitive-load summaries. Our study specifically targets this intersection.

### 2.3 Machine Execution, Memory Management, and Runtime Trade-offs

Systems literature documents enduring trade-offs beneath surface syntax. Szekeres et al. (2013) systematized the long-running conflict between memory-corruption exploits in unsafe languages (`C`/`C++`) and runtime mitigation costs, whereas Jung et al. (2018) (`RustBelt`) formally proved the semantic soundness of `Rust`'s ownership discipline for zero-overhead memory safety. Comparing memory reclamation strategies, Hertz & Berger (2005) showed that garbage collection matches explicit allocation throughput only with substantial heap headroom (roughly 5x live data) and degrades markedly under tight memory budgets. For managed runtimes, Barrett et al. (2017) demonstrated that JIT virtual machines frequently fail to reach stable steady states or exhibit high warmup variance. Across 27 languages, Pereira et al. (2021) measured energy, execution time, and memory simultaneously, confirming large efficiency gaps between compiled and interpreted languages while showing that the fastest language does not always minimize memory or energy. Our five-domain benchmark builds directly on these findings by separating cold CLI execution from warm steady-state execution and tracking kernel peak working-set memory and build latency jointly.

---

## 3. Tri-Stakeholder Bottleneck Taxonomy and Design Principles

Synthesizing the 29 studies above with a structural audit of 11 mainstream languages (`C`, `C++`, `Rust`, `Zig`, `C#`, `Go`, `Swift`, `Java`, `Node.js`, `Bun`, and `Python`) exposes a trilemma. Unsafe native languages (`C`, `C++`) optimize machine speed but provide weak compiler guardrails against AI memory errors and high human tracing cost. Dynamic scripting languages (`Python`, `JavaScript`) minimize small-scale authoring friction but suffer severe pure-compute and concurrency slowdowns alongside minimal static verification. High-assurance systems languages (`Rust`) pair strong compiler verification with native performance, yet lifetime complexity and lack of built-in effect or contract summaries leave human reviewers manually auditing side-effect scope and business invariants.

To resolve this trilemma as a design direction, we articulate four co-design principles:

1. **Principle P1 (AI Dimension: Strict Compiler Oracles with Machine-Readable Diagnostics):** Every implicit numeric coercion, ignored error return, mutable aliasing hazard in parallel loops, and undeclared side effect should fail compilation with deterministic JSON diagnostics (`error_code`, `line`, `col`, `hint`) suitable for automated LLM repair loops.
2. **Principle P2 (Human Dimension: Declarative Audit Surfaces Bounded by Working Memory):** Functions must declare their domain profile, permitted side effects, and pure pre/post-conditions in their header. The compiler should automatically emit a concise **Human Audit Card** highlighting only effectful functions, unchecked escape blocks, missing audit contracts, and functions exceeding the empirically grounded seven-variable working-memory threshold (Crichton et al., 2021).
3. **Principle P3 (Machine Dimension: Domain-Adaptive Native Lowering for Cross-Domain Balance):** Rather than chasing a microbenchmark crown in one domain at the cost of collapsing in another, the compiler should lower verified high-level constructs to native code with clean domain execution profiles (`compute`, `data`, `io`, `concurrent`, `audit`), keeping compilation latency, cold start, warm runtime, peak RSS, and binary size consistently competitive.
4. **Principle P4 (Accountability Dimension: Explicit Trust Boundaries):** Any bounds-check bypass or low-level escape hatch (`unchecked { ... }`) must require an explicit `unchecked` effect capability in the function signature and surface prominently in the audit manifest, allowing accountable human reviewers to focus scrutiny on unverified boundaries.

---

## 4. Reference Language Architecture and Prototype Implementation (`VeriSpec v0.1`)

To evaluate Principles P1–P4 empirically rather than purely conceptually, we built `VeriSpec v0.1`, a standalone executable prototype compiler (3,437 lines of Python implementing lexer, recursive-descent parser, static verifier, audit card emitter, and C11 native backend lowering to `gcc -O3` or `zig cc -O3`, accompanied by 212 lines of automated self-tests).

### 4.1 Language Surface and Static Checks

Every `VeriSpec` module begins with `module <name>` and restricts top-level items to typed `const`, `struct`, and `@domain(<profile>) fn` declarations. Each function specifies:

* **Domain Profile:** `@domain(compute | data | io | concurrent | audit)`
* **Explicit Effect Set:** `effects [pure]` or a non-empty subset of `{alloc, io, fs_read, parallel, unchecked}`. Combining `pure` with any side effect is rejected (`E_INVALID_EFFECT_SET`). Static call-graph checking enforces `effects(callee) ⊆ effects(caller)` transitively (`E_EFFECT_VIOLATION`).
* **Design-by-Contract Clauses:** Pure boolean `requires` and `ensures` predicates (binding `result` in postconditions) verified for purity (`E_CONTRACT_IMPURE`) and lowered into deterministic runtime trap guards.
* **Strict Type and Immutability Discipline:** All local bindings require explicit types (`let` immutable by default, `var` mutable). Implicit numeric coercions (`i64 + f64`) are forbidden (`E_TYPE_MISMATCH`). For financial and audit logic, `fixed64` encapsulates scaled 64-bit integer minor units with overflow-checked addition/subtraction (`__builtin_add_overflow`) and exact half-up basis-point scaling (`fixed64_mul_bps`); constructing `fixed64` from `f64` is statically rejected (`E_FIXED64_FLOAT_CAST`).
* **Mandatory Result Handling:** Calling any function returning `Result<T, i32>` without binding, inspecting, or propagating via `try` triggers `E_UNUSED_RESULT`.
* **Statically Race-Free Parallelism:** `parallel_for tid in start..end into out_arr { ... }` lowers onto native OS threads (Win32 `CreateThread` / POSIX `pthread`) while statically forbidding mutations to any outer variable other than `out_arr[tid]` indexed strictly by the loop variable `tid` (`E_PARALLEL_RACE`).

### 4.2 Compiler-Emitted Human Audit Card

On every successful build, `verispec --audit-out <file>.audit.md` emits both a human-readable Markdown Audit Card and machine-readable JSON metrics. For example, compiling `d5_audit.vs` produces a compact 20-line verification summary confirming `3` total functions (`1` pure, `2` effectful), `100.0%` non-main contract coverage, `0` unchecked blocks, and a peak working-memory count of `5` mutable locals (`<= 7` threshold), directing the human auditor exclusively to the two functions touching external I/O (`run_ledger` and `main`).

### 4.3 Negative Self-Test Verification

A dedicated unit test suite (`verispec/test_verispec.py`) verifies that `VeriSpec v0.1` rejects seven distinct error classes at compile time (`E_EFFECT_VIOLATION`, `E_TYPE_MISMATCH`, `E_FIXED64_FLOAT_CAST`, `E_IMMUTABLE_ASSIGN`, `E_UNUSED_RESULT`, `E_PARALLEL_RACE`, and unauthorized `unchecked` usage), traps violated `requires` contracts at runtime (exit code `99`), and executes multi-threaded `fixed64` end-to-end binaries identically to mathematical reference outputs.

---

## 5. Experimental Design and Methodology

### 5.1 Experimental Environment

All local compilation and execution experiments ran on a single dedicated workstation to preserve strict apples-to-apples hardware comparability:

* **Hardware:** Intel Core i7-9750H (6 physical cores / 12 hardware threads, 2.60 GHz base), 31.84 GB physical RAM, NVIDIA GeForce RTX 2070 Max-Q (unused for local CPU benchmarks; LLM inference offloaded via Google GenAI Interactions API).
* **Operating System:** Windows 10 (build `10.0.19045`, x86_64).
* **Compilers and Runtimes (All 12 Tested Natively):**
  `C` (MinGW-W64 WinLibs GCC `16.2.0`, `-O3 -std=c11`), `C++` (G++ `16.2.0`, `-O3 -std=c++20`), `Rust` (`rustc 1.100.0`, `-O`), `Zig` (`0.17.1`, `-OReleaseFast`), `VeriSpec v0.1` (frontend + GCC `16.2.0 -O3` backend with bounds and contract checks enabled), `C#` (`.NET 9.0.321`, `Release`), `Go` (`1.27.4`), `Swift` (`6.4.3`, `-O` against Windows SDK), `Java` (Eclipse Temurin OpenJDK `25.0.5.1 LTS`), `Node.js` (`v24.22.0`), `Bun` (`1.4.5`), and `Python` (`3.15.0`).

### 5.2 Five Unbiased Domain Workloads (`D1`–`D5`)

To avoid single-paradigm bias, we specified five heterogeneous workloads (`benchmarks/SPEC.md`) restricted strictly to each language's standard library (forbidding external C/CUDA/NumPy wrappers) and validated bit-for-bit identical output checksums across all 60 implementations (`12 languages × 5 domains`):

1. **`D1_compute` (Numerical Stencil):** 300 iterations of a 2D 5-point heat diffusion stencil over a `256 × 256` `f64` grid with fixed boundary and center heat sources (`checksum = 6035724`).
2. **`D2_data` (Data Structures and Memory):** Deterministic 31-bit LCG generation of a directed weighted graph (`V = 15,000`, `E = 90,000`), `100,000` hash-map insert/update operations, and six single-source binary min-heap Dijkstra runs (`checksum = 147820988`). Exact integer arithmetic (`< 2^53`) avoids unfair `BigInt` penalties in JavaScript runtimes.
3. **`D3_io` (Structured Log Streaming):** Line-by-line streaming, filtering (`200 <= status < 600`), and per-`(region, service)` aggregation over a shared `13.28 MB` deterministic file (`300,000` pipe-delimited rows, 24 distinct groups; `checksum = 299699:60217:4949034584:1081105:24`).
4. **`D4_concurrent` (Multi-Core Parallel Pipeline):** 6 parallel workers matching the host's 6 physical cores, each executing `2,000,000` items × 10 rounds of Park-Miller MINSTD modular arithmetic (`max intermediate < 2^53`, unbiased across `i64` and JS `Number`) using each language's idiomatic thread/goroutine/worker primitive (`checksum = 6046412404`).
5. **`D5_audit` (Auditable Financial Settlement Engine):** Exact integer-cent ledger processing over `150,000` transactions (`3.54 MB`) across `1,000` accounts with half-up basis-point fees, tier daily limits, non-negative balance invariants, and deterministic rejection rules (`checksum = 62101:87899:1208524591:21075416:1713400909`).

### 5.3 Measurement Protocol and Balance Metrics

For each `(language, domain)` pair we recorded:
* **Clean Release Build Time:** Median of 3 clean release builds (`0 ms` for interpreted/script runtimes).
* **Cold CLI Wall-Clock Time:** Following one unmeasured parity verification launch (which primes Windows Defender first-execution scanning of newly linked `.exe` binaries), median and interquartile range (IQR) across 5 fresh process invocations (`2` for multi-second Python `D1`/`D4`).
* **Warm Steady-State Time:** Internal monotonic timer measuring per-iteration time over 5 consecutive iterations after 1 untimed warmup pass, repeated across 3 independent trials (median reported) to evaluate JIT runtimes fairly (Barrett et al., 2017).
* **Peak Working-Set Memory (RSS):** Exact OS kernel `PeakWorkingSetSize` queried via Win32 `psapi.GetProcessMemoryInfo` on each child process handle before handle closure.
* **Cross-Domain Balance Index:** For domain $d$, relative slowdown is $r_{l,d} = T_{l,d} / \min_{l'} T_{l',d}$. We report both the 5-domain geometric mean ($\text{GM}_l = (\prod_d r_{l,d})^{1/5}$) and worst-case domain slowdown ($\max_d r_{l,d}$).

### 5.4 Google GenAI Interactions API Compiler-Feedback Protocol

To evaluate RQ3 without local GPU bottlenecks, we designed a controlled compiler-feedback synthesis harness (`experiments/ai_verifier_loop.py`) using the current `google-genai` Python SDK (`client.interactions.create`, `thinking_level="medium"`, `max_output_tokens=32768`). We evaluated two current Gemini 4 models (`gemini-4-hydrogen`, fast balanced tier, and `gemini-4-neon`, frontier tier) across six representative languages (`C`, `Rust`, `Go`, `C#`, `Python`, and `VeriSpec`) and five self-contained domain tasks (`T1`–`T5`, three independent repetitions per pair, totaling `180` task runs). Each task pairs a visible smoke test with hidden adversarial edge-case tests (for example, exact `.50` half-up financial fee rounding and negative/overflow boundary rejections). When compilation or the visible smoke test fails, only the compiler diagnostic or visible failure message is fed back via `previous_interaction_id` for up to 2 repair turns. Hidden tests remain concealed during repair to measure the true **Silent-Bug Escape Rate**: programs that compile cleanly and pass visible smoke checks yet violate hidden edge invariants.

---

## 6. Experimental Results and Analysis

### 6.1 Cross-Domain Execution, Build Time, Memory, and Artifact Efficiency (RQ1)

All 60 implementations compiled cleanly and passed bit-for-bit checksum parity across every timed repetition. Table 1 summarizes cross-domain warm steady-state relative slowdowns, geometric mean (`GM`), worst-case domain slowdown, 5-domain build time, average peak RSS, and average output artifact size.

| Rank | Language / Runtime | D1 Compute | D2 Data | D3 I/O | D4 Concur. | D5 Audit | **Warm GM** | **Worst Dom.** | **Cold GM** | **Build (5D)** | **Avg RSS** | **Avg Artifact** |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | `Rust 1.100` | **1.00×** (13.5 ms) | 1.18× (29.9 ms) | 1.73× (59.9 ms) | 1.19× (94.9 ms) | 1.33× (21.5 ms) | **1.26×** | **1.73×** | 1.20× | 4.89 s | 8.3 MB | 174.0 KB |
| 2 | `Go 1.27` | 3.69× (49.9 ms) | 1.35× (34.3 ms) | **1.00×** (34.7 ms) | 1.22× (96.8 ms) | **1.00×** (16.1 ms) | **1.43×** | 3.69× | **1.15×** | 5.28 s | 10.4 MB | 2,489.1 KB |
| 3 | `C (GCC 16)` | 1.07× (14.4 ms) | **1.00×** (25.3 ms) | 2.24× (77.7 ms) | 1.12× (89.5 ms) | 2.52× (40.7 ms) | **1.47×** | 2.52× | 1.21× | 10.31 s | **8.2 MB** | 68.9 KB |
| 4 | `C++ (G++ 16)` | 1.10× (14.9 ms) | 1.22× (30.8 ms) | 2.13× (73.8 ms) | 1.52× (121.1 ms) | 1.73× (27.9 ms) | **1.50×** | 2.13× | 1.26× | 14.56 s | 8.8 MB | 72.0 KB |
| 5 | `Zig 0.17` | 2.64× (35.7 ms) | 1.62× (41.0 ms) | 1.08× (37.6 ms) | **1.00×** (79.7 ms) | 1.93× (31.2 ms) | **1.55×** | 2.64× | 1.27× | 93.81 s | 11.6 MB | 874.5 KB |
| **6** | **`VeriSpec (Ours)`** | **1.11× (15.0 ms)** | **1.44× (36.4 ms)** | **3.37× (116.7 ms)** | **1.25× (99.4 ms)** | **4.44× (71.7 ms)** | **1.97×** | **4.44×** | **1.38×** | **13.37 s** | **8.2 MB** | **69.6 KB** |
| 7 | `C# (.NET 9)` | 4.00× (54.1 ms) | 2.90× (73.5 ms) | 1.70× (58.8 ms) | 1.25× (100.0 ms) | 1.58× (25.5 ms) | **2.08×** | 4.00× | 2.05× | 16.96 s | 28.0 MB | 158.7 KB (+RT) |
| 8 | `Swift 6.4` | 1.05× (14.3 ms) | 1.37× (34.7 ms) | 2.61× (90.3 ms) | 5.04× (402.0 ms) | 2.11× (34.0 ms) | **2.09×** | 5.04× | 1.82× | 14.81 s | 17.4 MB | 30.6 KB (+DLL) |
| 9 | `Java 25 LTS` | 2.89× (39.0 ms) | 1.86× (47.1 ms) | 3.27× (113.2 ms) | 1.09× (86.6 ms) | 6.20× (99.9 ms) | **2.60×** | 6.20× | 1.86× | 5.61 s | 54.7 MB | 2.5 KB (+JVM) |
| 10 | `Bun 1.4` | 4.94× (66.8 ms) | 1.97× (49.9 ms) | 2.50× (86.7 ms) | 9.36× (745.7 ms) | 4.84× (78.1 ms) | **4.06×** | 9.36× | 2.28× | 0.00 s | 51.6 MB | 1.8 KB (+RT) |
| 11 | `Node.js 24` | 5.74× (77.6 ms) | 1.89× (47.9 ms) | 5.10× (176.7 ms) | 5.77× (459.4 ms) | 8.20× (132.3 ms) | **4.83×** | 8.20× | 2.59× | 0.00 s | 63.5 MB | 1.8 KB (+RT) |
| 12 | `Python 3.15` | 313.1× (4,231 ms) | 16.7× (421.8 ms) | 11.0× (381.3 ms) | 357.1× (28,452 ms) | 29.3× (472.9 ms) | **56.98×** | 357.08× | 12.81× | 0.00 s | 17.9 MB | 1.4 KB (+RT) |

Three empirical patterns stand out in Figures 1–3 (`visualizations/fig1_domain_slowdown_heatmap.png`, `fig2_cross_domain_balance.png`, and `fig3_build_memory_tradeoffs.png`):

1. **No Single Language Dominates All Five Domains:** Four distinct languages hold the fastest median across the five domains (`Rust` in D1, `C` in D2, `Go` in D3 and D5, `Zig` in D4). Even top systems languages exhibit domain sensitivity: `Go` slows to `3.69×` on tight `f64` stencils (`D1`), `C` slows to `2.52×` on `fgets`-buffered line parsing (`D5`), and `Swift` slows to `5.04×` under Windows `DispatchQueue.concurrentPerform` scheduling (`D4`).
2. **Safety, Effects, and Contracts Impose Manageable Cross-Domain Overhead:** With every runtime bounds check, `requires`/`ensures` contract trap, and overflow-checked `fixed64` guard active, `VeriSpec` finishes within `1.11×` of fastest on Compute (`15.0 ms`), `1.44×` on Data Structures (`36.4 ms`), and `1.25×` on 6-core Concurrency (`99.4 ms`). Its highest relative slowdown occurs on `D5_audit` (`4.44×`, `71.7 ms` vs. `Go` `16.1 ms`) due to per-transaction contract validation and `fgets` parsing overhead, yet it still outperforms `Java 25` (`99.9 ms`), `Bun` (`78.1 ms`), `Node.js` (`132.3 ms`), and `Python` (`472.9 ms`). On cold CLI startup (`Cold GM = 1.38×`), `VeriSpec` beats `C#` (`2.05×`), `Swift` (`1.82×`), `Java 25` (`1.86×`), `Bun` (`2.28×`), and `Node.js` (`2.59×`).
3. **Memory, Build Latency, and Binary Footprint Trade-offs:** `VeriSpec` ties `C` for lowest average peak RSS (`8.19 MB`), using `3.4×` less memory than `C#` (`28.0 MB`), `6.7×` less than `Java 25` (`54.7 MB`), and `7.7×` less than `Node.js` (`63.5 MB`, which spikes to `123.0 MB` under `worker_threads` in `D4`). Its standalone average binary size (`69.6 KB`, dynamically linked to UCRT like GCC `C`) is `35×` smaller than `Go` (`2.49 MB`) and `12×` smaller than `Zig` (`874.5 KB`). Clean build latency across all 5 domains (`13.37 s`, of which VeriSpec frontend parsing, static checking, audit generation, and lowering represent `< 30 ms` total) sits below `C++` (`14.56 s`), `Swift` (`14.81 s`), `C#` (`16.96 s`), and `Zig` (`93.81 s` under Windows `-OReleaseFast`).

![Cross-Domain Slowdown Heatmap](../visualizations/fig1_domain_slowdown_heatmap.png)

![Cross-Domain Balance Comparison](../visualizations/fig2_cross_domain_balance.png)

![Build Time and Peak Memory Trade-offs](../visualizations/fig3_build_memory_tradeoffs.png)

An interactive HTML5 Canvas visualizer (`visualizations/benchmark_race.html`) renders all 12 languages in the horizontal bouncing-ball race format popularized by Ben Dicken and Ibro (`@axeng200`), allowing interactive switching across all five domains, aggregate runtime, build latency, and warm vs. cold timing modes.

### 6.2 Static Guardrail Coverage and Human Auditability Surface (RQ2)

Table 2 compares source verbosity (5-domain SLOC and lexical tokens) against a seven-criterion static verification rubric (`type_safety`, `memory_safety`, `race_freedom`, `effect_system`, `contracts`, `no_implicit_num`, and `audit_manifest`) derived from `benchmarks/results/auditability_metrics.json`.

| Language | 5-Domain SLOC | Approx. Tokens | Branch Points | Static Guardrail Rubric (%) | Native Effect System | Built-in Contracts | Compiler Audit Card |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `VeriSpec (Ours)` | 628 | 4,293 | 82 | **100.0%** | Yes | Yes | Yes |
| `Rust 1.100` | 329 | 3,356 | 72 | 57.1% | No | No | No |
| `Swift 6.4` | 359 | 3,305 | 92 | 50.0% | No | No | No |
| `Go 1.27` | 454 | 3,168 | 93 | 42.9% | No | No | No |
| `C# (.NET 9)` | 279 | 2,960 | 68 | 35.7% | No | No | No |
| `Java 25 LTS` | 304 | 3,373 | 74 | 35.7% | No | No | No |
| `Zig 0.17` | 404 | 4,618 | 76 | 35.7% | No | No | No |
| `Node.js / Bun` | 276 | 3,235 | 77 | 21.4% | No | No | No |
| `Python 3.15` | 236 | 2,075 | 51 | 21.4% | No | No | No |
| `C++ (G++ 16)` | 238 | 3,347 | 77 | 7.1% | No | No | No |
| `C (GCC 16)` | 404 | 5,200 | 114 | 7.1% | No | No | No |

Explicit annotations increase `VeriSpec`'s line count (`628` SLOC across 5 domains vs. `329` in `Rust` and `236` in `Python`), yet its lexical token count (`4,293` tokens) remains below both `Zig` (`4,618`) and `C` (`5,200`). Across all five `VeriSpec` benchmark modules, compiler-generated Audit Cards report `0` unchecked escape blocks, `100%` non-main contract coverage on four of five domains (`50%` on `D3_io`), and peak mutable local counts of `2` to `5` per function—never exceeding Crichton et al.'s (2021) seven-variable working-memory threshold. Consequently, human review focus narrows from inspecting all 19 functions across the five modules to inspecting only the 8 functions with declared external I/O or parallelism (a `57.9%` reduction in flagged review units).

### 6.3 AI Code Generation and Compiler-Feedback Verification Loop (RQ3)

All `180` live Google GenAI Interactions API runs (`2` models × `6` languages × `5` domain tasks × `3` repetitions, `thinking_level="medium"`, `max_output_tokens=32768`) completed with `0` API errors. Across the `180` evaluated runs, total token consumption reached `59,112` input tokens and `358,182` output-plus-thinking tokens (`USD 4.2757` evaluated run cost: `USD 1.2743` for `gemini-4-hydrogen` and `USD 3.0014` for `gemini-4-neon`; `USD 4.2842` cumulative billed spend including one `USD 0.0085` retry after a transient Windows Defender lock on a temporary directory). Table 3 summarizes accuracy, token budgets, and per-run API cost across all six languages.

| Language | Runs (`n`) | Compile@1 | Pass@1 (All Hidden) | Silent-Bug Escape | Mean Turns | Mean Input Tok | Hydrogen Mean Out+Think | Neon Mean Out+Think | Combined Mean Out+Think | Avg Cost / Run (`USD`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`VeriSpec (Ours)`** | **30** | **100.0%** | **100.0%** | **0.0%** | **1.00** | **927.4** | **3,844.1** | **4,591.7** | **4,217.9** | **`0.0509`** |
| `Rust 1.100` | 30 | 100.0% | 100.0% | 0.0% | 1.00 | 208.4 | 1,526.5 | 1,815.3 | 1,670.9 | `0.0198` |
| `Go 1.27` | 30 | 100.0% | 100.0% | 0.0% | 1.00 | 208.4 | 1,379.1 | 1,477.0 | 1,428.0 | `0.0167` |
| `C# (.NET 9)` | 30 | 100.0% | 100.0% | 0.0% | 1.00 | 209.4 | 1,498.7 | 1,766.2 | 1,632.4 | `0.0193` |
| `C (GCC 16)` | 30 | 100.0% | 100.0% | 0.0% | 1.00 | 208.4 | 1,657.8 | 1,764.7 | 1,711.3 | `0.0199` |
| `Python 3.15` | 30 | 100.0% | 100.0% | 0.0% | 1.00 | 208.4 | 1,027.0 | 1,530.6 | 1,278.8 | `0.0158` |

Three empirical findings emerge from Figures 4 and 5 (`visualizations/fig4_ai_verification_loop.png` and `fig5_tri_stakeholder_pareto.png`):

1. **Zero-Shot Synthesizability of Novel Strictly Verified Languages:** A frequent objection to proposing new programming languages in the LLM era is pre-training lock-in: low-resource or unseen languages suffer steep accuracy penalties in earlier benchmarks (Cassano et al., 2023). Our experiment refutes the assumption that this penalty is insurmountable for modern reasoning models. Despite zero pre-training exposure to `VeriSpec v0.1`, both `gemini-4-hydrogen` (`15/15`) and `gemini-4-neon` (`15/15`) compiled every program on Turn 1 against our strict effect, type, `fixed64`, and `parallel_for` checker and passed every hidden test case (`30/30 = 100.0%` Pass@1, `0.0%` silent-bug escape) when given a 720-token grammar brief.
2. **Quantifying the In-Context Verification Reasoning Tax:** Zero-shot accuracy on an unseen verified language is not free in inference compute. Relative to the five mainstream languages (`208.6` mean input tokens, `1,544.3` mean output-plus-thinking tokens, `USD 0.0183` mean cost per run), `VeriSpec` required `4.45×` more input tokens (`927.4`) for its grammar specification and `2.73×` more output-plus-thinking tokens (`4,217.9`; `2.71×` on `gemini-4-hydrogen` at `3,844.1` vs. `1,417.8`, and `2.75×` on `gemini-4-neon` at `4,591.7` vs. `1,670.8`). Per solved run, `VeriSpec` averaged `2.78×` the mainstream API cost (`USD 0.0509` vs. `USD 0.0183`; `3.22×` vs. `Python` and `2.57×` vs. `Rust`). Task-level inspection explains where that internal reasoning went: `T2_data` (`5,148.3` mean tokens) and `T1_compute` (`4,603.3` tokens) demanded careful tracking of explicit integer/float casts and heap allocation effects, whereas `T4_concurrent` (`3,338.0` tokens) was `VeriSpec`'s most token-efficient task; by contrast, `T4_concurrent` was `Rust`'s heaviest task (`2,061.8` tokens vs. `Go`'s `1,049.2` tokens) because borrow-checker thread scoping demands more reasoning than declarative `parallel_for`.
3. **Ceiling Effects on Self-Contained Prompts vs. Structural Accountability Guarantees:** On compact, well-specified algorithmic tasks (`T1`–`T5`), `Gemini 4` models with `thinking_level="medium"` hit a `100.0%` accuracy ceiling across all six languages, leaving zero Turn-2 repair differential to measure in this specific prompt suite. We verified offline (`0 USD`) that our test harness strictly catches subtle defects: a `Python` `T5_audit` solution using floating-point truncation passes the visible smoke case (`100000 10000 200 0 -> OK:89800:200`) yet triggers `silent_bug_escape=True` on the hidden half-up rounding input (`100000 25000 125 0`, emitting `OK:74688:312` instead of `OK:74687:313`), whereas `VeriSpec` rejects `fixed64(f64)` at compile time with structured JSON diagnostic `E_FIXED64_FLOAT_CAST`. Consistent with repository-scale findings in `SWE-bench` (Jimenez et al., 2023) and `EvalPlus` (Liu et al., 2023), self-contained greenfield tasks understate the failure rate of real production maintenance; even when an LLM writes correct code on Turn 1, `VeriSpec`'s compiler-emitted Audit Card and static effect boundaries give the accountable human reviewer machine-checked proof of what the program cannot do (no undeclared I/O, no float rounding drift, no data races), a guarantee none of the five mainstream baselines produce natively.

![Live Gemini 4 Interactions API Evaluation](../visualizations/fig4_ai_verification_loop.png)

![Tri-Stakeholder Design Space Pareto Analysis](../visualizations/fig5_tri_stakeholder_pareto.png)

---

## 7. Threats to Validity, Limitations, and Future Work

### 7.1 Threats to Validity

* **Internal Validity:** Compiler optimization flags, standard library buffering strategies (such as `fgets` vs. bulk `readFileAlloc`), and OS scheduling noise can influence relative timings. We mitigated variance by pinning exact toolchain versions, running multi-trial medians with IQR reporting, verifying bit-for-bit identical outputs across all 60 runs, and priming newly linked binaries once to exclude Windows Defender first-scan spikes.
* **Construct Validity:** Our static guardrail rubric and working-memory local-variable count serve as objective proxy metrics grounded in cognitive literature (Crichton et al., 2021), but they do not substitute for controlled human-subject code review experiments measuring real reviewer defect-detection rates and review duration.
* **External Validity:** All local benchmarks ran on one x86_64 Windows 10 workstation (Intel i7-9750H), and our five local workloads (`236`–`628` SLOC) plus five Interactions API synthesis tasks (`T1`–`T5`) are compact standalone programs rather than million-line repositories. In RQ3, frontier `Gemini 4` models with `thinking_level="medium"` saturated all five self-contained tasks at `100%` Pass@1 across all six languages, meaning multi-turn repair differentials and silent-bug escape rates under ambiguous, multi-file repository edits (Jimenez et al., 2023) require a dedicated follow-up benchmark. Cross-platform Linux/ARM64 behavior, incremental builds on large dependency graphs, and third-party ecosystem maturity also remain outside the measured scope.

### 7.2 Prototype Limitations

`VeriSpec v0.1` is a research vehicle designed to test a language direction rather than a production language:
1. It lowers to C11 via `gcc -O3` rather than implementing a native LLVM/Cranelift code generator, so backend compile time (`~2–4 s` per domain) reflects external C compilation rather than an incremental native compiler.
2. Its contracts (`requires`/`ensures`) are currently enforced dynamically at runtime rather than discharged statically via an SMT solver such as Z3/Boogie (Leino, 2010), which explains most of `VeriSpec`'s `4.44×` overhead in `D5_audit`.
3. Its type system lacks user-defined parametric generics, closures, and async I/O event loops, and zero pre-training representation imposed an empirical `2.73×` reasoning-token tax (`4,217.9` vs. `1,544.3` mean tokens) plus `4.45×` input-token grammar overhead during RQ3 synthesis.

### 7.3 Future Work

Four concrete directions follow directly from these empirical findings: (1) combining static SMT contract discharge (eliding proven runtime checks while preserving dynamic traps for unproven branches) to eliminate the `D5_audit` contract overhead; (2) conducting IRB-approved human-subject code review trials comparing defect detection speed and accuracy on raw baseline code versus compiler-emitted Human Audit Cards; (3) constructing a multi-file, underspecified repository-evolution benchmark with intentional silent-bug traps to move beyond the self-contained task ceiling observed in RQ3; and (4) integrating type- and effect-constrained decoding (Mündler et al., 2025) alongside grammar prompt caching to compress the `2.73×` zero-shot reasoning-token tax on novel auditable languages.

---

## 8. AI Co-Authorship and Transparency Disclosure

In keeping with open scientific integrity and to respect readers who hold reservations regarding AI-assisted scholarship, we disclose the exact role of artificial intelligence in this study using the CRediT (Contributor Roles Taxonomy) framework. Because current arXiv authorship policies restrict non-human co-authors and anonymous/pseudonymous account submissions, this work is archived exclusively on **Zenodo** with full source code, raw measurements, and reproducibility scripts.

| CRediT Role | `hobby-programmer-5000` (Human First Author) | `Gemini 4 Neon (Antigravity)` (AI Co-Author) |
| :--- | :--- | :--- |
| **Conceptualization** | Primary lead: formulated the tri-stakeholder thesis (human accountability + compiler guardrails + cross-domain balance), experiment scope, and Zenodo transparency stance | Synthesized literature taxonomy, formalized RQ1–RQ3, and structured the 4-principle design model |
| **Methodology & Software** | Directed language coverage, domain focus, API budget governance, and model deprecation audit (`gemini-3.8-flash` removal) | Implemented `VeriSpec v0.1`, 60 benchmark programs across 12 languages, verification harnesses, and visualization scripts |
| **Validation & Investigation** | Verified local environment setup, reviewed API spend ceiling, audited factual claims and model currency | Executed local 60-program parity suite, Interactions API loops, automated Crossref/DOI checks (`ref-fact-checker`), and prose audits (`anti-slop-editor`) |
| **Writing — Draft & Review** | Defined manuscript positioning, structural requirements, tone guardrails, and final approval | Drafted English manuscript and Korean executive summary under deterministic anti-slop and citation-verification gates |

All experimental numbers reported in this manuscript were generated by executing real compiled binaries and live API runs on documented hardware and verified programmatically against raw JSON logs. Every external scholarly citation was validated against live Crossref / DOI Handle metadata via `/reference-fact-check` (`Tier 0` + `Tier 1`).

---

## 9. Acknowledgments

The conceptualization of this study was directly inspired by two public technical posts on X (formerly Twitter) and the community discussions surrounding them:

* **Ibro (`@axeng200`):** for the C# optimization experiment and 11-language horizontal bouncing-ball visualization posted at https://x.com/axeng200/status/2126421896304750770 (which built upon the bouncing-ball benchmark visualization style introduced by Ben Dicken, `@BenjDicken`, and sparked the debate over AI-friendly high-performance languages).
* **kenji (`@kenjinote`):** for the concise human-perspective versus computer-binary comparison between `C++` (`12.0 KB`) and `Python` (`7.72 MB`) posted at https://x.com/kenjinote/status/2127317663924056163 (commenting on `@PythonPr`'s language comparison meme), which motivated our initial inquiry into human accountability versus machine efficiency.

---

## References

- Bacchelli, A., & Bird, C. (2013). Expectations, outcomes, and challenges of modern code review. *2013 35th International Conference on Software Engineering (ICSE)*, 712–721. https://doi.org/10.1109/ICSE.2013.6606617
- Barrett, E., Bolz-Tereick, C. F., Killick, R., Mount, S., & Tratt, L. (2017). Virtual machine warmup blows hot and cold. *Proceedings of the ACM on Programming Languages*, *1*(OOPSLA), Article 52. https://doi.org/10.1145/3133876
- Berger, E. D., Hollenbeck, C., Maj, P., Vitek, O., & Vitek, J. (2019). On the impact of programming languages on code quality: A reproduction study. *ACM Transactions on Programming Languages and Systems*, *41*(4), Article 21. https://doi.org/10.1145/3340571
- Cassano, F., Gouwar, J., Nguyen, D., Nguyen, S., Phipps-Costin, L., Pinckney, D., Yee, M.-H., Zi, Y., Anderson, C. J., Feldman, M. Q., Guha, A., Greenberg, M., & Jangda, A. (2023). MultiPL-E: A scalable and polyglot approach to benchmarking neural code generation. *IEEE Transactions on Software Engineering*, *49*(7), 3675–3691. https://doi.org/10.1109/TSE.2023.3267446
- Crichton, W., Agrawala, M., & Hanrahan, P. (2021). The role of working memory in program tracing. *Proceedings of the 2021 CHI Conference on Human Factors in Computing Systems*, Article 343. https://doi.org/10.1145/3411764.3445257
- Fulton, K. R., Chan, A., Votipka, D., Hicks, M., & Mazurek, M. L. (2021). Benefits and drawbacks of adopting a secure programming language: Rust as a case study. *Seventeenth Symposium on Usable Privacy and Security (SOUPS 2021)*, 597–616. USENIX Association. https://www.usenix.org/conference/soups2021/presentation/fulton
- Gao, Z., Bird, C., & Barr, E. T. (2017). To type or not to type: Quantifying detectable bugs in JavaScript. *2017 IEEE/ACM 39th International Conference on Software Engineering (ICSE)*, 758–769. https://doi.org/10.1109/ICSE.2017.75
- Hanenberg, S., Kleinschmager, S., Robbes, R., Tanter, É., & Stefik, A. (2014). An empirical study on the impact of static typing on software maintainability. *Empirical Software Engineering*, *19*(5), 1335–1382. https://doi.org/10.1007/s10664-013-9289-1
- Henniger, S., Chong, S., & Amin, N. (2026). Djinnlang: Higher-level programming by unambiguous specification with an LLM in the compiler. *arXiv*. https://doi.org/10.48550/arXiv.2609.23954
- Hertz, M., & Berger, E. D. (2005). Quantifying the performance of garbage collection vs. explicit memory management. *Proceedings of the 20th Annual ACM SIGPLAN Conference on Object-Oriented Programming, Systems, Languages, and Applications (OOPSLA '05)*, 313–326. https://doi.org/10.1145/1094811.1094836
- Jimenez, C. E., Yang, J., Wettig, A., Yao, S., Pei, K., Press, O., & Narasimhan, K. (2023). SWE-bench: Can language models resolve real-world GitHub issues? *arXiv*. https://doi.org/10.48550/arXiv.2310.06770
- Jung, R., Jourdan, J.-H., Krebbers, R., & Dreyer, D. (2018). RustBelt: Securing the foundations of the Rust programming language. *Proceedings of the ACM on Programming Languages*, *2*(POPL), Article 66. https://doi.org/10.1145/3158154
- Leijen, D. (2017). Type directed compilation of row-typed algebraic effects. *Proceedings of the 44th ACM SIGPLAN Symposium on Principles of Programming Languages (POPL 2017)*, 486–499. https://doi.org/10.1145/3009837.3009872
- Leino, K. R. M. (2010). Dafny: An automatic program verifier for functional correctness. In E. M. Clarke & A. Voronkov (Eds.), *Logic for Programming, Artificial Intelligence, and Reasoning (LPAR-16)* (LNCS Vol. 6355, pp. 348–370). Springer. https://doi.org/10.1007/978-3-642-17511-4_20
- Liang, J. T., Yang, C., & Myers, B. A. (2024). A large-scale survey on the usability of AI programming assistants: Successes and challenges. *Proceedings of the IEEE/ACM 46th International Conference on Software Engineering (ICSE '24)*, Article 52. https://doi.org/10.1145/3597503.3608128
- Liu, J., Xia, C. S., Wang, Y., & Zhang, L. (2023). Is your code generated by ChatGPT really correct? Rigorous evaluation of large language models for code generation. *arXiv*. https://doi.org/10.48550/arXiv.2305.01210
- McIntosh, S., Kamei, Y., Adams, B., & Hassan, A. E. (2016). An empirical study of the impact of modern code review practices on software quality. *Empirical Software Engineering*, *21*(5), 2146–2189. https://doi.org/10.1007/s10664-015-9381-9
- Mell, S., Zhang, B., Mell, D., Li, S., Ramalingam, R., Yu, N., Zdancewic, S., & Bastani, O. (2025). Quasar: A programming language specialized for LLM code actions. *arXiv*. https://doi.org/10.48550/arXiv.2506.12202
- Meyer, B. (1992). Applying "Design by Contract". *Computer*, *25*(10), 40–51. https://doi.org/10.1109/2.161279
- Misu, M. R. H., Lopes, C. V., Ma, I., & Noble, J. (2024). Towards AI-assisted synthesis of verified Dafny methods. *Proceedings of the ACM on Software Engineering*, *1*(FSE), Article 37. https://doi.org/10.1145/3643763
- Mohammadi, B. (2025). Pel, a programming language for orchestrating AI agents. *arXiv*. https://doi.org/10.48550/arXiv.2505.13453
- Mozannar, H., Bansal, G., Fourney, A., & Horvitz, E. (2024). Reading between the lines: Modeling user behavior and costs in AI-assisted programming. *Proceedings of the CHI Conference on Human Factors in Computing Systems (CHI '24)*. https://doi.org/10.1145/3613904.3641936
- Mündler, N., He, J., Wang, H., Sen, K., Song, D., & Vechev, M. (2025). Type-constrained code generation with language models. *Proceedings of the ACM on Programming Languages*, *9*(PLDI), Article 171. https://doi.org/10.1145/3729274
- Pan, R., Ibrahimzada, A. R., Krishna, R., Sankar, D., Wassi, L. P., Merler, M., Sobolev, B., Pavuluri, R., Sinha, S., & Jabbarvand, R. (2024). Lost in translation: A study of bugs introduced by large language models while translating code. *Proceedings of the IEEE/ACM 46th International Conference on Software Engineering (ICSE '24)*, Article 82. https://doi.org/10.1145/3597503.3639226
- Pearce, H., Ahmad, B., Tan, B., Dolan-Gavitt, B., & Karri, R. (2022). Asleep at the keyboard? Assessing the security of GitHub Copilot's code contributions. *2022 IEEE Symposium on Security and Privacy (SP)*, 754–768. https://doi.org/10.1109/SP46214.2022.9833571
- Pereira, R., Couto, M., Ribeiro, F., Rua, R., Cunha, J., Fernandes, J. P., & Saraiva, J. (2021). Ranking programming languages by energy efficiency. *Science of Computer Programming*, *205*, 102609. https://doi.org/10.1016/j.scico.2021.102609
- Perry, N., Srivastava, M., Kumar, D., & Boneh, D. (2023). Do users write more insecure code with AI assistants? *Proceedings of the 2023 ACM SIGSAC Conference on Computer and Communications Security (CCS '23)*, 2785–2799. https://doi.org/10.1145/3576915.3623157
- Rigby, P. C., & Bird, C. (2013). Convergent contemporary software peer review practices. *Proceedings of the 2013 9th Joint Meeting on Foundations of Software Engineering (ESEC/FSE 2013)*, 202–212. https://doi.org/10.1145/2491411.2491444
- Szekeres, L., Payer, M., Wei, T., & Song, D. (2013). SoK: Eternal war in memory. *2013 IEEE Symposium on Security and Privacy*, 48–62. https://doi.org/10.1109/SP.2013.13
