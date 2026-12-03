COURSE = "425"
NETID = "kfbremer"

# Login analysis audit bot.
#
# Run with:  python bot.py
# Every analysis lives in its own function below. main() calls them in order
# and rewrites FACTS.md from scratch, so the whole analysis can be reproduced
# by running this one script. Never hand-edit FACTS.md.

from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # draw charts to files, no screen needed
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).parent / "data"
LOGIN_FILE = DATA_DIR / "login_log.csv.gz"
EMPLOYEE_FILE = DATA_DIR / "employee_data.csv"
FACTS_FILE = Path(__file__).parent / "FACTS.md"
CHART_DIR = Path(__file__).parent / "charts"
WEEKDAY_CHART = CHART_DIR / "logins_by_weekday.png"
EMPLOYEE_LOGINS_FILE = Path(__file__).parent / "employee_logins.csv"
FAILURE_RATE_CHART = CHART_DIR / "top15_failure_rates.png"
TOP_N_FAILURE_RATES = 15
POST_TERMINATION_FILE = Path(__file__).parent / "post_termination_logins.csv"
INACTIVE_AS_OF = pd.Timestamp("2022-12-01")
INACTIVE_DAYS = 30
MISSING_ENTRIES_FILE = Path(__file__).parent / "missing_log_entries.csv"
TOP_N_CANDIDATES = 10
HOLIDAYS = {
    "Memorial Day": pd.Timestamp("2022-05-30"),
    "Independence Day": pd.Timestamp("2022-07-04"),
    "Labor Day": pd.Timestamp("2022-09-05"),
    "Thanksgiving": pd.Timestamp("2022-11-24"),
}
HOLIDAY_FILE = Path(__file__).parent / "holiday_summary.csv"
HOLIDAY_CHART = CHART_DIR / "holiday_actual_vs_expected.png"
DISTANCE_FLAGS_FILE = Path(__file__).parent / "distance_flags.csv"
DISTANCE_CHART = CHART_DIR / "travel_distance_vs_time.png"
MIN_FLAG_MILES = 100
MAX_PLAUSIBLE_MPH = 500
EARTH_RADIUS_MILES = 3958.8
LONG_DISTANCE_MILES = 1000
LONG_DISTANCE_MAX_HOURS = 12
IMPOSSIBLE_LABEL = "Potentially impossible travel"
UNUSUAL_LABEL = "Unusual long-distance travel"
FOCUS_USER = "EJeanneau51"
FOCUS_DATE = pd.Timestamp("2022-07-04")
BURST_CHART = CHART_DIR / "ejeanneau51_july4_by_hour.png"
WEEKDAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday",
                 "Friday", "Saturday", "Sunday"]


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------

def load_logins():
    """Read every login attempt. No rows are dropped or de-duplicated:
    each LogEntry is treated as a separate attempt."""
    logins = pd.read_csv(
        LOGIN_FILE,
        dtype={"LogEntry": "int64", "UserName": "string", "IPAddress": "string",
               "State": "string", "Country": "string", "LoginSuccess": "string"},
    )
    logins["Date"] = pd.to_datetime(logins["Date"], format="%Y-%m-%d")
    logins["Timestamp"] = pd.to_datetime(
        logins["Date"].dt.strftime("%Y-%m-%d") + " " + logins["LoginTime"],
        format="%Y-%m-%d %H:%M:%S",
    )
    return logins


def load_employees():
    """Read the employee list. Blank dates stay null (NaT); nothing is filled in.
    A blank EndDate means the person is still employed."""
    employees = pd.read_csv(EMPLOYEE_FILE, dtype="string")
    for col in ["StartDate", "EndDate"]:
        employees[col] = pd.to_datetime(employees[col], format="%m/%d/%Y")
    return employees


# ---------------------------------------------------------------------------
# Analyses
# ---------------------------------------------------------------------------

def flag_employee_date_issues(employees):
    """Add flag columns for employees whose dates are missing or inconsistent.
    Flagged employees are kept; their dates are not changed or guessed."""
    employees = employees.copy()
    employees["Flag_MissingStartDate"] = employees["StartDate"].isna()
    employees["Flag_EndBeforeStart"] = employees["EndDate"] < employees["StartDate"]
    employees["Flag_DateQualityIssue"] = (
        employees["Flag_MissingStartDate"] | employees["Flag_EndBeforeStart"]
    )
    return employees


def basic_questions(logins, employees):
    """Part 2: Basic Questions.

    a. Total login attempts (every row, including the 325 identical ones).
    b. Percent of all attempts that failed, rounded to 2 decimals.
    c. Attempts by day of the week, Monday to Sunday.
    d. Average attempts per employee per active day:
       numerator   = attempts by usernames in the employee file
       denominator = number of distinct (employee, date) pairs with at least
                     one attempt, success or failure. Days with no attempts are
                     not counted. "Admin" is not in the employee file, so its
                     attempts are left out of both.
    """
    total = len(logins)
    failures = int((logins["LoginSuccess"] == "Failure").sum())

    by_weekday = (
        logins["Date"].dt.day_name()
        .value_counts()
        .reindex(WEEKDAY_ORDER, fill_value=0)
    )

    employee_logins = logins[logins["UserName"].isin(employees["UserName"])]
    active_days = employee_logins[["UserName", "Date"]].drop_duplicates()

    return {
        "total_attempts": total,
        "failed_attempts": failures,
        "failure_pct": round(failures / total * 100, 2),
        "by_weekday": by_weekday,
        "employee_attempts": len(employee_logins),
        "employee_active_days": len(active_days),
        "employees_with_logins": employee_logins["UserName"].nunique(),
        "avg_per_employee_active_day": round(len(employee_logins) / len(active_days), 2),
    }


def chart_logins_by_weekday(by_weekday):
    """Save a column chart of attempts by weekday to charts/logins_by_weekday.png."""
    CHART_DIR.mkdir(exist_ok=True)
    text, muted, grid, blue = "#191919", "#666666", "#e5e5e5", "#257de0"

    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    fig.patch.set_facecolor("white")
    labels = [day[:3] for day in by_weekday.index]
    bars = ax.bar(labels, by_weekday.values, width=0.55, color=blue, zorder=2)
    for bar, value in zip(bars, by_weekday.values):
        ax.annotate(f"{value:,}", (bar.get_x() + bar.get_width() / 2, value),
                    xytext=(0, 4), textcoords="offset points",
                    ha="center", va="bottom", fontsize=9, color=text)

    ax.set_title("Login attempts by day of the week", loc="left",
                 fontsize=12, color=text, pad=14)
    ax.yaxis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(lambda v, _: f"{v/1000:,.0f}K" if v else "0"))
    ax.grid(axis="y", color=grid, linewidth=1, zorder=0)
    for side in ["top", "right", "left"]:
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(grid)
    ax.tick_params(colors=muted, length=0)
    ax.set_ylim(0, by_weekday.max() * 1.12)

    fig.tight_layout()
    fig.savefig(WEEKDAY_CHART, facecolor="white")
    plt.close(fig)


def employee_login_counts(logins, employees):
    """Part 3: successful and failed login totals for every employee.

    Left join: every employee in employee_data.csv gets one row, whether or
    not they appear in the login log. Usernames that are not employees
    (e.g. "Admin") are not included.

    An employee with no attempts gets 0 in the two count columns, because
    counting zero matching rows gives a true count of 0. The 0 fill applies
    only to these two count columns; no other missing value is filled.
    """
    counts = (
        logins.groupby(["UserName", "LoginSuccess"]).size()
        .unstack(fill_value=0)
        .reindex(columns=["Success", "Failure"], fill_value=0)
        .rename(columns={"Success": "SuccessfulLogins", "Failure": "FailedLogins"})
        .reset_index()
    )
    table = employees[["UserName", "FirstName", "LastName"]].merge(
        counts, on="UserName", how="left", validate="one_to_one"
    )
    no_logins = table["SuccessfulLogins"].isna() & table["FailedLogins"].isna()
    count_cols = ["SuccessfulLogins", "FailedLogins"]
    table[count_cols] = table[count_cols].fillna(0).astype("int64")

    table["EmployeeName"] = table["FirstName"] + " " + table["LastName"]
    table = table[["UserName", "EmployeeName", "SuccessfulLogins", "FailedLogins"]]
    table = table.sort_values(
        ["SuccessfulLogins", "UserName"], ascending=[False, True],
        kind="mergesort", ignore_index=True,
    )
    table.to_csv(EMPLOYEE_LOGINS_FILE, index=False)

    return {
        "rows": len(table),
        "employees_with_logins": int((~no_logins).sum()),
        "employees_no_logins": int(no_logins.sum()),
        "successful_total": int(table["SuccessfulLogins"].sum()),
        "failed_total": int(table["FailedLogins"].sum()),
    }


