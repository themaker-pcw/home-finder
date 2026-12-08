#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
house_count.py — 집 매물 가격을 세는 작은 엔진 (파이썬 표준 라이브러리만)

브라우저 화면에서 읽어 온 글자(read-*.txt)를 숫자로 바꾸고, 같은 지역 · 같은 평형 평소 호가보다
몇 % 싼지 세고, 지난 런과 견주고, 알림 글과 보고서를 만든다. 부동산 사이트에는 접속하지 않는다.

────────────────────────────────────────────────────────────────────────
결과 폴더 (엔진 파일이 어디에 있든 — 플러그인으로 설치해도 — 같은 곳)
  ~/home-finder/runs/날짜-시각/   런 폴더 (new 가 만든다)
  ~/home-finder/memory/           기억(조건 · 피드백 · 기록) — new 가 폴더만 만들어 둔다

명령 다섯 개
  python house_count.py new
      → ~/home-finder/runs/날짜-시각/ 을 만들고 그 위치를 한 줄로 낸다(빗금 / 로 적은 절대 경로)
  python house_count.py rank 런폴더 [옵션]
      → 런 폴더의 read-*.txt 를 모두 읽어 ranked.json 을 쓰고, 평소보다 싼 것부터 표로 보여 준다
      옵션: --deal 매매|전세|월세   (다른 거래 방식 줄은 세지 않고 "뺀 것"에 남긴다)
            --budget 26억          (이 값 이하면 조건에 맞음 · 띄어 쓰지 않는다: 5억5천 · 8500)
            --area 84              (전용 ㎡ 하나)
            --area-min 59 --area-max 84      (전용 ㎡ 범위)
            --pyeong-min 30 --pyeong-max 34  (평 조건 → 전용 ㎡ 로 어림: N평 이상 = 전용 N×2.3 이상(버림)
                                              · N평 이하 = 전용 N×2.7 이하(올림))
            --cut 5                (평소보다 몇 % 싸면 "싼 매물"로 볼지, 기본 5)
  python house_count.py diff 런폴더 [--prev 지난런폴더]
      → 이 런의 ranked.json 을 지난 런의 ranked.json 과 견주어 changes.json 을 쓰고 달라진 것만 표로 보여 준다
        지난 런 = ~/home-finder/runs 안에서 이 런보다 앞선 런 중 ranked.json 이 있고
                  지역 · --deal · --budget · 평형(전용 범위)이 같은 가장 최근 런. 없으면 처음이라고 적는다
  python house_count.py notify 런폴더
      → message.txt(알림 글)를 쓰고 위치를 낸다. 처음이면 "첫 보고서"를 늘 쓰고, 그다음부터는
        괜찮은 매물(조건을 줬으면 "조건에 맞음", 없으면 "싼 매물") 가운데 새로 보인 집 · 값이 내린 집이
        있을 때만 쓴다. 없으면 쓰지 않고(전에 쓴 message.txt 는 지운다) "보낼 것 없음"을 낸다
  python house_count.py report 런폴더
      → ranked.json · cards.json · changes.json · note-*.md 를 읽어 report.html · report-full.html 을 만들고 위치를 낸다

부르는 법 (에이전트)
  명령을 한 줄로, 위 꼴 그대로 친다. 변수 · 환경변수 · 따옴표 · python 옵션(-X utf8) · "; echo $?" 를
  붙이지 않는다(붙이면 허락 검사에 걸려 사람 없는 실행이 멈춘다). 런폴더 자리에는 new 가 낸 줄을 그대로 넣는다.
  예) python house_count.py rank C:/Users/me/home-finder/runs/20261207-094500 --deal 매매 --budget 26억 --area 84

────────────────────────────────────────────────────────────────────────
read-*.txt 의 꼴 (파일 하나 = 읽은 곳 하나 · COMPLEX 부터 단지마다 되풀이 · UTF-8)
  SOURCE: 읽은 곳 이름
  COMPLEX: 단지 이름(모르면 안 보임) | 지역 | 단지 화면 주소(없으면 -)
  LISTINGS:
  1 | 매물 주소(없으면 -) | 거래 방식 | 가격 글자 | 면적 글자 | 동 · 층 글자 | 향 | 설명 한 줄
  DEALS:
  1 | 계약 날짜 | 거래 방식 | 가격 글자 | 면적 글자 | 층 글자 | 표시(거래취소 · 직거래 · 없으면 -)

글자 → 숫자
  가격 → 만원: "25억 9,000"→259000 · "18억"→180000 · "29.2억"→292000 · "2억 8,000만원"→28000
              · "8,500만원"→8500 · "3억 5천"→35000. 월세 "9억/180" · "500 / 37만원" 은 보증금/월세로 나누고
              견줄 때는 보증금 + 월세 × 200 (어림값 · approx=true). "안 보임"은 숫자 없음(null)으로 두고 버리지 않는다
  면적 → 전용 ㎡(정수, 소수 버림): "전용 59"가 있으면 그 값이 먼저 · "110D/84m²"→84(빗금 뒤)
              · "공급 33평 (84m²)"→84(괄호 안) · "84㎡"→84 · "공급"만 있으면 면적 모름(null)

세는 규칙 (요약)
  같은 매물 합치기: 지역 · 단지 · 거래 방식 · 전용 · 가격 · 동층이 같으면 한 건(seen = 나온 횟수).
                    단지 "안 보임" · 동층 모름은 합치지 않는다
  묶음 = 지역 · 거래 방식 · 전용. 평소 = 묶음에서 자기 자신을 뺀 나머지 호가의 중앙값("지역 기준").
         묶음 안 같은 단지 매물이 5건 이상이면 그 단지끼리 다시 잼("단지 기준").
         가격을 아는 매물이 5건보다 적은 묶음은 "평소를 못 잼"
  몇 % 싼가 = (평소 − 가격) ÷ 평소 × 100 → --cut 이상이면 cheap=true
  실거래: 지역 · 단지 · 거래 방식 · 전용 · 계약 날짜 · 가격 · 층이 같으면 한 건("26.11.13"="2026.11.13").
          거래취소 · 직거래 · 면적 모름은 견주지 않고 excluded_deals 에 남긴다

