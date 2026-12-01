# 국문 요약본 (Korean Executive Summary)

**영문 원제:** *Co-Designing Programming Languages for Humans, AI Agents, and Machines: Empirical Foundations for Domain-Balanced, Auditable, and Compiler-Verified Software*  
**국문 제목:** 인간, AI 에이전트, 기계를 위한 프로그래밍 언어 공동 설계: 도메인 균형, 감사 가능성, 컴파일러 검증 소프트웨어의 실증적 토대

**저자:**
- **제1저자 (교신저자):** `hobby-programmer-5000` (`hobbyprogrammer5000@gmail.com`, Independent Researcher)
- **공저자 (AI 연구·구현 파트너):** `Gemini 4 Neon (Antigravity)` (Google DeepMind 모델, Antigravity 환경)

**공개 플랫폼:** Zenodo Open Research Archive (영문 본문 [manuscript_en.md](manuscript_en.md) 동봉)  
**작성일:** 2026년 12월 1일

> **AI 공동 집필 및 투명성 고지:** 본 연구의 프로토타입 컴파일러(`VeriSpec v0.1`), 12개 언어×5개 도메인 벤치마크, Google GenAI Interactions API 검증 실험, 영문 논문 및 본 국문 요약본은 인간 연구자와 AI 시스템(`Gemini 4 Neon`)의 협업으로 제작되었다. 역할 분담(CRediT 기준)과 자동 검증 기록은 영문 본문 Section 8에 공개되어 있다. 실명 대신 가명 계정을 사용하고 AI 공저를 명시하므로 arXiv가 아닌 Zenodo에 원시 데이터·재현 스크립트와 함께 아카이브한다.

---

## 1. 연구 배경과 문제 정의

대규모 언어 모델(LLM)이 프로덕션 코드를 직접 생성·리팩토링하면서, 개발 커뮤니티에서는 "어차피 AI가 코드를 작성하니 인간 가독성보다 실행 속도와 바이너리 경량성만 극대화하는 저수준 네이티브 언어가 정답 아닌가"라는 질문이 제기되고 있다. 그러나 이 관점은 두 가지 현실 제약을 간과한다.

1. **최종 법적·운영적 책임은 여전히 인간에게 있다.** AI가 작성한 코드라도 메모리 누수, 금융 반올림 오차, 데이터 경합, 보안 사고의 책임은 검수하고 승인한 인간 개발자와 조직이 진다(Liang et al., 2024; Mozannar et al., 2024; Perry et al., 2023).
2. **단일 언어가 모든 연산 도메인에서 지배적이지 않다.** 수치 연산, 자료구조, 스트리밍 I/O, 멀티코어 병렬화, 감사 가능한 금융 원장 등 이질적 워크로드에서 언어별 성능·메모리·빌드 시간 격차는 크게 달라진다(Barrett et al., 2017; Pereira et al., 2021).

본 연구는 특정 신생 언어의 보급을 주장하는 대신, **인간(감사 가능성·인지 부하 제한)**, **AI 에이전트(결정론적 컴파일러 검증 오라클)**, **기계(다중 도메인 균형 실행 효율)** 세 주체의 병목을 동시에 절충하는 **3자 공동 설계(Tri-Stakeholder Co-Design) 연구 방향**을 제안하고 정량적으로 검증한다.

---

## 2. 4대 언어 설계 원칙과 `VeriSpec v0.1` 프로토타입

29편의 동료 심사·프리프린트 문헌 조사와 11개 현역 언어 구조 분석을 종합하여 4대 설계 원칙을 도출하고, 이를 실행 가능한 프로토타입 컴파일러 **`VeriSpec v0.1`**(독립 파서·정적 검증기·감사 카드 생성기·C11 네이티브 백엔드)으로 구현했다.

1. **P1. 엄격한 정적 컴파일러 오라클과 JSON 진단 (AI 축):** 암묵적 수치 형변환(`i64 + f64`), 반환 오류(`Result<T, i32>`) 무시, 병렬 루프 외부 상태 변이, 미선언 부작용을 컴파일 단계에서 차단하고 LLM 자동 수복에 적합한 구조화 JSON 진단을 출력한다.
2. **P2. 작업 기억 한계에 맞춘 선언적 감사 표면 (인간 축):** 모든 함수 헤더에 도메인 프로필(`@domain`), 전이적 부작용 집합(`effects [pure|alloc|io|fs_read|parallel|unchecked]`), 사전·사후 계약(`requires`/`ensures`)을 명시한다. 컴파일러는 인간의 단기 작업 기억 한계(가변 지역변수 7개 이하)를 자동 점검하는 **인간 감사 카드(Human Audit Card)**를 생성한다(Crichton et al., 2021).
3. **P3. 도메인 적응형 네이티브 로어링 (기계 축):** 단일 마이크로벤치마크 1위에 집착하지 않고, 5개 도메인 전반에서 빌드 시간·콜드/웜 실행 속도·피크 메모리·바이너리 크기를 고르게 유지한다.
4. **P4. 신뢰 경계의 명시적 격리 (책임성 축):** 검증을 우회하는 블록(`unchecked`)은 함수 시그니처에 명시 권한을 요구하며 감사 카드 최상단에 노출한다.

