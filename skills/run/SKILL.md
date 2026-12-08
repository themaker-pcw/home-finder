---
name: run
description: "정한 지역(시 · 동 · 역)의 매물을 먼저 읽어 조건에 맞는 매물(매매 · 전세 · 월세)과 평소 호가보다 싸게 나온 매물(급매)을 숫자로 찾고, 싸게 나온 매물의 단지만 실거래가 · 거주 후기를 더 읽어 집값 기사와 함께 근거로 붙여 보고서로 보여 준다. 첫 보고서는 정해 둔 카톡 대화방에 보내고, 그 뒤 이틀마다 아침 예약으로 다시 돌면 지난 결과와 견주어 괜찮은 매물이 새로 보이거나 값이 내린 날에만 알린다. \"가락동에서 급매 찾아줘\", \"이 역 근처 예산 안에서 전세 찾아줘\", \"home-finder 지켜보기\" 같은 요청에 쓴다."
allowed-tools: Bash(python *house_count.py*), Bash(python3 *house_count.py*), Bash(py *house_count.py*), Bash(powershell *kakao_send.ps1*), Read(~/home-finder/**), Write(~/home-finder/**), Edit(~/home-finder/**), WebSearch, WebFetch
---

# home-finder — 실행 순서

정한 지역(시 · 동 · 역)의 매물을 먼저 읽어 조건에 맞는 매물(매매 · 전세 · 월세)과 평소 호가보다 싸게 나온 매물(급매)을 숫자로 찾고, 싸게 나온 매물의 단지만 실거래가 · 거주 후기를 더 읽어 집값 기사와 함께 근거로 붙여 보고서로 보여 준다. 첫 보고서는 정해 둔 카톡 대화방에 보내고, 그 뒤 이틀마다 아침 예약으로 다시 돌면 지난 결과와 견주어 괜찮은 매물이 새로 보이거나 값이 내린 날에만 알린다. "가락동에서 급매 찾아줘", "이 역 근처 예산 안에서 전세 찾아줘", "home-finder 지켜보기" 같은 요청에 쓴다.

이 파일은 메인 에이전트가 읽는다. 각 단계는 Agent 도구로 이 플러그인의 서브에이전트에게 맡긴다. subagent_type은 아래 괄호의 이름이다. 종류가 표시된 단계는 메인 에이전트가 직접 한다.

START: 1. 길 고르기
END: 15. 카톡으로 알리기

## State

그래프 전체가 공유하는 값. 노드의 state·return은 이 키를 쓴다.

```python
class State(TypedDict):
    mode: str   # 글 — 처음(사람이 부름) · 지켜보기(예약이 부름) 중 하나
    areas: list   # 목록 — 찾을 지역 · 1~3곳 · 시 · 동 · 역 이름과 구 · 사람이 확인한 것
    deal: str   # 글 — 거래 방식 · 매매 · 전세 · 월세 중 하나
    cond: str   # 글 — 조건 · 예산 · 평형(전용 ㎡ 또는 평 · 이상 · 이하도 된다) · 그 밖에 바라는 것
    count: str   # 글 — 자세히 볼 매물 개수 · 3 · 5 중, 기본 3
    run: str   # 글 — 이번 런 폴더 위치 · 엔진이 ~/home-finder/runs/ 아래에 만든다
    sources: list   # 목록 — 갈래마다 읽어 적은 파일 위치 · 못 읽은 갈래는 이유
    ranked: str   # 글 — 엔진이 센 순위 파일 위치(ranked.json) · 런마다 하나 · 평소는 지역 · 평형마다 따로 잰다
    complexes: list   # 목록 — 싸게 나온 매물의 단지 · 3곳까지 · 엔진이 조건에 맞는 매물의 순위에서 뽑은 것
    changes: str   # 글 — 지난 런과 달라진 것 파일 위치(changes.json) · 지난 런이 없으면 "처음"
    cards: list   # 목록 — 근거가 붙은 매물 카드 · 카드마다 매물 주소 · 가격과 평소 대비 · 왜 싼가 · 실거래가 · 후기 · 기사 · 직접 확인할 것 · short(보고서용 한 줄)
    report: str   # 글 — 보고서 위치(report.html 핵심 한 장 · report-full.html 전체 자료)
    sent: str   # 글 — 카톡 알림을 맡겼는지 · 안 맡겼으면 이유
```

## Nodes(실행 순서)

1. **길 고르기** (Router) — 처음 실행인지 지켜보기 실행인지 고른다
2. **질문하기** (Interview) — 지역 · 거래 방식 · 조건 · 개수를 한 번에 정한다
3. **지난 조건 불러오기** (메인이 직접) — 지난번에 확인받은 조건을 묻지 않고 불러온다
4. **지역으로 보내기** (Fan-out) — 지역 매물을 읽는 두 곳으로 동시에 보낸다
5. **네이버 부동산 읽기** (`home-finder:naver`) — 지역의 큰 단지부터 매물 호가를 화면에서 읽어 적는다 → return: sources 에 read-naver.txt 위치 또는 못 읽은 이유 · guardrail: 파일 위치를 돌려줬거나 못 읽은 이유를 돌려줬다
6. **당근부동산 읽기** (`home-finder:daangn`) — 지역의 아파트 매물 목록을 화면에서 읽어 적는다 → return: sources 에 read-daangn.txt 위치 또는 못 읽은 이유 · guardrail: 파일 위치를 돌려줬거나 못 읽은 이유를 돌려줬다
7. **합쳐서 세기** (Fan-in) — 지역 매물을 모아 엔진으로 세고 싼 매물의 단지를 뽑는다
8. **근거로 보내기** (Fan-out) — 근거를 읽는 세 곳으로 동시에 보낸다 — 단지 후보가 없으면 기사만
9. **호갱노노 읽기** (`home-finder:hogang`) — 단지마다 최근 실거래가를 화면에서 읽어 적는다 → return: sources 에 read-hogang.txt 위치 또는 못 읽은 이유 · guardrail: 파일 위치를 돌려줬거나 못 읽은 이유를 돌려줬다
10. **집품 읽기** (`home-finder:zippum`) — 단지마다 살아 본 사람의 후기를 화면에서 읽어 간추린다 → return: sources 에 note-zippum.md 위치 또는 못 읽은 이유 · guardrail: 파일 위치를 돌려줬거나 못 읽은 이유를 돌려줬다
11. **집값 기사 읽기** (`home-finder:news`) — 지역 · 단지의 최근 집값 기사를 찾아 적는다 → return: sources 에 note-news.md 위치 또는 못 찾은 이유 · guardrail: 파일 위치를 돌려줬거나 못 찾은 이유를 돌려줬다
12. **근거 붙여 다시 세기** (Fan-in) — 실거래 · 후기 · 기사를 모아 다시 세고 지난 런과 견준다
13. **분석하기** (`home-finder:analyze`) — 싼 매물을 열어 읽고 왜 싼지 근거 카드를 쓴다 → return: cards · guardrail: 카드의 모든 주장에 근거가 붙어 있거나, 달라진 것이 없다고 돌려줬다 · 카드마다 short 가 있다
14. **전달하기** (메인이 직접) — 보고서를 보여 주고 알림 글을 만든다 — 처음은 첫 보고서, 그다음은 괜찮은 매물이 새로 보이거나 값이 내린 날만
15. **카톡으로 알리기** (메인이 직접) — 알림 글이 생기면 카톡 발송 도구로 정해 둔 대화방에 보낸다 — 처음은 첫 보고서, 그다음은 괜찮은 새 매물이 있는 날만
16. **지켜보는 조건** (Memory) — 지난번에 확인받은 조건을 다음 실행에 넘긴다
17. **문제점 · 피드백** (Memory) — 문제점과 피드백을 남긴다

## 메인 에이전트가 직접 하는 단계

### 1. 길 고르기 (Router)

Role: 처음 실행인지 지켜보기 실행인지 고른다

Condition:

- 요청에 "지켜보기"가 들어 있거나 예약이 부른 실행이면 → 지켜보기 길
- 그 밖에는 → 처음 길(사람에게 묻는다)

### 2. 질문하기 (Interview)

Role: 지역 · 거래 방식 · 조건 · 개수를 한 번에 정한다

Prompt:

#### 할 일
1. 처음 요청에 없는 것만 한 번에 묻는다.
   - 어느 지역에서 찾을까요 — 시 · 동 · 역 중 기준 1~3곳
   - 거래 방식 — 매매 · 전세 · 월세 중 하나
   - 조건 — 예산 · 평형(전용 ㎡ 나 평 · 예: 84 · 30평 이상) · 그 밖에 바라는 것
   - 몇 건을 자세히 볼까요 — 3건(기본) · 5건
2. 시 전체처럼 너무 넓거나 같은 이름이 여럿이면 → 구 · 동이나 역으로 좁혀 달라고 되묻는다.
3. 역 이름을 받았으면 → 그 역이 있는 동을 함께 확인받는다.
4. 정한 값을 한 화면에 보여 주고 한 번에 확인받는다.
5. 확인받은 조건(areas · deal · cond · count)을 ~/home-finder/memory/watch.json 에 적는다 — 다음 지켜보기 실행이 읽는다.
6. 카톡 알림을 받을 방을 정한다 — ~/home-finder/kakao-send.json 이 있으면 묻지 않는다.
   - 없으면 → 첫 보고서와 괜찮은 새 매물 알림을 받을 카톡 대화방 이름을 묻는다(PC 카카오톡 대화창 제목 그대로 · 기본은 나와의 채팅 — 창 제목은 내 프로필 이름).
   - 받은 이름으로 ~/home-finder/kakao-send.json 을 적는다: {"room": "대화창 제목"}
   - 알림을 받지 않겠다고 하면 → 만들지 않는다.
7. 런 폴더를 만든다 (house-count 엔진 · new).

#### 멈출 때
- aside MCP 가 응답하지 않으면 → Aside 브라우저를 켜 달라고 알리고 멈춘다.

#### 하지 않는 것
- 지역 이름 · 예산을 지어내지 않는다 — 사람이 준 값만 쓴다.
- 평을 전용 ㎡ 로 바꿔 적지 않는다 — 받은 말 그대로 cond 에 둔다. 바꾸는 일은 엔진이 한다.
- 사라 · 말라, 오를지 내릴지는 말하지 않는다 — 매물을 찾아 견줄 뿐이다.
- 대화방 이름을 지어내지 않는다. 이미 있는 kakao-send.json 은 고치지 않는다 — 받는 방을 바꾸는 일은 사람이 직접 한다.

return: areas · deal · cond · count · run

MCP: aside — 이 단계에서 메인 에이전트가 쓴다

aside MCP는 repl 도구만 쓴다 — exec(브라우저 에이전트)는 쓰지 않는다. repl에서는 코드를 `{ … }`로 감싸고, `const t = await openTab(주소)`로 연 탭을 변수로 잡아 그 탭으로만 읽는다: `await t.waitForSelector(…)`로 기다린 뒤 `await t.evaluate(() => …)`로 화면 글자를 읽어 돌려주고, 다 읽으면 `await closeTab(t)`로 닫는다. 전역 `page`는 쓰지 않는다 — 다른 갈래가 동시에 돌면 그쪽 탭을 가리킬 수 있다. 호출 한 번은 120초까지다.

Libraries:

- 엔진 위치: 이 스킬 폴더(이 글이 불릴 때 맨 위에 적히는 Base directory)의 `house_count.py` · `kakao_send.ps1`. 그 **절대 경로**로, 사람이 Claude Code 를 연 폴더(작업 폴더)에서 부른다. `python` 이 없으면 `python3` 또는 `py`.
- house-count 엔진 = python <Base directory>/house_count.py — 화면에서 읽어 온 가격 글자를 숫자로 바꿔 같은 지역 · 같은 평형 평소 호가보다 몇 % 싼지 세고, 지난 런과 견주고, 알림 글과 보고서를 만든다(new · rank · diff · notify · report). 런 폴더는 ~/home-finder/runs/ 아래에 만든다. 쓰는 법은 파일 맨 위 설명을 먼저 읽는다.

### 3. 지난 조건 불러오기 (메인이 직접)

Role: 지난번에 확인받은 조건을 묻지 않고 불러온다

state: mode

Prompt:

#### 할 일
1. ~/home-finder/memory/watch.json 에서 지난번에 확인받은 areas · deal · cond · count 를 읽는다.
2. 런 폴더를 만든다 (house-count 엔진 · new).
3. 사람에게 묻지 않고 다음 단계로 넘긴다.

#### 멈출 때
- ~/home-finder/memory/watch.json 이 없으면 → 지어내지 않고 "먼저 한 번 직접 실행해 조건을 정해 달라"고 남기고 멈춘다.
- aside MCP 가 응답하지 않으면 → 그 상태를 ~/home-finder/memory/watch-log.md 에 한 줄 남기고 멈춘다.

#### 하지 않는 것
- 조건을 바꾸거나 보태지 않는다 — 저장된 그대로 쓴다.

return: areas · deal · cond · count · run

guardrail:

조건을 읽었거나 멈춘 이유를 남겼다

넘기기 전에 이 기준을 채웠는지 확인한다. 못 채웠으면 무엇이 모자란지 함께 알린다.

Libraries:

- house-count 엔진 = python <Base directory>/house_count.py — 화면에서 읽어 온 가격 글자를 숫자로 바꿔 같은 지역 · 같은 평형 평소 호가보다 몇 % 싼지 세고, 지난 런과 견주고, 알림 글과 보고서를 만든다(new · rank · diff · notify · report). 런 폴더는 ~/home-finder/runs/ 아래에 만든다. 쓰는 법은 파일 맨 위 설명을 먼저 읽는다.

### 4. 지역으로 보내기 (Fan-out)

Role: 지역 매물을 읽는 두 곳으로 동시에 보낸다

state: areas · deal · cond · run

### 7. 합쳐서 세기 (Fan-in)

Role: 지역 매물을 모아 엔진으로 세고 싼 매물의 단지를 뽑는다

Reducer:

1. 갈래마다 돌려준 파일 위치를 sources 에 모은다 — 못 읽은 갈래는 이유를 그대로 남긴다.
2. 엔진으로 센다 (house-count 엔진 · rank) — deal 과 cond 의 예산 · 평형을 넘긴다. 평으로 받은 평형(30평 이상 등)은 평 그대로 넘긴다 — 전용 ㎡ 로 바꾸는 일은 엔진이 한다.
3. 순위 표를 보여 준다 — 조건에 맞는 매물 · 평소보다 싼 매물.
4. 엔진이 낸 단지 후보(싸게 나온 매물의 단지 · 3곳까지)를 complexes 로 삼는다.
5. 매물 파일(read-naver · read-daangn)이 하나도 없으면 → 세지 않고 이유를 알리고 멈춘다.
6. 못 읽은 갈래를 대신 읽지 않는다. 숫자를 직접 세지 않는다.

return: sources · ranked · complexes

Libraries:

- house-count 엔진 = python <Base directory>/house_count.py — 화면에서 읽어 온 가격 글자를 숫자로 바꿔 같은 지역 · 같은 평형 평소 호가보다 몇 % 싼지 세고, 지난 런과 견주고, 알림 글과 보고서를 만든다(new · rank · diff · notify · report). 런 폴더는 ~/home-finder/runs/ 아래에 만든다. 쓰는 법은 파일 맨 위 설명을 먼저 읽는다.

### 8. 근거로 보내기 (Fan-out)

Role: 근거를 읽는 세 곳으로 동시에 보낸다 — 단지 후보가 없으면 기사만

state: areas · complexes · deal · cond · run

### 12. 근거 붙여 다시 세기 (Fan-in)

Role: 실거래 · 후기 · 기사를 모아 다시 세고 지난 런과 견준다

Reducer:

1. 세 갈래가 돌려준 파일 위치를 sources 에 더한다 — 못 읽은 갈래는 이유를 그대로 남긴다.
2. 엔진으로 다시 센다 (house-count 엔진 · rank · 같은 옵션) — 매물마다 실거래 중앙값과의 차이가 붙는다.
3. 지난 런과 견준다 (house-count 엔진 · diff) — 새로 보인 매물 · 가격이 바뀐 매물 · 안 보이게 된 매물. 지난 런이 없으면 changes 는 "처음"이다.
4. 달라진 것 표를 보여 준다.
5. 세 갈래가 다 못 읽었어도 멈추지 않는다 → 못 읽은 이유를 남기고 다음으로 넘긴다.
6. 못 읽은 갈래를 대신 읽지 않는다. 숫자를 직접 세거나 견주지 않는다.

return: sources · ranked · changes

Libraries:

- house-count 엔진 = python <Base directory>/house_count.py — 화면에서 읽어 온 가격 글자를 숫자로 바꿔 같은 지역 · 같은 평형 평소 호가보다 몇 % 싼지 세고, 지난 런과 견주고, 알림 글과 보고서를 만든다(new · rank · diff · notify · report). 런 폴더는 ~/home-finder/runs/ 아래에 만든다. 쓰는 법은 파일 맨 위 설명을 먼저 읽는다.

### 14. 전달하기 (메인이 직접)

Role: 보고서를 보여 주고 알림 글을 만든다 — 처음은 첫 보고서, 그다음은 괜찮은 매물이 새로 보이거나 값이 내린 날만

state: mode · run · cards · changes · sources

Prompt:

#### 할 일
1. 보고서를 만든다 (house-count 엔진 · report) — report.html 은 핵심 한 장, 긴 표 · 원문 · 메모는 report-full.html.
2. 알림 글을 만든다 (house-count 엔진 · notify) — 처음 실행이든 지켜보기 실행이든 늘 돌린다.
   - 견줄 지난 결과가 없으면 → 엔진이 "첫 보고서"(숫자 셋 · 자세히 본 매물 · 매물 화면 주소)를 만든다.
   - 지난 결과가 있으면 → 괜찮은 매물(조건에 맞음 · 조건이 없으면 평소보다 쌈)이 새로 보이거나 값이 내렸을 때만 만든다. 없으면 만들지 않는다.
3. 처음 실행이면 → report.html 을 열어 보여 주고 두 파일 위치를 알린다.
4. 지켜보기 실행이면 → 달라진 것만 알린다: 새로 보인 매물 · 가격이 내린 매물 · 안 보이게 된 매물 · 그대로인 건수. 달라진 것이 없으면 "달라진 것 없음" 한 줄만.
5. 지켜보기 실행이면 → ~/home-finder/memory/watch-log.md 에 날짜 · 달라진 것 · 알림 글을 만들었는지를 한 줄 더한다.
6. 못 읽은 갈래가 있으면 함께 알린다.
7. 처음 실행이면 → 카드를 다시 쓸지 묻는다 — "이대로 받기" · "카드 다시 쓰기". "카드 다시 쓰기"면 고칠 카드와 고칠 점을 받아 분석하기로 되돌린다(다시 오면 report · notify 를 다시 돌린다).

#### 멈출 때
- 보고서 만들기가 실패하면 → 고치지 말고 이유를 그대로 알린다.

#### 하지 않는 것
- 지켜보기 실행에서는 사람에게 묻지 않는다 — 보는 사람이 없다.
- 알림 글을 직접 쓰거나 고치지 않는다 — 엔진이 만든 그대로 둔다. 메시지를 직접 보내지 않는다.
- "안 보이게 된 매물"을 팔렸다고 말하지 않는다 — 목록 밖으로 밀렸을 수도 있다.
- 카드와 숫자를 직접 다시 쓰지 않는다. 못 읽은 숫자는 숨기지 않는다.
- 호가는 부르는 값이다 — 사라 · 말라는 하지 않는다.

return: report

guardrail:

보고서 위치를 알렸거나 못 만든 이유를 알렸다

넘기기 전에 이 기준을 채웠는지 확인한다. 못 채웠으면 무엇이 모자란지 함께 알린다.

Libraries:

- house-count 엔진 = python <Base directory>/house_count.py — 화면에서 읽어 온 가격 글자를 숫자로 바꿔 같은 지역 · 같은 평형 평소 호가보다 몇 % 싼지 세고, 지난 런과 견주고, 알림 글과 보고서를 만든다(new · rank · diff · notify · report). 런 폴더는 ~/home-finder/runs/ 아래에 만든다. 쓰는 법은 파일 맨 위 설명을 먼저 읽는다.

### 15. 카톡으로 알리기 (메인이 직접)

Role: 알림 글이 생기면 카톡 발송 도구로 정해 둔 대화방에 보낸다 — 처음은 첫 보고서, 그다음은 괜찮은 새 매물이 있는 날만

state: mode · run

Prompt:

#### 할 일
1. 런 폴더에 알림 글(message.txt)이 있으면 → 카톡 발송 도구에 맡긴다 (kakao-send 도구 · 10시 이후 · 키보드가 쉬고 있을 때). 처음 실행이든 지켜보기 실행이든 같다.
2. 결과는 도구가 message.txt.sendlog 에 남긴다.
3. ~/home-finder/memory/watch-log.md 에 날짜와 "카톡 알림을 맡겼다"(처음이면 "첫 보고서를 맡겼다") 또는 맡기지 않은 이유를 한 줄 더한다.

#### 멈출 때
- 알림 글이 없으면 → 아무것도 하지 않는다(지켜보기에서 괜찮은 새 매물 · 값 내린 매물이 없는 날).
- kakao-send.json 이 없으면 → 보내지 않고 그 사실을 남긴다.

#### 하지 않는 것
- 카톡 창을 직접 조작하지 않는다 — 보내는 일은 도구가 한다.
- 알림 글을 고치지 않는다. 받는 방을 바꾸거나 더하지 않는다 — 받는 방은 kakao-send.json 에 사람이 적어 둔 한 곳뿐이다.
- 도구가 못 보냈다고 해서 다시 시도하지 않는다.

return: sent

guardrail:

도구에 맡겼거나 맡기지 않은 이유를 남겼다

넘기기 전에 이 기준을 채웠는지 확인한다. 못 채웠으면 무엇이 모자란지 함께 알린다.

Libraries:

- kakao-send 도구 = powershell -NoProfile -ExecutionPolicy Bypass -File <Base directory>/kakao_send.ps1 -File [런 폴더]/message.txt -NotBefore 10:00 -Detach — 알림 글 파일을 ~/home-finder/kakao-send.json 에 적힌 카톡 대화방 한 곳에 보낸다. 그 파일이 없으면 보내지 않는다(NO_CONFIG).

### 16. 지켜보는 조건 (Memory)

Role: 지난번에 확인받은 조건을 다음 실행에 넘긴다

Where: ~/home-finder/memory/watch.json

### 17. 문제점 · 피드백 (Memory)

Where: ~/home-finder/memory/feedback.md

## Edges(Conditional edge·Loop 포함)

- 1. 길 고르기 → 2. 질문하기 (Conditional edge: 사람이 직접 불렀다)
- 1. 길 고르기 → 3. 지난 조건 불러오기 (Conditional edge: 지켜보기 실행이다)
- 2. 질문하기 → 4. 지역으로 보내기
- 2. 질문하기 → 16. 지켜보는 조건 (Memory 쓰기)
- 3. 지난 조건 불러오기 → 4. 지역으로 보내기
- 4. 지역으로 보내기 → 5. 네이버 부동산 읽기
- 4. 지역으로 보내기 → 6. 당근부동산 읽기
- 5. 네이버 부동산 읽기 → 7. 합쳐서 세기
- 6. 당근부동산 읽기 → 7. 합쳐서 세기
- 7. 합쳐서 세기 → 8. 근거로 보내기
- 8. 근거로 보내기 → 9. 호갱노노 읽기
- 8. 근거로 보내기 → 10. 집품 읽기
- 8. 근거로 보내기 → 11. 집값 기사 읽기
- 9. 호갱노노 읽기 → 12. 근거 붙여 다시 세기
- 10. 집품 읽기 → 12. 근거 붙여 다시 세기
- 11. 집값 기사 읽기 → 12. 근거 붙여 다시 세기
- 12. 근거 붙여 다시 세기 → 13. 분석하기
- 13. 분석하기 → 14. 전달하기
- 14. 전달하기 ⇢ 13. 분석하기 (Loop: 사람이 카드를 다시 써 달라고 한다 · Stop when: 사람이 보고서를 받아들였다 · Max iterations: 2)
- 14. 전달하기 → 15. 카톡으로 알리기
- 14. 전달하기 → 17. 문제점 · 피드백 (Memory 쓰기)
- 16. 지켜보는 조건 → 3. 지난 조건 불러오기 (Memory 읽기)
- 17. 문제점 · 피드백 → 13. 분석하기 (Memory 읽기)

## 규칙

- 서브에이전트를 부를 때 할 일을 다시 쓰지 않는다. 할 일은 그 서브에이전트 파일에 있다. state 값만 넘기고, 앞 단계의 판단이나 귀띔을 덧붙이지 않는다.
- 단계를 건너뛰거나 메인 에이전트가 대신하지 않는다. 막히면 막힌 곳을 그대로 보고한다.
- 다음 단계는 앞 단계의 결과가 도착한 뒤에 시작한다. 서브에이전트는 `run_in_background: false`로 불러 끝날 때까지 기다린다(이 스킬의 허용 규칙이 이 차례에만 통한다). 그래도 뒤에서 돌면 끝났다는 알림이 온 뒤에 다음 단계를 시작한다(Fan-out이면 한 메시지에 여러 개를 함께 부른다).
- 사람에게 묻기, 다른 스킬 부르기, 다음 단계 시작은 메인 에이전트만 한다. 서브에이전트는 결과를 돌려줄 뿐이다.
- Conditional edge의 Label은 조건이다. 조건에 맞는 선 하나만 따라간다.
- Interview는 메인 에이전트가 사용자에게 직접 묻는다. 답을 추측하지 않고, 답을 return 형식으로 정리해 넘긴다.
- Router는 메인 에이전트가 Condition을 보고 나가는 선 중 하나만 고른다.
- Fan-out은 나가는 선의 단계들을 서브에이전트로 동시에 실행한다.
- Fan-in은 들어오는 선의 단계가 모두 끝난 뒤 Reducer대로 합친다.
- Memory에서 나가는 선은 그 단계를 시작하기 전에 파일을 읽으라는 뜻이고, 들어오는 선은 끝나면 문제점과 피드백을 파일 끝에 덧붙이라는 뜻이다. 있던 내용은 지우지 않는다. 실행 순서에는 들지 않는다.
- Loop(⇢)는 앞 단계로 되돌아간다. 선에 적힌 Stop when 조건이 맞으면 더 돌지 않는다. Max iterations(적지 않았으면 3번)를 다 돌았는데도 안 되면 멈추고 사람에게 묻는다.
- 각 단계는 서브에이전트 파일의 return 형식대로 결과를 정리해 다음 단계에 넘긴다(정하지 않은 단계는 짧게 정리해 넘긴다).
- 각 단계는 넘기기 전에 서브에이전트 파일의 guardrail 조건을 채웠는지 확인한다. 못 채웠으면 무엇이 모자란지 함께 넘긴다.
- Libraries의 명령은 적힌 경로 그대로 한 줄로 친다. `cd` · 파이프 · `python -c` · 변수(`$R`) · 환경변수(`X=1` · `$env:X`) · `; echo $?` · 인터프리터 옵션(`python -X utf8`)을 붙이면 허용 창이 뜨고, 사람 없이 돌 때는 거절된다. 경로는 빗금(`/`)으로, 값은 빈칸 없이 따옴표 없이 넣는다.
- aside MCP는 repl 도구만 쓴다 — exec(브라우저 에이전트)는 쓰지 않는다. repl에서는 코드를 `{ … }`로 감싸고, `const t = await openTab(주소)`로 연 탭을 변수로 잡아 그 탭으로만 읽는다: `await t.waitForSelector(…)`로 기다린 뒤 `await t.evaluate(() => …)`로 화면 글자를 읽어 돌려주고, 다 읽으면 `await closeTab(t)`로 닫는다. 전역 `page`는 쓰지 않는다 — 다른 갈래가 동시에 돌면 그쪽 탭을 가리킬 수 있다. 호출 한 번은 120초까지다.

## Tools(그래프 전체)

- Skills: 없음
- MCP: aside
- Libraries: house-count 엔진 = python <Base directory>/house_count.py — 화면에서 읽어 온 가격 글자를 숫자로 바꿔 같은 지역 · 같은 평형 평소 호가보다 몇 % 싼지 세고, 지난 런과 견주고, 알림 글과 보고서를 만든다(new · rank · diff · notify · report). 런 폴더는 ~/home-finder/runs/ 아래에 만든다. 쓰는 법은 파일 맨 위 설명을 먼저 읽는다., kakao-send 도구 = powershell -NoProfile -ExecutionPolicy Bypass -File <Base directory>/kakao_send.ps1 -File [런 폴더]/message.txt -NotBefore 10:00 -Detach — 알림 글 파일을 ~/home-finder/kakao-send.json 에 적힌 카톡 대화방 한 곳에 보낸다. 그 파일이 없으면 보내지 않는다(NO_CONFIG).
- 웹 검색: WebSearch, WebFetch — 집값 기사 읽기
