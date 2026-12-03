# AX_flow: 다중 도메인 현금 흐름 시뮬레이션 및 의사결정 지원 플랫폼

> **AX 인재전쟁 x PwC 해커톤 프로젝트**  
> 재무·마케팅(주문, 예산)·공급망(발주) 데이터를 통합하여 시나리오별 현금 흐름을 시뮬레이션하고, 리스크 기반 승인 제어·부서별 LLM 권고·경영진 요약 리포트(`one_pager.pdf`)·해시 무결성 검증까지 자동화한 End-to-End 의사결정 파이프라인입니다.

---

## 1. System Architecture

LLM의 수치 환각과 통제되지 않은 자동 실행 리스크를 방지하기 위해, **시뮬레이션**과 **AI 추론 영역**을 철저히 분리 설계했습니다.

```mermaid
flowchart LR
    A[다중 도메인 CSV<br/>재무·마케팅·공급망] --> B[스키마 정합성 검증<br/>validate_files.py]
    B --> C[현금 흐름 시뮬레이션<br/>cash_simulator.py]
    C --> D[리스크 규칙 평가<br/>approval_rules.py]
    C --> E[부서별 LLM 인사이트<br/>llm_wrapper.py]
    D -->|임계치 초과| F[HITL 다중 승인 제어<br/>action_handler.py]
    D -->|정상 범위| G[자동 승인 처리]
    E & F & G --> H[경영진 리포트 & 차트 생성<br/>generate_report.py]
    H --> I[UUID 격리 & 해시 무결성 검증<br/>manifest.json]
```

---

## 2. Key Features & Engineering

* **다중 도메인 데이터 통합 및 시뮬레이션 (`validate_files.py`, `cash_simulator.py`)**
  * 미지급금, 미수금, 일별 현금, 주문, 예산, 발주 등 6종 CSV의 스키마 및 정합성을 사전 검증합니다.
  * 보수(`conservative`), 기본(`base`), 낙관(`optimistic`) 3가지 수요 시나리오별 현금 잔액 추이(`full_cash_projection.csv`)를 산출합니다.
* **Human-in-the-Loop 승인 제어 및 멱등성 보장 (`approval_rules.py`, `idempotency.py`)**
  * 비즈니스 임계치에 따라 리스크 항목의 승인 플래그(`approval_flags.csv`)를 자동 생성하고 다중 승인자를 지정합니다.
  * `idempotency_key` 기반 중복 차단 및 공급업체 어댑터 패턴을 통해 이중 발주·이중 승인을 원천 방지합니다.
* **가드레일 기반 부서별 LLM 맞춤형 권고 (`llm_wrapper.py`)**
  * LLM이 직접 숫자를 계산하지 않고 검증된 시뮬레이션 수치(`Shortfall`, `PO`)만을 컨텍스트로 입력받아, 구매·영업·마케팅 부서별 실행 조치와 장단점을 구조화된 JSON으로 도출합니다.
* **감사 추적(Audit Trail) 및 데이터 무결성 검증 (`generate_manifest.py`, `verify_manifest.py`)**
  * 모든 실행을 고유 UUID 디렉터리에 격리하여 메타데이터와 이벤트 로그(`events_log.csv`)를 기록합니다.
  * 최종 산출물(`one_pager.pdf`, 차트, CSV)의 해시값을 `manifest.json`에 기록·검증해 엔터프라이즈급 데이터 불변성을 보장합니다.

---

## 3. Generated Outputs

* `full_cash_projection.csv` : 시나리오별 일자별 현금 흐름 예측 데이터
* `approval_flags.csv` : 리스크 임계치 초과 항목 및 승인 대기 리스트
* `one_pager.pdf` : 핵심 지표 및 승인 필요 내역이 요약된 1페이지 경영진 보고서
* `manifest.json` : 전체 산출물 해시 무결성 검증 매니페스트

---