def username_failure_rates(logins, employees):
    """Part 3: failure rate for every username in the login log.

    Includes every username with at least one attempt, whether or not it is
    in the employee file (so "Admin" is included). Every username here has at
    least one attempt, so the denominator is never zero.

    FailureRate = FailedAttempts / TotalAttempts
    Sorted by FailureRate descending; ties broken by UserName A to Z.
    """
    rates = (
        logins.assign(IsFailure=logins["LoginSuccess"] == "Failure")
        .groupby("UserName")
        .agg(TotalAttempts=("IsFailure", "size"), FailedAttempts=("IsFailure", "sum"))
        .reset_index()
    )
    rates["FailureRate"] = rates["FailedAttempts"] / rates["TotalAttempts"]
    rates["InEmployeeFile"] = rates["UserName"].isin(employees["UserName"])
    rates = rates.sort_values(
        ["FailureRate", "UserName"], ascending=[False, True],
        kind="mergesort", ignore_index=True,
    )
    return {
        "usernames": len(rates),
        "top": rates.head(TOP_N_FAILURE_RATES),
    }


def chart_top_failure_rates(top, overall_failure_pct):
    """Save a horizontal bar chart of the top failure rates.

    Bars for usernames not in the employee file are orange; employees are
    blue. A gray reference line marks the failure rate across all attempts.
    """
    CHART_DIR.mkdir(exist_ok=True)
    text, muted, grid = "#191919", "#666666", "#e5e5e5"
    employee_color, other_color, reference = "#257de0", "#f47230", "#8c8c8c"

    data = top.iloc[::-1]  # highest rate at the top of the chart
    pct = data["FailureRate"] * 100
    colors = [employee_color if e else other_color for e in data["InEmployeeFile"]]

    fig, ax = plt.subplots(figsize=(8, 6.5), dpi=150)
    fig.patch.set_facecolor("white")
    bars = ax.barh(data["UserName"], pct, height=0.6, color=colors, zorder=2)
    for bar, value in zip(bars, pct):
        ax.annotate(f"{value:.2f}%", (value, bar.get_y() + bar.get_height() / 2),
                    xytext=(4, 0), textcoords="offset points",
                    ha="left", va="center", fontsize=8.5, color=text)

    ax.axvline(overall_failure_pct, color=reference, linewidth=1, zorder=3)
    ax.annotate(f"All attempts: {overall_failure_pct:.2f}%",
                (overall_failure_pct, len(data) - 0.4), xytext=(4, 0),
                textcoords="offset points", ha="left", va="bottom",
                fontsize=8.5, color=muted)

    ax.set_title(f"Top {len(data)} usernames by login failure rate", loc="left",
                 fontsize=12, color=text, pad=14)
    ax.set_xlim(0, 112)
    ax.xaxis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.grid(axis="x", color=grid, linewidth=1, zorder=0)
    for side in ["top", "right", "bottom"]:
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color(grid)
    ax.tick_params(colors=muted, length=0)
    ax.tick_params(axis="y", labelcolor=text)

    handles = [
        matplotlib.patches.Patch(color=employee_color, label="In employee file"),
        matplotlib.patches.Patch(color=other_color, label="Not in employee file"),
    ]
    ax.legend(handles=handles, loc="lower right", frameon=False,
              fontsize=8.5, labelcolor=text)

    fig.tight_layout()
    fig.savefig(FAILURE_RATE_CHART, facecolor="white")
    plt.close(fig)


def post_termination_logins(logins, employees):
    """Part 3: every login dated one day or more after the employee's EndDate.

    Inner join: only login rows whose UserName is in the employee file.
    Employees with a blank (null) EndDate are still employed; comparing a
    null date is never true, so their logins are never selected. Logins on
    the EndDate itself are not counted (0 days after, not 1 or more).
    """
    joined = logins.merge(
        employees, on="UserName", how="inner", validate="many_to_one"
    )
    after_end = joined[(joined["Date"] - joined["EndDate"]).dt.days >= 1]

    table = pd.DataFrame({
        "LogEntry": after_end["LogEntry"],
        "UserName": after_end["UserName"],
        "EmployeeName": after_end["FirstName"] + " " + after_end["LastName"],
        "EndDate": after_end["EndDate"],
        "LoginDate": after_end["Date"],
        "LoginSuccess": after_end["LoginSuccess"],
        "DateQualityIssue": after_end["Flag_DateQualityIssue"],
    }).sort_values("LogEntry", ignore_index=True)

    table[["LogEntry", "EmployeeName", "EndDate", "LoginDate", "LoginSuccess"]].to_csv(
        POST_TERMINATION_FILE, index=False, date_format="%Y-%m-%d"
    )

    by_employee = (
        table.groupby(["UserName", "EmployeeName", "EndDate", "DateQualityIssue"])
        .agg(
            Logins=("LogEntry", "size"),
            Successful=("LoginSuccess", lambda s: int((s == "Success").sum())),
            Failed=("LoginSuccess", lambda s: int((s == "Failure").sum())),
            FirstLoginAfterEnd=("LoginDate", "min"),
            LastLoginAfterEnd=("LoginDate", "max"),
        )
        .reset_index()
        .sort_values("UserName", ignore_index=True)
    )
    on_end_date = joined[joined["Date"] == joined["EndDate"]]

    return {
        "rows": len(table),
        "successful": int((table["LoginSuccess"] == "Success").sum()),
        "failed": int((table["LoginSuccess"] == "Failure").sum()),
        "by_employee": by_employee,
        "on_end_date_logins": len(on_end_date),
        "on_end_date_employees": on_end_date["UserName"].nunique(),
    }


def inactive_employees(logins, employees):
    """Part 3: current employees whose last login was 30+ days before 2022-12-01.

    "Not terminated" = EndDate is blank (null). Inner join: only current
    employees with at least one login attempt are considered. LastLoginDate
    is the latest Date of any attempt, successful or failed.
    TimeToLogin = days from LastLoginDate to 2022-12-01 (a positive number).
    """
    current = employees[employees["EndDate"].isna()]
    last_login = (
        logins.groupby("UserName")["Date"].max().rename("LastLoginDate").reset_index()
    )
    joined = current.merge(last_login, on="UserName", how="inner", validate="one_to_one")
    joined["TimeToLogin"] = (INACTIVE_AS_OF - joined["LastLoginDate"]).dt.days

    table = (
        joined.loc[joined["TimeToLogin"] >= INACTIVE_DAYS,
                   ["UserName", "LastLoginDate", "TimeToLogin", "Flag_DateQualityIssue"]]
        .sort_values(["TimeToLogin", "UserName"], ascending=[False, True],
                     kind="mergesort", ignore_index=True)
    )
    return {
        "current_employees": len(current),
        "current_with_logins": len(joined),
        "current_without_logins": len(current) - len(joined),
        "table": table,
    }


def non_employee_logins(logins, employees):
    """Part 3: login attempts whose UserName is not in the employee file.

    Anti-join: keep log rows with no matching employee. Failures are broken
    down by the Country recorded on each attempt; a blank Country would be
    shown as "(blank)", not dropped.
    """
    unmatched = logins[~logins["UserName"].isin(employees["UserName"])]
    failures = unmatched[unmatched["LoginSuccess"] == "Failure"]
    by_country = (
        failures["Country"].fillna("(blank)")
        .value_counts()
        .rename_axis("Country")
        .reset_index(name="FailedAttempts")
        .sort_values(["FailedAttempts", "Country"], ascending=[False, True],
                     kind="mergesort", ignore_index=True)
    )
    return {
        "attempts": len(unmatched),
        "usernames": unmatched["UserName"].value_counts(),
        "successful": int((unmatched["LoginSuccess"] == "Success").sum()),
        "failed": len(failures),
        "failures_by_country": by_country,
    }


