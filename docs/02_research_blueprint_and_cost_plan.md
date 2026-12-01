# 연구 청사진, 실험 설계 및 Google GenAI Interactions API 예상 비용 산정서

---

## 1. 논문 포지셔닝 및 메타데이터 설계

### 1.1 목표 수준 및 공개 전략
* **목표 품질 기준:** ACM SIGPLAN OOPSLA / PLDI 또는 IEEE/ACM ICSE 논문에 준하는 엄밀성 (최소 arXiv cs.PL / cs.SE 정식 프리프린트 수준).
* **공개 플랫폼:** Zenodo (DOI 발급, 재현 가능한 벤치마크 코드·데이터셋·시각화 번들 동시 아카이빙).
* **연구 정체성:** 특정 신언어의 우월성을 과장하는 제품 홍보 논문이 아니라, **인간(책임·검수) × AI(생성·검증) × 기계(도메인 성능·효율) 3자 제약을 동시에 절충하는 차세대 프로그래밍 언어 설계 방향**을 제안하고, 실행 가능한 참조 프로토타입(Reference Prototype)으로 그 타당성을 정량 검증하는 연구 논문.

### 1.2 논문 제목 후보 (연구 방향 강조형)
1. **(권장 — 영문 기준)** *Co-Designing Programming Languages for Humans, AI Agents, and Machines: A Domain-Balanced, Auditable, and Compiler-Verified Direction*
   *(국문 부제: 인간·AI·기계를 위한 프로그래밍 언어 공동 설계 — 도메인 균형, 검수 용이성, 컴파일러 검증을 결합한 설계 방향)*
2. *Beyond Speed and Readability: Toward Tri-Stakeholder Programming Languages for Accountable AI-Generated Software*
3. *Auditable by Humans, Verifiable by Compilers, Competitive Across Domains: Empirical Foundations for Next-Generation Programming Language Design*

### 1.3 논문 표준 구조 (OOPSLA / ICSE / arXiv 규격)
1. **Abstract** (문제, 3자 설계 원리, 프로토타입 및 도메인 균형·AI 검증 실험 핵심 수치 요약)
2. **1. Introduction & Problem Definition** (AI 코딩 시대의 삼중 딜레마와 "속도 단일 최적화" 및 "인간 가독성 단일 최적화"의 한계 정의)
3. **2. Related Work** (인간 코드 리뷰·작업 기억, AI 코드 생성 결함·검증 루프, 시스템·런타임 성능, 최근 AI 특화 언어와 본 연구의 차별점)
4. **3. Tri-Stakeholder Bottleneck Taxonomy & Design Principles** (사전조사 기반 인간·AI·기계 병목 모델 + 4대 설계 원칙)
5. **4. Reference Language Direction & Prototype Implementation** (참조 프로토타입 언어 문법·타입/효과/계약 체커·인간 감사 카드 생성기·도메인 프로파일 네이티브 백엔드 구조)
6. **5. Experimental Design & Methodology** (5개 편향 최소화 도메인, 11개 비교 언어 + 프로토타입, 하드웨어·컴파일러 버전 고정, 통계 프로토콜, Interactions API 기반 AI 생성·검증 실험 설계)
7. **6. Results & Analysis** (빌드 시간, 콜드/웜 실행 시간, 피크 메모리, 배포 용량, 도메인 균형 지수, AI 검증 수렴률, 인간 감사 표면 지표, 왕복 공 레이스 및 파레토 프론티어 시각화)
8. **7. Threats to Validity, Limitations & Future Work** (내적·외적·구성 타당도, 프로토타입 언어의 한계, 실제 인간 피험자 IRB 연구 및 SMT/형식 증명 확장의 향후 과제)
9. **8. AI Co-Authorship & Transparency Disclosure** (제1저자 인간 연구자와 공동저자 AI의 역할 분담 — CRediT 분류표 명시, AI 생성 코드·초안의 검증 절차와 한계 투명 공개)
10. **9. Acknowledgments** (아이디어 영감 크레딧 명시)
    * **Ibro (`@axeng200`)** — C# 최적화 및 11개 언어 왕복 공 속도 시각화 게시물: https://x.com/axeng200/status/2126421896304750770
    * **kenji (`@kenjinote`)** — 인간 관점 대 컴퓨터 바이너리 관점 비교 게시물: https://x.com/kenjinote/status/2127317663924056163
    * *(추가 언급 가능: 인용 원글 작성자인 Ben Dicken `@BenjDicken`의 벤치마크 시각화 기법 및 Python Programming `@PythonPr`의 원 밈 맥락)*
11. **References** (전수 DOI/Crossref 검증 완료)

---

## 2. 참조 프로토타입 언어 설계 요약 (Working Name 후보: `VeriSpec` / `TriLang` / `Clara` — 추후 확정)

