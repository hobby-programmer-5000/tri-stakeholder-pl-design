# AI-인간-기계 3자 공진화 관점의 프로그래밍 언어 사전조사 보고서

> **저작권 및 윤리 준수 원칙:** 본 문서는 원문의 초록·본문을 무단 복제하지 않고, 공개 서지 메타데이터와 실증 연구의 핵심 결론을 연구자의 관점에서 재구성·종합하여 작성하였다. 모든 인용 문헌은 APA 7th 형식과 DOI 기준으로 기록하며 `/reference-fact-check` 도구로 1:1 대조 및 Crossref 검증을 거친다.

---

## 1. 연구 배경 및 문제 제기

소프트웨어 공학의 언어 설계사는 오랫동안 **기계 효율(실행 속도, 메모리, 에너지)**과 **인간 생산성(작성 속도, 가독성, 유지보수성)** 사이의 절충으로 설명되어 왔다. 최근 대규모 언어 모델(LLM)이 코드 작성의 상당 부분을 대체하면서 "사람이 코드를 직접 쓰지 않으니 가장 빠르고 가벼운 저수준 언어만 쓰면 된다"는 주장이 힘을 얻고 있다.

그러나 실제 소프트웨어 수명 주기에는 세 주체가 동시에 개입한다.

1. **인간(최종 책임자 및 검수자):** 요구사항을 정의하고 AI가 산출한 코드의 보안·정확성·법적 책임을 최종 승인한다.
2. **AI 및 컴파일러(생성기 및 검증기):** 코드를 작성하고 정적 분석·타입 검사·테스트 피드백을 반복하며 결함을 걸러낸다.
3. **실행 기계(하드웨어 및 런타임):** 빌드 시간, 콜드 스타트, 정상 상태(steady-state) 처리량, 피크 메모리, 배포 용량의 제약을 받는다.

어느 한 주체만 극대화한 언어는 다른 두 주체에서 심각한 병목을 유발한다. 본 사전조사는 인간 측 병목, 기계·AI 측 병목, 그리고 현행 11개 주요 언어의 도메인별 장단점을 문헌과 기술 명세로 종합하여, 세 주체의 제약을 절충하는 언어 설계 방향을 도출한다.

---

## 2. 인간 측 병목 (Human Bottlenecks)

### 2.1 작업 기억 한계와 프로그램 추적 오류

인간이 코드를 읽고 동작을 머릿속으로 시뮬레이션(tracing)할 때 가장 먼저 부딪히는 제약은 단기 작업 기억(working memory) 용량이다. Crichton et al. (2021)은 통제 실험에서 개발자가 프로그램 실행 상태를 추적할 때 안정적으로 유지할 수 있는 변수-값 쌍이 약 7개 내외에 불과하며, 상태 변수가 이 한계를 넘어서면 값 혼동 오류가 급증함을 보였다. 암묵적 전역 상태, 숨은 부수효과(side effect), 깊은 상속·오버로딩 계층은 인간 검수자의 작업 기억을 빠르게 소진시켜 결함 탐지율을 떨어뜨린다.

### 2.2 코드 리뷰의 핵심 병목: 결함 탐색이 아니라 '이해 비용'

현대 소프트웨어 개발에서 코드 리뷰는 품질 보증의 최종 관문이지만, 실증 연구들은 리뷰어가 겪는 최대 난관이 문법 점검이 아니라 **변경 의도와 맥락 이해**임을 반복 확인하였다.

* Bacchelli & Bird (2013)는 Microsoft 현장 조사에서 리뷰어의 기대(결함 발견)와 실제 결과(코드 개선, 대안 탐색, 지식 전파) 사이에 간극이 존재하며, 변경 사항을 이해하는 데 드는 인지 비용이 가장 큰 장애물임을 보고하였다.
* Rigby & Bird (2013)는 다수 산업·오픈소스 프로젝트의 리뷰 관행을 비교하며, 작고 빈번하며 독립적인 변경 단위일수록 리뷰 효율과 결함 검출력이 유지됨을 보였다.
* McIntosh et al. (2016)은 대규모 오픈소스 저장소 분석에서 리뷰 범위가 부족하거나 리뷰어 참여도가 낮을수록 배포 후 결함(post-release defects)이 유의하게 증가함을 정량 입증하였다.