def missing_log_entries(logins):
    """Part 4: every LogEntry number missing between the lowest and highest ID.

    LogEntry should rise by exactly 1 per attempt. Any number in that range
    that does not appear in the log is missing. A "gap" is a run of one or
    more consecutive missing numbers; each gap is described by the log rows
    just before and just after it.
    """
    ordered = logins.sort_values("LogEntry", ignore_index=True)
    ids = ordered["LogEntry"]
    full_range = pd.RangeIndex(ids.min(), ids.max() + 1)
    missing = full_range.difference(pd.Index(ids))

    pd.DataFrame({"MissingLogEntry": missing}).to_csv(MISSING_ENTRIES_FILE, index=False)

    step = ids.diff()
    after_gap = ordered[step > 1]
    before_gap = ordered.loc[after_gap.index - 1]
    gaps = pd.DataFrame({
        "FirstMissing": before_gap["LogEntry"].to_numpy() + 1,
        "MissingCount": (after_gap["LogEntry"].to_numpy()
                         - before_gap["LogEntry"].to_numpy() - 1),
        "Date": before_gap["Date"].to_numpy(),
        "TimeBefore": before_gap["Timestamp"].to_numpy(),
        "TimeAfter": after_gap["Timestamp"].to_numpy(),
    })
    by_date = (
        gaps.groupby("Date")
        .agg(Gaps=("FirstMissing", "size"), MissingEntries=("MissingCount", "sum"),
             FirstGapAfter=("TimeBefore", "min"), LastGapBefore=("TimeAfter", "max"))
        .reset_index()
    )
    return {
        "first_id": int(ids.min()),
        "last_id": int(ids.max()),
        "missing": missing,
        "gaps": gaps,
        "gap_sizes": gaps["MissingCount"].value_counts().sort_index(),
        "by_date": by_date,
    }


def deletion_candidates(logins, missing):
    """Part 4: screen usernames that could have deleted the missing records.

    The deleted rows themselves are gone, so this cannot name who they
    belonged to. Instead it asks: who was present every time deletions
    happened? For each username it counts, over the dates with gaps:
      - GapDaysActive: dates with any attempt
      - GapDaysLoggedInBeforeFirstGap: dates with a successful login at or
        before the first gap of that day (logged in before deletions began)
    Ranked by the second count, then the first, then UserName.

    Limitations: the timestamps around a gap show where in the sequence
    records are missing, not when they were deleted; deletion could have
    happened later. This screen assumes deletions happened on the gap dates,
    and it identifies potential candidates only. It does not prove who, if
    anyone, deleted records.
    """
    first_gap = missing["by_date"].set_index("Date")["FirstGapAfter"]
    on_gap_days = logins[logins["Date"].isin(first_gap.index)]
    before_first_gap = on_gap_days[
        (on_gap_days["LoginSuccess"] == "Success")
        & (on_gap_days["Timestamp"] <= on_gap_days["Date"].map(first_gap))
    ]
    screen = pd.DataFrame({
        "GapDaysActive": on_gap_days.groupby("UserName")["Date"].nunique(),
        "GapDaysLoggedInBeforeFirstGap":
            before_first_gap.groupby("UserName")["Date"].nunique(),
    })
    # A username with no qualifying login on any gap day really has 0 such days.
    screen["GapDaysLoggedInBeforeFirstGap"] = (
        screen["GapDaysLoggedInBeforeFirstGap"].fillna(0).astype("int64"))
    screen = (
        screen.reset_index()
        .sort_values(["GapDaysLoggedInBeforeFirstGap", "GapDaysActive", "UserName"],
                     ascending=[False, False, True], kind="mergesort",
                     ignore_index=True)
    )
    return {
        "gap_days": len(first_gap),
        "top": screen.head(TOP_N_CANDIDATES),
        "all_days_count": int((screen["GapDaysLoggedInBeforeFirstGap"]
                               == len(first_gap)).sum()),
        "one_short_count": int((screen["GapDaysLoggedInBeforeFirstGap"]
                                == len(first_gap) - 1).sum()),
    }


def holiday_activity(logins):
    """Part 5: actual vs expected login attempts on the four company holidays.

    Expected = average daily attempts on the non-holiday dates in the data
    that fall on the same weekday as the holiday (e.g. Memorial Day, a
    Monday, is compared with every non-holiday Monday). Every calendar date
    in the range is counted; a date with no attempts would count as 0
    attempts, since that is a true count. (No date in this data has 0.)

    DifferencePct = (Actual - Expected) / Expected * 100
    Also records who made the attempts, to help explain unusual results.

    Supplemental comparison: the holiday's attempts with its single most
    active username removed, compared with the SAME expected value. The
    baseline is not changed (the top username is not removed from it).
    """
    all_dates = pd.date_range(logins["Date"].min(), logins["Date"].max(), freq="D")
    daily = logins.groupby("Date").size().reindex(all_dates, fill_value=0)
    holiday_dates = pd.DatetimeIndex(list(HOLIDAYS.values()))

    rows = []
    for name, date in HOLIDAYS.items():
        baseline = daily[(daily.index.dayofweek == date.dayofweek)
                         & ~daily.index.isin(holiday_dates)]
        actual = int(daily.get(date, 0))
        expected = baseline.mean()
        on_day = logins[logins["Date"] == date]
        by_user = on_day["UserName"].value_counts()
        top_user_attempts = int(by_user.iloc[0]) if len(by_user) else 0
        actual_excl_top = actual - top_user_attempts
        rows.append({
            "Holiday": name,
            "Date": date,
            "Weekday": date.day_name(),
            "ActualAttempts": actual,
            "ExpectedAttempts": round(expected, 2),
            "DifferencePct": round((actual - expected) / expected * 100, 2),
            "Baseline": f"Average of {len(baseline)} non-holiday {date.day_name()}s",
            "BaselineDays": len(baseline),
            "BaselineMin": int(baseline.min()),
            "BaselineMax": int(baseline.max()),
            "Usernames": int(on_day["UserName"].nunique()),
            "SuccessfulAttempts": int((on_day["LoginSuccess"] == "Success").sum()),
            "FailedAttempts": int((on_day["LoginSuccess"] == "Failure").sum()),
            "TopUserName": by_user.index[0] if len(by_user) else pd.NA,
            "TopUserAttempts": top_user_attempts,
            "NonUSAttempts": int((on_day["Country"] != "United States").sum()),
            "SupplementalActualExcludingTopUser": actual_excl_top,
            "SupplementalDifferencePctExcludingTopUser":
                round((actual_excl_top - expected) / expected * 100, 2),
        })
    table = pd.DataFrame(rows)
    table.to_csv(HOLIDAY_FILE, index=False, date_format="%Y-%m-%d")
    return {"table": table}


def chart_holiday_activity(table):
    """Save a grouped bar chart of actual vs expected attempts per holiday."""
    CHART_DIR.mkdir(exist_ok=True)
    text, muted, grid = "#191919", "#666666", "#e5e5e5"
    actual_color, expected_color = "#257de0", "#f47230"

    labels = [f"{r.Holiday}\n{r.Date:%b} {r.Date.day}" for r in table.itertuples()]
    x = range(len(table))
    width = 0.32

    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=150)
    fig.patch.set_facecolor("white")
    series = [
        ("Actual", table["ActualAttempts"], actual_color, -width / 2 - 0.01),
        ("Expected", table["ExpectedAttempts"], expected_color, width / 2 + 0.01),
    ]
    for label, values, color, offset in series:
        bars = ax.bar([i + offset for i in x], values, width=width,
                      color=color, label=label, zorder=2)
        for bar, value in zip(bars, values):
            ax.annotate(f"{value:,.0f}", (bar.get_x() + bar.get_width() / 2, value),
                        xytext=(0, 3), textcoords="offset points",
                        ha="center", va="bottom", fontsize=8.5, color=text)

    ax.set_title("Login attempts on company holidays: actual vs expected",
                 loc="left", fontsize=12, color=text, pad=14)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.yaxis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(lambda v, _: f"{v/1000:,.0f}K" if v else "0"))
    ax.set_ylim(0, max(table["ActualAttempts"].max(), table["ExpectedAttempts"].max()) * 1.3)
    ax.grid(axis="y", color=grid, linewidth=1, zorder=0)
    for side in ["top", "right", "left"]:
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(grid)
    ax.tick_params(colors=muted, length=0)
    ax.tick_params(axis="x", labelcolor=text)
    ax.legend(loc="upper right", frameon=False, fontsize=9, labelcolor=text)

    fig.tight_layout()
    fig.savefig(HOLIDAY_CHART, facecolor="white")
    plt.close(fig)