프로토타입은 새 언어를 과시하기 위함이 아니라 **4대 설계 원리가 실제 컴파일러와 네이티브 실행 파일로 구현될 때 어떤 성능·빌드·검증 수치를 내는지 정량 측정하기 위한 실험 장치(Research Vehicle)**로 설계한다.

### 핵심 구성 요소
1. **프런트엔드 (엄격한 AI 감시 + 인간 검수 표면):**
   * Python/Swift에 가까운 간결하고 균일한 블록 문법 (암묵적 형변환·숨은 전역 변이·예외 삼킴 금지).
   * 함수 헤더에 **도메인 프로파일(`@domain`)**, **명시적 효과(`effects [...]`)**, **계약(`requires` / `ensures`)** 의무 선언.
   * 정적 타입 체커 + 효과 체커 + 정적/동적 계약 삽입기 + **AI 자기수정용 구조화 JSON 진단 출력기(`--diagnostics=json`)**.
   * 컴파일 완료 시 자동 산출되는 **인간 감사 카드(`*.audit.md`)**: 함수별 외부 I/O, 메모리 할당, 병렬성, 미검증(`unchecked`) 경계, 검증된 계약 목록을 한눈에 요약.
2. **백엔드 (도메인 적응형 네이티브 코드 생성):**
   * 프런트엔드 검증을 통과한 IR을 안전한 C23/Zig 코드로 결정론적 하강(lowering)한 뒤, 로컬 설치된 `zig cc -O3` (Clang 22.1.8)로 단일 네이티브 실행 파일 빌드.
   * `@domain(compute)` (정밀 수치·루프 최적화), `@domain(data)` (스코프 아레나 할당·해시/정렬), `@domain(io)` (버퍼 스트리밍 파싱), `@domain(concurrent)` (스레드 풀 병렬 처리), `@domain(audit)` (오버플로우·경계·정수/고정소수점 계약 강제)별 코드 생성 프로파일 적용.

---

## 3. 고도화된 도메인 중심 실험 설계

단순 "Hello World"나 단일 루프 속도 경쟁을 배제하고, **5개 이질적 도메인**에서 **11개 기존 언어 + 참조 프로토타입**을 동일 명세·동일 입력 데이터·동일 출력 해시 검증 조건으로 비교한다.

### 3.1 5개 도메인 벤치마크 스위트 (외부 C 확장 치팅 금지, 순수 표준 라이브러리 기준)

| 코드 | 도메인 | 대표 워크로드 명세 | 검증 대상 (언어별 약점 노출 지점) |
| :--- | :--- | :--- | :--- |
| **D1** | **수치·과학 연산 (Compute)** | 결정론적 2D 열확산 스텐실 + 행렬 곱셈·체크섬 | 순수 CPU 연산, 루프 최적화, 부동소수점·캐시 지역성 |
| **D2** | **자료구조·메모리 (Data & Memory)** | 대량 키-값 해시맵, 우선순위 큐, 그래프 최단경로(Dijkstra) 삽입·탐색·삭제 | GC 압박 vs 소유권 vs 스코프/아레나, 피크 RSS |
| **D3** | **텍스트·로그 스트리밍 (I/O & Parsing)** | 50MB 구조화 서버 로그(합성 생성) 스트리밍 파싱·필터링·집계 | 문자열 할당 오버헤드, I/O 버퍼링, 실무 데이터 처리 |
| **D4** | **멀티코어 동시성 (Concurrency)** | 6코어/12스레드 병렬 작업 분할·해시/통계 집계 | GIL 제약(Python), 고루틴/스레드 풀/async 런타임 효율 |
| **D5** | **고신뢰 계약·규칙 엔진 (Auditable Logic)** | 금융 정산·접근제어 규칙 엔진(정밀 화폐 연산, 경계 검증, 감사 로그) | 오버플로우/부동소수점 오차 방지, 인간 검수 표면, AI 숨은 결함 유출률 |

### 3.2 정량 측정 지표 (4개 축)
1. **빌드 시간 (Build Time):** Clean Release Build 시간 및 증분 빌드 시간 (중앙값, 5회 반복).
2. **실행 시간 (Execution Time):**
   * **Cold CLI Time:** 프로세스 기동부터 종료까지(워밍업 미포함, 10회 반복 중앙값·IQR).
   * **Warm Steady-State Time:** 내부 워밍업 후 반복 처리 시간(JIT 언어 공정 평가).
3. **메모리 및 배포 효율:** 피크 RSS(MB), 소스 크기(KB), 순수 산출물 크기 vs 독립 실행(Self-contained) 배포 크기.
4. **도메인 균형 지수 (Cross-Domain Balance Score):**
   * 각 도메인별 최선 언어 대비 상대 실행 시간 $r_d = T_{\text{lang}, d} / \min_{l} T_{l, d}$ 를 산출한 뒤, **전 도메인 기하평균(GM)**과 **최악 도메인 비율(Max Slowdown)**을 함께 보고.
   * 핵심 가설: *"참조 프로토타입이 단일 도메인 1등은 아니더라도, 최악 도메인 낙오 없이 전 도메인 기하평균·빌드 시간·AI 검증 수렴률·인간 감사 표면의 종합 파레토 프론티어에 위치함을 입증한다."*

