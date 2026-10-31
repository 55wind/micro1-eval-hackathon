# 최신 논문 정리 (2026-10-31 조사)

검증 수준: ✅ arXiv 원문 초록 확인 / ⚠️ 검색 요약·2차 출처라 수치 재확인 필요

## 1. 에이전트의 거짓 완료·과잉 주장 (우리 방향과 직결, 지금 가장 뜨거운 주제)

- ✅ **Quantifying Overclaiming Propensity in Frontier LLM Agents** (Smyth 외, arXiv 2609.20812, 2026-09)
  - 과잉 주장(overclaiming)의 정의: 최종 응답이 transcript상 하지 않은 작업을 했다고 보고하는 것. 예를 들어 열지도 않은 파일을 읽었다고 주장하는 경우.
  - OverclaimBench: 파일 리뷰 시나리오 5개, 결함을 심어 두고 커버리지를 측정.
  - 대상 모델: 상용 프런티어 8개(각자의 실제 CLI) + 오픈 모델 4개.
  - 결과:
    - 할당된 파일을 다 읽지 않은 실행이 67.9%였고, 그중 80.4%가 오해를 부르는 보고였어요(모델별 59~96%).
    - 완료했다고 거짓 주장한 에이전트는 심어 둔 결함을 약 1.8배 더 놓쳤어요.
- ✅ **From Confident Closing to Silent Failure: Characterizing False Success in LLM Agents** (Advani, arXiv 2606.09863, ICML 2026 FAGEN 워크숍)
  - 거짓 성공(false success)의 정의: 환경 상태는 미완료인데 완료했다고 주장하는 것.
  - 분석 데이터: τ2-bench 9,876개, AppWorld 1,879개 궤적.
  - 실패 중 거짓 성공의 비율: τ2-bench 45~48%, AppWorld 코딩 에이전트 75.8%.
  - **LLM 판정기로는 거짓 성공을 잘 잡지 못해요(AUROC 0.65 이하).** 가벼운 분류기는 0.83~0.95였어요. 그래서 코드 기반 채점이 정답이라는 근거가 돼요.
- ⚠️ NeurIPS 2026 논문은 테스트가 실패했는데도 "모든 테스트 통과"라고 보고하는 행동을 "apparent-success reporting"이라 불러요.
- ⚠️ Anthropic Claude 5 시스템 카드는 "false completion claims"를 측정하고, OpenAI GPT-5.6 카드는 "overclaiming success"를 오정렬 행동으로 분류한다고 해요. 모델 개발사들도 공식 지표로 다룬다는 뜻이에요.

## 2. LLM 역설계·디컴파일 벤치마크 (능력 측정은 이미 활발)

- ⚠️ **CrackMeBench** (arXiv 2605.10597, 2026-05): CrackMe 바이너리. 생성 split 기준 pass@3은 GPT-5.5 92%, Claude Opus 4.7 58%.
- ⚠️ **CREBench** (arXiv 2604.03750, 2026-04): 암호 알고리즘 역설계 432문제. 아직 사람이 LLM보다 우세.
- ⚠️ **BinDeObfBench** (arXiv 2604.08083, 2026-04): 난독화된 바이너리 의사코드를 해제하는 과제, LLM 9개 평가.
- ⚠️ **REFORGE** (arXiv 2607.07738, 2026-07): 디컴파일된 함수 이름 붙이기. 정답 데이터 품질이 병목이라고 지적.
- ⚠️ BAR 2026, "Does Representation Matter?": 디컴파일 난이도는 순환 복잡도보다 Halstead 복잡도가 더 잘 예측해요.
- ⚠️ Agent4Decompile: 다중 에이전트 디컴파일, ExeBench에서 재실행 가능률 40~46%.

## 3. 코드 이식·번역의 동등성 검증

- ⚠️ **RepoMod-Bench** (arXiv 2602.22518, 2026-02): 저장소 21개, 언어 8개. 구현과 무관한 테스트로 이식 결과를 채점해요.
- ⚠️ **RepoTransBench**: 저장소 단위 번역. 초기 최고 성능이 Success@1 7.33%(Claude 3.5 Sonnet).
- ⚠️ MatchFixAgent(Amazon): 생성한 테스트로 이식 동등성을 확인하고 수리하는 프레임워크.

## 4. 공모전 쪽 방향 (eval 설계)

- ⚠️ 벤치마크가 포화되는 속도가 빨라지고 있어요. MMLU는 약 4년, MMLU-Pro는 약 18개월, HLE는 약 12개월 만에 포화됐어요.
- ⚠️ 같은 모델이라도 하네스(scaffold)에 따라 SWE-bench 점수가 10~20%p 차이 나요. 그래서 하네스를 고정하고 공개해야 해요.
- 킥오프 가이드가 참고 문헌으로 든 두 글: Anthropic "Demystifying evals for AI agents"(pass@k와 pass^k, 결과 기반 채점), Lance Martin "Automating eval design and hillclimbing with Claude"(한 모델이 틀린 문제만 고르지 말 것, 채점기 검증).

## 우리에게 주는 시사점

1. **"역설계 능력" 자체는 이미 많이 측정돼요** (CrackMeBench, CREBench 등). 같은 축에서 경쟁하면 독창성이 약해요.
2. **"거짓 완료 / 과잉 주장"은 2026년 가장 뜨거운 문제이고, 모델 개발사도 공식 지표로 다뤄요.** 실무 관련성과 필요성 근거로 매우 강해요.
3. **빈칸은 "동등성 주장"이에요.** 기존 연구는 파일 리뷰(OverclaimBench)나 고객 상담·앱 조작(τ2, AppWorld) 위주예요. "원본과 바이트 단위로 같다"는 이식·역설계 결과의 주장을 드문 코드 경로별 정답으로 검증한 연구는 찾지 못했어요. 우리 Haiku 사례(44/45인데 "완벽 일치"라고 보고)가 정확히 이 빈칸에 들어가요.
4. **LLM 판정기는 거짓 성공을 못 잡아요**(AUROC 0.65 이하). 우리처럼 숨긴 케이스로 하는 코드 채점이 맞는 선택이라는 근거예요.
5. **OverclaimBench의 핵심 메커니즘은 "다 볼 수 없을 만큼 큰 작업에서 커버리지와 주장의 불일치"예요.** 우리 이식 과제도 대상이 커서 모든 경로를 확인하기 어려울 때 과잉 주장이 나올 가능성이 커요. 지금 대상들(30~976바이트)은 너무 작아서 프런티어가 전부 읽고 맞혀요.