def haversine_miles(lat1, lon1, lat2, lon2):
    """Great-circle distance in miles between two latitude/longitude points."""
    lat1, lon1, lat2, lon2 = (np.radians(v) for v in (lat1, lon1, lat2, lon2))
    a = (np.sin((lat2 - lat1) / 2) ** 2
         + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2)
    return 2 * EARTH_RADIUS_MILES * np.arcsin(np.sqrt(a))


def travel_distance_flags(logins):
    """Part 6: consecutive U.S. logins by the same username that imply
    unreasonable travel.

    - Only attempts with Country == "United States" are used. Each username's
      U.S. attempts are put in time order (ties broken by LogEntry), and each
      attempt is paired with that username's previous U.S. attempt.
    - Distance: Haversine formula on the recorded latitude/longitude.
    - Speed: miles / elapsed hours. When elapsed time is 0 (simultaneous),
      speed is undefined and left null, not set to 0 or infinity.
    - Primary screen, "Potentially impossible travel": distance >= 100 miles
      AND (speed > 500 mph OR simultaneous).
    - Supplemental screen, "Unusual long-distance travel": distance >= 1,000
      miles AND elapsed time <= 12 hours. This travel may be physically
      possible; it is flagged because repeated long jumps may be worth a look.
    - A pair can meet both screens; ScreeningCriterion lists every screen met.
    - If either attempt is missing a coordinate, distance stays null and the
      pair is not flagged; such pairs are counted and reported.
    """
    us = (
        logins[logins["Country"] == "United States"]
        .sort_values(["UserName", "Timestamp", "LogEntry"], kind="mergesort",
                     ignore_index=True)
    )
    prev = us.groupby("UserName").shift(1)
    has_prev = prev["LogEntry"].notna()
    cur, prev = us[has_prev], prev[has_prev]

    pairs = pd.DataFrame({
        "UserName": cur["UserName"],
        "LogEntry1": prev["LogEntry"].astype("int64"),
        "LogEntry2": cur["LogEntry"],
        "DateTime1": prev["Timestamp"],
        "DateTime2": cur["Timestamp"],
        "State1": prev["State"],
        "State2": cur["State"],
        "Latitude1": prev["Latitude"],
        "Longitude1": prev["Longitude"],
        "Latitude2": cur["Latitude"],
        "Longitude2": cur["Longitude"],
        "IPAddress1": prev["IPAddress"],
        "IPAddress2": cur["IPAddress"],
        "LoginSuccess1": prev["LoginSuccess"],
        "LoginSuccess2": cur["LoginSuccess"],
    })
    pairs["DistanceMiles"] = haversine_miles(
        pairs["Latitude1"], pairs["Longitude1"], pairs["Latitude2"], pairs["Longitude2"])
    elapsed = pairs["DateTime2"] - pairs["DateTime1"]
    pairs["ElapsedTime"] = elapsed.astype(str)
    pairs["ElapsedHours"] = elapsed.dt.total_seconds() / 3600
    pairs["Simultaneous"] = pairs["ElapsedHours"] == 0
    pairs["ImpliedMPH"] = (pairs["DistanceMiles"] / pairs["ElapsedHours"]).where(
        ~pairs["Simultaneous"])

    far = pairs["DistanceMiles"] >= MIN_FLAG_MILES
    pairs["Impossible"] = far & ((pairs["ImpliedMPH"] > MAX_PLAUSIBLE_MPH)
                                 | pairs["Simultaneous"])
    pairs["Unusual"] = ((pairs["DistanceMiles"] >= LONG_DISTANCE_MILES)
                        & (pairs["ElapsedHours"] <= LONG_DISTANCE_MAX_HOURS))
    pairs["Flagged"] = pairs["Impossible"] | pairs["Unusual"]
    pairs["ScreeningCriterion"] = np.select(
        [pairs["Impossible"] & pairs["Unusual"], pairs["Impossible"], pairs["Unusual"]],
        [f"{IMPOSSIBLE_LABEL}; {UNUSUAL_LABEL}", IMPOSSIBLE_LABEL, UNUSUAL_LABEL],
        default="",
    )
    flags = pairs[pairs["Flagged"]].sort_values(
        ["UserName", "LogEntry1"], ignore_index=True)
    columns = ["UserName", "ScreeningCriterion"] + [
        c for c in flags.columns
        if c not in ("UserName", "ScreeningCriterion", "Impossible", "Unusual", "Flagged")]
    out = flags[columns].round({"DistanceMiles": 1, "ElapsedHours": 4, "ImpliedMPH": 1})
    out.to_csv(DISTANCE_FLAGS_FILE, index=False, date_format="%Y-%m-%d %H:%M:%S")

    unusual = flags[flags["Unusual"]]
    unusual_by_user = (
        unusual.groupby("UserName")
        .agg(Pairs=("LogEntry1", "size"),
             Route=("State1", lambda s: " / ".join(sorted(
                 set(s) | set(unusual.loc[s.index, "State2"])))),
             MinMiles=("DistanceMiles", "min"), MaxMiles=("DistanceMiles", "max"),
             MinHours=("ElapsedHours", "min"), MaxHours=("ElapsedHours", "max"),
             SameDay=("DateTime1", lambda s: int(
                 (s.dt.date == unusual.loc[s.index, "DateTime2"].dt.date).sum())))
        .reset_index()
        .sort_values(["Pairs", "UserName"], ascending=[False, True], ignore_index=True)
    )

    def same_day(frame):
        return int((frame["DateTime1"].dt.date == frame["DateTime2"].dt.date).sum())

    far_pairs = pairs[far]
    return {
        "us_attempts": len(us),
        "pairs": len(pairs),
        "missing_coordinates": int(pairs["DistanceMiles"].isna().sum()),
        "simultaneous_pairs": int(pairs["Simultaneous"].sum()),
        "simultaneous_far": int((pairs["Simultaneous"] & far).sum()),
        "far_pairs": far_pairs,
        "flags": flags,
        "flagged_same_day": same_day(flags),
        "impossible": int(flags["Impossible"].sum()),
        "impossible_same_day": same_day(flags[flags["Impossible"]]),
        "unusual": int(flags["Unusual"].sum()),
        "unusual_same_day": same_day(unusual),
        "both": int((flags["Impossible"] & flags["Unusual"]).sum()),
        "unusual_by_user": unusual_by_user,
        "max_far_mph": far_pairs["ImpliedMPH"].max(),
    }


def chart_travel_distance(far_pairs):
    """Save a scatter plot of elapsed time vs distance for pairs 100+ miles apart.

    Gray: not flagged (context). Orange: unusual long-distance travel
    (1,000+ miles within 12 hours). Red-violet diamonds: potentially
    impossible travel (over 500 mph). The blue line marks 500 mph; the
    light orange shaded area marks the 1,000 miles / 12 hours screen.
    Simultaneous pairs (0 hours) cannot be placed on a log axis; their
    count is given in FACTS.md.
    """
    CHART_DIR.mkdir(exist_ok=True)
    text, muted, grid = "#191919", "#666666", "#e5e5e5"
    context_color, unusual_color, impossible_color = "#a6a6a6", "#f47230", "#c2185b"
    line_color, region_color = "#257de0", "#f47230"

    timed = far_pairs[far_pairs["ElapsedHours"] > 0]
    plain = timed[~timed["Flagged"]]
    unusual_only = timed[timed["Unusual"] & ~timed["Impossible"]]
    impossible = timed[timed["Impossible"]]

    fig, ax = plt.subplots(figsize=(8, 5), dpi=150)
    fig.patch.set_facecolor("white")
    hours = np.logspace(-1, np.log10(max(timed["ElapsedHours"].max(), 1) * 1.5), 200)
    y_top = max(far_pairs["DistanceMiles"].max(), LONG_DISTANCE_MILES) * 1.15

    ax.fill_between([hours.min(), LONG_DISTANCE_MAX_HOURS], LONG_DISTANCE_MILES, y_top,
                    color=region_color, alpha=0.08, linewidth=0, zorder=1,
                    label=f"{LONG_DISTANCE_MILES:,}+ miles within "
                          f"{LONG_DISTANCE_MAX_HOURS} hours (screen area)")
    ax.scatter(plain["ElapsedHours"], plain["DistanceMiles"], s=14,
               color=context_color, alpha=0.6, linewidths=0, zorder=2,
               label=f"Not flagged, {MIN_FLAG_MILES}+ miles apart ({len(plain):,})")
    ax.scatter(unusual_only["ElapsedHours"], unusual_only["DistanceMiles"], s=30,
               color=unusual_color, edgecolors="white", linewidths=1, zorder=3,
               label=f"{UNUSUAL_LABEL} ({len(unusual_only):,})")
    ax.scatter(impossible["ElapsedHours"], impossible["DistanceMiles"], s=40,
               marker="D", color=impossible_color, edgecolors="white", linewidths=1,
               zorder=4, label=f"{IMPOSSIBLE_LABEL} ({len(impossible):,})")
    ax.plot(hours, MAX_PLAUSIBLE_MPH * hours, color=line_color, linewidth=1.5,
            zorder=5, label=f"{MAX_PLAUSIBLE_MPH} mph threshold")

    ax.set_xscale("log")
    ax.set_xlim(hours.min(), hours.max())
    ax.set_ylim(0, y_top)
    ax.xaxis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    ax.yaxis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_xlabel("Elapsed time between consecutive U.S. logins (hours, log scale)",
                  color=muted, fontsize=9)
    ax.set_ylabel("Distance (miles)", color=muted, fontsize=9)
    ax.set_title("Travel distance vs elapsed time, consecutive U.S. logins",
                 loc="left", fontsize=12, color=text, pad=14)
    ax.grid(color=grid, linewidth=1, zorder=0)
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
    for side in ["left", "bottom"]:
        ax.spines[side].set_color(grid)
    ax.tick_params(colors=muted, length=0)
    ax.legend(loc="center right", frameon=False, fontsize=8, labelcolor=text)

    fig.tight_layout()
    fig.savefig(DISTANCE_CHART, facecolor="white")
    plt.close(fig)


