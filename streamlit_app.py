# =====================================================================
#  시험·수행 플래너 (파이썬 Streamlit 웹 버전)
#  - 파이썬만으로 만든 웹 앱. HTML을 직접 쓰지 않는다.
#  - 실행: 명령 창에서  streamlit run streamlit_app.py
#  - 계산(1~3번)은 PC 버전 planner_app.py 와 똑같고, 화면(4번)만 Streamlit으로 바꿨다.
# =====================================================================
import json
from datetime import date, timedelta

import pandas as pd
import streamlit as st

WEEKDAY = ["월", "화", "수", "목", "금", "토", "일"]
COLORS = ["#2563eb", "#c8371e", "#7c3aed", "#0e8a7a", "#b7791f", "#db2777", "#475569", "#4d7c0f", "#0369a1"]
CONF_RATE = {"쉬워함": 0.8, "보통": 1.0, "어려워함": 1.25}


# ---------------------------------------------------------------------
# 1. 처음 데이터
#    - EMPTY: 앱을 처음 열면 이 빈 상태에서 시작한다 (사람마다 따로)
#    - SAMPLE: "예시로 채워 보기" 버튼을 누르면 쓰는 예시 (신일고 1학년 2학기 기말)
# ---------------------------------------------------------------------
BASIC_SETTINGS = {
    "wake": "07:00", "sleep": 7.5,
    "school_from": "08:00", "school_to": "16:30",
    "weekday_start": "17:00", "weekend_start": "09:00",
    "dinner_from": "18:30", "dinner_to": "19:10",
    "lunch_from": "12:00", "lunch_to": "13:00",
    "weekday_max": 4, "weekend_max": 8,
}
EMPTY = {"start": "", "career": "", "settings": BASIC_SETTINGS, "academies": [], "subjects": [],
         "checks": {}, "setup_done": False}
NEW_MATERIAL = ["교과서·학습지", 3, 2, ""]       # 새 과목에 처음 넣어 주는 시험 자료

SAMPLE = {
    "start": "2026-11-23",
    "career": "컴공",
    "settings": dict(BASIC_SETTINGS, wake="07:15", sleep=7.25),
    # days, hw_day: 월=0 ... 일=6  /  homework: 일주일 숙제 시간
    "academies": [
        {"name": "수학 학원", "subject": "공통수학", "days": [5, 6], "from": "13:30", "to": "17:30", "homework": 4, "hw_day": 5},
        {"name": "국어 학원", "subject": "공통국어", "days": [6], "from": "18:00", "to": "22:00", "homework": 2, "hw_day": 6},
        {"name": "영어 학원", "subject": "공통영어", "days": [5], "from": "18:00", "to": "22:00", "homework": 2, "hw_day": 5},
    ],
    # 위에서부터 중요한 순서. materials: [이름, 1회독 시간, 회독 수, 팁]
    # cram: True 이면 계획 마지막 7일에만 공부 (막판 과목)
    "subjects": [
        {"name": "공통수학", "exam": "2026-12-08", "period": "1", "conf": "어려워함", "career": True, "cram": False,
         "range": "교과서 83~142쪽 (Ⅱ-2 명제 ~ Ⅲ 함수와 그래프), 수업 디벗 학습지, 추가 배부 유인물",
         "materials": [["학습지", 5, 3, "가장 중요. 학습지가 시험의 중심"], ["교과서", 2, 1, "교과서 기본 문제"],
                       ["모의고사형 어려운 문제", 3, 1, "어려운 문제는 모의고사에서 나옴"]]},
        {"name": "공통국어", "exam": "2026-12-11", "period": "1", "conf": "보통", "career": False, "cram": False,
         "range": "교과서 111~117, 121~128쪽 (국어의 변화와 발전, 한글 맞춤법), 공통국어 A/B 프린트·학습지",
         "materials": [["문학", 3, 2, "본문 자체를 정확히 + 문제가 있는 학습지"], ["문법", 3, 2, "어려움. 문제가 있는 학습지 반복"]]},
        {"name": "공통영어", "exam": "2026-12-09", "period": "1", "conf": "쉬워함", "career": False, "cram": False,
         "range": "교과서 3과 64~68쪽·71쪽, 올림포스 13·14·16·17과, 10월 모의고사 오답 TOP10, 워드마스터 전 범위",
         "materials": [["올림포스", 4, 2, "대부분 여기서 나옴"], ["교과서", 1, 1, "빈칸 채우기"], ["워드마스터", 2, 2, "단어 암기"]]},
        {"name": "통합사회", "exam": "2026-12-10", "period": "1", "conf": "어려워함", "career": False, "cram": False,
         "range": "통합사회A 68~105쪽, B 10~53쪽, C 134~154쪽, 학습지·수업자료, 도표 문제 출제",
         "materials": [["일반사회", 3, 2, "헷갈리는 개념 + 어려운 모의고사 문제"], ["윤리", 2, 2, "벤다이어그램으로 개념 정리"],
                       ["지리", 1, 1, "비교적 쉬움"], ["도표 문제", 1, 1, "도표 해석"]]},
        {"name": "통합과학", "exam": "2026-12-07", "period": "2", "conf": "어려워함", "career": True, "cram": False,
         "range": "교과서 12~67, 70~154쪽 중 범위 단원, 하이탑 내신 탑티어 통합과학2, 10월 학평 해당 문항",
         "materials": [["물리", 3, 2, "짧지만 생각하게 하는 계산 문제"], ["화학", 2, 1, "시중 문제집 수준"],
                       ["생명", 2, 2, "수업 필기가 핵심"], ["지구과학", 1, 1, "개념 문제"]]},
        {"name": "한국사", "exam": "2026-12-07", "period": "1", "conf": "쉬워함", "career": False, "cram": True,
         "range": "교과서 66~148쪽 (76·85·92 일부·120~123·138~144쪽 제외)",
         "materials": [["교과서+사료 문제", 3, 2, "처음 보는 사료도 교과서로 풀기"]]},
        {"name": "정보", "exam": "2026-12-09", "period": "2", "conf": "보통", "career": False, "cram": True,
         "range": "인공지능 기초: 교과서 10~21, 60~99, 116~123, 147~177쪽, 수업자료 PPT, 선형회귀 수행평가",
         "materials": [["코들+교과서", 2, 1, "코들 문제와 교과서"]]},
    ],
    "checks": {},   # 완료한 칸: "날짜|시" -> 할 일 key
    "setup_done": True,
}