### 2.3 AI 보조 코딩 시대의 새로운 인간 병목: 검증 세금과 과신 편향

AI가 코드 초안을 빠르게 생성하더라도 인간은 최종 책임자로서 그 코드를 검증해야 한다. 최근 인간-AI 협업 연구들은 작성 시간이 줄어든 자리에 **검증 비용과 자동화 편향**이 새 병목으로 자리 잡았음을 지적한다.

* Mozannar et al. (2024)은 AI 코드 추천 도구 사용 세션을 12개 활동 상태(CUPS 분류체계)로 추적하여, 개발자가 제안을 그대로 받아들이기보다 프롬프트 수정, 제안 검증, 미세 편집, 디버깅에 상당한 숨은 시간 비용을 지출하고 있음을 실증하였다.
* Perry et al. (2023)의 보안 과제 사용자 연구에서는 AI 보조 도구를 사용한 집단이 대조군보다 보안상 더 취약한 코드를 작성했음에도, 자신의 코드가 안전하다고 믿는 과신 경향이 오히려 더 강하게 나타났다.
* Liang et al. (2024)의 대규모 개발자 설문에서도 응답자들은 AI 보조 도구가 보일러플레이트 작성에는 유용하지만, 의도 불일치 파악과 생성 코드 검증 부담이 주요 사용성 장벽이라고 보고하였다.

### 2.4 정적 타입과 안전 언어의 인간 측 양면성

엄격한 언어 규칙은 인간 검수 부담을 줄여주기도 하지만, 진입 장벽을 높이는 양면성을 가진다.

* Hanenberg et al. (2014)은 통제 실험에서 문서화되지 않은 API를 활용하거나 타입 오류를 수정하는 유지보수 과제에서 정적 타입 체계가 동적 타입보다 작업 완료 시간을 유의하게 단축함을 보였다.
* Gao et al. (2017)은 JavaScript 공개 버그 이력에 Flow와 TypeScript의 정적 타입 검사를 소급 적용해, 이미 리뷰와 테스트를 통과한 실제 버그 중 약 15%를 정적 타입만으로 사전 탐지할 수 있음을 정량화하였다.
* 반면 Berger et al. (2019)은 대규모 GitHub 저장소의 언어별 결함률 연구를 재현·재분석하여, 언어 선택과 결함 빈도 사이의 인과적 효과 크기가 기존 주장보다 훨씬 작고 저장소 편향 요인이 크다고 경고하였다.
* 또한 Fulton et al. (2021)의 Rust 도입 사례 연구는 컴파일 타임 메모리·동시성 안전성이 장기 안정성과 디버깅 비용을 크게 낮추는 반면, 소유권·수명(lifetime) 규칙의 가파른 학습 곡선과 인력 확보 난이도가 조직 도입의 현실적 병목임을 보여주었다.

---

## 3. 기계 및 AI 측 병목 (Machine, Compiler, and AI Bottlenecks)

### 3.1 AI 코드 생성의 구조적 취약점

LLM 기반 코드 생성은 단순 함수 합성을 넘어 다언어·대규모 저장소 환경으로 확장되면서 네 가지 뚜렷한 병목을 드러냈다.