────────────────────────────────────────────────────────────────────────
ranked.json (rank 가 쓴다)
  run · created(ISO 시각) · options{deal, budget_text, budget, area, area_min, area_max, pyeong_min, pyeong_max, cut}
  area_min · area_max (실제로 센 전용 범위, 없으면 null) · area_label · area_notes[평 어림 설명]
  has_conditions · regions[] · sources[{file, source, listings, deals}]
  summary{lines, listings, match, cheap, excluded, deals_used, deals_excluded}
  listings[] (싼 순) — rank, region, complex, complex_url, url, deal, price_text, price, deposit, monthly, approx,
       area_text, area, dongfloor, direction, desc, seen, sources[], raw[{source, file, line, text}],
       group_size, baseline, basis("지역 기준"|"단지 기준"|null), pct, cheap, status("평소를 못 잼"|"면적 모름"|"숫자 없음"|""),
       deal_median, deal_count, deal_pct, match(true|false, 조건이 없으면 null)
  deals[] — region, complex, deal, date, date_text, price_text, price, deposit, monthly, approx, area_text, area,
       floor, mark, seen, sources[], raw[]
  deal_stats[{region, complex, deal, area, median, count}] · excluded[](뺀 매물 줄 + reason)
  excluded_deals[](뺀 실거래 + reason) · candidates[단지 이름, 3곳까지]

changes.json (diff 가 쓴다)
  run · prev(지난 런 경로|null) · first(true|false) · note
  new[] · gone[] · down[] · up[] — 집마다 kind, region, complex, deal, area, dongfloor, price, price_label,
       before, before_label, change_pct, match, cheap, pct, baseline, basis
  same(그대로 건수) · uncertain[{region, deal, area, price, price_label, before, after, note:"확실하지 않음"}]

cards.json (분석 단계가 쓴다 · 엔진은 읽기만) — 목록
  [{url, complex, title, price, why, deals, living, news, check[], evidence[], short{why, check[]}}]
  price 예: "2억 2,000 — 평소 2억 4,500보다 10.2% 낮음 · 실거래 2억 1,900보다 0.5% 높음"
           (— 앞이 큰 숫자, "N% 낮음/높음"이 칩). short 가 없으면 why 첫 문장 · check 를 쓴다

