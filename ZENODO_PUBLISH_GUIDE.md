# Zenodo & GitHub Publication Guide (`tri-stakeholder-pl-design` v1.0.0)

본 가이드는 **실명 노출 없이(`hobby-programmer-5000` / `hobbyprogrammer5000@gmail.com`)** 영문 본문 PDF, 국문 요약 PDF, 그리고 전체 재현 패키지를 **Zenodo DOI**로 정식 발행하기 위한 단계별 체크리스트입니다.

> **권장 발행 전략 (Method A + GitHub 연동):**
> 1. **Zenodo 직접 업로드(Method A)**로 `dist/` 폴더의 파일 3개(`manuscript_en.pdf`, `executive_summary_ko.pdf`, `tri-stakeholder-pl-design-v1.0.0-artifact.zip`)를 올리면, Zenodo 웹페이지 최상단에서 **14쪽 영문 논문 PDF가 브라우저 내 바로 미리보기(Inline PDF Preview)** 됩니다.
> 2. 동시에 `hobby-programmer-5000` GitHub 저장소에도 코드를 공개해 두고 Zenodo의 `Related works`에 GitHub URL을 연결하면, 독자가 논문 PDF 미리보기와 최신 코드 저장소를 한 번에 탐색할 수 있습니다. (반대로 GitHub Release 기반 자동 Zenodo 발행을 원할 경우 Method B도 `.zenodo.json`이 이미 준비되어 있습니다.)

---

## Pre-Publish Verification Checklist (자동 검증 완료 현황)

- [x] **실명/로컬 경로 유출 점검:** 전체 저장소 및 JSON/감사 카드에서 로컬 Windows 사용자명 0건 확인
- [x] **인용·DOI 팩트체크 (`/reference-fact-check --tier 1`):** 영문 본문 29/29 `PASS`, 국문 요약 7/7 `PASS`
- [x] **학술 문체·AI투 감사 (`/anti-slop-editor`):** 영문·국문 모두 `Score 0/100`, `verify` 7개 게이트 전부 `PASS`
- [x] **PDF 시각 검수 완료:** `paper/manuscript_en.pdf` (14쪽, 수식·표 3개·그림 5개·APA 참고문헌 정상), `paper/executive_summary_ko.pdf` (4쪽, 한글 폰트·표 정상)
- [x] **AI 공저 및 출처 크레딧 명시:** `Gemini 4 Neon (Antigravity)` 공저자·CRediT 표(Section 8), Ibro (`@axeng200`) 및 kenji (`@kenjinote`) 감사의 글(Section 9)

---

## Method A: Zenodo 직접 업로드 (가장 빠름 · PDF 인라인 미리보기 지원)