1. **언어 간 성능 편차:** Cassano et al. (2023)은 18개 이상 언어를 포괄하는 MultiPL-E 벤치마크에서 동일 모델이라도 학습 비중이 높은 Python과 달리 저자원·엄격 타입 언어에서 생성 정확도가 크게 하락함을 보였다.
2. **취약 패턴 재생산:** Pearce et al. (2022)은 GitHub Copilot이 보안 민감 시나리오에서 높은 비율로 CWE 취약점을 포함한 코드를 생성함을 실증하였다.
3. **불충분한 테스트 통과 뒤 숨은 결함:** Liu et al. (2023)은 EvalPlus로 테스트 케이스를 대폭 확장했을 때 기존 벤치마크를 통과하던 LLM 생성 코드의 통과율이 큰 폭으로 떨어짐을 보였다. 컴파일이나 얕은 단위 테스트 통과만으로는 경계 조건·의미 결함을 걸러내지 못한다.
4. **실제 저장소 맥락 및 언어 번역 오류:** Jimenez et al. (2023)의 SWE-bench는 다파일 의존성이 얽힌 실제 이슈 해결 난이도를 드러냈으며, Pan et al. (2024)은 LLM 기반 코드 번역 과정에서 발생하는 결함을 체계적으로 분류해 언어 의미론 차이(산술 오버플로우, 널 처리, 표준 라이브러리 불일치 등)가 컴파일·런타임 오류의 핵심 원인임을 규명하였다.

### 3.2 컴파일러·형식 검증 기반 AI 감시 루프와 최근 언어 제안

AI의 실수를 줄이는 가장 확실한 수단은 **기계적 검증 오라클(타입 체커, 효과 체커, SMT 검증기)**을 생성 루프에 결합하는 것이다.

* **계약 및 자동 검증 언어:** Meyer (1992)가 정립한 계약에 의한 설계(Design by Contract)와 Leino (2010)의 Dafny는 사전조건(`requires`), 사후조건(`ensures`), 루프 불변식을 언어 문법에 통합해 컴파일 단계에서 기능 정확성을 자동 검증한다. Misu et al. (2024)은 LLM과 Dafny 검증기를 결합해 명세 기반의 검증된 메서드를 합성하는 파이프라인의 가능성과 한계를 제시하였다.
* **타입 제약 디코딩과 효과 시스템:** Mündler et al. (2025)은 언어 모델의 토큰 생성 단계에 타입 제약을 직접 적용해 컴파일 오류를 큰 폭으로 줄일 수 있음을 보였다. 한편 Leijen (2017)의 행-타입 대수적 효과(row-typed algebraic effects) 컴파일 연구는 I/O, 예외, 상태 변이 같은 부수효과를 타입 시그니처에 명시하면서도 효율적인 코드 생성이 가능함을 입증하였다.
* **2025–2026년 LLM/에이전트 특화 언어 제안과 연구 공백:** 최근에는 LLM 자체를 겨냥한 새 언어 연구가 등장하고 있다. Mohammadi (2025)의 Pel은 AI 에이전트 오케스트레이션을 위한 최소 문법과 권한(capability) 제어를, Mell et al. (2025)의 Quasar는 LLM 코드 액션의 내부 로직과 외부 도구 호출을 효과 주석으로 분리해 보안·병렬화를 달성하는 설계를 제안하였다. Henniger et al. (2026)의 Djinnlang은 컴파일러 내부에 LLM과 Dafny 검증기를 결합해 명세 중심 프로그래밍을 탐색하였다. 그러나 이들 연구는 주로 에이전트 도구 호출이나 형식 명세 합성에 초점을 맞추며, **일반 다도메인 소프트웨어의 빌드·실행 성능 균형과 인간 최종 검수자의 인지 부하를 단일 범용 언어 설계 차원에서 동시 검증하지는 못하였다.**

### 3.3 실행 기계·런타임 병목

하드웨어와 런타임 수준에서는 네 가지 구조적 트레이드오프가 지배적이다.

