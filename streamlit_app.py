# =====================================================================
#  시험·수행 플래너 (파이썬 Streamlit 웹 버전)
#  - 파이썬만으로 만든 웹 앱. HTML을 직접 쓰지 않는다.
#  - 실행: 명령 창에서  streamlit run streamlit_app.py
#  - 계산(1~3번)은 PC 버전 planner_app.py 와 똑같고, 화면(4번)만 Streamlit으로 바꿨다.
# =====================================================================
import json
import os
from datetime import date, timedelta

import pandas as pd
import streamlit as st

WEEKDAY = ["월", "화", "수", "목", "금", "토", "일"]
COLORS = ["#2563eb", "#c8371e", "#7c3aed", "#0e8a7a", "#b7791f", "#db2777", "#475569", "#4d7c0f", "#0369a1"]
CONF_RATE = {"쉬워함": 0.8, "보통": 1.0, "어려워함": 1.25}
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "planner_web_data.json")


# ---------------------------------------------------------------------
# 1. 처음 데이터 (planner_data.json 이 없을 때 사용)
# ---------------------------------------------------------------------
DEFAULT = {
    "start": "2026-11-23",
    "career": "컴공",
    "settings": {
        "wake": "07:15", "sleep": 7.25,
        "school_from": "08:00", "school_to": "16:30",
        "weekday_start": "17:00", "weekend_start": "09:00",
        "dinner_from": "18:30", "dinner_to": "19:10",
        "lunch_from": "12:00", "lunch_to": "13:00",
        "weekday_max": 4, "weekend_max": 8,
    },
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
}