### Step A-1. Zenodo 로그인 및 새 업로드 열기
1. https://zenodo.org 접속 → `hobbyprogrammer5000@gmail.com` (또는 `hobby-programmer-5000` GitHub 계정 연동) 로그인
2. 우측 상단 **`+ New upload`** 클릭 (https://zenodo.org/uploads/new)

### Step A-2. 파일 업로드 (`dist/` 폴더의 3개 파일 드래그 앤 드롭)
`tri-stakeholder-pl/dist/` 폴더에서 아래 **3개 파일**을 그대로 올립니다.
1. `manuscript_en.pdf` *(업로드 후 좌측의 `Default preview`가 이 파일로 지정되었는지 확인)*
2. `executive_summary_ko.pdf`
3. `tri-stakeholder-pl-design-v1.0.0-artifact.zip`

*(참고: 무결성 검증용 `SHA256SUMS.txt`도 원하시면 함께 첨부 가능합니다.)*

### Step A-3. Zenodo 메타데이터 입력 (그대로 복사·붙여넣기)

- **Digital Object Identifier (DOI):** `No` 선택 → **"Get a DOI now!"** 클릭하여 Zenodo DOI 사전 예약(선택 사항: 예약된 DOI를 나중에 GitHub `README.md` 배지에 넣을 수 있음)
- **Resource type:** `Publication` → `Preprint`
- **Title:**
  ```text
  Co-Designing Programming Languages for Humans, AI Agents, and Machines: Empirical Foundations for Domain-Balanced, Auditable, and Compiler-Verified Software
  ```
- **Publication date:** `2026-12-01`
- **Creators (2명 추가 — 순서 유지):**
  1. **Creator 1 (Person or Organization → Person / Family name 칸 또는 Organizational 표기):**
     - Family name: `hobby-programmer-5000` *(Given name 비워두거나 `-` 없이 Family name 단독 입력; Zenodo는 단일 핸들을 Family name으로 입력하면 `hobby-programmer-5000` 그대로 표시)*
     - Affiliation: `Independent Researcher`
     - Role: `Project leader` (선택)
  2. **Creator 2:**
     - Name / Organization 선택(추천: Zenodo UI에서 `Organization` 라디오 버튼을 선택하면 성/이름 분리 없이 `Gemini 4 Neon (Antigravity)`가 그대로 출력됨!)
     - Name: `Gemini 4 Neon (Antigravity)`
     - Affiliation: `AI Co-Author (Google DeepMind Model via Antigravity)`
     - Role: `Researcher` (선택)
- **Description:**
  ```text
  Programming language design has historically balanced machine execution efficiency against human authoring ergonomics. As large language models (LLMs) increasingly generate and refactor production code, a prominent counter-argument contends that authoring cost approaches zero and that software should default exclusively to the fastest, lowest-level native languages. This view overlooks a third constraint: humans remain legally and operationally accountable for reviewing, approving, and maintaining AI-generated code, while machines execute heterogeneous workloads where no single language dominates every domain.

  This Zenodo archival package accompanies our study proposing a tri-stakeholder research direction for programming language design that treats human auditability, compiler-enforced AI verification, and balanced cross-domain machine efficiency as joint first-class objectives. Included are the full English manuscript (manuscript_en.pdf, 14 pages), a Korean executive summary (executive_summary_ko.pdf, 4 pages), and the complete reproducibility artifact (tri-stakeholder-pl-design-v1.0.0-artifact.zip) containing the VeriSpec v0.1 prototype compiler, 12-language x 5-domain bit-for-bit verified benchmark suite (60 programs), interactive bouncing-ball race visualizer (visualizations/benchmark_race.html), publication figures (fig1–fig5), and raw logs from 180 live Google GenAI Interactions API runs (Gemini 4 Hydrogen and Gemini 4 Neon).

  AI Co-Authorship & Transparency Disclosure: This study, prototype compiler, benchmark suite, and manuscript were co-authored by a human independent researcher (hobby-programmer-5000) and an AI system (Gemini 4 Neon via Antigravity). Exact CRediT role division and automated citation/prose verification details are documented in Section 8 of the manuscript.

  Acknowledgments: Inspired by public technical discussions initiated by Ibro (@axeng200, https://x.com/axeng200/status/2126421896304750770, building on Ben Dicken @BenjDicken's bouncing-ball benchmark format) and kenji (@kenjinote, https://x.com/kenjinote/status/2127317663924056163).
  ```
- **Licenses:** `Creative Commons Attribution 4.0 International (CC BY 4.0)` *(코드 MIT 병행 듀얼 라이선스는 아래 Additional notes에 명시)*
- **Languages:** `English` (선택적으로 `Korean` 추가 가능)
- **Version:** `1.0.0`
- **Keywords (Subjects):**
  `programming language design`, `human-AI collaboration`, `compiler verification`, `software auditability`, `cross-domain benchmarking`, `design by contract`, `effect systems`, `LLM code generation`
- **Additional notes:**
  ```text
  Dual licensing: Source code, benchmarks, and VeriSpec v0.1 compiler are licensed under MIT; manuscript text, Korean executive summary, figures, and datasets are licensed under CC BY 4.0 (see LICENSE inside the artifact archive). Corresponding author contact: hobbyprogrammer5000@gmail.com.
  ```
- **Related works (선택 권장):**
  - `References` | URL: `https://x.com/axeng200/status/2126421896304750770`
  - `References` | URL: `https://x.com/kenjinote/status/2127317663924056163`
  - `Is supplemented by` | URL: `https://github.com/hobby-programmer-5000/tri-stakeholder-pl-design` | Resource type: `Software`

### Step A-4. 최종 검토 후 Publish 클릭
- **`Save draft` → `Preview`**를 눌러 저자명, PDF 미리보기, 라이선스를 한 번 확인한 뒤 **`Publish`**를 누르면 즉시 영구 Zenodo DOI(`10.5281/zenodo.xxxxxxx`)가 발급됩니다.
- 발행 후 수정이 필요하면 Zenodo의 **"New version"** 기능으로 `v1.0.1`을 올릴 수 있습니다(DOI는 영구 버전 체인으로 유지).

---

## Method B: GitHub (`hobby-programmer-5000`) 공개 및 자동 Zenodo 릴리스 연동

> **주의 (실명 보호):** 아래 명령은 전역 git 설정(`--global`)을 건드리지 않고, `tri-stakeholder-pl` 폴더 내부에만 로컬 커밋 작성자(`hobby-programmer-5000`)를 강제 설정합니다.

### Step B-1. GitHub 저장소 (발행 완료)
- 공개 저장소 URL: `https://github.com/hobby-programmer-5000/tri-stakeholder-pl-design`
- Release `v1.0.0`에 `manuscript_en.pdf`, `executive_summary_ko.pdf`, `tri-stakeholder-pl-design-v1.0.0-artifact.zip`, `SHA256SUMS.txt` 첨부 완료.

### Step B-2. 추가 수정 후 재푸시할 때의 로컬 Git 명령 (PowerShell)
```powershell
git log -1 --format="Author: %an <%ae> | Committer: %cn <%ce>"
git push origin main --tags
```

### Step B-3. GitHub ↔ Zenodo 자동 아카이브 연동 (선택 사항)
1. https://zenodo.org/account/settings/github/ 접속 → `hobby-programmer-5000/tri-stakeholder-pl-design` 토글 **ON**
2. GitHub 저장소에서 새 릴리스(예: `v1.0.1`)를 발행하면 루트의 `.zenodo.json`을 Zenodo가 자동으로 읽어 메타데이터를 채우고 DOI를 발급합니다.
3. *(추천)* `v1.0.0`을 지금 바로 Zenodo에 올리면서 **브라우저 내 PDF 인라인 미리보기**까지 지원하려면 **Method A**로 `dist/`의 3개 파일을 업로드하고 `Related works`에 `https://github.com/hobby-programmer-5000/tri-stakeholder-pl-design`을 연결하세요.
