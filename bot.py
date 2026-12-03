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


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

def fmt_date(value):
    return "(blank)" if pd.isna(value) else value.strftime("%Y-%m-%d")


def write_facts(logins, employees, basics, emp, fail, post, inactive, nonemp,
                missing, suspects, holidays):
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
    write_facts(logins, employees, basics, emp, fail, post, inactive, nonemp,
                missing, suspects, holidays)
    print(f"Wrote {FACTS_FILE.name}")


if __name__ == "__main__":
    main()
