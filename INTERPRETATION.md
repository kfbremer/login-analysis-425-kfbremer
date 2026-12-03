# Findings and Interpretation

**Course/NetID:** ACC 425, kfbremer

This file is entirely yours — `bot.py` never reads or writes it. `FACTS.md`, the CSVs, and the charts are the computed half of this lab; this file is the judgment half. Replace every bracketed placeholder below with your actual answer. A few sentences per item is normally enough.

## Part 2 — Logins by day of week

The pattern of login attempts makes sense to me since most employees are expected to work Monday through Friday rather than on the weekends. I found the chart helpful because it made it much easier to visualize how significantly login activity dropped on Saturday and Sunday compared to the rest of the week. Overall, the pattern seems reasonable for a typical workweek.

## Part 3 — The failure-rate list

The first thing that stood out to me was the Admin username, which had a 100% failure rate across 1,277 login attempts and was not listed in the employee file. I found this suspicious because it could indicate that someone was repeatedly trying to gain unauthorized access to the system. EJeanneau51 also stood out to me because their failure rate of 81.99% was significantly higher than the overall failure rate of 19.85%. Although neither finding necessarily confirms unauthorized activity, I think both are worth investigating further.

**Post-termination logins:** I found 4,595 login attempts across five employees after their recorded termination dates, with 3,413 of those attempts being successful. One employee in particular stood out to me because their termination date was in 2013, yet they still had thousands of login attempts in 2022.

**Inactive accounts (30+ days, not terminated):** Two current employees had not logged in for at least 30 days as of December 1, 2022. AFilon70 had been inactive for 107 days, while EJeanneau51 had been inactive for 45 days and was also identified earlier as having an unusually high failure rate.

**Non-employee logins:** There were 1,277 login attempts that did not match an employee in the employee file, all of which came from the Admin username and were unsuccessful. These attempts originated from 42 recorded countries, with China, Canada, and Germany accounting for the highest numbers of failed attempts.

## Part 4 — Who deleted the records

Your candidate and one-sentence reasoning:

I identified Alena Bovaird (ABovaird72) as the most likely candidate for further investigation because she was the only employee who successfully logged in before the first recorded gap on all 13 dates with missing records, although this alone does not prove she was responsible for deleting them.

The agent's take:
- Agent's answer: Alena Bovaird (ABovaird72) is a lead for follow-up, not a conclusion. She is the only employee with a successful login before the first recorded gap on all 13 affected dates, and gaps in the sequential LogEntry IDs mean rows were removed after being written, so the person responsible had to be active in the system around those times. This is circumstantial because the login policy says many logins per day are normal, so heavy or early-morning use could produce the same pattern, and being logged in does not show she had the access to delete log records.

  Test to run before concluding anything: a placebo test of the same criterion. I would pick 13 comparison dates that have no gaps, matched where possible by weekday and volume. On each date I would apply the same rule, “successful login before the cut point”, using a randomly chosen cut point. If ABovaird72, or several other employees, also meet the criterion on all or nearly all of the placebo dates, the pattern comes from her routine rather than the gaps. If she passes on the gap dates but rarely on the placebo dates, the finding is much stronger. Either result would then need the next step: checking who actually has write or delete rights on the log store.
- Do you agree? I mostly agree with the agent's response because I think comparing Alena's login activity on dates with missing records to dates without missing records would help determine whether this pattern is actually unusual for her. However, I don't necessarily agree that the records had to have been deleted around the time of the gaps, since they could have been removed at a later time. I would also want to look into her account permissions before drawing any conclusions.

## Part 5 — Holidays

Your baseline/expectation and what the bot found:

Since the company is closed on these four holidays, I expected login activity to be significantly lower than on a typical workday. I chose to compare each holiday to the average number of login attempts on non-holiday occurrences of the same weekday to account for differences in activity throughout the week.

Memorial Day, Labor Day, and Thanksgiving all met my expectations, with approximately 98% fewer login attempts than usual. Independence Day, however, stood out because it had 5.41% more login attempts than a typical Monday. After excluding EJeanneau51, who accounted for 8,445 of the 8,533 attempts, login activity was 98.91% below the original baseline, making it much more consistent with the other holidays.

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 6 — Travel distance

Your threshold and what the bot flagged:

[What threshold or rule did you use, and how many pairs did it flag?]

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 7 — What we found on our own

[What did you look for? What (if anything) did you find? Do you think it's worth escalating? What's one additional check that would help you decide?]