def load_data():
    try:
        with open(DATA_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return json.loads(json.dumps(DEFAULT))       # 깊은 복사


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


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
# ---------------------------------------------------------------------
st.set_page_config(page_title="시험·수행 플래너", page_icon="🗓️", layout="wide")
st.markdown("""<style>
.block-container{padding-top:1.6rem;max-width:1240px}
h1{letter-spacing:-.02em}
</style>""", unsafe_allow_html=True)            # 여백만 조금 다듬는 한 줄

if "data" not in st.session_state:              # 처음 열 때 저장된 데이터 불러오기
    st.session_state.data = load_data()
data = st.session_state.data
names = [s["name"] for s in data["subjects"]]
WD_LABEL = [w + "요일" for w in WEEKDAY]

st.title("시험·수행 플래너")
st.caption("시험 전날까지 1시간 단위로 자동 배치 · 파이썬(Streamlit)으로 만든 웹 앱")

tab_plan, tab_start, tab_subj = st.tabs(["🗓️ 시간표", "⚙️ 시작 설정", "📚 과목·자료"])

# ---------------- 시작 설정 탭 ----------------
with tab_start:
    st.subheader("계획표 만들기 전에 5가지만 정하자")
    s = data["settings"]

    st.markdown("**1. 계획 시작일**")
    start_in = st.date_input("시작일", to_date(data["start"]) or date.today(), format="YYYY-MM-DD")

    st.markdown("**2. 고정 일정** (공부를 넣지 않는 시간)")
    tm = lambda key: pd.to_datetime(s[key], format="%H:%M").time()
    c = st.columns(4)
    school_from = c[0].time_input("등교", tm("school_from"))
    school_to = c[1].time_input("하교", tm("school_to"))
    wd_start = c[2].time_input("평일 공부 시작", tm("weekday_start"))
    we_start = c[3].time_input("주말 공부 시작", tm("weekend_start"))
    c = st.columns(4)
    wake = c[0].time_input("일어나는 시간", tm("wake"))
    sleep = c[1].number_input("자는 시간(시간)", 6.0, 10.0, float(s["sleep"]), 0.25)
    wd_max = c[2].number_input("평일 최대 공부(시간)", 1, 10, int(s["weekday_max"]))
    we_max = c[3].number_input("주말 최대 공부(시간)", 1, 14, int(s["weekend_max"]))

    st.markdown("학원")
    acad_df = pd.DataFrame([{
        "이름": a["name"], "과목": a.get("subject", ""), "시작": a["from"], "끝": a["to"],
        "숙제(시간/주)": int(a.get("homework", 2)), "숙제 마감": WD_LABEL[int(a.get("hw_day", 5))],
        "수업 요일": ",".join(WEEKDAY[d] for d in a["days"])} for a in data["academies"]])
    acad_edit = st.data_editor(acad_df, num_rows="dynamic", use_container_width=True, hide_index=True,
        column_config={"과목": st.column_config.SelectboxColumn(options=names),
                       "숙제 마감": st.column_config.SelectboxColumn(options=WD_LABEL),
                       "수업 요일": st.column_config.TextColumn(help="예: 토,일")})

    st.markdown("**3~5. 과목별 난이도·막판 / 시험 일정 / 시험 범위**")
    exam_df = pd.DataFrame([{
        "과목": x["name"], "난이도": x["conf"], "막판(마지막 주만)": bool(x.get("cram")),
        "시험 날짜": to_date(x["exam"]), "교시": str(x["period"]), "시험 범위": x["range"]} for x in data["subjects"]])
    exam_edit = st.data_editor(exam_df, use_container_width=True, hide_index=True, disabled=["과목"],
        column_config={"난이도": st.column_config.SelectboxColumn(options=list(CONF_RATE)),
                       "시험 날짜": st.column_config.DateColumn(format="YYYY-MM-DD"),
                       "시험 범위": st.column_config.TextColumn(width="large")})

    if st.button("계획표 만들기", type="primary"):
        hm = lambda t: t.strftime("%H:%M")
        data["start"] = start_in.isoformat()
        s.update({"school_from": hm(school_from), "school_to": hm(school_to), "weekday_start": hm(wd_start),
                  "weekend_start": hm(we_start), "wake": hm(wake), "sleep": float(sleep),
                  "weekday_max": int(wd_max), "weekend_max": int(we_max)})
        data["academies"] = [{
            "name": r["이름"] or "학원", "subject": r["과목"] or "", "from": r["시작"], "to": r["끝"],
            "homework": int(r["숙제(시간/주)"] or 2), "hw_day": WD_LABEL.index(r["숙제 마감"]) if r["숙제 마감"] in WD_LABEL else 5,
            "days": [WEEKDAY.index(x.strip()) for x in str(r["수업 요일"] or "").split(",") if x.strip() in WEEKDAY]}
            for _, r in acad_edit.iterrows() if str(r["이름"] or "").strip()]
        for x, (_, r) in zip(data["subjects"], exam_edit.iterrows()):
            x["conf"], x["cram"] = r["난이도"], bool(r["막판(마지막 주만)"])
            x["exam"] = r["시험 날짜"].isoformat() if pd.notna(r["시험 날짜"]) else ""
            x["period"], x["range"] = str(r["교시"] or ""), str(r["시험 범위"] or "")
        save_data(data)
        st.success("저장했어! 시간표 탭을 눌러 봐.")

# ---------------- 과목·자료 탭 ----------------
with tab_subj:
    data["career"] = st.text_input("목표 진로", data.get("career", ""))
    st.caption("위에서부터 중요한 순서야. 순위 숫자를 바꾸면 순서가 바뀌어.")
    for i, x in enumerate(data["subjects"]):
        with st.expander(f"{i + 1}순위 · {x['name']}  ({x['conf']}{', 진로 관련' if x.get('career') else ''})"):
            c = st.columns([1, 1, 2])
            new_rank = c[0].number_input("순위", 1, len(names), i + 1, key=f"rank{i}")
            x["career"] = c[1].checkbox("진로 관련 (x1.2)", bool(x.get("career")), key=f"car{i}")
            mats = pd.DataFrame(x["materials"], columns=["시험 자료", "1회독 시간", "회독 수", "팁"])
            edited = st.data_editor(mats, num_rows="dynamic", use_container_width=True, hide_index=True, key=f"mat{i}")
            x["materials"] = [[r["시험 자료"], float(r["1회독 시간"] or 1), int(r["회독 수"] or 1), r["팁"] or ""]
                              for _, r in edited.iterrows() if str(r["시험 자료"] or "").strip()]
            if new_rank != i + 1:
                data["subjects"].insert(new_rank - 1, data["subjects"].pop(i))
                save_data(data)
                st.rerun()
    if st.button("과목 저장", type="primary"):
        save_data(data)
        st.success("저장했어!")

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
                 use_container_width=True, height=36 * (r1 - r0 + 2))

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
                save_data(data)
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