def fresh(d):
    return json.loads(json.dumps(d))            # 깊은 복사 (원본이 안 바뀌게)


# ---------------------------------------------------------------------
# 2. 작은 도구 함수
# ---------------------------------------------------------------------
def to_min(hhmm):
    """'07:15' -> 435분"""
    h, m = str(hhmm).strip().split(":")
    return int(h) * 60 + int(m)


def to_hhmm(minutes):
    minutes = int(minutes) % 1440
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def to_date(text):
    """'2026-12-07' -> date. 형식이 틀리면 None"""
    try:
        return date.fromisoformat(str(text).strip())
    except ValueError:
        return None


def show(d):
    return f"{d.month}/{d.day}({WEEKDAY[d.weekday()]})"


def bedtime(data):
    """일어나는 시간 - 수면 시간. 자정을 넘기면 24시간을 더한다."""
    s = data["settings"]
    t = to_min(s["wake"]) - int(float(s["sleep"]) * 60)
    if t < 12 * 60:
        t += 1440
    return t


# ---------------------------------------------------------------------
# 3. 시간표 계산 (알고리즘)
# ---------------------------------------------------------------------
def plan_range(data):
    """계획 기간: 시작일 ~ 첫 시험 전날"""
    start = to_date(data["start"]) or date.today()
    exams = [to_date(s["exam"]) for s in data["subjects"]]
    future = [e for e in exams if e and e > start]
    if not future:
        return start, start + timedelta(days=13)          # 시험이 없으면 2주
    return start, min(future) - timedelta(days=1)


def time_rows(data):
    """시간표에 보여 줄 줄(시): 가장 이른 시작 시각 ~ 취침"""
    s = data["settings"]
    first = min(to_min(s["school_from"]), to_min(s["weekday_start"]), to_min(s["weekend_start"]))
    return first // 60, (bedtime(data) - 1) // 60


def day_cells(data, day):
    """하루를 1시간 칸으로 나눈다. {시: ('fixed', 이름) / ('free',) / ('sleep', 이름) / ('off',)}"""
    s = data["settings"]
    weekend = day.weekday() >= 5
    study_from = to_min(s["weekend_start"] if weekend else s["weekday_start"])
    bed = bedtime(data)

    fixed = [(to_min(s["dinner_from"]), to_min(s["dinner_to"]), "저녁")]
    if weekend:
        fixed.append((to_min(s["lunch_from"]), to_min(s["lunch_to"]), "점심"))
    else:
        fixed.append((to_min(s["school_from"]), to_min(s["school_to"]), "학교"))
    for a in data["academies"]:
        if day.weekday() in a["days"]:
            fixed.append((to_min(a["from"]), to_min(a["to"]), a["name"]))

    cells = {}
    r0, r1 = time_rows(data)
    for h in range(r0, r1 + 1):
        a, b = h * 60, h * 60 + 60
        best, overlap = None, 0
        for f_from, f_to, name in fixed:                 # 가장 많이 겹치는 고정 일정 찾기
            o = min(b, f_to) - max(a, f_from)
            if o > overlap:
                best, overlap = name, o
        if best and overlap >= 30:
            cells[h] = ("fixed", best)
        elif a >= study_from and b <= bed:
            cells[h] = ("free",)
        elif b > bed:
            cells[h] = ("sleep", "취침 " + to_hhmm(bed))
        else:
            cells[h] = ("off",)
    return cells


