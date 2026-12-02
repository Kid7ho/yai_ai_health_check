<div align="center">

# AI 건강지킴이

**카카오톡으로 받은 건강정보, 논문과 식약처 자료로 확인해 드려요**

경기도자원봉사센터 이사장상 · YAI × Liner 산학협력

[![카카오톡 채널](https://img.shields.io/badge/카카오톡_채널-바로_써_보기-FEE500?style=for-the-badge&logo=kakaotalk&logoColor=000000)](https://pf.kakao.com/_FZXrX) [![Award](https://img.shields.io/badge/경기도자원봉사센터-이사장상-B45309?style=for-the-badge)](https://devonestep.kr/12/1439)

![Python](https://img.shields.io/badge/Python_3.11-3776AB?logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white) ![Liner API](https://img.shields.io/badge/Liner_API-Academic_Search_·_Model-5B3CC4) ![식약처](https://img.shields.io/badge/식약처-Open_API-2E9E5B) ![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white) ![Fly.io](https://img.shields.io/badge/Fly.io-8B5CF6?logo=flydotio&logoColor=white)

</div>

---

## 📌 소개

> 어르신이 카카오톡으로 받은 건강정보를 채널에 공유하면, 학술 논문과 식약처 공공데이터로 확인해 신호등 4단계로 알려 주는 카카오톡 서비스입니다.
>
> *A KakaoTalk service that checks the health information older adults receive against academic papers and Korea's food safety data, and answers with a four-level traffic light.*

단톡방으로 퍼지는 "이 즙만 먹으면 당뇨가 완치돼요" 같은 건강정보를, 새 앱을 설치하지 않고 **늘 쓰던 카카오톡 공유 한 번**으로 확인할 수 있게 만들었습니다.
경기도자원봉사센터 공모전에서 **이사장상**을 받았고, 이 서비스로 복지관 어르신들께 직접 사용법을 알려 드리는 **현장 봉사**까지 진행했습니다.

- **기간** 2026.07 – 2026.11
- **공모전** 2026 AI×공공·사회 데이터 활용 자원봉사 실행 아이디어 지원 프로그램 (경기도자원봉사센터)
- **소속** 연세대학교 인공지능 학회 YAI × Liner 산학협력 · 연세대학교 AI중심대학사업단 AX 산학협력 프로젝트(AXP)

> [!NOTE]
> 이 서비스는 진단하지 않습니다. 모든 결과에는 "식약처 자료와 논문으로 본 참고 정보예요. 진단이 아니니 의사·약사와 상의하세요."가 항상 함께 나갑니다.
> 대상은 음식 · 식품 · 건강기능식품 정보이며, 의약품 · 시술 · 질병 진단은 다루지 않습니다.

---

## 🌱 왜 만들었나

<table>
<tr>
<td width="55%">

- 유튜브 노인 건강영상 조회수 상위 100건 중 **42건이 생성형 AI로 만든 영상**이었습니다.
- TV에 나온 의사가 사실은 제품을 홍보하던 **'쇼닥터'** 였던 일처럼, 말하는 사람의 권위가 근거를 대신합니다.
- 어르신들은 스마트폰이 있지만 **진짜를 가릴 방법**이 없습니다.

그래서 **말한 사람이 아니라 근거로만** 판단하고, 어르신이 이미 익숙한 **카카오톡 공유**만으로 쓸 수 있게 설계했습니다.

</td>
<td width="45%"><img src="docs/images/card-1.jpg" alt="카드뉴스 1: 건강정보 이해능력과 AI 제작 건강 영상 통계"></td>
</tr>
</table>

---

## 💬 이렇게 써요

[카카오톡 채널](https://pf.kakao.com/_FZXrX)을 추가하고, 받은 링크나 글을 보내면 15초 안팎으로 결과가 옵니다.

| ① 영상에서 공유 누르기 | ② 링크 복사 | ③ 채널 채팅창에 붙여넣기 | ④ 결과 확인 |
|:---:|:---:|:---:|:---:|
| <img src="docs/images/step-share.jpg" width="180" alt="영상에서 공유 버튼을 누르는 화면"> | <img src="docs/images/step-copy.jpg" width="180" alt="링크 복사를 고르는 화면"> | <img src="docs/images/step-paste.jpg" width="180" alt="채팅창에 붙여넣는 화면"> | <img src="docs/images/step-result.jpg" width="180" alt="결과 카드"> |

유튜브 영상, 뉴스 기사, 블로그 글, 직접 붙여 넣은 문장 모두 확인할 수 있습니다.
결과 카드의 **[왜 그런지 보기]** 로 식약처 인정 내용과 관련 연구 수를, **[친구에게 보내기]** 로 결과를 가족·친구에게 전할 수 있습니다.

### 네 가지 답변

| 신호등 | 답변 | 언제 나오나 |
|:---:|---|---|
| 🟢 | **믿을 만해요** | 식약처가 인정한 기능성과 일치하고, 논문 근거도 뒷받침합니다 |
| 🟠 | **조심하세요** | 일부만 맞거나, 인정받지 않은 효능을 말합니다 |
| 🔴 | **주의하세요** | 질병을 고친다는 말처럼 법으로 금지된 표현이 있거나, 반박하는 연구가 많습니다 |
| ⚪ | **알 수 없어요** | 근거가 부족하면 억지로 판단하지 않고 모른다고 답합니다 |

최종 판정은 언어 모델이 아니라 **사람이 읽고 검수할 수 있는 규칙표**가 내립니다. 그래서 같은 근거에는 항상 같은 답이 나오고, 모든 판정을 어떤 규칙으로 나왔는지 되짚을 수 있습니다.

---

## 🛠 동작 방식

```mermaid
flowchart LR
    A["① 입력<br/>유튜브 · 기사 · 글"] --> B["② 내용 추출<br/>자막 · 영상 이해 · 본문"]
    B --> C["③ 주장 추출<br/>언어 모델 + 규칙"]
    C --> D1["④-1 학술 검증<br/>Liner 논문 검색<br/>논문 입장 분류"]
    C --> D2["④-2 공적 기록 확인<br/>식약처 기능성 인정"]
    D1 --> E["⑤ 판정<br/>규칙표"]
    D2 --> E
    E --> F["⑥ 결과 전달<br/>카카오 카드"]
    F --> G["⑦ 공유<br/>친구에게 보내기"]
```

| 단계 | 하는 일 |
|---|---|
| ① 입력 | 공유 문구에서 링크를 찾고, 단축 링크를 풀고, 내부망 주소를 막습니다 |
| ② 내용 추출 | 유튜브 자막을 가져오고, 자막이 없으면 Gemini가 영상의 말과 화면 글자를 받아 적습니다. 기사·블로그는 본문만 골라냅니다 |
| ③ 주장 추출 | Liner Model API가 "성분이 어디에 좋다"는 원문 구절을 옮겨 적고, 검사기가 원문에 없는 구절을 거릅니다. 질병 치료·금지 광고 표현은 규칙이 찾습니다 |
| ④ 이중 검증 | **Liner Academic Search**로 관련 논문을 찾아 뒷받침·반박을 분류하고, **식약처 건강기능식품 기능성 원료 인정 현황**과 고시형 기능성 문구로 국가 인정 여부를 확인합니다 |
| ⑤ 판정 | YAML 규칙표가 국가 인정 · 인정 문구 일치 · 논문 근거를 조합해 신호등을 정합니다. 확실히 맞는 규칙이 없으면 '알 수 없어요'입니다 |
| ⑥ 결과 전달 | 카카오 응답 제한(5초) 안에 먼저 답하고, 결과는 콜백으로 보냅니다 |

<details>
<summary><b>카드뉴스로 보기</b> (공모전 제출 자료)</summary>
<br>
<p align="center">
<img src="docs/images/card-2.jpg" width="32%" alt="카드뉴스 2: 허위 영상과 서비스 결과 화면 비교">
<img src="docs/images/card-3.jpg" width="32%" alt="카드뉴스 3: 7단계 서비스 파이프라인">
<img src="docs/images/card-4.jpg" width="32%" alt="카드뉴스 4: 학술 연구와 공공데이터 이중 검증">
</p>
</details>

### 진단하지 않는다는 원칙을 코드로 지킵니다

1. **면책 문구 강제** 카카오 카드를 만드는 함수가 하나뿐이고, 그 함수가 면책 문구를 항상 붙입니다. 끌 수 있는 옵션이 없습니다.
2. **범위 밖 거부** 의약품 · 시술 · 질병 진단 이야기는 판정하지 않고 의사·약사에게 안내합니다.
3. **진단 표현 차단** "치료됩니다" 같은 표현이 어르신에게 나갈 문구에 섞이면 내보내지 않고 안전한 문구로 바꿉니다.

---

## 🏆 성과

### 공모전

| 날짜 | 단계 | 결과 |
|---|---|---|
| 8.24 – 8.31 | 예선 · 온라인 국민투표 | 101팀 중 국민투표 **6위** |
| 9월 초 | 본선 진출 | 101팀 중 **본선 15팀** 선정 |
| 9.12 | 본선 · 2026 자원봉사 아이디어톤 | **실행 지원 10팀** 선정, **경기도자원봉사센터 이사장상** |
| 11.4 · 11.6 | 현장 봉사 · 고양시노인종합복지관 | 어르신 설문 **46명 중 23명**이 앞으로도 쓰겠다고 응답 |
| 11.10 | 성과공유회 | 경기도자원봉사센터 이사장 **표창장과 메달** 수상 |

<p align="center">
<img src="docs/images/ideathon-stage.jpg" width="32%" alt="아이디어톤 본선 발표">
<img src="docs/images/award-team.jpg" width="32%" alt="이사장상 수상 팀 사진">
<img src="docs/images/medal-certificate.jpg" width="32%" alt="이사장 표창장과 메달">
</p>
<p align="center"><sub>아이디어톤 본선 발표 (9.12) · 이사장상 수상 · 성과공유회 표창장과 메달 (11.10) — <a href="https://devonestep.kr/12/1439">성과공유회 기사</a></sub></p>

### 서비스 품질

| 항목 | 결과 |
|---|---|
| 핵심 주장 추출 재현율 (실제 링크 45건) | 규칙 기반 **40% → 약 80%** (언어 모델 + 규칙) |
| 논문 입장 분류 정확도 (주장 · 논문 383쌍) | **89%** |
| 골든 테스트셋 | **23건 중 23건** 일치 |
| 의료 자문 | 신경과 교수님께 실제 결과 20건 검토, **"판정 체계가 전반적으로 적절하다"** 는 의견 |
| 비용 | 확인 1건당 약 **42원** |

### 현장에서 배운 것

두 차례 봉사와 가족 테스트에서 가장 반응이 좋았던 설명은 **"새 앱 없이 쓰던 카카오톡으로 바로 확인할 수 있다"** 였습니다.
반대로 "알 수 없어요가 너무 많아. 그럼 왜 써?"라는 말도 들었습니다. 받은 피드백으로 결과 문구를 "연구 10편 중 7편은 효과가 있다고 했어요"처럼 쉬운 말로 바꾸고, 오타 · 띄어쓰기 · 말투가 달라도 알아듣도록 고쳤습니다.
**정확한 도구와 실제로 쓰이는 도구는 다르다**는 것을 배웠습니다.

---

## 🧰 기술 스택

| 분류 | 사용 기술 |
|---|---|
| 서버 | Python 3.11 · FastAPI · asyncio 작업 큐 · SQLite |
| 외부 API | Liner Academic Search API · Liner Model API · 식품안전나라 Open API (식약처) · 공공데이터포털 · Google Gemini |
| 채널 | 카카오톡 챗봇 (오픈빌더 스킬 · 콜백) · Kakao JavaScript SDK |
| 판정 | YAML 규칙표 (의료 자문 검수 대상) |
| 배포 · 테스트 | Docker · Fly.io · pytest · uv |

---

## 👥 팀

연세대학교 인공지능 학회 **YAI 18기 · Liner 산학협력팀**

| 이름 | 역할 |
|---|---|
| **현진명** (팀장) | 팀 리드 · 서비스 기획 · 개발 전체 &nbsp; [![GitHub](https://img.shields.io/badge/-Kid7ho-181717?logo=github&logoColor=white)](https://kid7ho.github.io/) [![LinkedIn](https://img.shields.io/badge/-LinkedIn-0A66C2?logo=linkedin&logoColor=white)](https://www.linkedin.com/in/imjimmy03) |
| 곽나연 | 현장 봉사 진행 · 공모전 본선 발표 지원 |
| 이강원 | 현장 봉사 진행 · 공모전 본선 발표 지원 |
| 이현준 | 현장 봉사 진행 · 공모전 본선 발표 지원 |
| 최윤혁 | 현장 봉사 진행 · 공모전 본선 발표 지원 |

---

## 🚀 직접 실행하기

API 키가 없어도 Fake 구현체로 전체 파이프라인이 돌아갑니다.

```bash
uv sync --extra dev
uv run pytest                                          # 전체 테스트
uv run uvicorn healthcheck.api.app:app --reload        # 스킬 서버
```

서버를 띄운 뒤 <http://127.0.0.1:8000/debug>에서 카카오톡처럼 생긴 화면으로 확인 과정을 볼 수 있습니다.
설정, 규칙표 검수, 저장하는 데이터, 폴더 구조는 [개발 문서](docs/DEVELOPMENT.md)에 정리했습니다.