def out_of_order_timestamps(logins):
    """Part 7: rows whose timestamp is earlier than the row before them.

    LogEntry is assigned in order, so when rows are sorted by LogEntry the
    timestamps should never go backwards. Each backwards step is reported
    with who owns the row, the row just before it, the date, country, and
    IP address, so any concentration is visible.

    Out-of-order rows can come from delayed or batched logging, clock
    differences, or other system issues; they are not by themselves
    evidence of intentional tampering.
    """
    ordered = logins.sort_values("LogEntry", ignore_index=True)
    step_back = ordered["Timestamp"].diff() < pd.Timedelta(0)
    rows = ordered[step_back]
    before = ordered.loc[rows.index - 1]
    minutes_back = (before["Timestamp"].to_numpy() - rows["Timestamp"].to_numpy()) / np.timedelta64(1, "m")
    return {
        "rows": len(rows),
        "by_user": rows["UserName"].value_counts(),
        "by_date": rows["Date"].dt.strftime("%Y-%m-%d").value_counts().sort_index(),
        "by_country": rows["Country"].value_counts(),
        "unique_ips": rows["IPAddress"].nunique(),
        "ip_prefixes": rows["IPAddress"].str.rsplit(".", n=1).str[0].value_counts(),
        "before_by_same_user": int((before["UserName"].to_numpy()
                                    == rows["UserName"].to_numpy()).sum()),
        "before_by_other_user": int((before["UserName"].to_numpy()
                                     != rows["UserName"].to_numpy()).sum()),
        "minutes_back_min": float(minutes_back.min()) if len(rows) else np.nan,
        "minutes_back_median": float(np.median(minutes_back)) if len(rows) else np.nan,
        "minutes_back_max": float(minutes_back.max()) if len(rows) else np.nan,
    }


def focus_user_burst(logins):
    """Part 7: signs of automated login attempts by EJeanneau51 on 2022-07-04.

    Looks at the gaps between consecutive attempts, attempts per minute,
    source IP addresses, success vs failure, how the day's LogEntry IDs line
    up with time, and whether anything similar happened on other dates.

    These are signs consistent with automated attempts. They do not by
    themselves confirm unauthorized access.
    """
    user = logins[logins["UserName"] == FOCUS_USER]
    day = user[user["Date"] == FOCUS_DATE].sort_values(["Timestamp", "LogEntry"])
    other_days = user[user["Date"] != FOCUS_DATE]
    foreign = day[day["Country"] != "United States"]

    gaps = foreign["Timestamp"].diff().dt.total_seconds().dropna()
    per_minute = foreign.set_index("Timestamp").resample("1min").size()
    per_ip = foreign["IPAddress"].value_counts()

    whole_day = logins[logins["Date"] == FOCUS_DATE]
    others_that_day = whole_day[whole_day["UserName"] != FOCUS_USER]

    user_days = logins.groupby(["UserName", "Date"]).size()
    not_focus = user_days.drop((FOCUS_USER, FOCUS_DATE))
    ordered = logins.sort_values(["UserName", "Timestamp", "LogEntry"])
    fast = ordered.groupby("UserName")["Timestamp"].diff().dt.total_seconds() <= 1
    fast_outside = fast & ~((ordered["UserName"] == FOCUS_USER)
                            & (ordered["Date"] == FOCUS_DATE))

    typical_hourly = (other_days["Timestamp"].dt.hour.value_counts()
                      .reindex(range(24), fill_value=0) / other_days["Date"].nunique())
    day_hourly = day["Timestamp"].dt.hour.value_counts().reindex(range(24), fill_value=0)

    return {
        "day_attempts": len(day),
        "day_success": int((day["LoginSuccess"] == "Success").sum()),
        "day_failure": int((day["LoginSuccess"] == "Failure").sum()),
        "by_country": day.groupby(["Country", "LoginSuccess"]).size(),
        "us_rows": day[day["Country"] == "United States"],
        "foreign_attempts": len(foreign),
        "foreign_first": foreign["Timestamp"].min(),
        "foreign_last": foreign["Timestamp"].max(),
        "foreign_distinct_seconds": foreign["Timestamp"].nunique(),
        "gap_1s_share": float((gaps == 1).mean() * 100),
        "gap_median": float(gaps.median()),
        "gap_max": float(gaps.max()),
        "per_minute_max": int(per_minute.max()),
        "per_minute_median": float(per_minute[per_minute > 0].median()),
        "first_minute": per_minute.index[0],
        "first_minute_attempts": int(per_minute.iloc[0]),
        "last_minute": per_minute.index[-1],
        "last_minute_attempts": int(per_minute.iloc[-1]),
        "foreign_ips": len(per_ip),
        "foreign_ip_prefixes": foreign["IPAddress"].str.rsplit(".", n=1).str[0].value_counts(),
        "per_ip_min": int(per_ip.min()),
        "per_ip_median": float(per_ip.median()),
        "per_ip_max": int(per_ip.max()),
        "foreign_ips_used_by_others": int(
            (logins["IPAddress"].isin(per_ip.index)
             & (logins["UserName"] != FOCUS_USER)).sum()),
        "day_id_first": int(whole_day["LogEntry"].min()),
        "day_id_last": int(whole_day["LogEntry"].max()),
        "day_rows": len(whole_day),
        "others_that_day": len(others_that_day),
        "others_first": others_that_day["Timestamp"].min(),
        "others_last": others_that_day["Timestamp"].max(),
        "others_in_time_order": bool(
            others_that_day.sort_values("LogEntry")["Timestamp"].is_monotonic_increasing),
        "other_days": other_days["Date"].nunique(),
        "other_days_mean": float(other_days.groupby("Date").size().mean()),
        "other_days_max": int(other_days.groupby("Date").size().max()),
        "other_days_failure_pct": float((other_days["LoginSuccess"] == "Failure").mean() * 100),
        "other_days_countries": other_days["Country"].value_counts(),
        "other_days_ips": other_days["IPAddress"].nunique(),
        "overall_failure_pct": float((user["LoginSuccess"] == "Failure").mean() * 100),
        "foreign_other_dates": int(((logins["Country"] != "United States")
                                    & (logins["UserName"] == FOCUS_USER)
                                    & (logins["Date"] != FOCUS_DATE)).sum()),
        "next_highest_user_day": not_focus.idxmax(),
        "next_highest_user_day_attempts": int(not_focus.max()),
        "fast_pairs_outside": int(fast_outside.sum()),
        "fast_pairs_outside_top": ordered.loc[fast_outside, "UserName"].value_counts().head(1),
        "typical_hourly": typical_hourly,
        "day_hourly": day_hourly,
    }