def rate_of(rank, subject, n):
    """순위(1순위 1.5배 ~ 꼴찌 1.0배) x 자신감 x 진로(1.2배)"""
    r = 1 + 0.5 * (n - 1 - rank) / max(1, n - 1)
    r *= CONF_RATE.get(subject["conf"], 1.0)
    if subject.get("career"):
        r *= 1.2
    return r


def step_name(r):
    return "1회독" if r == 1 else f"{r}회독 (오답)"


def academy_subject(data, a):
    for s in data["subjects"]:
        if s["name"] == a.get("subject"):
            return s
    return None


def make_tasks(data, start, end):
    """할 일 목록 만들기"""
    tasks = []
    subjects = data["subjects"]
    n = len(subjects)
    academy_names = {a.get("subject") for a in data["academies"]}
    cram_start = max(start, end - timedelta(days=6))      # 막판 과목은 마지막 7일만

    # (1) 학원 없는 과목: 자료 x 회독 수 + 시험 전날 최종 복습
    for rank, s in enumerate(subjects):
        exam = to_date(s["exam"])
        if s["name"] in academy_names or not exam or exam <= start:
            continue
        rate = rate_of(rank, s, n)
        first_day = cram_start if s.get("cram") else start
        for m_name, hours, rounds, tip in s["materials"]:
            prev = None
            for r in range(1, int(rounds) + 1):
                due = exam - timedelta(days=3 if (r == 1 and int(rounds) > 1) else 2)
                key = f"{s['name']}|{m_name}|{r}"
                tasks.append({"key": key, "subject": s["name"], "part": m_name,
                              "step": step_name(r), "tip": tip,
                              "hours": max(1, round(float(hours) * (1 if r == 1 else 0.5) * rate)),
                              "from": first_day, "due": max(first_day, min(due, end)),
                              "after": prev, "priority": n - rank})
                prev = key                                 # 앞 회독이 끝나야 다음 회독
        final = exam - timedelta(days=1)
        if start <= final <= end:
            tasks.append({"key": f"{s['name']}|최종", "subject": s["name"], "part": "최종 복습",
                          "step": "전 범위 훑기", "tip": "", "hours": 1, "from": final, "due": final,
                          "after": None, "priority": n - rank})

    # (2) 학원 있는 과목: 일주일 숙제 (지난 마감 다음 날 ~ 이번 마감 요일)
    for a in data["academies"]:
        s = academy_subject(data, a)
        if not s:
            continue
        rank = subjects.index(s)
        days = [start + timedelta(days=k) for k in range((end - start).days + 1)]
        dues = [d for d in days if d.weekday() == int(a.get("hw_day", 5))]
        for j, d in enumerate(dues):
            frm = dues[j - 1] + timedelta(days=1) if j > 0 else start
            tasks.append({"key": f"{a['name']}|{d}", "subject": s["name"], "part": a["name"] + " 숙제",
                          "step": "일주일 숙제 · " + show(d) + "까지", "tip": "학원 과목은 숙제만 해",
                          "hours": int(a.get("homework", 2)), "from": frm, "due": d,
                          "after": None, "priority": n - rank + 50})
    return tasks