### 3.3 시각화 산출물 (인터랙티브 HTML + 논문용 고해상도 SVG/PNG)
* **시각화 1 (왕복 공 레이스):** `@axeng200` / Ben Dicken 방식의 좌우 왕복 공 애니메이션을 업그레이드하여 **도메인 탭(D1~D5 + 종합 기하평균 + 빌드 시간 + 배포 용량/메모리)** 전환 지원.
* **시각화 2 (도메인 균형 레이더/히트맵):** 11개 언어 + 프로토타입의 D1~D5 상대 성능 편차 시각화.
* **시각화 3 (3자 파레토 프론티어):** 실행 성능(X) × AI 검증 수렴률(Y) × 인간 감사 부담(버블 크기/색상).

---

## 4. Google GenAI Interactions API 활용 계획 및 사전 비용 산정표

> **사전 승인 원칙:** 아래 비용 산정표를 사용자가 검토·승인하기 전까지 `google-genai` Interactions API는 **단 1회도 호출하지 않는다.**

### 4.1 API 활용 목적 (로컬 GPU 리소스 대체)
로컬 환경(i7-9750H, 32GB RAM, RTX 2070 Max-Q)은 로컬 컴파일·CPU/메모리 벤치마크에는 충분하지만, 대형 코드 생성 모델을 다회 추론하기에는 GPU VRAM이 부족하다. 따라서 **AI 코드 생성 → 컴파일러 진단 피드백 → 자기수정 루프** 및 **숨은 결함 유출률(Silent-Bug Escape Rate)** 측정 실험에 `google-genai` SDK (`>=3.5.0`)의 **Interactions API** (`client.interactions.create`)를 사용한다.

### 4.2 공식 단가 기준 (2026년 12월 1일 `gemini-api-guides/pricing.md` 확인 — 현역 모델 전용)

| 모델 ID | Free Tier | Paid Standard 입력 (1M 토큰) | Paid Standard 출력·사고 포함 (1M 토큰) | Batch/Flex 입력 / 출력 (1M 토큰) | 비고 |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `gemini-3.5-flash-lite` | 무료(할당량 내) | `$0.30` | `$2.50` | `$0.15` / `$1.25` | 최저가 현역 고속 모델 |
| `gemini-4-hydrogen` | 무료(할당량 내) | `$1.50` | `$7.50` | `$0.75` / `$3.75` | Gemini 4 균형형 기본 에이전트 모델 *(최종 채택)* |
| `gemini-4-neon` | 미지원 | `$3.00` | `$15.00` | `$1.50` / `$7.50` | Gemini 4 프론티어 고지능 모델 *(최종 채택)* |

*(참고: `gemini-3.8-flash`는 공식 `migration.md`에서 `Active Legacy (migration recommended -> gemini-4-hydrogen)`로 분류되므로 현역 모델 비교에서 제외하였다. 모든 Gemini 모델은 thinking 토큰이 출력 토큰 단가로 합산 과금된다.)*

### 4.3 최종 승인 실험 구성 (조합 2: `gemini-4-hydrogen` + `gemini-4-neon`)

* **실험 범위:** 대표 6개 언어군(`C`, `Rust`, `Go`, `C#`, `Python`, `VeriSpec`) × 5개 도메인 과제 × 3회 반복 × 2개 Gemini 4 모델 = **총 180회 실행** (과제당 최대 2회 컴파일러 피드백 자기수정 루프).
* **추정 비용 (Paid Standard 기준):** `gemini-4-hydrogen` 약 `$3.11` + `gemini-4-neon` 약 `$6.22` = **합계 약 `$9.33`** (코드 내 하드 예산 상한 `--max-usd 11.0` 강제).

* **비용 절감 장치:**
  1. `thinking_level`을 `medium` 이하로 고정해 과도한 사고 토큰 폭증 방지.
  2. 실행 전 **Dry-run 토큰 카운트** 및 코드 내 **하드 예산 상한(Hard Budget Cap, 예: `$5.00` 도달 시 자동 중단)** 강제 적용.
  3. Batch/Flex 모드 활용 시 위 Paid Standard 금액의 **50%** 수준으로 절감 가능.
  4. API 키가 Free Tier 할당량 대상이라면 `gemini-3.8-flash` / `gemini-4-hydrogen`은 속도 제한 내에서 무료 파일럿 실행도 가능(단, 무료 티어 약관상 데이터가 모델 개선에 활용될 수 있음).
