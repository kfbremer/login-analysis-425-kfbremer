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
- Agent's answer: Independence Day (2022-07-04) is the one that doesn't match. It had 8,533 attempts, 5.4% above the Monday baseline, while the other three holidays dropped about 98%. Memorial Day, Labor Day and Thanksgiving had 164–180 attempts each, which fits the expected pattern.

  The cause is almost certainly one account, EJeanneau51. That username made 8,445 of the 8,533 attempts, about 99%. Three details point to a failed-login attack or a malfunctioning script rather than normal work:

  - Failures: 8,458 of the 8,533 attempts failed, and only 75 succeeded.
  - Location: 8,444 attempts came from outside the US, while the other three holidays had none.
  - Remaining activity: Without that account, the day had 88 attempts, a drop of about 98.9%. That matches the other holidays.

  So the holiday itself was quiet, and the total was inflated by this account.

  What I would investigate:

  1. The attempts themselves: I'd pull the EJeanneau51 rows and check the timing (a steady rate or bursts), the source IPs and countries (one or many), and whether any attempt succeeded. A few of the 75 successes could belong to this account, which would make it a likely compromise. If the other 75 or so successes were all from other users, that would suggest the attack failed.
  2. The account's history: I'd check employee_data.csv for this user's hire and termination dates, since an attack on a terminated employee's username looks different from one on a current employee. I'd also look at their normal login locations and volume, and whether the account was active or had failures before or after July 4.
  3. Wider patterns: I'd check whether other usernames were targeted that day (the log shows 73 distinct names), whether similar bursts happened on non-holiday dates, and whether the source IPs appear elsewhere in the log.
  4. Follow-up: I'd check whether EJeanneau51 has any activity around the LogEntry gaps from your earlier analysis, so the two findings can be compared.

  One caution on your setup. The "expected" figure is the average of non-holiday Mondays, and the Mondays range from 7,448 to 8,816. That is a reasonable comparison, but the holiday drop is so large that the choice of baseline doesn't change the conclusion.
- Do you agree? I agree with the agent's overall reasoning, especially because removing just one username made Independence Day's login activity much more consistent with the other three holidays. I also think it is interesting that EJeanneau51 was already flagged in my earlier analysis for having an unusually high failure rate and being inactive for 45 days. I would want to look more closely at the account's IP addresses, login locations, and whether any of its attempts on July 4 were successful before concluding that the account was compromised.

## Part 6 — Travel distance

Your threshold and what the bot flagged:

For my initial analysis, I used the Haversine formula to calculate the distance between consecutive U.S. login attempts by the same username. I considered travel potentially impossible if two login locations were at least 100 miles apart and required a travel speed greater than 500 mph, or if the attempts occurred simultaneously. This initial threshold resulted in zero flagged pairs.

After reviewing the preliminary results, I decided to include an additional screening threshold of at least 1,000 miles within 12 hours. Although this distance is physically possible to travel within that time, I felt that repeated activity of this nature was worth looking into.

The additional threshold resulted in 12 flagged pairs, all belonging to MPiddlesden66, with logins alternating between California and Illinois. Seven pairs involved successful logins on both ends, while five included one failed attempt. None occurred on the same calendar day because all 12 pairs crossed midnight. While this pattern could be explained by a VPN or legitimate travel, I think the frequency of these location changes is worth investigating further.

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 7 — What we found on our own

[What did you look for? What (if anything) did you find? Do you think it's worth escalating? What's one additional check that would help you decide?]