보고서: report.html(핵심 한 장) · report-full.html(전체 자료). 메모: 런 폴더의 note-*.md(글 그대로 싣는다)
파일 입출력은 모두 UTF-8.
"""

import argparse
import html
import json
import math
import re
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime
from fractions import Fraction
from pathlib import Path

BASE = Path.home() / "home-finder"
RUNS = BASE / "runs"
MEMORY = BASE / "memory"
UNKNOWN = {"", "-", "안 보임", "안보임", "모름", "없음"}
APPROX_NOTE = "월세는 보증금 + 월세 × 200 으로 바꾼 어림값으로 견준다"
COLORS = ["#2563eb", "#16a34a", "#d97706", "#db2777", "#7c3aed", "#0891b2"]


# ───────────────────────── 공통 ─────────────────────────
def _ensure_utf8_stdout():
    for stream in (sys.stdout, sys.stderr):
        try:
            enc = (getattr(stream, "encoding", "") or "").lower().replace("-", "")
            if enc != "utf8":
                stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


def die(msg):
    print(msg, file=sys.stderr)
    sys.exit(1)


def fwd(p):
    return str(Path(p).resolve()).replace("\\", "/")


def is_unknown(s):
    return (s or "").strip() in UNKNOWN


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def run_dir(text):
    p = Path(text).expanduser()
    if not p.is_dir():
        die(f"런 폴더가 없다: {text}")
    return p.resolve()


# ───────────────────────── 글자 → 숫자 ─────────────────────────
_MONEY = re.compile(r"^(?:(\d+(?:\.\d+)?)억)?(?:(\d+(?:\.\d+)?)(천만|천|백만|만)?)?$")
_NUM = r"(\d+(?:\.\d+)?)"


def parse_money(text):
    """가격 글자 → 만원(int). 못 읽으면 None."""
    if text is None:
        return None
    s = str(text).strip()
    if is_unknown(s):
        return None
    s = re.sub(r"^(매매|전세|월세|반전세)\s*", "", s)
    s = s.replace(",", "").replace("원", "").replace(" ", "")
    if not s:
        return None
    m = _MONEY.match(s)
    if not m or (m.group(1) is None and m.group(2) is None):
        return None
    total = 0.0
    if m.group(1):
        total += float(m.group(1)) * 10000
    if m.group(2):
        mult = {"천만": 1000, "천": 1000, "백만": 100, "만": 1}[m.group(3) or "만"]
        total += float(m.group(2)) * mult
    return int(round(total))


def parse_price(text):
    s = (text or "").strip()
    out = {"price": None, "deposit": None, "monthly": None, "approx": False}
    if is_unknown(s):
        return out
    if "/" in s:
        left, right = s.split("/", 1)
        dep, mon = parse_money(left), parse_money(right)
        out["deposit"], out["monthly"] = dep, mon
        if dep is not None and mon is not None:
            out["price"] = dep + mon * 200
            out["approx"] = True
        return out
    out["price"] = parse_money(s)
    return out


def parse_area(text):
    """면적 글자 → 전용 ㎡(int). 모르면 None."""
    s = (text or "").strip()
    if is_unknown(s):
        return None
    m = re.search(r"전용\s*" + _NUM, s)
    if m:
        return int(float(m.group(1)))
    if "/" in s:
        m = re.search(_NUM, s.rsplit("/", 1)[1])
        if m:
            return int(float(m.group(1)))
    m = re.search(r"\(\s*" + _NUM + r"\s*(?:m²|㎡|m2|제곱미터)?\s*\)", s)
    if m:
        return int(float(m.group(1)))
    if "공급" in s:
        return None
    m = re.fullmatch(_NUM + r"\s*(?:m²|㎡|m2)?", s)
    if m:
        return int(float(m.group(1)))
    return None


def norm_deal(s):
    s = (s or "").strip()
    for key in ("반전세", "월세"):
        if key in s:
            return "월세"
    for key in ("전세", "매매"):
        if key in s:
            return key
    return s


def norm_date(s):
    nums = re.findall(r"\d+", s or "")
    if len(nums) >= 3:
        y = int(nums[0])
        y = y + 2000 if y < 100 else y
        return f"{y:04d}-{int(nums[1]):02d}-{int(nums[2]):02d}"
    return (s or "").strip()


def norm_df(s):
    return "" if is_unknown(s) else re.sub(r"\s+", "", s)


def fmt_money(v):
    if v is None:
        return "숫자 없음"
    v = int(round(v))
    eok, rest = divmod(v, 10000)
    if eok and rest:
        return f"{eok}억 {rest:,}"
    if eok:
        return f"{eok}억"
    return f"{rest:,}만"


def price_label(m):
    if m.get("monthly") is not None and m.get("deposit") is not None:
        return f"{fmt_money(m['deposit'])}/{m['monthly']:,}만 (어림 {fmt_money(m['price'])})"
    if m.get("price") is None:
        t = (m.get("price_text") or "").strip()
        return f"숫자 없음({t})" if t else "숫자 없음"
    return fmt_money(m["price"])


def pct_phrase(p):
    if p is None:
        return ""
    if p > 0:
        return f"평소보다 {p}% 쌈"
    if p < 0:
        return f"평소보다 {abs(p)}% 비쌈"
    return "평소와 같음"


def fmt_num(x):
    return str(int(x)) if float(x).is_integer() else str(x)


def area_range(a):
    mins, maxs, notes = [], [], []
    if a.area is not None:
        mins.append(a.area)
        maxs.append(a.area)
    if a.area_min is not None:
        mins.append(a.area_min)
    if a.area_max is not None:
        maxs.append(a.area_max)
    if a.pyeong_min is not None:
        v = math.floor(Fraction(str(a.pyeong_min)) * Fraction(23, 10))
        mins.append(v)
        notes.append(f"{fmt_num(a.pyeong_min)}평 이상 → 전용 {v}㎡ 이상(평 × 2.3, 버림)")
    if a.pyeong_max is not None:
        v = math.ceil(Fraction(str(a.pyeong_max)) * Fraction(27, 10))
        maxs.append(v)
        notes.append(f"{fmt_num(a.pyeong_max)}평 이하 → 전용 {v}㎡ 이하(평 × 2.7, 올림)")
    return (max(mins) if mins else None), (min(maxs) if maxs else None), notes


def area_label(amin, amax):
    if amin is None and amax is None:
        return "전용 전체"
    if amin is not None and amax is not None:
        return f"전용 {amin}㎡" if amin == amax else f"전용 {amin}~{amax}㎡"
    if amin is not None:
        return f"전용 {amin}㎡ 이상"
    return f"전용 {amax}㎡ 이하"


# ───────────────────────── read-*.txt 읽기 ─────────────────────────
def parse_read_file(path):
    text = path.read_text(encoding="utf-8-sig")
    src = path.stem
    cx = {"name": "안 보임", "region": "", "url": ""}
    section = None
    listings, deals, skipped = [], [], []
    for ln, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        up = line.upper()
        if up.startswith("SOURCE:"):
            src = line.split(":", 1)[1].strip() or src
            continue
        if up.startswith("COMPLEX:"):
            parts = [p.strip() for p in line.split(":", 1)[1].split("|")]
            while len(parts) < 3:
                parts.append("")
            cx = {"name": parts[0] or "안 보임", "region": parts[1],
                  "url": "" if is_unknown(parts[2]) else parts[2]}
            section = None
            continue
        if up.startswith("LISTINGS:"):
            section = "L"
            continue
        if up.startswith("DEALS:"):
            section = "D"
            continue
        if not re.match(r"^\d+\s*\|", line) or section is None:
            skipped.append(line)
            continue
        if section == "L":
            p = [x.strip() for x in line.split("|", 7)]
            while len(p) < 8:
                p.append("")
            rec = {"source": src, "file": path.name, "line": ln, "raw": line,
                   "region": cx["region"], "complex": cx["name"], "complex_url": cx["url"],
                   "url": "" if is_unknown(p[1]) else p[1], "deal": norm_deal(p[2]),
                   "price_text": p[3], "area_text": p[4], "area": parse_area(p[4]),
                   "dongfloor": "" if is_unknown(p[5]) else p[5],
                   "direction": "" if is_unknown(p[6]) else p[6], "desc": p[7]}
            rec.update(parse_price(p[3]))
            listings.append(rec)
        else:
            p = [x.strip() for x in line.split("|", 6)]
            while len(p) < 7:
                p.append("")
            rec = {"source": src, "file": path.name, "line": ln, "raw": line,
                   "region": cx["region"], "complex": cx["name"],
                   "date_text": p[1], "date": norm_date(p[1]), "deal": norm_deal(p[2]),
                   "price_text": p[3], "area_text": p[4], "area": parse_area(p[4]),
                   "floor": "" if is_unknown(p[5]) else p[5],
                   "mark": "" if is_unknown(p[6]) else p[6]}
            rec.update(parse_price(p[3]))
            deals.append(rec)
    return {"file": path.name, "source": src, "listings": listings, "deals": deals, "skipped": skipped}


def _start_merged(r):
    m = {k: v for k, v in r.items() if k not in ("source", "file", "line", "raw")}
    m["seen"] = 1
    m["sources"] = [r["source"]]
    m["raw"] = [{"source": r["source"], "file": r["file"], "line": r["line"], "text": r["raw"]}]
    return m


def _add_seen(m, r):
    m["seen"] += 1
    if r["source"] not in m["sources"]:
        m["sources"].append(r["source"])
    m["raw"].append({"source": r["source"], "file": r["file"], "line": r["line"], "text": r["raw"]})
    if not m.get("url") and r.get("url"):
        m["url"] = r["url"]


def mergeable(m):
    return not is_unknown(m["complex"]) and bool(norm_df(m["dongfloor"]))


def merge_listings(rows):
    out, index = [], {}
    for r in rows:
        if mergeable(r):
            key = (r["region"], r["complex"], r["deal"], r["area"], r["price"], norm_df(r["dongfloor"]))
            if key in index:
                _add_seen(out[index[key]], r)
                continue
            index[key] = len(out)
        out.append(_start_merged(r))
    return out


def merge_deals(rows):
    out, index = [], {}
    for r in rows:
        key = (r["region"], r["complex"], r["deal"], r["area"], r["date"], r["price"], norm_df(r["floor"]))
        if key in index:
            _add_seen(out[index[key]], r)
            continue
        index[key] = len(out)
        out.append(_start_merged(r))
    return out


def sort_key(m):
    return (m.get("pct") is None, -(m.get("pct") or 0), m.get("price") if m.get("price") is not None else float("inf"))


# ───────────────────────── new ─────────────────────────
def cmd_new(a):
    RUNS.mkdir(parents=True, exist_ok=True)
    MEMORY.mkdir(parents=True, exist_ok=True)
    name = datetime.now().strftime("%Y%m%d-%H%M%S")
    p = RUNS / name
    n = 2
    while p.exists():
        p = RUNS / f"{name}-{n}"
        n += 1
    p.mkdir(parents=True)
    print(fwd(p))


# ───────────────────────── rank ─────────────────────────
def cmd_rank(a):
    run = run_dir(a.run)
    files = sorted(run.glob("read-*.txt"))
    if not files:
        die(f"read-*.txt 가 없다: {fwd(run)}")
    budget = None
    if a.budget:
        budget = parse_money(a.budget)
        if budget is None:
            die(f"--budget 를 읽지 못했다: {a.budget} (띄어 쓰지 않는다: 26억 · 5억5천 · 8500)")
    amin, amax, notes = area_range(a)
    deal_opt = norm_deal(a.deal) if a.deal else None

    parsed = [parse_read_file(f) for f in files]
    rows, drows, excluded, excluded_deals = [], [], [], []
    regions = set()
    n_lines = 0
    for p in parsed:
        for r in p["listings"]:
            n_lines += 1
            if r["region"]:
                regions.add(r["region"])
            if deal_opt and r["deal"] != deal_opt:
                e = _start_merged(r)
                e["reason"] = f"거래 방식이 {deal_opt} 이 아님"
                excluded.append(e)
                continue
            rows.append(r)
        for d in p["deals"]:
            if d["region"]:
                regions.add(d["region"])
            if deal_opt and d["deal"] != deal_opt:
                e = _start_merged(d)
                e["reason"] = f"거래 방식이 {deal_opt} 이 아님"
                excluded_deals.append(e)
                continue
            drows.append(d)

    merged = merge_listings(rows)

    # 평소(묶음 중앙값)
    groups = defaultdict(list)
    for m in merged:
        m.update(baseline=None, basis=None, pct=None, cheap=False, group_size=None, status="",
                 deal_median=None, deal_count=0, deal_pct=None, match=None)
        if m["area"] is None:
            m["status"] = "면적 모름"
            continue
        groups[(m["region"], m["deal"], m["area"])].append(m)
    for items in groups.values():
        priced = [x for x in items if x["price"] is not None]
        for x in items:
            x["group_size"] = len(priced)
        if len(priced) < 5:
            for x in items:
                x["status"] = "평소를 못 잼"
            continue
        by_cx = defaultdict(list)
        for x in priced:
            if not is_unknown(x["complex"]):
                by_cx[x["complex"]].append(x)
        for x in items:
            pool, basis = priced, "지역 기준"
            if not is_unknown(x["complex"]) and len(by_cx.get(x["complex"], [])) >= 5:
                pool, basis = by_cx[x["complex"]], "단지 기준"
            others = [y["price"] for y in pool if y is not x]
            if not others:
                continue
            base = statistics.median(others)
            x["baseline"] = int(round(base))
            x["basis"] = basis
            if x["price"] is None:
                x["status"] = "숫자 없음"
            else:
                x["pct"] = round((base - x["price"]) / base * 100, 1)
                x["cheap"] = x["pct"] >= a.cut
        for x in items:
            if x["price"] is None and not x["status"]:
                x["status"] = "숫자 없음"

    # 실거래
    used = []
    for d in merge_deals(drows):
        mark = d.get("mark") or ""
        if "취소" in mark:
            d["reason"] = "거래취소"
        elif "직거래" in mark:
            d["reason"] = "직거래"
        elif d["area"] is None:
            d["reason"] = "면적 모름"
        elif d["price"] is None:
            d["reason"] = "가격 숫자 없음"
        else:
            used.append(d)
            continue
        excluded_deals.append(d)
    stat_src = defaultdict(list)
    for d in used:
        stat_src[(d["region"], d["complex"], d["deal"], d["area"])].append(d["price"])
    deal_stats = []
    stat_map = {}
    for k, prices in stat_src.items():
        med = int(round(statistics.median(prices)))
        stat_map[k] = (med, len(prices))
        deal_stats.append({"region": k[0], "complex": k[1], "deal": k[2], "area": k[3],
                           "median": med, "count": len(prices)})
    for m in merged:
        if is_unknown(m["complex"]):
            continue
        k = (m["region"], m["complex"], m["deal"], m["area"])
        if k in stat_map:
            med, cnt = stat_map[k]
            m["deal_median"], m["deal_count"] = med, cnt
            if m["price"] is not None:
                m["deal_pct"] = round((med - m["price"]) / med * 100, 1)

    # 조건
    has_cond = budget is not None or amin is not None or amax is not None
    for m in merged:
        if not has_cond:
            continue
        ok = True
        if budget is not None:
            ok = ok and m["price"] is not None and m["price"] <= budget
        if amin is not None:
            ok = ok and m["area"] is not None and m["area"] >= amin
        if amax is not None:
            ok = ok and m["area"] is not None and m["area"] <= amax
        m["match"] = ok

    merged.sort(key=sort_key)
    for i, m in enumerate(merged, 1):
        m["rank"] = i

    candidates = []
    for m in merged:
        if has_cond and not m["match"]:
            continue
        if is_unknown(m["complex"]) or m["complex"] in candidates:
            continue
        candidates.append(m["complex"])
        if len(candidates) == 3:
            break

    ranked = {
        "run": fwd(run),
        "created": datetime.now().isoformat(timespec="seconds"),
        "options": {"deal": deal_opt, "budget_text": a.budget, "budget": budget, "area": a.area,
                    "area_min": a.area_min, "area_max": a.area_max,
                    "pyeong_min": a.pyeong_min, "pyeong_max": a.pyeong_max, "cut": a.cut},
        "area_min": amin, "area_max": amax, "area_label": area_label(amin, amax), "area_notes": notes,
        "has_conditions": has_cond,
        "regions": sorted(regions),
        "sources": [{"file": p["file"], "source": p["source"], "listings": len(p["listings"]),
                     "deals": len(p["deals"])} for p in parsed],
        "summary": {"lines": n_lines, "listings": len(merged),
                    "match": sum(1 for m in merged if m["match"]),
                    "cheap": sum(1 for m in merged if m["cheap"]),
                    "excluded": len(excluded), "deals_used": len(used),
                    "deals_excluded": len(excluded_deals)},
        "listings": merged,
        "deals": used,
        "deal_stats": deal_stats,
        "excluded": excluded,
        "excluded_deals": excluded_deals,
        "candidates": candidates,
    }
    save_json(run / "ranked.json", ranked)

    print(cond_line(ranked))
    s = ranked["summary"]
    print(f"읽은 줄 {s['lines']} · 합친 뒤 매물 {s['listings']} · 조건에 맞음 {s['match']} · "
          f"싼 매물 {s['cheap']} · 뺀 줄 {s['excluded']} · 실거래 {s['deals_used']}건(뺀 실거래 {s['deals_excluded']})")
    print()
    print_table(RANK_HEAD, [rank_row(m) for m in merged])
    if any(m.get("approx") for m in merged):
        print(f"※ {APPROX_NOTE}")
    print()
    print("단지 후보: " + (" · ".join(candidates) if candidates else "없음"))
    print(f"ranked.json → {fwd(run / 'ranked.json')}")


def cond_line(r):
    o = r["options"]
    parts = [" · ".join(r["regions"]) or "지역 모름", o["deal"] or "거래 방식 전체"]
    if o["budget"] is not None:
        parts.append(f"예산 {fmt_money(o['budget'])} 이하")
    al = r["area_label"]
    if r["area_notes"]:
        al += " (어림: " + " / ".join(r["area_notes"]) + ")"
    parts.append(al)
    parts.append(f"싼 매물 = 평소보다 {fmt_num(o['cut'])}% 이상 쌈")
    return "조건: " + " · ".join(parts)


RANK_HEAD = ["순위", "단지", "동·층", "전용", "가격", "평소(기준)", "평소보다", "실거래 중앙(건)",
             "실거래보다", "조건", "싼 매물", "나온 횟수", "비고"]


def rank_row(m):
    base = f"{fmt_money(m['baseline'])}({m['basis']})" if m.get("baseline") is not None else "-"
    deal = f"{fmt_money(m['deal_median'])}({m['deal_count']})" if m.get("deal_median") is not None else "-"
    dpct = "-"
    if m.get("deal_pct") is not None:
        p = m["deal_pct"]
        dpct = f"{p}% 쌈" if p > 0 else (f"{abs(p)}% 비쌈" if p < 0 else "같음")
    match = "-" if m.get("match") is None else ("맞음" if m["match"] else "아님")
    return [m.get("rank", ""), m["complex"], m["dongfloor"] or "모름",
            f"{m['area']}㎡" if m["area"] is not None else "면적 모름",
            price_label(m), base, pct_phrase(m.get("pct")) or "-", deal, dpct, match,
            "싼 매물" if m.get("cheap") else "-", m.get("seen", 1), m.get("status") or ""]


def print_table(head, rows):
    print(" | ".join(head))
    print(" | ".join("---" for _ in head))
    for r in rows:
        print(" | ".join(str(c) for c in r))


# ───────────────────────── diff ─────────────────────────
def run_sig(r):
    return {"regions": r.get("regions"), "deal": r["options"].get("deal"),
            "budget": r["options"].get("budget"), "area_min": r.get("area_min"), "area_max": r.get("area_max")}


def find_prev(run, cur):
    if not RUNS.is_dir():
        return None
    sig = run_sig(cur)
    best = None
    for d in sorted(RUNS.iterdir()):
        if not d.is_dir() or d.name >= run.name or d.resolve() == run:
            continue
        f = d / "ranked.json"
        if not f.exists():
            continue
        try:
            r = load_json(f)
        except Exception:
            continue
        if run_sig(r) == sig:
            best = d
    return best


def house_key(m):
    return (m["region"], m["complex"], m["deal"], m["area"], norm_df(m["dongfloor"]))


def lowest(items):
    priced = [x for x in items if x.get("price") is not None]
    return min(priced, key=lambda x: x["price"]) if priced else items[0]


def change_entry(kind, m, before=None):
    e = {"kind": kind, "region": m["region"], "complex": m["complex"], "deal": m["deal"], "area": m["area"],
         "dongfloor": m["dongfloor"], "price": m.get("price"), "price_label": price_label(m),
         "before": None, "before_label": None, "change_pct": None,
         "match": m.get("match"), "cheap": m.get("cheap"), "pct": m.get("pct"),
         "baseline": m.get("baseline"), "basis": m.get("basis")}
    if before is not None:
        e["before"] = before.get("price")
        e["before_label"] = price_label(before)
        if e["before"] and e["price"] is not None:
            e["change_pct"] = round((e["price"] - e["before"]) / e["before"] * 100, 1)
    return e


def cmd_diff(a):
    run = run_dir(a.run)
    cur_path = run / "ranked.json"
    if not cur_path.exists():
        die("ranked.json 이 없다 — rank 를 먼저 돌린다")
    cur = load_json(cur_path)
    prev_dir = run_dir(a.prev) if a.prev else find_prev(run, cur)
    if prev_dir is None or not (prev_dir / "ranked.json").exists():
        ch = {"run": fwd(run), "prev": None, "first": True, "note": "견줄 지난 런이 없다",
              "new": [], "gone": [], "down": [], "up": [], "same": 0, "uncertain": []}
        save_json(run / "changes.json", ch)
        print("견줄 지난 런이 없다 — changes.json 에 처음이라고 적었다")
        print(f"changes.json → {fwd(run / 'changes.json')}")
        return
    prev = load_json(prev_dir / "ranked.json")

    def split(listings):
        sure, unsure = defaultdict(list), Counter()
        for m in listings:
            if mergeable(m):
                sure[house_key(m)].append(m)
            else:
                unsure[(m["region"], m["deal"], m["area"], m.get("price"))] += 1
        return sure, unsure

    cs, cu = split(cur["listings"])
    ps, pu = split(prev["listings"])
    new, gone, down, up, same = [], [], [], [], 0
    for k, items in cs.items():
        now = lowest(items)
        if k not in ps:
            new.append(change_entry("새로 보임", now))
            continue
        was = lowest(ps[k])
        if now.get("price") is not None and was.get("price") is not None and now["price"] != was["price"]:
            (down if now["price"] < was["price"] else up).append(
                change_entry("가격 내림" if now["price"] < was["price"] else "가격 올림", now, was))
        else:
            same += 1
    for k, items in ps.items():
        if k not in cs:
            gone.append(change_entry("안 보이게 됨", lowest(items)))
    uncertain = []
    for k in sorted(set(cu) | set(pu), key=lambda x: str(x)):
        if cu.get(k, 0) != pu.get(k, 0):
            uncertain.append({"region": k[0], "deal": k[1], "area": k[2], "price": k[3],
                              "price_label": fmt_money(k[3]), "before": pu.get(k, 0), "after": cu.get(k, 0),
                              "note": "확실하지 않음"})
    for lst in (new, down, up, gone):
        lst.sort(key=sort_key)
    ch = {"run": fwd(run), "prev": fwd(prev_dir), "first": False, "note": "",
          "new": new, "gone": gone, "down": down, "up": up, "same": same, "uncertain": uncertain}
    save_json(run / "changes.json", ch)

    print(f"지난 런: {fwd(prev_dir)}")
    print(f"새로 보임 {len(new)} · 안 보이게 됨 {len(gone)} · 가격 내림 {len(down)} · 가격 올림 {len(up)} · "
          f"그대로 {same} · 확실하지 않음 {len(uncertain)}")
    rows = [diff_row(e) for e in new + down + up + gone]
    rows += [["확실하지 않음", "(단지·동층 모름)", "-", f"{u['area']}㎡" if u["area"] is not None else "면적 모름",
              u["price_label"], f"줄 수 {u['before']} → {u['after']}", "-", "-", "-"] for u in uncertain]
    if rows:
        print()
        print_table(["구분", "단지", "동·층", "전용", "가격", "바뀜", "평소보다", "조건", "싼 매물"], rows)
    else:
        print("달라진 것 없음")
    print(f"changes.json → {fwd(run / 'changes.json')}")


def diff_row(e):
    change = "-"
    if e["before"] is not None:
        change = f"{e['before_label']} → {e['price_label']}"
        if e["change_pct"] is not None:
            change += f" ({e['change_pct']:+}%)"
    match = "-" if e.get("match") is None else ("맞음" if e["match"] else "아님")
    return [e["kind"], e["complex"], e["dongfloor"] or "모름",
            f"{e['area']}㎡" if e["area"] is not None else "면적 모름",
            e["price_label"], change, pct_phrase(e.get("pct")) or "-", match, "싼 매물" if e.get("cheap") else "-"]


# ───────────────────────── 카드 ─────────────────────────
def load_cards(run):
    f = run / "cards.json"
    if not f.exists():
        return None
    try:
        data = load_json(f)
    except Exception:
        return None
    return data if isinstance(data, list) else None


def first_sentence(s):
    s = (s or "").strip()
    m = re.match(r"(.+?[.!?])(\s|$)", s)
    return m.group(1) if m else s


def card_short(c):
    short = c.get("short") or {}
    why = short.get("why") or first_sentence(c.get("why", ""))
    check = short.get("check") or c.get("check") or []
    return why, list(check)


def card_chips(price):
    head, _, tail = (price or "").partition("—")
    chips = []
    for seg in tail.split("·"):
        m = re.search(r"(\d+(?:\.\d+)?)%\s*(낮음|높음)", seg)
        if not m:
            continue
        w = re.match(r"([가-힣]+)", seg.strip())
        w = w.group(1) if w else ""
        if w.endswith("보다"):
            w = w[:-2]
        label = f"{w}보다 " if w else ""
        chips.append({"text": f"{label}{m.group(1)}% {m.group(2)}", "low": m.group(2) == "낮음"})
    return head.strip(), chips


# ───────────────────────── notify ─────────────────────────
def cmd_notify(a):
    run = run_dir(a.run)
    if not (run / "ranked.json").exists():
        die("ranked.json 이 없다 — rank 를 먼저 돌린다")
    r = load_json(run / "ranked.json")
    ch = load_json(run / "changes.json") if (run / "changes.json").exists() else None
    first = ch is None or bool(ch.get("first"))
    report = fwd(run / "report.html")
    msg_path = run / "message.txt"
    head2 = " · ".join([r["created"][:10], " · ".join(r["regions"]) or "지역 모름",
                        r["options"]["deal"] or "거래 방식 전체", r["area_label"]])
    s = r["summary"]

    if first:
        lines = ["[집 찾기 에이전트가 보냅니다] 첫 보고서", head2,
                 f"읽은 매물 {s['listings']}건 · 조건에 맞음 {s['match']}건 · 평소보다 싼 매물 {s['cheap']}건"]
        cards = load_cards(run)
        if cards:
            lines.append(f"자세히 본 매물 {len(cards)}건")
            for i, c in enumerate(cards[:5], 1):
                big, chips = card_chips(c.get("price", ""))
                lines.append(" · ".join([f"{i}. {c.get('complex', '')}", big] + [x["text"] for x in chips]))
                why, _ = card_short(c)
                lines.append(why)
                if str(c.get("url", "")).startswith("https"):
                    lines.append(c["url"])
        else:
            lines.append("평소보다 싼 매물")
            good = [m for m in r["listings"] if m.get("cheap") and (m.get("match") if r["has_conditions"] else True)]
            if not good:
                lines.append("(없음)")
            for m in good[:3]:
                lines.append(" · ".join([m["complex"], m["dongfloor"] or "동·층 모름", price_label(m),
                                         pct_phrase(m.get("pct"))]))
        lines.append("앞으로는 조건에 맞는 매물이 새로 보이거나 값이 내린 날에만 알려 드립니다.")
        lines.append(f"보고서 — {report}")
        msg_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(fwd(msg_path))
        return

    def good(e):
        return bool(e.get("match")) if r["has_conditions"] else bool(e.get("cheap"))

    alerts = [("새로", e) for e in ch.get("new", []) if good(e)] + \
             [("내림", e) for e in ch.get("down", []) if good(e)]
    if not alerts:
        if msg_path.exists():
            msg_path.unlink()
        print("보낼 것 없음")
        return
    alerts.sort(key=lambda t: sort_key(t[1]))
    n_new = sum(1 for k, _ in alerts if k == "새로")
    n_down = len(alerts) - n_new
    lines = ["[집 찾기 에이전트가 보냅니다]", head2, f"새로 보임 {n_new}건 · 값 내림 {n_down}건"]
    for kind, e in alerts[:5]:
        parts = [kind, e["complex"], e["dongfloor"] or "동·층 모름",
                 f"{e['before_label']} → {e['price_label']}" if kind == "내림" else e["price_label"]]
        pc = pct_phrase(e.get("pct"))
        if pc:
            parts.append(pc)
        lines.append(" · ".join(parts))
    lines.append(f"보고서 — {report}")
    msg_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(fwd(msg_path))


# ───────────────────────── report ─────────────────────────
CSS = """
*{box-sizing:border-box}
body{margin:0;background:#fff;color:#1b1b1b;font-family:"Pretendard","Apple SD Gothic Neo","Malgun Gothic",sans-serif;line-height:1.6}
main{max-width:980px;margin:0 auto;padding:48px 24px 64px}
.kicker{margin:0;color:#6b6b6b;font-size:14px;letter-spacing:.02em}
h1{margin:4px 0 28px;font-size:34px;line-height:1.25}
h2{margin:44px 0 14px;font-size:20px;border-bottom:2px solid #1b1b1b;padding-bottom:6px}
h3{margin:0 0 6px;font-size:18px}
ul.cond{margin:0;padding-left:20px}
.bigs{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-top:28px}
.big{border:1px solid #e5e5e5;border-top:6px solid var(--c);border-radius:10px;padding:18px 20px}
.big b{display:block;font-size:46px;line-height:1.1;color:var(--c)}
.big span{color:#555}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:16px}
.card{border:1px solid #e5e5e5;border-left:6px solid var(--c);border-radius:10px;padding:16px 18px}
.card .price{font-size:30px;font-weight:700;color:var(--c);line-height:1.2;margin:6px 0}
.chip{display:inline-block;font-size:13px;padding:2px 10px;border-radius:999px;margin:0 6px 6px 0;background:#f2f2f2}
.chip.low{background:var(--c);color:#fff}
.card ul{margin:6px 0 0;padding-left:18px;font-size:14px}
.muted{color:#6b6b6b;font-size:14px}
.empty{padding:16px;border:1px dashed #bbb;border-radius:10px;color:#555}
table{width:100%;border-collapse:collapse;font-size:13px;margin:8px 0}
th,td{border-bottom:1px solid #e5e5e5;padding:6px 8px;text-align:left;vertical-align:top}
th{background:#fafafa}
pre{white-space:pre-wrap;background:#fafafa;border:1px solid #eee;border-radius:8px;padding:12px;font-size:13px}
footer{margin-top:56px;padding-top:16px;border-top:1px solid #ddd;color:#444}
a{color:#2563eb}
"""


def esc(x):
    return html.escape("" if x is None else str(x))


def page(title, body):
    return (f'<!doctype html><html lang="ko"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{esc(title)}</title><style>{CSS}</style></head><body><main>{body}</main></body></html>")


def html_table(head, rows):
    h = "".join(f"<th>{esc(c)}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>"


def cond_items(r):
    o = r["options"]
    items = [f"지역: {' · '.join(r['regions']) or '지역 모름'}", f"거래 방식: {o['deal'] or '전체'}"]
    if o["budget"] is not None:
        items.append(f"예산: {fmt_money(o['budget'])} 이하 (받은 글자 {o['budget_text']})")
    al = r["area_label"]
    if r["area_notes"]:
        al += " — 어림: " + " / ".join(r["area_notes"])
    items.append(f"면적: {al}")
    items.append(f"싼 매물: 평소보다 {fmt_num(o['cut'])}% 이상 쌈")
    if any(m.get("approx") for m in r["listings"]):
        items.append(APPROX_NOTE)
    return "<ul class='cond'>" + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>"


def changes_html(ch, full):
    if ch is None:
        return ""
    out = ["<h2>지난 런과 달라진 것</h2>"]
    if ch.get("first"):
        out.append("<p class='muted'>첫 런 — 견줄 지난 런이 없다.</p>")
        return "".join(out)
    out.append(f"<p>새로 보임 {len(ch['new'])} · 안 보이게 됨 {len(ch['gone'])} · 가격 내림 {len(ch['down'])} · "
               f"가격 올림 {len(ch['up'])} · 그대로 {ch['same']} · 확실하지 않음 {len(ch['uncertain'])}</p>")
    rows = [diff_row(e) for e in ch["new"] + ch["down"] + ch["up"] + ch["gone"]]
    if full:
        rows += [["확실하지 않음", "(단지·동층 모름)", "-", f"{u['area']}㎡" if u["area"] is not None else "면적 모름",
                  u["price_label"], f"줄 수 {u['before']} → {u['after']}", "-", "-", "-"] for u in ch["uncertain"]]
        out.append(f"<p class='muted'>지난 런: {esc(ch['prev'])}</p>")
    if rows:
        out.append(html_table(["구분", "단지", "동·층", "전용", "가격", "바뀜", "평소보다", "조건", "싼 매물"], rows))
    else:
        out.append("<p class='muted'>달라진 것 없음</p>")
    return "".join(out)


def find_listing(r, url):
    if not url:
        return None
    for m in r["listings"]:
        if m.get("url") == url:
            return m
    return None


def cards_html(r, cards, full):
    if not cards:
        return "<p class='empty'>카드가 아직 없다 — 분석 단계가 cards.json 을 쓰면 여기에 나온다.</p>"
    out = ["<div class='cards'>"]
    for i, c in enumerate(cards):
        col = COLORS[i % len(COLORS)]
        big, chips = card_chips(c.get("price", ""))
        why, check = card_short(c)
        out.append(f"<div class='card' style='--c:{col}'>")
        out.append(f"<h3>{esc(c.get('complex', ''))}</h3>")
        if c.get("title"):
            out.append(f"<div class='muted'>{esc(c['title'])}</div>")
        out.append(f"<div class='price'>{esc(big or c.get('price', ''))}</div>")
        out.append("".join(f"<span class='chip{' low' if x['low'] else ''}'>{esc(x['text'])}</span>" for x in chips))
        m = find_listing(r, c.get("url"))
        if m:
            bits = []
            if m.get("baseline") is not None:
                bits.append(f"평소 {fmt_money(m['baseline'])}({m['basis']})")
            if m.get("deal_median") is not None:
                bits.append(f"실거래 중앙 {fmt_money(m['deal_median'])}({m['deal_count']}건)")
            if bits:
                out.append(f"<div class='muted'>{esc(' · '.join(bits))}</div>")
        if full:
            for label, key in (("가격", "price"), ("이유", "why"), ("실거래", "deals"), ("살아 본 사람", "living"),
                               ("기사", "news")):
                if c.get(key):
                    out.append(f"<p><b>{label}</b> {esc(c[key])}</p>")
            if c.get("check"):
                out.append("<b>확인할 것</b><ul>" + "".join(f"<li>{esc(x)}</li>" for x in c["check"]) + "</ul>")
            if c.get("evidence"):
                out.append("<b>근거</b><ul>" + "".join(f"<li>{esc(x)}</li>" for x in c["evidence"]) + "</ul>")
        else:
            out.append(f"<p>{esc(why)}</p>")
            if check:
                out.append("<ul>" + "".join(f"<li>{esc(x)}</li>" for x in check) + "</ul>")
        url = str(c.get("url", ""))
        if url.startswith("http"):
            out.append(f"<p><a href='{esc(url)}'>매물 화면 열기</a></p>")
        out.append("</div>")
    out.append("</div>")
    return "".join(out)


def cmd_report(a):
    run = run_dir(a.run)
    if not (run / "ranked.json").exists():
        die("ranked.json 이 없다 — rank 를 먼저 돌린다")
    r = load_json(run / "ranked.json")
    ch = load_json(run / "changes.json") if (run / "changes.json").exists() else None
    cards = load_cards(run)
    notes = sorted(run.glob("note-*.md"))
    s = r["summary"]
    title_line = " · ".join([" · ".join(r["regions"]) or "지역 모름", r["options"]["deal"] or "거래 방식 전체",
                             r["area_label"]])
    date = r["created"][:10]
    third = ("조건에 맞음", s["match"]) if r["has_conditions"] else ("실거래", s["deals_used"])
    bigs = [("읽은 매물", s["listings"]), third, ("평소보다 싼 매물", s["cheap"])]

    # 핵심 한 장
    b = [f"<p class='kicker'>집 찾기 보고서 · {esc(date)}</p><h1>{esc(title_line)}</h1>",
         "<h2>조건</h2>", cond_items(r),
         "<div class='bigs'>" + "".join(
             f"<div class='big' style='--c:{COLORS[i]}'><b>{esc(v)}</b><span>{esc(k)}</span></div>"
             for i, (k, v) in enumerate(bigs)) + "</div>",
         changes_html(ch, False),
         "<h2>매물 카드</h2>", cards_html(r, cards, False),
         "<h2>읽은 곳</h2><ul class='cond'>" + "".join(
             f"<li>{esc(x['source'])} — 매물 {x['listings']}줄 · 실거래 {x['deals']}줄</li>" for x in r["sources"]) + "</ul>",
         "<footer><p>호가는 부르는 값이다 · 사고파는 판단은 직접 확인하고 한다</p>"
         "<p><a href='report-full.html'>전체 자료 보기 → report-full.html</a></p></footer>"]
    (run / "report.html").write_text(page(f"집 찾기 보고서 — {title_line}", "".join(b)), encoding="utf-8")

    # 전체 자료
    rows_all = [rank_row(m) for m in r["listings"]]
    match_rows = [rank_row(m) for m in r["listings"] if m.get("match")]
    cheap_rows = [rank_row(m) for m in r["listings"] if m.get("cheap")]
    f = [f"<p class='kicker'>집 찾기 전체 자료 · {esc(date)}</p><h1>{esc(title_line)}</h1>",
         "<h2>조건과 읽은 곳</h2>", cond_items(r),
         html_table(["파일", "읽은 곳", "매물 줄", "실거래 줄"],
                    [[x["file"], x["source"], x["listings"], x["deals"]] for x in r["sources"]]),
         f"<p class='muted'>단지 후보: {esc(' · '.join(r['candidates']) or '없음')}</p>",
         changes_html(ch, True) or "<h2>지난 런과 달라진 것</h2><p class='muted'>diff 를 아직 돌리지 않았다.</p>",
         "<h2>조건에 맞는 매물</h2>",
         html_table(RANK_HEAD, match_rows) if match_rows else
         f"<p class='muted'>{'조건에 맞는 매물이 없다' if r['has_conditions'] else '조건을 주지 않았다'}</p>",
         "<h2>평소보다 싼 매물</h2>",
         html_table(RANK_HEAD, cheap_rows) if cheap_rows else "<p class='muted'>평소보다 싼 매물이 없다</p>",
         "<h2>매물 카드</h2>", cards_html(r, cards, True),
         "<h2>전체 순위</h2>", html_table(RANK_HEAD, rows_all),
         "<h2>실거래</h2>",
         html_table(["단지", "거래", "전용", "중앙값", "건수"],
                    [[d["complex"], d["deal"], f"{d['area']}㎡", fmt_money(d["median"]), d["count"]]
                     for d in r["deal_stats"]]) if r["deal_stats"] else "<p class='muted'>견줄 실거래가 없다</p>",
         html_table(["단지", "계약 날짜", "거래", "가격", "전용", "층", "나온 횟수", "읽은 곳"],
                    [[d["complex"], d["date"], d["deal"], price_label(d), f"{d['area']}㎡", d["floor"] or "-",
                      d["seen"], " · ".join(d["sources"])] for d in r["deals"]]) if r["deals"] else "",
         "<h3>견주지 않은 실거래</h3>" + (html_table(
             ["단지", "계약 날짜", "거래", "가격", "면적 글자", "층", "뺀 까닭"],
             [[d["complex"], d["date"], d["deal"], price_label(d), d["area_text"], d["floor"] or "-", d["reason"]]
              for d in r["excluded_deals"]]) if r["excluded_deals"] else "<p class='muted'>없음</p>"),
         "<h2>후기 · 기사 메모</h2>",
         "".join(f"<h3>{esc(n.name)}</h3><pre>{esc(n.read_text(encoding='utf-8-sig'))}</pre>" for n in notes)
         or "<p class='muted'>메모(note-*.md)가 아직 없다</p>",
         "<h2>뺀 것</h2>",
         html_table(["읽은 곳", "단지", "거래", "가격 글자", "면적 글자", "동·층", "뺀 까닭", "원문"],
                    [[" · ".join(e["sources"]), e["complex"], e["deal"], e["price_text"], e["area_text"],
                      e["dongfloor"] or "-", e["reason"], e["raw"][0]["text"]] for e in r["excluded"]])
         if r["excluded"] else "<p class='muted'>뺀 매물 줄 없음</p>",
         "<footer><p>호가는 부르는 값이다 · 사고파는 판단은 직접 확인하고 한다</p>"
         "<p><a href='report.html'>← 핵심 한 장 report.html</a></p></footer>"]
    (run / "report-full.html").write_text(page(f"집 찾기 전체 자료 — {title_line}", "".join(f)), encoding="utf-8")
    print(fwd(run / "report.html"))
    print(fwd(run / "report-full.html"))


# ───────────────────────── main ─────────────────────────
def main():
    _ensure_utf8_stdout()
    ap = argparse.ArgumentParser(description="집 매물 가격을 세는 작은 엔진 — 맨 위 주석에 쓰는 법")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("new", help="런 폴더를 만든다")
    p = sub.add_parser("rank", help="read-*.txt → ranked.json")
    p.add_argument("run")
    p.add_argument("--deal")
    p.add_argument("--budget")
    p.add_argument("--area", type=int)
    p.add_argument("--area-min", type=int)
    p.add_argument("--area-max", type=int)
    p.add_argument("--pyeong-min", type=float)
    p.add_argument("--pyeong-max", type=float)
    p.add_argument("--cut", type=float, default=5.0)
    p = sub.add_parser("diff", help="지난 런과 견준다")
    p.add_argument("run")
    p.add_argument("--prev")
    p = sub.add_parser("notify", help="알림 글 message.txt")
    p.add_argument("run")
    p = sub.add_parser("report", help="보고서 두 장")
    p.add_argument("run")
    a = ap.parse_args()
    {"new": cmd_new, "rank": cmd_rank, "diff": cmd_diff, "notify": cmd_notify, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    main()