def make_plan(data):
    """빈칸 채우기 (EDF). 완료 표시한 칸은 그 자리에 고정한다."""
    start, end = plan_range(data)
    tasks = make_tasks(data, start, end)
    by_key = {t["key"]: t for t in tasks}
    left = {t["key"]: t["hours"] for t in tasks}
    late = {t["key"]: 0 for t in tasks}
    for k in data["checks"].values():                    # 이미 한 칸은 남은 시간에서 뺀다
        if k in left:
            left[k] = max(0, left[k] - 1)

    s = data["settings"]
    days = []
    last = None
    d = start
    while d <= end:
        cells = day_cells(data, d)
        limit = int(s["weekend_max"] if d.weekday() >= 5 else s["weekday_max"])
        used = 0
        for h, cell in cells.items():                    # 완료 칸 먼저 놓기
            k = data["checks"].get(f"{d}|{h}")
            if k in by_key and cell[0] == "free":
                cells[h] = ("study", by_key[k], True)
                used += 1
        count = {}                                       # 오늘 과목별로 몇 칸 넣었는지
        for h in sorted(cells):
            if cells[h][0] != "free" or used >= limit:
                continue
            ready = [t for t in tasks if left[t["key"]] > 0 and t["from"] <= d
                     and (t["after"] is None or left[t["after"]] == 0)]
            if not ready:
                break

            def days_left(t):                            # 마감까지 남은 날 (오늘 포함)
                return max(1, (t["due"] - d).days + 1)

            def order(t):
                urgent = 0 if left[t["key"]] >= days_left(t) else 1     # 급한 일 먼저
                due_key = t["due"] if urgent == 0 else date.max
                return (urgent, due_key,
                        count.get(t["subject"], 0),                     # 오늘 덜 한 과목 먼저
                        -left[t["key"]] / days_left(t),                 # 하루에 해야 할 양이 많은 일 먼저
                        t["due"], -t["priority"])                       # 마감 빠른 순, 우선순위 순
            ready.sort(key=order)                        # 핵심: 고르게 나누면서 마감 지키기
            pick = ready[0]
            if pick["subject"] == last:                  # 같은 과목 연속이면 섞기
                for t in ready[1:]:
                    if t["subject"] != last and order(t)[:3] == order(pick)[:3]:
                        pick = t
                        break
            if d > pick["due"]:
                late[pick["key"]] += 1
            cells[h] = ("study", pick, False)
            left[pick["key"]] -= 1
            used += 1
            last = pick["subject"]
            count[pick["subject"]] = count.get(pick["subject"], 0) + 1
        days.append({"date": d, "cells": cells, "hours": used})
        d += timedelta(days=1)

    short = [(t, left[t["key"]] + late[t["key"]]) for t in tasks if left[t["key"]] + late[t["key"]] > 0]
    return {"start": start, "end": end, "days": days, "short": short}


def find_issues(data):
    """계획이 이상하게 나오는 원인 찾기"""
    out = []
    w = to_min(data["settings"]["wake"])
    if w >= 12 * 60:
        out.append(f"일어나는 시간이 오후 {data['settings']['wake']}이야. 오전이 맞는지 확인해 줘.")
    start = to_date(data["start"])
    if not start:
        out.append("계획 시작일 형식이 틀렸어. 예: 2026-11-23")
        return out
    for s in data["subjects"]:
        e = to_date(s["exam"])
        if s["exam"] and not e:
            out.append(f"{s['name']} 시험 날짜 형식이 틀렸어. 예: 2026-12-07")
        elif e and e <= start:
            out.append(f"{s['name']} 시험({show(e)})이 시작일보다 앞이라 계획에 안 들어가.")
    return out


def tint(color, amount):
    """색을 흰색과 섞어서 연하게 만든다"""
    r, g, b = int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)
    mix = lambda c: int(255 - (255 - c) * amount)
    return f"#{mix(r):02x}{mix(g):02x}{mix(b):02x}"


# ---------------------------------------------------------------------
# 4. 화면 (Streamlit)
#    - 처음 열면: 5단계 시작 설정 (빈 상태에서 하나씩 입력)
#    - 다 끝나면: 시간표 / 설정 고치기 / 과목·자료 탭
#    - 데이터는 그 사람 화면(세션)에만 있다. 남기고 싶으면 파일로 저장 -> 다음에 불러오기
# ---------------------------------------------------------------------
st.set_page_config(page_title="시험·수행 플래너", page_icon="🗓️", layout="wide")
st.markdown("""<style>
.block-container{padding-top:1.6rem;max-width:1240px}
h1{letter-spacing:-.02em}
</style>""", unsafe_allow_html=True)            # 여백만 조금 다듬는 한 줄

if "data" not in st.session_state:              # 처음 열면 빈 상태
    st.session_state.data = fresh(EMPTY)
    st.session_state.step = 1
data = st.session_state.data
WD_LABEL = [w + "요일" for w in WEEKDAY]
STEPS = ["시작일", "생활 시간", "과목·시험", "과목 순위", "학원", "확인"]


def go(step):
    st.session_state.step = step
    st.rerun()


def clean_time(v, default):
    """'9:30', '09:30' -> '09:30'. 이상하면 default"""
    try:
        return to_hhmm(to_min(v))
    except (ValueError, AttributeError):
        return default


