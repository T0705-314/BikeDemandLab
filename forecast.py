"""Weekly rolling-origin evaluation for Capital Bikeshare. Run with Python 3.11+."""
import csv
import math
from datetime import date, timedelta
from io import TextIOWrapper
from zipfile import ZipFile

import numpy as np

from source import ROOT, archive

FIRST_TEST = date(2012, 1, 2)
METHODS = ("last_week", "four_weeks", "ridge")
PENALTY = 10.0
RESULTS = ROOT / "results"


def read_daily(path):
    with ZipFile(path) as source, source.open("day.csv") as f:
        rows = list(csv.DictReader(TextIOWrapper(f, encoding="ascii")))
    days = [date.fromisoformat(r["dteday"]) for r in rows]
    if len(days) != 731 or days != [date(2011, 1, 1) + timedelta(days=i) for i in range(731)]:
        raise ValueError("Expected one row per day in 2011 and 2012.")
    y = np.array([int(row["cnt"]) for row in rows], dtype=float)
    if any(int(r["casual"]) + int(r["registered"]) != y[i] for i, r in enumerate(rows)):
        raise ValueError("Daily counts do not balance.")
    # The only covariate beyond the counts is the preannounced holiday calendar.
    holiday = [int(r["holiday"]) for r in rows]
    return days, holiday, y


def features(days, holiday, history, start):
    """Seven design rows for a Monday forecast. Only the prefix before Monday is accepted."""
    if len(history) != start or start < 28 or days[start].weekday() != 0:
        raise ValueError("Expected four complete weeks or more, ending on Sunday.")
    weeks = np.asarray(history[-28:], dtype=float).reshape(4, 7)
    result = []
    for h in range(7):
        i = start + h
        angle = 2 * math.pi * i / 365.25
        result.append([
            i / 365.25, math.sin(angle), math.cos(angle),
            math.sin(2 * angle), math.cos(2 * angle), holiday[i],
            *[int(h == dow) for dow in range(1, 7)],
            weeks[-1, h], weeks[:, h].mean(), weeks[-1].mean(), weeks.mean(),
        ])
    return np.asarray(result)


def predict(train_x, train_y, future_x):
    """Standardize using the training fold only. The intercept is unpenalized."""
    mean = train_x.mean(axis=0)
    scale = train_x.std(axis=0)
    scale[scale < 1e-10] = 1.0
    x = (train_x - mean) / scale
    offset = train_y.mean()
    coef = np.linalg.solve(x.T @ x + PENALTY * np.eye(x.shape[1]), x.T @ (train_y - offset))
    return np.maximum(0, offset + (future_x - mean) / scale @ coef)


def backtest(days, holidays, y):
    xs, ys, records = [], [], []
    for i, origin in enumerate(days):
        if origin.weekday() != 0 or i < 28 or i + 7 > len(days):
            continue
        x = features(days, holidays, y[:i], i)
        if origin >= FIRST_TEST:
            predictions = {
                "last_week": y[i-7:i],
                "four_weeks": y[i-28:i].reshape(4, 7).mean(axis=0),
                "ridge": predict(np.vstack(xs), np.concatenate(ys), x),
            }
            for h in range(7):
                records.append({
                    "origin": origin.isoformat(), "date": days[i+h].isoformat(),
                    "horizon": h+1, "holiday": holidays[i+h], "actual": int(y[i+h]),
                    **{k: round(float(v[h]), 6) for k, v in predictions.items()},
                })
        # This week's labels become part of training only AFTER issuing all seven forecasts.
        xs.append(x)
        ys.append(y[i:i+7])
    return records


def compare(rows):
    actual = np.array([r["actual"] for r in rows])
    week_count = len(actual) // 7
    if not week_count or len(actual) % 7 or actual.sum() <= 0:
        raise ValueError("Metrics need complete weeks with positive demand in aggregate.")
    errors = {m: np.array([r[m] for r in rows]) - actual for m in METHODS}
    baseline = np.abs(errors["last_week"]).reshape(-1, 7).mean(axis=1)
    out = []
    for m, err in errors.items():
        abs_err = np.abs(err)
        by_week = abs_err.reshape(-1, 7).mean(axis=1)
        out.append({
            "model": m, "days": len(actual), "weeks": week_count,
            "mae": round(float(abs_err.mean()), 4),
            "wape_pct": round(float(100 * abs_err.sum() / actual.sum()), 4),
            "bias": round(float(err.mean()), 4),
            "wins_vs_last_week": int(np.sum(by_week < baseline)),
            "p90_abs_error": round(float(np.quantile(abs_err, .9)), 4),
        })
    return out


def write(name, rows):
    RESULTS.mkdir(exist_ok=True)
    with (RESULTS / name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    rows = backtest(*read_daily(archive()))
    if len(rows) != 364 or len({r["date"] for r in rows}) != 364:
        raise ValueError("Expected 52 complete non-overlapping forecast weeks.")
    summary = compare(rows)
    write("daily.csv", rows)
    write("metrics.csv", summary)
    for row in summary:
        print(row)


if __name__ == "__main__":
    main()