---

## 3. 핵심 실증 결과 요약

### 3.1 RQ1: 12개 언어 × 5개 도메인 편향 없는 성능 균형 벤치마크

동일 워크스테이션(Intel i7-9750H 6코어/12스레드, 31.84 GB RAM, Windows 10 x86_64)에서 외부 라이브러리 없이 표준 라이브러리만으로 12개 언어 × 5개 도메인(`D1 수치 스텐실`, `D2 자료구조·다익스트라`, `D3 13.28 MB 로그 스트리밍`, `D4 6코어 병렬 파이프라인`, `D5 15만 건 금융 원장 정산`) 총 **60개 프로그램**을 구현하고 비트 단위 체크섬 일치를 검증했다.

| 순위 | 언어 / 런타임 | D1 수치 | D2 자료구조 | D3 I/O | D4 병렬 | D5 금융감사 | **웜 기하평균 (GM)** | **최악 도메인** | **콜드 GM** | **5도메인 빌드** | **평균 Peak RSS** | **평균 산출물** |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | `Rust 1.100` | **1.00×** | 1.18× | 1.73× | 1.19× | 1.33× | **1.26×** | **1.73×** | 1.20× | 4.89 s | 8.3 MB | 174.0 KB |
| 2 | `Go 1.27` | 3.69× | 1.35× | **1.00×** | 1.22× | **1.00×** | **1.43×** | 3.69× | **1.15×** | 5.28 s | 10.4 MB | 2,489.1 KB |
| 3 | `C (GCC 16)` | 1.07× | **1.00×** | 2.24× | 1.12× | 2.52× | **1.47×** | 2.52× | 1.21× | 10.31 s | **8.2 MB** | 68.9 KB |
| 4 | `C++ (G++ 16)` | 1.10× | 1.22× | 2.13× | 1.52× | 1.73× | **1.50×** | 2.13× | 1.26× | 14.56 s | 8.8 MB | 72.0 KB |
| 5 | `Zig 0.17` | 2.64× | 1.62× | 1.08× | **1.00×** | 1.93× | **1.55×** | 2.64× | 1.27× | 93.81 s | 11.6 MB | 874.5 KB |
| **6** | **`VeriSpec (제안)`** | **1.11×** | **1.44×** | **3.37×** | **1.25×** | **4.44×** | **1.97×** | **4.44×** | **1.38×** | **13.37 s** | **8.2 MB** | **69.6 KB** |
| 7 | `C# (.NET 9)` | 4.00× | 2.90× | 1.70× | 1.25× | 1.58× | **2.08×** | 4.00× | 2.05× | 16.96 s | 28.0 MB | 158.7 KB (+RT) |
| 8 | `Swift 6.4` | 1.05× | 1.37× | 2.61× | 5.04× | 2.11× | **2.09×** | 5.04× | 1.82× | 14.81 s | 17.4 MB | 30.6 KB (+DLL) |
| 9 | `Java 25 LTS` | 2.89× | 1.86× | 3.27× | 1.09× | 6.20× | **2.60×** | 6.20× | 1.86× | 5.61 s | 54.7 MB | 2.5 KB (+JVM) |
| 10 | `Bun 1.4` | 4.94× | 1.97× | 2.50× | 9.36× | 4.84× | **4.06×** | 9.36× | 2.28× | 0.00 s | 51.6 MB | 1.8 KB (+RT) |
| 11 | `Node.js 24` | 5.74× | 1.89× | 5.10× | 5.77× | 8.20× | **4.83×** | 8.20× | 2.59× | 0.00 s | 63.5 MB | 1.8 KB (+RT) |
| 12 | `Python 3.15` | 313.1× | 16.7× | 11.0× | 357.1× | 29.3× | **56.98×** | 357.08× | 12.81× | 0.00 s | 17.9 MB | 1.4 KB (+RT) |