def iso(v):
    """표에서 나온 날짜(Timestamp/date/빈칸) -> '2026-12-07' 또는 ''"""
    if v is None or (not isinstance(v, date) and pd.isna(v)):
        return ""
    return pd.Timestamp(v).date().isoformat()


# ---------- 입력 화면 조각들 (시작 설정과 '설정 고치기' 탭에서 같이 쓴다) ----------
def ui_start(key):
    return st.date_input("계획 시작일 (보통 오늘)", to_date(data["start"]) or date.today(),
                         format="YYYY-MM-DD", key=key + "start")


def ui_life(key):
    s = data["settings"]
    tm = lambda k: pd.to_datetime(s[k], format="%H:%M").time()
    c = st.columns(4)
    v = {"school_from": c[0].time_input("등교", tm("school_from"), key=key + "sf"),
         "school_to": c[1].time_input("하교", tm("school_to"), key=key + "st"),
         "weekday_start": c[2].time_input("평일 공부 시작", tm("weekday_start"), key=key + "ws"),
         "weekend_start": c[3].time_input("주말 공부 시작", tm("weekend_start"), key=key + "es")}
    c = st.columns(4)
    v["wake"] = c[0].time_input("일어나는 시간", tm("wake"), key=key + "wk")
    out = {k: t.strftime("%H:%M") for k, t in v.items()}
    out["sleep"] = float(c[1].number_input("자는 시간(시간)", 5.0, 10.0, float(s["sleep"]), 0.25, key=key + "sl"))
    out["weekday_max"] = int(c[2].number_input("평일 최대 공부(시간)", 1, 10, int(s["weekday_max"]), key=key + "wm"))
    out["weekend_max"] = int(c[3].number_input("주말 최대 공부(시간)", 1, 14, int(s["weekend_max"]), key=key + "em"))
    return out


def ui_subjects(key):
    st.caption("한 줄에 한 과목. 맨 아래 빈 줄을 눌러서 추가해. "
               + ("중요한 순서는 다음 단계에서 정해." if key == "w" else "중요한 순서는 📚 과목·자료 탭에서 바꿔."))
    df = pd.DataFrame({
        "과목": pd.Series([x["name"] for x in data["subjects"]], dtype="object"),
        "시험 날짜": pd.to_datetime(pd.Series([x["exam"] or None for x in data["subjects"]], dtype="object")),
        "교시": pd.Series([str(x["period"]) for x in data["subjects"]], dtype="object"),
        "난이도": pd.Series([x["conf"] for x in data["subjects"]], dtype="object"),
        "막판(마지막 주만)": pd.Series([bool(x.get("cram")) for x in data["subjects"]], dtype="bool"),
        "시험 범위": pd.Series([x["range"] for x in data["subjects"]], dtype="object"),
    })
    edit = st.data_editor(df, num_rows="dynamic", width="stretch", hide_index=True, key=key + "subj",
        column_config={"과목": st.column_config.TextColumn(required=True),
                       "시험 날짜": st.column_config.DateColumn(format="YYYY-MM-DD"),
                       "난이도": st.column_config.SelectboxColumn(options=list(CONF_RATE), default="보통"),
                       "막판(마지막 주만)": st.column_config.CheckboxColumn(default=False),
                       "시험 범위": st.column_config.TextColumn(width="large")})
    old = {x["name"]: x for x in data["subjects"]}
    out, seen = [], set()
    for _, r in edit.iterrows():
        name = str(r["과목"] or "").strip()
        if not name or name in seen:
            continue
        seen.add(name)
        o = old.get(name, {})
        out.append({"name": name, "exam": iso(r["시험 날짜"]), "period": str(r["교시"] or ""),
                    "conf": r["난이도"] if r["난이도"] in CONF_RATE else "보통",
                    "cram": bool(r["막판(마지막 주만)"]), "range": str(r["시험 범위"] or ""),
                    "career": o.get("career", False), "materials": o.get("materials", [list(NEW_MATERIAL)])})
    return out


def ui_rank(key):
    """과목 순위 정하기: ▲▼ 버튼으로 순서를 바꾼다 (위에 있을수록 중요 = 공부 시간 더)"""
    subs = data["subjects"]
    st.caption("**위에 있을수록 중요한 과목**이야. 1순위는 공부 시간 1.5배, 마지막 순위는 1.0배로 계산돼. "
               "진로와 관련된 과목에 체크하면 1.2배를 더 줘.")
    for i, x in enumerate(subs):
        c = st.columns([1, 4, 3, 1, 1])
        c[0].markdown(f"**{i + 1}순위**")
        c[1].markdown(f"**{x['name']}** · {x['conf']}")
        x["career"] = c[2].checkbox("진로 관련 (×1.2)", bool(x.get("career")), key=f"{key}car_{x['name']}")
        if c[3].button("▲", key=f"{key}up_{x['name']}", disabled=(i == 0)):
            subs[i - 1], subs[i] = subs[i], subs[i - 1]
            st.rerun()
        if c[4].button("▼", key=f"{key}dn_{x['name']}", disabled=(i == len(subs) - 1)):
            subs[i + 1], subs[i] = subs[i], subs[i + 1]
            st.rerun()


