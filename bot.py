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


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

def fmt_date(value):
    return "(blank)" if pd.isna(value) else value.strftime("%Y-%m-%d")


def write_facts(logins, employees, basics, emp):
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
    FACTS_FILE.write_text("\n".join(lines) + "\n")


def main():
    logins = load_logins()
    employees = flag_employee_date_issues(load_employees())
    basics = basic_questions(logins, employees)
    chart_logins_by_weekday(basics["by_weekday"])
    emp = employee_login_counts(logins, employees)
    write_facts(logins, employees, basics, emp)
    print(f"Wrote {FACTS_FILE.name}")


if __name__ == "__main__":
    main()