- **도메인 분산 검증:** 5개 도메인의 최속 언어가 4개(`Rust`, `C`, `Go`, `Zig`)로 갈렸다. 단일 언어 속도 우위론의 한계가 수치로 드러났다.
- **검증 비용의 감당 가능성:** 모든 경계 검사·계약 트랩·`fixed64` 오버플로 검사를 켠 상태에서도 `VeriSpec`은 웜 기하평균 `1.97×`(콜드 CLI `1.38×`)를 기록해 `C#`, `Swift`, `Java 25`, `Bun`, `Node.js`, `Python`을 모두 앞섰다. 평균 피크 메모리는 `8.19 MB`로 `C`와 공동 최저이며, 네이티브 바이너리 크기(`69.6 KB`)는 `Go` 대비 `35×` 작다.
- **시각화:** Ben Dicken과 Ibro(`@axeng200`)의 스타일을 확장한 12개 언어×5개 도메인 인터랙티브 바운싱-볼 레이스([benchmark_race.html](../visualizations/benchmark_race.html))와 논문용 정적 그래프 5종(`fig1`–`fig5`)을 제작했다.

### 3.2 RQ2: 정적 가드레일과 인간 감사 표면 축소

- **가드레일 커버리지:** 7개 정적 검증 기준 루브릭에서 `VeriSpec`은 `100.0%`를 달성해 차순위 `Rust`(`57.1%`), `Swift`(`50.0%`), `Go`(`42.9%`), `C`/`C++`(`7.1%`)와 뚜렷한 격차를 보였다.
- **토큰 및 검수 범위:** 5개 도메인 기준 `VeriSpec`은 명시적 계약·타입 표기 때문에 줄 수(`628` SLOC)는 늘었지만, 어휘 토큰 수(`4,293`)는 `Zig`(`4,618`)와 `C`(`5,200`)보다 적었다. 자동 생성된 인간 감사 카드는 5개 모듈 전체 `19`개 함수 중 외부 I/O나 병렬 처리가 있는 **`8`개 함수로 인간 검수 대상을 `57.9%` 축소**했고, 모든 함수가 가변 지역변수 `2`–`5`개 범위(작업 기억 상한 `7`개 이내)를 충족했다.

### 3.3 RQ3: Google GenAI Interactions API 180회 실측 검증

로컬 GPU 한계를 보완하기 위해 최신 `google-genai` Interactions API로 **`gemini-4-hydrogen`**과 **`gemini-4-neon`**(`thinking_level="medium"`)을 6개 언어(`VeriSpec`, `Rust`, `Go`, `C#`, `C`, `Python`) × 5개 도메인 과제 × 3회 반복, 총 **180회** 실측했다(API 오류 0건, 평가 180회 실비 `USD 4.2757`, Windows 임시 폴더 잠금 재시도 1회 포함 누적 결제 `USD 4.2842`).