def ui_academies(key):
    st.caption("학원이 있는 과목은 학원 숙제만 넣어 줘. 학원이 없으면 비워 두고 넘어가면 돼.")
    rows = data["academies"]
    df = pd.DataFrame({
        "이름": pd.Series([a["name"] for a in rows], dtype="object"),
        "과목": pd.Series([a.get("subject", "") for a in rows], dtype="object"),
        "수업 요일": pd.Series([",".join(WEEKDAY[d] for d in a["days"]) for a in rows], dtype="object"),
        "시작": pd.Series([a["from"] for a in rows], dtype="object"),
        "끝": pd.Series([a["to"] for a in rows], dtype="object"),
        "숙제(시간/주)": pd.Series([int(a.get("homework", 2)) for a in rows], dtype="int64"),
        "숙제 마감": pd.Series([WD_LABEL[int(a.get("hw_day", 5))] for a in rows], dtype="object"),
    })
    edit = st.data_editor(df, num_rows="dynamic", width="stretch", hide_index=True, key=key + "acad",
        column_config={"과목": st.column_config.SelectboxColumn(options=[x["name"] for x in data["subjects"]]),
                       "수업 요일": st.column_config.TextColumn(help="예: 토,일"),
                       "시작": st.column_config.TextColumn(help="예: 13:30"),
                       "끝": st.column_config.TextColumn(help="예: 17:30"),
                       "숙제(시간/주)": st.column_config.NumberColumn(min_value=0, max_value=20, default=2),
                       "숙제 마감": st.column_config.SelectboxColumn(options=WD_LABEL, default="토요일")})
    out = []
    for _, r in edit.iterrows():
        name = str(r["이름"] or "").strip()
        if not name:
            continue
        hw = r["숙제(시간/주)"]
        out.append({"name": name, "subject": r["과목"] or "",
                    "days": [WEEKDAY.index(x.strip()) for x in str(r["수업 요일"] or "").split(",") if x.strip() in WEEKDAY],
                    "from": clean_time(r["시작"], "18:00"), "to": clean_time(r["끝"], "22:00"),
                    "homework": int(hw) if pd.notna(hw) else 2,
                    "hw_day": WD_LABEL.index(r["숙제 마감"]) if r["숙제 마감"] in WD_LABEL else 5})
    return out


def ui_file(save=True):
    """파일로 저장 / 불러오기 (웹 앱은 창을 닫으면 입력이 사라지니까)"""
    c = st.columns(2)
    if save:
        c[0].download_button("💾 내 계획 파일로 저장", json.dumps(data, ensure_ascii=False, indent=2),
                             file_name="my_planner.json", mime="application/json")
    up = c[1].file_uploader("📂 저장한 파일 불러오기", type="json", label_visibility="collapsed")
    if up is not None and st.session_state.get("loaded") != up.name + str(up.size):
        try:
            loaded = json.load(up)
            loaded.setdefault("checks", {})
            loaded["setup_done"] = True
            st.session_state.data = loaded
            st.session_state.loaded = up.name + str(up.size)
            st.rerun()
        except ValueError:
            c[1].error("이 파일은 플래너 파일이 아니야.")


st.title("시험·수행 플래너")
st.caption("시험 전날까지 1시간 단위로 자동 배치 · 파이썬(Streamlit)으로 만든 웹 앱")