* **메모리 안전성과 성능의 긴장:** Szekeres et al. (2013)은 C/C++ 계열 메모리 손상 취약점과 방어 기법 사이의 지속적 비용 경쟁을 체계화하였고, Jung et al. (2018)의 RustBelt는 Rust 소유권 타입 시스템의 건전성(soundness)을 형식적으로 증명하며 런타임 오버헤드 없는 메모리 안전성의 이론적 토대를 제시하였다.
* **가비지 컬렉션(GC) 대 명시적 메모리 관리:** Hertz & Berger (2005)는 GC가 충분한 힙 여유 공간(약 5배 수준)이 확보되면 명시적 메모리 관리와 대등한 처리량을 낼 수 있지만, 메모리가 제한된 환경에서는 성능이 급격히 저하되고 페이지 폴트·지연 스파이크가 발생함을 정량 입증하였다.
* **VM/JIT 워밍업 불안정성과 콜드 스타트:** Barrett et al. (2017)은 JVM, V8, PyPy 등 주요 가상 머신이 예상과 달리 안정적 정상 상태(steady state)에 도달하지 못하거나 긴 워밍업 편차를 보이는 사례가 빈번함을 보고하였다. 이는 단기 실행 CLI나 서버리스 환경에서 AOT 네이티브 언어와 큰 격차를 만든다.
* **에너지·시간·메모리 효율 격차:** Pereira et al. (2021)은 27개 언어 비교에서 C, C++, Rust 등 컴파일 언어가 실행 시간과 에너지 효율 최상위권을 차지하는 반면, Python 같은 동적 인터프리터 언어는 동일 연산에서 수십 배 높은 시간·에너지를 소모함을 보고하였다. 또한 가장 빠른 언어가 항상 최소 메모리나 최소 에너지를 의미하지는 않는다는 점도 확인하였다.

---

## 4. 현행 11개 언어의 다차원 비교 매트릭스

비교 대상은 본 연구의 동기가 된 벤치마크 논의에 등장한 11개 언어/런타임(`C`, `C++`, `Rust`, `Zig`, `C#`, `Go`, `Swift`, `Java`, `Node.js`, `Bun`, `Python`)이다. 각 언어의 구조적 특성을 성능, 빌드·배포, 강점 도메인, AI 감시력, 인간 검수성 기준으로 정리하면 다음과 같다.