| 언어 | 실행 (`n`) | Compile@1 | Pass@1 (숨김 테스트 포함) | Silent-Bug Escape | 평균 턴 | 평균 입력 토큰 | Hydrogen 출력+추론 토큰 | Neon 출력+추론 토큰 | 통합 평균 출력+추론 토큰 | 1회 평균 비용 (`USD`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`VeriSpec (제안)`** | **30** | **100.0%** | **100.0%** | **0.0%** | **1.00** | **927.4** | **3,844.1** | **4,591.7** | **4,217.9** | **`0.0509`** |
| `Rust 1.100` | 30 | 100.0% | 100.0% | 0.0% | 1.00 | 208.4 | 1,526.5 | 1,815.3 | 1,670.9 | `0.0198` |
| `Go 1.27` | 30 | 100.0% | 100.0% | 0.0% | 1.00 | 208.4 | 1,379.1 | 1,477.0 | 1,428.0 | `0.0167` |
| `C# (.NET 9)` | 30 | 100.0% | 100.0% | 0.0% | 1.00 | 209.4 | 1,498.7 | 1,766.2 | 1,632.4 | `0.0193` |
| `C (GCC 16)` | 30 | 100.0% | 100.0% | 0.0% | 1.00 | 208.4 | 1,657.8 | 1,764.7 | 1,711.3 | `0.0199` |
| `Python 3.15` | 30 | 100.0% | 100.0% | 0.0% | 1.00 | 208.4 | 1,027.0 | 1,530.6 | 1,278.8 | `0.0158` |

1. **사전학습 미포함 신규 언어의 Zero-Shot 합성 가능성 입증:** 모델 학습 데이터에 전혀 없던 `VeriSpec v0.1`을 약 720토큰 문법 요약만으로 제공했을 때, `Gemini 4 Hydrogen`과 `Neon` 모두 **30/30회 100.0% 1회차 컴파일 및 숨김 에지 테스트 통과**를 기록했다. "AI 시대에는 신규 언어를 만들 수 없다"는 반론을 실증적으로 반박한 결과다.
2. **인컨텍스트 검증 추론 토큰 세금(Reasoning-Token Tax) 정량화:** 대신 `VeriSpec`은 주류 5개 언어 평균 대비 문법 주입 입력 토큰 `4.45×`(`927.4` vs. `208.6`), 출력·추론 토큰 **`2.73×`**(`4,217.9` vs. `1,544.3`), 1회당 API 비용 **`2.78×`**(`USD 0.0509` vs. `USD 0.0183`)를 더 소비했다.
3. **단독 과제 천장 효과와 구조적 감사 보장의 의미:** 독립 소규모 과제(`T1`–`T5`)에서는 최신 `Gemini 4` 모델이 6개 언어 모두 100% Pass@1 천장에 도달했다. 그러나 오프라인 하네스 음수 검증에서 부동소수점 반올림 결함이 있는 `Python` 코드는 공개 테스트를 통과하고 숨김 테스트에서만 실패(`silent_bug_escape=True`)한 반면, `VeriSpec`은 `fixed64(f64)`를 컴파일 시점에 `E_FIXED64_FLOAT_CAST`로 원천 차단했다. 즉 LLM이 1회차에 정답을 맞추더라도, 인간 책임자에게 "이 프로그램이 미선언 I/O·데이터 경합·부동소수점 드리프트를 구조적으로 일으킬 수 없음"을 기계 검증 문서로 증명해 주는 가치는 기존 주류 언어가 대체하지 못한다.

---

## 4. 한계와 향후 과제

- **프로토타입 제약:** `VeriSpec v0.1`은 C11(`gcc -O3`) 백엔드에 의존하며, 계약(`requires`/`ensures`)을 SMT 정적 증명 대신 런타임 검사로 수행하므로 `D5_audit`에서 `4.44×` 오버헤드가 발생한다.
- **향후 연구 방향:** (1) Z3/Boogie 기반 SMT 정적 계약 방전으로 증명된 런타임 검사 제거, (2) 인간 개발자 대상 통제 코드 리뷰 실험(원본 코드 vs. 인간 감사 카드), (3) 단독 과제 천장을 넘는 대규모 다중 파일 저장소 유지보수 벤치마크 구축, (4) 문법 프롬프트 캐싱과 타입 제약 디코딩(Mündler et al., 2025)을 결합해 신규 검증 언어의 `2.73×` 추론 토큰 세금 절감.

---

## 5. 감사의 글 (Acknowledgments)

본 연구의 출발점이 된 두 공개 X 게시물과 작성자에게 감사를 표한다.
- **Ibro (`@axeng200`):** https://x.com/axeng200/status/2126421896304750770 (Ben Dicken `@BenjDicken`의 바운싱-볼 벤치마크 시각화를 확장한 C# 최적화 실험 및 AI 친화 고성능 언어 논의)
- **kenji (`@kenjinote`):** https://x.com/kenjinote/status/2127317663924056163 (`C++ 12.0 KB` vs. `Python 7.72 MB`의 인간 관점 대 컴퓨터 바이너리 관점 비교)

---

## References

*(주요 인용 문헌 7편 발췌; 전체 29편 검증 목록은 영문 본문 [manuscript_en.md](manuscript_en.md) 참조)*

- Barrett, E., Bolz-Tereick, C. F., Killick, R., Mount, S., & Tratt, L. (2017). Virtual machine warmup blows hot and cold. *Proceedings of the ACM on Programming Languages*, *1*(OOPSLA), Article 52. https://doi.org/10.1145/3133876
- Crichton, W., Agrawala, M., & Hanrahan, P. (2021). The role of working memory in program tracing. *Proceedings of the 2021 CHI Conference on Human Factors in Computing Systems*, Article 343. https://doi.org/10.1145/3411764.3445257
- Liang, J. T., Yang, C., & Myers, B. A. (2024). A large-scale survey on the usability of AI programming assistants: Successes and challenges. *Proceedings of the IEEE/ACM 46th International Conference on Software Engineering (ICSE '24)*, Article 52. https://doi.org/10.1145/3597503.3608128
- Mozannar, H., Bansal, G., Fourney, A., & Horvitz, E. (2024). Reading between the lines: Modeling user behavior and costs in AI-assisted programming. *Proceedings of the CHI Conference on Human Factors in Computing Systems (CHI '24)*. https://doi.org/10.1145/3613904.3641936
- Mündler, N., He, J., Wang, H., Sen, K., Song, D., & Vechev, M. (2025). Type-constrained code generation with language models. *Proceedings of the ACM on Programming Languages*, *9*(PLDI), Article 171. https://doi.org/10.1145/3729274
- Pereira, R., Couto, M., Ribeiro, F., Rua, R., Cunha, J., Fernandes, J. P., & Saraiva, J. (2021). Ranking programming languages by energy efficiency. *Science of Computer Programming*, *205*, 102609. https://doi.org/10.1016/j.scico.2021.102609
- Perry, N., Srivastava, M., Kumar, D., & Boneh, D. (2023). Do users write more insecure code with AI assistants? *Proceedings of the 2023 ACM SIGSAC Conference on Computer and Communications Security (CCS '23)*, 2785–2799. https://doi.org/10.1145/3576915.3623157