# =====================================================================
#  A. 시작 설정 (처음 열었을 때)
# =====================================================================
if not data.get("setup_done"):
    step = st.session_state.step
    st.progress(step / len(STEPS), text=f"시작 설정 {step}/{len(STEPS)} · {STEPS[step - 1]}")

    if step == 1:
        st.subheader("1. 언제부터 계획을 짤까?")
        start_in = ui_start("w")
        st.caption("계획은 시작일부터 **첫 시험 전날**까지 짜여.")
        if st.button("다음 →", type="primary"):
            data["start"] = start_in.isoformat()
            go(2)
        st.divider()
        st.markdown("이미 저장해 둔 파일이 있거나, 먼저 구경만 하고 싶으면:")
        ui_file(save=False)
        if st.button("예시로 채워 보기 (신일고 1학년 기말 예시)"):
            st.session_state.data = fresh(SAMPLE)
            st.rerun()

    elif step == 2:
        st.subheader("2. 생활 시간 (공부를 넣지 않는 시간)")
        life = ui_life("w")
        c = st.columns([1, 1, 6])
        if c[0].button("← 이전"):
            data["settings"].update(life); go(1)
        if c[1].button("다음 →", type="primary"):
            data["settings"].update(life); go(3)

    elif step == 3:
        st.subheader("3. 과목 · 시험 일정 · 시험 범위")
        subs = ui_subjects("w")
        c = st.columns([1, 1, 6])
        if c[0].button("← 이전"):
            data["subjects"] = subs; go(2)
        if c[1].button("다음 →", type="primary"):
            if not any(to_date(x["exam"]) for x in subs):
                st.error("시험 날짜가 있는 과목을 하나 이상 넣어 줘.")
            else:
                data["subjects"] = subs; go(4)

    elif step == 4:
        st.subheader("4. 과목 순위 정하기")
        ui_rank("w")
        c = st.columns([1, 1, 6])
        if c[0].button("← 이전"):
            go(3)
        if c[1].button("다음 →", type="primary"):
            go(5)

    elif step == 5:
        st.subheader("5. 학원 (있으면)")
        acads = ui_academies("w")
        c = st.columns([1, 1, 6])
        if c[0].button("← 이전"):
            data["academies"] = acads; go(4)
        if c[1].button("다음 →", type="primary"):
            data["academies"] = acads; go(6)

    else:
        st.subheader("6. 확인")
        start, end = plan_range(data)
        s = data["settings"]
        st.markdown(
            f"- 계획 기간: **{show(start)} ~ {show(end)}** ({(end - start).days + 1}일)\n"
            f"- 기상 {s['wake']} · 취침 {to_hhmm(bedtime(data))} · 평일 최대 {s['weekday_max']}시간 · 주말 최대 {s['weekend_max']}시간\n"
            f"- 과목 순위: " + " > ".join(x["name"] for x in data["subjects"]) + "\n"
            f"- 학원 {len(data['academies'])}개" + (": " + ", ".join(a["name"] for a in data["academies"]) if data["academies"] else ""))
        for msg in find_issues(data):
            st.warning("확인해 줘: " + msg)
        c = st.columns([1, 2, 5])
        if c[0].button("← 이전"):
            go(5)
        if c[1].button("계획표 만들기 ✨", type="primary"):
            data["setup_done"] = True
            st.rerun()
    st.stop()                                     # 시작 설정 중에는 아래 화면을 안 그린다

# =====================================================================
#  B. 계획표 화면 (시작 설정을 끝낸 뒤)
# =====================================================================
tab_plan, tab_start, tab_subj = st.tabs(["🗓️ 시간표", "⚙️ 설정 고치기", "📚 과목·자료"])

# ---------------- 설정 고치기 탭 ----------------
with tab_start:
    st.markdown("**1. 계획 시작일**")
    start_in = ui_start("t")
    st.markdown("**2. 생활 시간**")
    life = ui_life("t")
    st.markdown("**3. 과목 · 시험 일정 · 시험 범위**")
    subs = ui_subjects("t")
    st.markdown("**4. 학원**")
    acads = ui_academies("t")
    if st.button("바꾼 내용으로 다시 만들기", type="primary"):
        data["start"] = start_in.isoformat()
        data["settings"].update(life)
        data["subjects"], data["academies"] = subs, acads
        st.rerun()
    st.divider()
    ui_file()
    if st.button("처음부터 다시 (입력 모두 지우기)"):
        st.session_state.data = fresh(EMPTY)
        st.session_state.step = 1
        st.rerun()

# ---------------- 과목·자료 탭 ----------------
with tab_subj:
    names = [s["name"] for s in data["subjects"]]
    data["career"] = st.text_input("목표 진로", data.get("career", ""))
    st.caption("위에서부터 중요한 순서야. 순위 숫자를 바꾸면 순서가 바뀌어. 시험 자료(학습지, 교과서 등)를 과목마다 넣어 줘.")
    for i, x in enumerate(data["subjects"]):
        with st.expander(f"{i + 1}순위 · {x['name']}  ({x['conf']}{', 진로 관련' if x.get('career') else ''})"):
            c = st.columns([1, 1, 2])
            new_rank = c[0].number_input("순위", 1, len(names), i + 1, key=f"rank{i}")
            x["career"] = c[1].checkbox("진로 관련 (x1.2)", bool(x.get("career")), key=f"car{i}")
            mats = pd.DataFrame(x["materials"], columns=["시험 자료", "1회독 시간", "회독 수", "팁"])
            edited = st.data_editor(mats, num_rows="dynamic", width="stretch", hide_index=True, key=f"mat{i}")
            x["materials"] = [[r["시험 자료"], float(r["1회독 시간"] or 1), int(r["회독 수"] or 1), r["팁"] or ""]
                              for _, r in edited.iterrows() if str(r["시험 자료"] or "").strip()]
            if new_rank != i + 1:
                data["subjects"].insert(new_rank - 1, data["subjects"].pop(i))
                st.rerun()