| 언어 / 런타임 | 실행·메모리 특성 | 빌드·배포 특성 | 강점 도메인 | 핵심 장점 | 핵심 단점 (병목 지점) | AI 감시력 (컴파일러 오라클) | 인간 검수성 (인지 부하) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **C** | 최고 수준 네이티브 속도, 최소 메모리·바이너리 | 매우 빠른 컴파일, 동적 링크 시 극소 바이너리 | OS 커널, 임베디드, 드라이버, FFI 표준 | 하드웨어 직접 제어, 예측 가능한 메모리 레이아웃 | 미정의 동작(UB), 메모리 안전성 부재, 약한 타입 안전 | 낮음 (메모리 버그·UB 무통과) | 낮음 (포인터·수동 해제 추적 부담) |
| **C++** | 최고 수준 속도, 제로 코스트 추상화 | 긴 템플릿 컴파일 시간, 복잡한 빌드 시스템 | 게임 엔진, HPC, GPU/CUDA, 브라우저, 초저지연 금융 | 극한의 최적화 자유도, 방대한 네이티브 생태계 | 거대한 문법 복잡도, 암묵적 변환·UB, 메모리 취약성 | 중하 (타입은 있으나 UB·수명 미보장) | 매우 낮음 (숨은 복사·템플릿·오버로딩) |
| **Rust** | C/C++급 네이티브 속도, GC 없음, 낮은 RSS | 느린 릴리스 컴파일, 중형 정적 바이너리 | 시스템 보안, 인프라, CLI, 웹어셈블리, 고신뢰 백엔드 | 컴파일 타임 메모리·데이터 레이스 차단, 강력한 enum/패턴 매칭 | 가파른 학습 곡선, 긴 컴파일 대기, 라이프타임 마찰 | 매우 높음 (차용 검사기가 강력한 오라클) | 중상 (안전 경계 명확, 단 라이프타임/매크로 가독성 부담) |
| **Zig** | C급 네이티브 속도, 명시적 할당자(Allocator) | 빠른 컴파일, 크로스 컴파일 내장, 소형 바이너리 | 시스템 도구, 임베디드, C 대체/상호운용 | 숨은 제어 흐름·할당 없음, `comptime` 메타프로그래밍 | 아직 성숙 중인 생태계, 완전한 컴파일 타임 메모리 안전 미보장 | 중상 (명시적 에러·할당, 단 UAF 정적 차단 한계) | 높음 (숨은 동작 배제, 명시적 구조) |
| **C# (.NET)** | 높은 JIT/Native AOT 속도, 세대별 GC | 빠른 증분 빌드, 런타임 포함 시 중대형 배포(AOT로 축소 가능) | 엔터프라이즈 백엔드, 게임(Unity), 데스크톱, 고성능 서비스 | 현대적 문법, `Span<T>` 등 저수준 최적화 경로, 풍부한 표준 라이브러리 | GC 정지 위험, .NET 런타임 의존(비-AOT 시), 다수 기능에 따른 스타일 분기 | 높음 (강타입·널 안전성·분석기 생태계) | 높음 (명확한 구조, 단 고급 최적화 코드 시 복잡도 증가) |
| **Go** | 준수한 네이티브 속도, 저지연 병렬 GC | 극도로 빠른 컴파일, 단일 정적 바이너리(수 MB) | 클라우드 인프라, 마이크로서비스, 네트워크 서버, DevOps CLI | 단순한 문법, 경량 고루틴 동시성, 일관된 코드 스타일 | 제네릭·표현력 제약, `nil` 포인터·에러 처리 반복, 수치/SIMD 열세 | 중상 (빠른 타입 검사, 단 널·불변성 보장 약함) | 매우 높음 (단순 문법, 낮은 인지 부하) |
| **Swift** | 높은 AOT 속도, ARC(참조 카운팅) 메모리 관리 | Windows/Linux 툴체인 성숙도 편차, 중형 컴파일 시간 | Apple 플랫폼 앱, 안전 지향 네이티브 앱·서버 | 값 타입 우선 설계, 옵셔널 안전성, 현대적 동시성(`async/await`) | 순환 참조 위험, Apple 외 크로스플랫폼 생태계·툴체인 제약 | 높음 (강타입·옵셔널·동시성 격리 검사) | 높음 (읽기 쉬운 문법, 단 프로토콜/제네릭 심화 시 복잡) |
| **Java** | 뛰어난 장기 실행 JIT 성능, 고도화된 GC | 빠른 바이트코드 컴파일, JVM 콜드 스타트·높은 기본 RAM | 대규모 엔터프라이즈 서버, 분산 데이터 플랫폼 | 검증된 생태계, 높은 서버 처리량, 가상 스레드(최신 LTS) | 높은 콜드 스타트·메모리 점유, 장황한 보일러플레이트, `null` 유산 | 중상 (강타입, 단 기본 널 안전성 부재) | 중상 (명시적이나 보일러플레이트가 본질 로직을 가림) |
| **Node.js (JS/TS)** | V8 JIT 기반 준수한 I/O 속도, 단일 스레드 이벤트 루프 | 즉시 실행(JS) / 경량 트랜스파일(TS), 대형 런타임 의존 | 웹 백엔드/BFF, 풀스택, 스크립팅, I/O 집약 서비스 | 방대한 npm 생태계, 비동기 I/O 편의성, TS 결합 시 타입 보조 | CPU 집약·멀티스레드 연산 약세, JS 동적 타입·런타임 오류, TS 타입 소거 | JS 낮음 / TS 중상 (런타임 미검증 한계) | 중상 (간결하나 비동기 콜백·동적 객체 추론 부담) |
| **Bun (JS/TS)** | JavaScriptCore 기반 빠른 기동·I/O 처리 | 초고속 번들·트랜스파일 내장, 단일 런타임 | 현대 웹 툴링, 빠른 서버리스/엣지 JS·TS 서비스 | Node 호환성 + 빠른 스타트업·빌드 통합 경험 | 상대적 신생 런타임, 호환 엣지케이스, JS/TS 언어 한계 공유 | JS 낮음 / TS 중상 | 중상 (Node.js와 동일 언어 표면) |
| **Python** | 느린 순수 인터프리터 속도, GIL(전통적 병렬 제약) | 빌드 단계 없음, 독립 패키징 시 수십 MB(런타임 포함) | AI/ML 오케스트레이션, 데이터 과학, 자동화, 신속 프로토타이핑 | 최저 수준 작성 마찰, 압도적 과학·AI 라이브러리(C/CUDA 래퍼) | 순수 연산 수십 배 지연, 동적 타입 런타임 크래시, 배포 용량 비대화 | 매우 낮음 (정적 검사 선택적·우회 가능) | 높음(소규모) / 낮음(대규모 동적 코드베이스 추적) |

