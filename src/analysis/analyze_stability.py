"""Evaluate indicator stability on pre-2023 observations, then describe recent changes."""
import csv
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, median, pstdev

if __package__:
    from .exam_order import presentation_key
else:
    from exam_order import presentation_key

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results"
OUT = RESULTS / "stability"
EPS = 1e-9

def read(folder, name):
    with (RESULTS / folder / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def group(rows, keys):
    result = defaultdict(list)
    for r in rows:
        result[tuple(r[k] for k in keys)].append(r)
    return result

def values(rows, index, field):
    result = {int(r[index]): float(r[field]) for r in rows}
    assert len(result) == len(rows)
    return result

def collect():
    series = []
    def add(exam, subject, metric, level, family, unit, scale, obs, time="연도", years=None):
        series.append(dict(exam=exam, subject=subject, metric=metric, level=level, family=family,
                           unit=unit, scale=scale, obs=obs, time=time, years=years,
                           aggregate=subject=="전과목 평균"))
    annual = [r for r in read("distributions", "annual") if r["수준"] != "별도"]
    for (exam, subject, metric), rs in group(annual, ("시험", "과목", "지표")).items():
        add(exam, subject, metric, rs[0]["수준"],
            "표준점수 비율" if exam in ("수능 표준점수", "LEET") else "고정 기준 비율",
            "%", 100, values(rs, "시행연도", "비율_pct"))
    bins = [r for r in read("distributions", "annual_bins")
            if r["수준"] != "별도" and (r["구간체계"] == "9등급" or r["시험"] == "공인회계사 1차")]
    def grade(r):
        return int(r["구간"].split("등급", 1)[0])
    for (exam, subject), rs in group(bins, ("시험", "과목")).items():
        by_year = group(rs, ("시행연도",))
        if rs[0]["구간체계"] == "9등급":
            specs = [("1–3등급", lambda r: grade(r) <= 3),
                     ("4–6등급", lambda r: 4 <= grade(r) <= 6),
                     ("7–9등급", lambda r: grade(r) >= 7)]
        else:
            specs = [("40점 미만", lambda r: float(r["하한"]) < 40),
                     ("40점 이상 80점 미만", lambda r: 40 <= float(r["하한"]) < 80)]
        for label, pred in specs:
            obs = {}
            for (y,), rows in by_year.items():
                n = int(rows[0]["분모"])
                assert n > 0 and all(int(r["분모"]) == n for r in rows)
                assert sum(int(r["인원"]) for r in rows) == n
                obs[int(y)] = 100 * sum(int(r["인원"]) for r in rows if pred(r)) / n
            add(exam, subject, label, rs[0]["수준"], "고정 기준 비율", "%", 100, obs)
    annual = [r for r in read("summary", "annual") if r["자료범위"] == "기본"]
    for (exam, subject, metric), rs in group(annual, ("시험", "과목", "지표")).items():
        add(exam, subject, metric, rs[0]["수준"],
            "평균(척도 범위 대비)" if metric == "평균" else "전문자격 과락률",
            "점" if metric == "평균" else "%", 980 if exam == "TOEIC L&R" else 100,
            values(rs, "시행연도", "값"))
    for (metric,), rs in group(read("summary", "dietitian_rounds"), ("지표",)).items():
        add("영양사", "전체", metric, "L2", "회차별 " + metric, "점", 220,
            values(rs, "회차", "값"), time="회차",
            years={int(r["회차"]): int(r["시행연도"]) for r in rs})
    assert len({(r["exam"], r["subject"], r["metric"]) for r in series}) == len(series)
    return series

def baseline(r):
    obs = r["obs"]
    cut = 46 if r["time"] == "회차" else 2022
    past = sorted(y for y in obs if y <= cut)
    recent = sorted(y for y in obs if y > cut)
    assert past and recent and all(math.isfinite(v) for v in obs.values())
    xs = [obs[y] for y in past]
    ds = [abs(obs[y] - obs[y-1]) for y in past if y-1 in past]
    mu, sd = mean(xs), pstdev(xs)
    vol = median(ds) if ds else math.nan
    return dict(r, past=past, recent=recent, n=len(past), pairs=len(ds), mu=mu,
                lo=min(xs), hi=max(xs), sd=sd, vol=vol, peak=max(ds, default=math.nan),
                relSd=sd*100/r["scale"], relVol=vol*100/r["scale"],
                edge=r["unit"] == "%" and (mu < 5 or mu > 95))

def eligible(r):
    return r["level"] == "L1" and not r["aggregate"] and not r["edge"] and r["n"] >= 5 and r["pairs"] >= 4

def classify(series):
    stats = [baseline(r) for r in series]
    peers = defaultdict(list)
    for r in stats:
        if eligible(r):
            peers[r["family"]].append(r)
    for r in stats:
        p = peers[r["family"]]
        r["peerN"] = len(p)
        r["peerSd"] = median(x["relSd"] for x in p) if p else math.nan
        r["peerVol"] = median(x["relVol"] for x in p) if p else math.nan
        if r["level"] != "L1" or r["n"] < 5 or r["pairs"] < 4:
            label = "기간 제한"
        elif r["aggregate"]:
            label = "종합 보조"
        elif r["edge"]:
            label = "희소·포화 보조"
        elif len(p) < 3:
            label = "비교군 부족"
        elif r["relSd"] <= r["peerSd"] + EPS and r["relVol"] <= r["peerVol"] + EPS:
            label = "저변동 후보"
        else:
            label = "보조"
        r["label"] = label
    return sorted(stats, key=lambda r: presentation_key(r["exam"], r["subject"], r["metric"]))

def fmt(x):
    if not math.isfinite(x):
        return ""
    return f"{0.0 if abs(x) < 0.0000005 else x:.6f}"

def seq(xs):
    return " ".join(map(str, xs))


def year_seq(r, observations):
    """Calendar years in observation order; repeated years represent separate rounds."""
    if r["time"] == "회차":
        return seq(r["years"][x] for x in observations)
    return seq(observations)

BASE_HEADER = ["시험","과목","지표","수준","비교군","관측단위","값단위","척도범위","과거관측","과거시행연도","관측수","연속쌍","과거평균","과거최소","과거최대","과거값표준편차","연속절대변동중앙값","연속절대변동최대","척도환산표준편차","척도환산중앙변동","비교군수","비교군표준편차중앙값","비교군연속변동중앙값","판정"]
REC_HEADER = ["시험","과목","지표","수준","관측단위","과거관측","과거시행연도","최근관측","최근시행연도","과거평균","최근평균","최근최소","최근최대","차이","차이단위","최근각값","과거중앙값동방향관측수","비교기간방향유지","관측하나제외최소차","관측하나제외최대차","관측하나제외방향유지","과거중앙변동대비","판정"]
SHAPE_HEADER = ["시험","과목","수준","구간체계","과거연속쌍_종료연도","연속쌍수","연간TVD중앙값_pp","연간TVD최대_pp","비교군수","비교군중앙TVD_pp","비교군최대TVD중앙값_pp","판정"]

def base_row(r):
    sd_round = r["time"] == "회차" and r["metric"] == "표준편차"
    return [r["exam"], r["subject"], r["metric"], r["level"], r["family"], r["time"], r["unit"],
            r["scale"], seq(r["past"]), year_seq(r, r["past"]), r["n"], r["pairs"], "" if sd_round else fmt(r["mu"]),
            *[fmt(r[k]) for k in ("lo", "hi", "sd", "vol", "peak", "relSd", "relVol")],
            r["peerN"], fmt(r["peerSd"]), fmt(r["peerVol"]), r["label"]]

def recent_row(r):
    obs, past, recent = r["obs"], r["past"], r["recent"]
    vals = [obs[y] for y in recent]
    sd_round = r["time"] == "회차" and r["metric"] == "표준편차"
    full = mean(vals) - r["mu"]
    sign = (full > 0) - (full < 0)
    pm = median(obs[y] for y in past)
    cut, end = (44, 48) if r["time"] == "회차" else (2020, 2024)
    fixed = [y for y in past if y >= cut]
    short = [y for y in recent if y <= end]
    windows = []
    for p in (past, fixed if len(fixed) == 3 else None):
        for q in (short, recent):
            if p and len(q) >= 2 and (p, q) not in windows:
                windows.append((p, q))
    def diff(p, q):
        return mean(obs[y] for y in q) - mean(obs[y] for y in p)
    omitted = [diff([x for x in p if x != y], [x for x in q if x != y])
               for p, q in windows for y in p + q]
    def status(ok):
        return "유지" if ok else "변경 가능"
    return [r["exam"], r["subject"], r["metric"], r["level"], r["time"], seq(past), year_seq(r, past), seq(recent), year_seq(r, recent),
            "" if sd_round else fmt(r["mu"]), "" if sd_round else fmt(mean(vals)),
            fmt(min(vals)), fmt(max(vals)), "" if sd_round else fmt(full),
            "%p" if r["unit"] == "%" else "점", seq(fmt(v) for v in vals),
            "" if sd_round or not sign else sum((v-pm)*sign > EPS for v in vals),
            "" if sd_round or not sign else status(all(diff(p,q)*sign > EPS for p,q in windows)),
            "" if sd_round else fmt(min(omitted)), "" if sd_round else fmt(max(omitted)),
            "" if sd_round or not sign else status(all(d*sign > EPS for d in omitted)),
            "" if sd_round or r["level"] != "L1" or not r["vol"] > 0 else fmt(abs(full)/r["vol"]),
            r["label"]]

def distribution_rows():
    raw = [r for r in read("distributions", "annual_tvd") if int(r["시행연도"]) <= 2022]
    groups = []
    for (exam, subject, level, grid), rs in group(raw, ("시험", "과목", "수준", "구간체계")).items():
        vals = [float(r["TVD_pp"]) for r in rs]
        groups.append(dict(exam=exam, subject=subject, level=level, grid=grid,
                           years=sorted(int(r["시행연도"]) for r in rs), vals=vals,
                           typ=median(vals), peak=max(vals)))
    peers = defaultdict(list)
    for r in groups:
        if r["level"] == "L1" and r["subject"] != "전과목 평균" and len(r["vals"]) >= 4:
            peers[r["grid"]].append(r)
    result = []
    for r in sorted(groups, key=lambda x: presentation_key(x["exam"], x["subject"], grid=x["grid"])):
        p = peers[r["grid"]]
        mt = median(x["typ"] for x in p) if p else math.nan
        mp = median(x["peak"] for x in p) if p else math.nan
        if r["level"] != "L1" or len(r["vals"]) < 4:
            label = "기간 제한"
        elif r["subject"] == "전과목 평균":
            label = "종합 보조"
        elif len(p) < 3:
            label = "비교군 부족"
        elif r["typ"] <= mt + EPS and r["peak"] <= mp + EPS:
            label = "저변동 후보"
        else:
            label = "보조"
        result.append([r["exam"], r["subject"], r["level"], r["grid"], seq(r["years"]), len(r["vals"]),
                       fmt(r["typ"]), fmt(r["peak"]), len(p), fmt(mt), fmt(mp), label])
    return result

def save(name, header, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)

def main():
    stats = classify(collect())
    save("indicator_stability.csv", BASE_HEADER, [base_row(r) for r in stats])
    save("recent_changes.csv", REC_HEADER, [recent_row(r) for r in stats])
    save("distribution_stability.csv", SHAPE_HEADER, distribution_rows())

if __name__ == "__main__":
    main()