def chart_focus_user_burst(burst):
    """Save a grouped bar chart: EJeanneau51's attempts by hour on 2022-07-04
    vs that user's average attempts per hour on their other active days.
    Log scale, because the burst is thousands of times larger."""
    CHART_DIR.mkdir(exist_ok=True)
    text, muted, grid = "#191919", "#666666", "#e5e5e5"
    day_color, typical_color = "#f47230", "#257de0"

    hours = np.arange(24)
    day = burst["day_hourly"].to_numpy()
    typical = burst["typical_hourly"].to_numpy()
    width = 0.4

    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=150)
    fig.patch.set_facecolor("white")
    ax.bar(hours - width / 2 - 0.01, np.where(day > 0, day, np.nan), width=width,
           color=day_color, zorder=2, label=f"{FOCUS_DATE:%B} {FOCUS_DATE.day} attempts")
    ax.bar(hours + width / 2 + 0.01, np.where(typical > 0, typical, np.nan), width=width,
           color=typical_color, zorder=2,
           label=f"Average on other active days ({burst['other_days']} days)")
    for h, value in zip(hours, day):
        if value > 0:
            ax.annotate(f"{value:,}", (h - width / 2, value), xytext=(0, 3),
                        textcoords="offset points", ha="center", va="bottom",
                        fontsize=7.5, color=text)

    ax.set_yscale("log")
    ax.set_ylim(0.1, max(day.max(), 1) * 4)
    ax.yaxis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.10g}"))
    ax.set_xticks(hours)
    ax.set_xticklabels([f"{h:02d}" for h in hours], fontsize=8)
    ax.set_xlabel("Hour of day", color=muted, fontsize=9)
    ax.set_ylabel("Login attempts (log scale)", color=muted, fontsize=9)
    ax.set_title(f"{FOCUS_USER}: attempts by hour on {FOCUS_DATE:%Y-%m-%d} vs a typical day",
                 loc="left", fontsize=12, color=text, pad=14)
    ax.grid(axis="y", color=grid, linewidth=1, zorder=0)
    for side in ["top", "right", "left"]:
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(grid)
    ax.tick_params(colors=muted, length=0)
    ax.legend(loc="upper right", frameon=False, fontsize=8.5, labelcolor=text)

    fig.tight_layout()
    fig.savefig(BURST_CHART, facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

def fmt_date(value):
    return "(blank)" if pd.isna(value) else value.strftime("%Y-%m-%d")


def write_facts(logins, employees, basics, emp, fail, post, inactive, nonemp,
                missing, suspects, holidays, travel, order, burst):
    flagged = employees[employees["Flag_DateQualityIssue"]].sort_values("UserName")
    lines = [
        "# FACTS",
        "",
        f"Generated by bot.py for course {COURSE}, NetID {NETID}. Do not edit by hand.",
        "",
        "## Data loaded",
        "",
        f"- Login attempts: {len(logins):,}",
        f"- Login date range: {fmt_date(logins['Date'].min())} to {fmt_date(logins['Date'].max())}",
        f"- Employees: {len(employees):,}",
        "",
        "## Employee date-quality flags",
        "",
        f"- Missing StartDate: {int(employees['Flag_MissingStartDate'].sum())}",
        f"- EndDate before StartDate: {int(employees['Flag_EndBeforeStart'].sum())}",
        f"- Total flagged (kept in the data, dates not changed): {len(flagged)}",
        "",
        "| UserName | StartDate | EndDate | Issue |",
        "|---|---|---|---|",
    ]
    for _, row in flagged.iterrows():
        issue = "Missing StartDate" if row["Flag_MissingStartDate"] else "EndDate before StartDate"
        lines.append(
            f"| {row['UserName']} | {fmt_date(row['StartDate'])} | {fmt_date(row['EndDate'])} | {issue} |"
        )
    lines += [
        "",
        "## Part 2: Basic Questions",
        "",
        f"**a. Total login attempts:** {basics['total_attempts']:,}",
        "",
        f"**b. Failed logins:** {basics['failure_pct']:.2f}% "
        f"({basics['failed_attempts']:,} of {basics['total_attempts']:,} attempts)",
        "",
        "**c. Login attempts by day of the week:**",
        "",
        "| Day | Attempts |",
        "|---|---:|",
    ]
    for day, count in basics["by_weekday"].items():
        lines.append(f"| {day} | {count:,} |")
    lines += [
        "",
        f"![Login attempts by day of the week]({WEEKDAY_CHART.relative_to(FACTS_FILE.parent).as_posix()})",
        "",
        f"**d. Average login attempts per employee per active day:** "
        f"{basics['avg_per_employee_active_day']:.2f}",
        "",
        f"- Attempts by employees: {basics['employee_attempts']:,} "
        f"(excludes {basics['total_attempts'] - basics['employee_attempts']:,} attempts "
        "by usernames not in the employee file)",
        f"- Active employee-days (distinct employee + date pairs with at least one attempt): "
        f"{basics['employee_active_days']:,}",
        f"- Employees with at least one attempt: {basics['employees_with_logins']:,}",
        f"- Calculation: {basics['employee_attempts']:,} / {basics['employee_active_days']:,}",
    ]
    lines += [
        "",
        "## Part 3: Employee Analysis",
        "",
        "### Logins per employee",
        "",
        f"- Saved to `{EMPLOYEE_LOGINS_FILE.name}` "
        "(left join: every employee, sorted by SuccessfulLogins descending)",
        f"- **Row count: {emp['rows']:,}**",
        f"- Employees with at least one attempt: {emp['employees_with_logins']:,}",
        f"- Employees with no attempts (shown as 0): {emp['employees_no_logins']:,}",
        f"- Successful logins across all employees: {emp['successful_total']:,}",
        f"- Failed logins across all employees: {emp['failed_total']:,} "
        f"(all failed attempts minus {basics['failed_attempts'] - emp['failed_total']:,} "
        "by usernames not in the employee file)",
    ]
    lines += [
        "",
        f"### Top {len(fail['top'])} usernames by failure rate",
        "",
        f"- Usernames in the login log (employees and non-employees): {fail['usernames']:,}",
        "- Failure rate = failed attempts / total attempts for that username",
        "- Sorted by failure rate, highest first; ties broken by UserName",
        "",
        "| Rank | UserName | In employee file | Total attempts | Failed attempts | Failure rate |",
        "|---:|---|---|---:|---:|---:|",
    ]
    for rank, row in enumerate(fail["top"].itertuples(index=False), start=1):
        lines.append(
            f"| {rank} | {row.UserName} | {'Yes' if row.InEmployeeFile else 'No'} | "
            f"{row.TotalAttempts:,} | {row.FailedAttempts:,} | {row.FailureRate * 100:.2f}% |"
        )
    lines += [
        "",
        f"![Top {len(fail['top'])} usernames by login failure rate]"
        f"({FAILURE_RATE_CHART.relative_to(FACTS_FILE.parent).as_posix()})",
    ]

    lines += [
        "",
        "### Post-termination logins",
        "",
        "- Rule: login Date is 1 or more days after the employee's EndDate "
        "(employees with a blank EndDate are still employed and never match)",
        f"- Full list: [{POST_TERMINATION_FILE.name}]({POST_TERMINATION_FILE.name}) "
        "(every post-termination login, sorted by LogEntry)",
        f"- **Post-termination logins: {post['rows']:,}** "
        f"({post['successful']:,} successful, {post['failed']:,} failed) "
        f"by {len(post['by_employee'])} employees",
        f"- Not counted: {post['on_end_date_logins']:,} logins made on the EndDate itself "
        f"by {post['on_end_date_employees']} employees",
        "",
        "| UserName | EmployeeName | EndDate | Logins | Successful | Failed | First login after end | Last login after end | Date-quality flag |",
        "|---|---|---|---:|---:|---:|---|---|---|",
    ]
    for row in post["by_employee"].itertuples(index=False):
        lines.append(
            f"| {row.UserName} | {row.EmployeeName} | {fmt_date(row.EndDate)} | "
            f"{row.Logins:,} | {row.Successful:,} | {row.Failed:,} | "
            f"{fmt_date(row.FirstLoginAfterEnd)} | {fmt_date(row.LastLoginAfterEnd)} | "
            f"{'Yes' if row.DateQualityIssue else 'No'} |"
        )

    lines += [
        "",
        "### Inactive employees",
        "",
        f"- Current employees (blank EndDate): {inactive['current_employees']:,}; "
        f"with at least one login: {inactive['current_with_logins']:,}; "
        f"with none (not assessed): {inactive['current_without_logins']:,}",
        f"- Rule: last login attempt (successful or failed) {INACTIVE_DAYS} or more days "
        f"before {fmt_date(INACTIVE_AS_OF)}",
        f"- **Inactive employees: {len(inactive['table'])}**",
        "",
        "| UserName | LastLoginDate | TimeToLogin (days) | Date-quality flag |",
        "|---|---|---:|---|",
    ]
    for row in inactive["table"].itertuples(index=False):
        lines.append(
            f"| {row.UserName} | {fmt_date(row.LastLoginDate)} | {row.TimeToLogin} | "
            f"{'Yes' if row.Flag_DateQualityIssue else 'No'} |"
        )

    names = ", ".join(f"{name} ({count:,})" for name, count in nonemp["usernames"].items())
    lines += [
        "",
        "### Non-employee logins",
        "",
        f"- **Attempts with no matching employee username: {nonemp['attempts']:,}**",
        f"- Usernames involved: {names}",
        f"- Successful: {nonemp['successful']:,}",
        f"- Failed: {nonemp['failed']:,}",
        f"- Countries with failed attempts: {len(nonemp['failures_by_country'])}",
        "",
        "| Country | Failed attempts |",
        "|---|---:|",
    ]
    for row in nonemp["failures_by_country"].itertuples(index=False):
        lines.append(f"| {row.Country} | {row.FailedAttempts:,} |")

    sizes = ", ".join(
        f"{count} gap{'s' if count != 1 else ''} of {size}"
        for size, count in missing["gap_sizes"].items())
    lines += [
        "",
        "## Part 4: Data Integrity",
        "",
        "### Missing LogEntry numbers",
        "",
        f"- LogEntry range: {missing['first_id']:,} to {missing['last_id']:,}",
        f"- **Missing LogEntry numbers: {len(missing['missing']):,}**",
        f"- Full list: [{MISSING_ENTRIES_FILE.name}]({MISSING_ENTRIES_FILE.name}) "
        "(sorted ascending)",
        f"- These fall in {len(missing['gaps']):,} gaps ({sizes}) "
        f"on {len(missing['by_date'])} dates",
        "",
        "| Date | Gaps | Missing entries | First gap after | Last gap before |",
        "|---|---:|---:|---|---|",
    ]
    for row in missing["by_date"].itertuples(index=False):
        lines.append(
            f"| {fmt_date(row.Date)} | {row.Gaps} | {row.MissingEntries} | "
            f"{row.FirstGapAfter:%Y-%m-%d %H:%M:%S} | {row.LastGapBefore:%Y-%m-%d %H:%M:%S} |"
        )

    lines += [
        "",
        "### Deletion candidate screen",
        "",
        f"- For each of the {suspects['gap_days']} dates with gaps: who had any attempt, "
        "and who had a successful login at or before that day's first gap",
        f"- Usernames logged in before the first gap on all {suspects['gap_days']} dates: "
        f"{suspects['all_days_count']}; on {suspects['gap_days'] - 1} of "
        f"{suspects['gap_days']}: {suspects['one_short_count']}",
        "",
        "**Limitations of this screen:**",
        "",
        "- The timestamps around each gap show *where* in the log sequence records "
        "are missing. They do not establish *when* the records were deleted; the "
        "deletion could have happened at any later time.",
        "- This screen assumes the deletions happened on the gap dates, after that "
        "day's first gap. If that assumption is wrong, the ranking does not apply.",
        "- Being logged in at the time is not evidence of deleting anything. The login "
        "log does not record who changed the log itself, and someone with direct "
        "database access may not appear in it at all.",
        "- **This identifies potential candidates for follow-up. It does not prove "
        "that any user is responsible.**",
        "",
        "| Rank | UserName | Gap dates logged in before first gap | Gap dates with any attempt |",
        "|---:|---|---:|---:|",
    ]
    for rank, row in enumerate(suspects["top"].itertuples(index=False), start=1):
        lines.append(
            f"| {rank} | {row.UserName} | {row.GapDaysLoggedInBeforeFirstGap} of "
            f"{suspects['gap_days']} | {row.GapDaysActive} of {suspects['gap_days']} |"
        )

    lines += [
        "",
        "## Part 5: Holidays",
        "",
        "- Expected = average daily login attempts on non-holiday dates in the data "
        "that fall on the same weekday as the holiday",
        "- Difference = (actual - expected) / expected",
        f"- Full results: [{HOLIDAY_FILE.name}]({HOLIDAY_FILE.name})",
        "",
        "| Holiday | Date | Weekday | Actual | Expected | Difference | Baseline | Baseline range |",
        "|---|---|---|---:|---:|---:|---|---|",
    ]
    for row in holidays["table"].itertuples(index=False):
        lines.append(
            f"| {row.Holiday} | {fmt_date(row.Date)} | {row.Weekday} | "
            f"{row.ActualAttempts:,} | {row.ExpectedAttempts:,.2f} | {row.DifferencePct:+.2f}% | "
            f"{row.Baseline} | {row.BaselineMin:,} to {row.BaselineMax:,} |"
        )
    lines += [
        "",
        f"![Login attempts on company holidays: actual vs expected]"
        f"({HOLIDAY_CHART.relative_to(FACTS_FILE.parent).as_posix()})",
        "",
        "**Who logged in on each holiday:**",
        "",
        "| Holiday | Usernames | Successful | Failed | Top username | Top username attempts | Attempts from outside the US |",
        "|---|---:|---:|---:|---|---:|---:|",
    ]
    for row in holidays["table"].itertuples(index=False):
        lines.append(
            f"| {row.Holiday} | {row.Usernames:,} | {row.SuccessfulAttempts:,} | "
            f"{row.FailedAttempts:,} | {row.TopUserName} | {row.TopUserAttempts:,} | "
            f"{row.NonUSAttempts:,} |"
        )
    lines += [
        "",
        "**Supplemental comparison: excluding each holiday's most active username**",
        "",
        "- Supplemental only. The main results above are unchanged.",
        "- Each holiday's single most active username is removed from that holiday's "
        "actual count. The expected value (baseline) is the same as above and is not "
        "adjusted.",
        "",
        "| Holiday | Username excluded | Attempts excluded | Actual excluding that username | Expected (unchanged) | Difference |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for row in holidays["table"].itertuples(index=False):
        lines.append(
            f"| {row.Holiday} | {row.TopUserName} | {row.TopUserAttempts:,} | "
            f"{row.SupplementalActualExcludingTopUser:,} | {row.ExpectedAttempts:,.2f} | "
            f"{row.SupplementalDifferencePctExcludingTopUser:+.2f}% |"
        )

    lines += [
        "",
        "## Part 6: Travel Distance",
        "",
        f"- U.S. login attempts analyzed: {travel['us_attempts']:,}",
        f"- Consecutive U.S. login pairs (same username, in time order): {travel['pairs']:,}",
        f"- Distance: Haversine formula on recorded latitude/longitude "
        "(approximate, IP-based locations)",
        f"- Pairs skipped for missing coordinates: {travel['missing_coordinates']:,}",
        f"- Simultaneous pairs (0 seconds apart): {travel['simultaneous_pairs']:,}; "
        f"of those, {MIN_FLAG_MILES}+ miles apart: {travel['simultaneous_far']:,}",
        f"- Pairs {MIN_FLAG_MILES}+ miles apart (any speed): {len(travel['far_pairs']):,}; "
        f"fastest implied speed among them: {travel['max_far_mph']:,.1f} mph",
        f"- Full list: [{DISTANCE_FLAGS_FILE.name}]({DISTANCE_FLAGS_FILE.name}) "
        "(the ScreeningCriterion column shows which screen each pair meets)",
        "",
        "| Screen | Rule | Flagged pairs | On the same day |",
        "|---|---|---:|---:|",
        f"| {IMPOSSIBLE_LABEL} (primary) | {MIN_FLAG_MILES}+ miles apart and over "
        f"{MAX_PLAUSIBLE_MPH} mph, or {MIN_FLAG_MILES}+ miles apart with 0 seconds elapsed | "
        f"{travel['impossible']:,} | {travel['impossible_same_day']:,} |",
        f"| {UNUSUAL_LABEL} (supplemental) | {LONG_DISTANCE_MILES:,}+ miles apart within "
        f"{LONG_DISTANCE_MAX_HOURS} hours; may be physically possible | "
        f"{travel['unusual']:,} | {travel['unusual_same_day']:,} |",
        f"| **Total flagged pairs** (a pair meeting both screens counts once; "
        f"pairs meeting both: {travel['both']:,}) | | **{len(travel['flags']):,}** | "
        f"**{travel['flagged_same_day']:,}** |",
        "",
        f"**{UNUSUAL_LABEL} by username:**",
        "",
        "| UserName | Pairs | States | Distance (miles) | Elapsed (hours) | On the same day |",
        "|---|---:|---|---|---|---:|",
    ]
    for row in travel["unusual_by_user"].itertuples(index=False):
        lines.append(
            f"| {row.UserName} | {row.Pairs:,} | {row.Route} | "
            f"{row.MinMiles:,.0f} to {row.MaxMiles:,.0f} | "
            f"{row.MinHours:.1f} to {row.MaxHours:.1f} | {row.SameDay:,} |"
        )
    lines += [
        "",
        f"![Travel distance vs elapsed time, consecutive U.S. logins]"
        f"({DISTANCE_CHART.relative_to(FACTS_FILE.parent).as_posix()})",
    ]

    def listing(series):
        return ", ".join(f"{name} ({count:,})" for name, count in series.items()) or "none"

    us_rows = burst["us_rows"]
    us_text = "; ".join(
        f"LogEntry {r.LogEntry} at {r.Timestamp:%H:%M:%S}, {r.State}, {r.LoginSuccess}"
        for r in us_rows.itertuples()) or "none"
    nxt_user, nxt_date = burst["next_highest_user_day"]
    lines += [
        "",
        "## Part 7: Independent Analysis",
        "",
        "### Out-of-order timestamps",
        "",
        "- Rule: sorted by LogEntry, a row whose timestamp is earlier than the row before it",
        f"- **Out-of-order rows: {order['rows']:,}**",
        f"- By username: {listing(order['by_user'])}",
        f"- By date: {listing(order['by_date'])}",
        f"- By country: {listing(order['by_country'])}",
        f"- Distinct IP addresses: {order['unique_ips']:,} "
        f"(by first three parts of the address: {listing(order['ip_prefixes'])})",
        f"- The row just before each one belongs to a different username: "
        f"{order['before_by_other_user']:,}; to the same username: "
        f"{order['before_by_same_user']:,}",
        f"- How far back in time: {order['minutes_back_min']:,.1f} to "
        f"{order['minutes_back_max']:,.1f} minutes (median {order['minutes_back_median']:,.1f})",
        "- Note: out-of-order rows can result from delayed or batched logging, clock "
        "differences between systems, or other system issues. They are not, by "
        "themselves, evidence of intentional tampering.",
        "",
        f"### {FOCUS_USER} on {fmt_date(FOCUS_DATE)}",
        "",
        f"- Attempts: {burst['day_attempts']:,} ({burst['day_success']:,} successful, "
        f"{burst['day_failure']:,} failed)",
        f"- Attempts from outside the United States: {burst['foreign_attempts']:,}, "
        f"all failed, from {burst['foreign_first']:%H:%M:%S} to {burst['foreign_last']:%H:%M:%S}",
        f"- U.S. attempts that day: {us_text}",
        "",
        "**Timing and frequency (attempts from outside the U.S.)**",
        "",
        f"- Distinct seconds with an attempt: {burst['foreign_distinct_seconds']:,} "
        f"of {burst['foreign_attempts']:,} attempts",
        f"- Gaps between consecutive attempts of exactly 1 second: "
        f"{burst['gap_1s_share']:.2f}% (median gap {burst['gap_median']:g} s, "
        f"longest {burst['gap_max']:g} s)",
        f"- Attempts per minute: up to {burst['per_minute_max']}, "
        f"median {burst['per_minute_median']:g} in active minutes. The first and last "
        "minutes are partial and can have fewer than 60: "
        f"{burst['first_minute']:%H:%M} had {burst['first_minute_attempts']}, "
        f"{burst['last_minute']:%H:%M} had {burst['last_minute_attempts']}",
        "",
        "**Source IP addresses (attempts from outside the U.S.)**",
        "",
        f"- Distinct IP addresses: {burst['foreign_ips']:,} "
        f"(by first three parts: {listing(burst['foreign_ip_prefixes'])})",
        f"- Attempts per IP address: {burst['per_ip_min']} to {burst['per_ip_max']} "
        f"(median {burst['per_ip_median']:g})",
        f"- Times these IP addresses appear for any other username: "
        f"{burst['foreign_ips_used_by_others']:,}",
        "",
        "**How the day's LogEntry IDs line up with time**",
        "",
        f"- All {burst['day_rows']:,} attempts on {fmt_date(FOCUS_DATE)} have LogEntry "
        f"{burst['day_id_first']:,} to {burst['day_id_last']:,}",
        f"- The other {burst['others_that_day']:,} attempts that day (other usernames, "
        f"{burst['others_first']:%H:%M} to {burst['others_last']:%H:%M}) sit between "
        f"{FOCUS_USER}'s rows in that ID range; among themselves they are "
        f"{'in' if burst['others_in_time_order'] else 'not in'} time order",
        "",
        "**Other dates**",
        "",
        f"- {FOCUS_USER} on {burst['other_days']} other active days: average "
        f"{burst['other_days_mean']:.1f} attempts per day (most {burst['other_days_max']}), "
        f"{burst['other_days_failure_pct']:.2f}% failed, "
        f"{burst['other_days_ips']} distinct IP addresses, countries: "
        f"{listing(burst['other_days_countries'])}",
        f"- {FOCUS_USER} failure rate: {burst['overall_failure_pct']:.2f}% overall; "
        f"{burst['other_days_failure_pct']:.2f}% excluding {fmt_date(FOCUS_DATE)}, "
        f"which is below the company-wide rate of {basics['failure_pct']:.2f}% (Part 2)",
        f"- {FOCUS_USER} attempts from outside the U.S. on other dates: "
        f"{burst['foreign_other_dates']:,}",
        f"- Highest attempts by any other username on any day: "
        f"{burst['next_highest_user_day_attempts']:,} ({nxt_user}, {fmt_date(nxt_date)})",
        f"- Consecutive attempts by the same username 1 second or less apart, anywhere "
        f"else in the log: {burst['fast_pairs_outside']:,} "
        f"(most: {listing(burst['fast_pairs_outside_top'])})",
        "",
        "**What this does and does not show**",
        "",
        f"- Evidence consistent with automated login attempts: one attempt per second "
        "without a break, rotation across many IP addresses that no other user ever "
        "used, and every attempt failing.",
        f"- Not confirmed: unauthorized access. Every attempt from outside the U.S. "
        f"failed, and the only successful {FOCUS_USER} login that day came from the "
        "user's usual U.S. state. Confirming or ruling out a compromise would need "
        "records outside this log (for example, account activity after login, "
        "password-reset history, or confirmation from the user).",
        "- Locations are based on IP addresses, which can point to proxies or "
        "compromised machines rather than where a person actually was.",
        "",
        f"![{FOCUS_USER} attempts by hour on {fmt_date(FOCUS_DATE)} vs a typical day]"
        f"({BURST_CHART.relative_to(FACTS_FILE.parent).as_posix()})",
    ]

    FACTS_FILE.write_text("\n".join(lines) + "\n")


def main():
    logins = load_logins()
    employees = flag_employee_date_issues(load_employees())
    basics = basic_questions(logins, employees)
    chart_logins_by_weekday(basics["by_weekday"])
    emp = employee_login_counts(logins, employees)
    fail = username_failure_rates(logins, employees)
    chart_top_failure_rates(fail["top"], basics["failure_pct"])
    post = post_termination_logins(logins, employees)
    inactive = inactive_employees(logins, employees)
    nonemp = non_employee_logins(logins, employees)
    missing = missing_log_entries(logins)
    suspects = deletion_candidates(logins, missing)
    holidays = holiday_activity(logins)
    chart_holiday_activity(holidays["table"])
    travel = travel_distance_flags(logins)
    chart_travel_distance(travel["far_pairs"])
    order = out_of_order_timestamps(logins)
    burst = focus_user_burst(logins)
    chart_focus_user_burst(burst)
    write_facts(logins, employees, basics, emp, fail, post, inactive, nonemp,
                missing, suspects, holidays, travel, order, burst)
    print(f"Wrote {FACTS_FILE.name}")


if __name__ == "__main__":
    main()