### 4.1 비교에서 드러나는 구조적 공백

11개 언어를 인간·AI·기계 3자 기준으로 배치하면 **어느 현행 언어도 세 축을 동시에 만족시키지 못하는 삼중 딜레마(Trilemma)**가 드러난다.

* **C / C++:** 기계 성능은 최상위이지만 AI 감시력(UB·메모리 안전)과 인간 검수성이 무너진다.
* **Python / JavaScript:** 소규모 코드의 인간 작성·읽기는 쾌적하지만, AI 실수를 막는 정적 감시력과 순수 연산·멀티코어 기계 성능이 약하다.
* **Rust:** 기계 성능과 AI 감시력은 최상위이지만, 빌드 시간과 소유권/수명 문법이 인간 검수·학습 및 고속 반복의 병목이 된다.
* **Go / C# / Java / Swift / Zig:** 중간 지대를 잘 점유하지만, 각각 **명시적 부수효과·계약 검증의 부재(Go/Zig/Java/C#)**, **GC 메모리·콜드 스타트 편차(Java/C#/Go)**, **크로스플랫폼 툴체인 제약(Swift)**, **완전한 메모리 안전 미보장(Zig)**이라는 고유한 빈틈을 남긴다.

---

## 5. 사전조사 기반 절충 언어 설계 방향 (4대 원리)

문헌과 11개 언어 분석을 종합하면, AI 협업 시대의 범용 언어는 특정 벤치마크 1등을 노리기보다 다음 **네 가지 설계 원리의 균형점**을 지향해야 한다.

1. **엄격하고 기계 친화적인 컴파일러 오라클 (AI 병목 해소):**
   강한 정적 타입, 명시적 에러 반환, 암묵적 형변환 금지, 사전·사후 조건 계약(`requires`/`ensures`)을 언어 기본 문법으로 포함하고, 컴파일러가 AI 자기수정 루프에 즉시 투입할 수 있는 구조화된 진단(JSON Diagnostics)을 출력한다.
2. **작업 기억을 보호하는 선언적 감사 표면 (인간 병목 해소):**
   모든 함수에 허용된 부수효과(`effects [pure | alloc | io | parallel]`)와 불변식 계약을 선언하게 하여, 인간 검수자가 함수 본문 전체를 라인 단위로 추적하지 않고도 경계 조건과 외부 영향 범위를 즉시 파악하게 한다. 컴파일러는 빌드 시점에 **인간 감사 카드(Human Audit Manifest)**를 자동 생성한다.
3. **도메인 적응형 균형 성능 (기계 병목 해소):**
   극단적 수동 메모리 튜닝이나 무거운 가상 머신 대신, 스코프/아레나 기반 안전 메모리와 네이티브 컴파일 백엔드(예: C/LLVM 하강)를 결합한다. 함수·모듈 단위의 도메인 프로파일(`@domain(compute | data | io | concurrent)`)에 따라 컴파일러가 도메인에 맞는 최적화 전략(루프 벡터화, 아레나 할당, 스트리밍 버퍼링, 워커 병렬화)을 선택하되, 빌드 시간과 실행 시간, 피크 메모리 모두에서 치명적 약점이 없도록 균형을 잡는다.
4. **신뢰 경계의 명시적 분리 (책임성 확보):**
   정적으로 검증된 안전 영역과 성능 목적의 저수준 탈출구(`unchecked` / FFI)를 문법과 감사 보고서에서 엄격히 분리한다. AI가 코드를 생성하더라도 인간 책임자는 전체 코드가 아닌 **미검증 경계와 계약 선언부**에 검수 역량을 집중할 수 있다.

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