# ---------------- 시간표 탭 ----------------
with tab_plan:
    p = make_plan(data)
    weeks = (len(p["days"]) + 6) // 7
    head = st.columns([3, 2])
    head[0].subheader(f"{show(p['start'])} ~ {show(p['end'])} 시간표 ({len(p['days'])}일)")
    week = head[1].radio("주차", list(range(weeks)), format_func=lambda w: f"{w + 1}주차",
                         horizontal=True, label_visibility="collapsed")
    days = p["days"][week * 7: week * 7 + 7]
    r0, r1 = time_rows(data)
    color_of = {x["name"]: COLORS[i % len(COLORS)] for i, x in enumerate(data["subjects"])}

    # 표 만들기: 행 = 시간, 열 = 날짜
    table, colors = {}, {}
    for d in days:
        col, ccol = [], []
        for h in range(r0, r1 + 1):
            cell = d["cells"].get(h, ("off",))
            if cell[0] == "study":
                t = cell[1]
                col.append(("✓ " if cell[2] else "") + f"{t['subject']} · {t['part']}")
                ccol.append(color_of.get(t["subject"], "#475569"))
            elif cell[0] in ("fixed", "sleep"):
                col.append(cell[1]); ccol.append("fixed")
            elif cell[0] == "free":
                col.append("자유"); ccol.append("free")
            else:
                col.append(""); ccol.append("")
        key = f"{show(d['date'])} · {d['hours']}h"
        table[key], colors[key] = col, ccol
    df = pd.DataFrame(table, index=[f"{h:02d}:00" for h in range(r0, r1 + 1)])
    cdf = pd.DataFrame(colors, index=df.index)

    def paint(c):                                   # 칸 색칠하기
        if c == "fixed":
            return "background-color:#f1efeb;color:#7a756e"
        if c == "free":
            return "color:#c2bdb6"
        if c.startswith("#"):
            return f"background-color:{tint(c, 0.16)};color:#141414;font-weight:600;border-left:4px solid {c}"
        return ""
    st.dataframe(df.style.apply(lambda col: [paint(c) for c in cdf[col.name]], axis=0),
                 width="stretch", height=36 * (r1 - r0 + 2))

    # 칸 자세히 보기
    st.markdown("**칸 자세히 보기**")
    c = st.columns([2, 2, 3])
    day_pick = c[0].selectbox("날짜", list(range(len(days))), format_func=lambda i: show(days[i]["date"]))
    study_hours = [h for h, v in sorted(days[day_pick]["cells"].items()) if v[0] == "study"]
    if study_hours:
        h_pick = c[1].selectbox("시간", study_hours, format_func=lambda h: f"{h:02d}:00")
        t, done = days[day_pick]["cells"][h_pick][1], days[day_pick]["cells"][h_pick][2]
        sub = next((x for x in data["subjects"] if x["name"] == t["subject"]), None)
        with c[2]:
            st.markdown(f"**{t['subject']} · {t['part']}**  \n할 일: {t['part']} {t['step']}  \n"
                        + (f"팁: {t['tip']}  \n" if t.get("tip") else "")
                        + (f"시험 범위: {sub['range']}  \n" if sub and sub["range"] else "")
                        + f"끝낼 기한: {show(t['due'])}까지")
            key = f"{days[day_pick]['date']}|{h_pick}"
            if st.button("완료 취소" if done else "완료", key="done"):
                if done:
                    data["checks"].pop(key, None)
                else:
                    data["checks"][key] = t["key"]
                st.rerun()
    else:
        c[1].info("이 날은 공부 칸이 없어.")

    issues = find_issues(data)
    for msg in issues:
        st.warning("확인해 줘: " + msg)
    if p["short"]:
        st.warning(f"마감 전까지 {sum(h for _, h in p['short'])}시간이 부족해 (잠은 줄이지 않았어)")
    elif not issues:
        st.success("모든 할 일을 첫 시험 전까지 넣었어!")
