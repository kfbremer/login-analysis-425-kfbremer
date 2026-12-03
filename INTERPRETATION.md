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
- Agent's answer: All 12 flagged pairs are the same user, MPiddlesden66, moving between California and Illinois. That is the most important thing in the file, and it changes how I'd read each pair.

  What separates "investigate" from "explainable"

  - Distance versus location error: IP geolocation is off by tens of miles, not 1,760. Imprecise location data can't explain any of these pairs, so each one is either real movement, a VPN or proxy, or two people.
  - Feasibility: The implied speeds are 156–219 mph over 8–11.5 hours, which is possible by air but not by car. They are never impossible, and none is simultaneous.
  - Repetition and clustering: One round trip is a business trip. Crossings on consecutive days are not.
  - IP history: The same IPs recurring across months suggest fixed or known locations. A brand-new IP, especially a failed login, deserves more scrutiny.
  - Outcome at the new location: A failure followed by a success from the same IP is a typo. A failure with no success afterward is a possible password-guessing attempt.
  - Same-day flips: In this file, every change of location happens overnight, between a login at 20:25–23:46 and one at 07:49–08:05 the next morning. There are no same-day flips, which fits one person actually moving rather than two people sharing credentials.

  Three calls

  1. Jun 13 → Jun 14 (CA → IL, entries 5300683 → 5301005): explainable. Both logins succeeded, the gap was 8.6 hours (204 mph, so feasible by air), and the return flagged on Jun 16 → 17 completes a three-day round trip. I'd close it out with a quick check against travel or expense records.
  2. Nov 1 → Nov 2 (CA → IL, entries 6160221 → 6160686): probably explainable, but I'd check one thing first. The Illinois login failed, which is the only unusual part. Both IPs (68.6.118.120 and 73.246.117.19) appear in earlier flagged pairs, so they look like known locations rather than a new source. I'd pull the user's next few logins from 73.246.117.19 to confirm a success follows the failure. If none does, I'd upgrade this one.
  3. Nov 16 → Nov 17 (CA → IL, entries 6256557 → 6256958): investigate. This is the third cross-country flip in four days: CA → IL on Nov 14–15, IL → CA on Nov 15–16, then CA → IL again. Nightly cross-country trips could be booked flights, but they are not a plausible work pattern. This pair also uses an Illinois IP (216.171.10.132) that appears nowhere else in the file, with coordinates about 7 miles from the user's usual Illinois logins. I'd compare it with HR and travel records for those dates, check whether the IP belongs to a consumer ISP or a hosting or VPN provider, and ask the user directly.

  Across all 12 pairs, the Illinois side uses seven different IPs and the California side uses six. That is more than one fixed home or office would produce, so I'd run the IP ownership lookup on the whole set, not just the Nov 16–17 pair.

  Finally, the screening only shows pairs that met your threshold. A move with a longer gap, such as CA on Sep 9 and IL on Sep 20, wouldn't appear, so the true number of crossings is probably higher.
- Do you agree? I mostly agree with the agent's reasoning because I think the frequency of the location changes is more concerning than the distance itself, especially given the repeated trips between California and Illinois over just a few days. However, after asking Claude Code to verify the agent's findings, I noticed a few discrepancies. Although the agent was correct about the failed login on November 2, which was followed by a successful login 20 seconds later, it incorrectly identified the IP address from November 17 as unfamiliar. This IP address actually appeared in 40,404 records across 274 different usernames, suggesting that it could be a shared network.

  I still think the repeated location changes are worth investigating, but I would not automatically assume that a failed login followed by a successful one was simply a typo or that overnight location changes rule out shared credentials or VPN usage. I would want to review travel records and IP address information before reaching a conclusion.

## Part 7 — What we found on our own

For my independent analysis, I wanted to look further into EJeanneau51's unusual login activity on July 4, specifically the timing and frequency of the attempts and whether the timestamps appeared in chronological order.

I found 88 out-of-order timestamps, all associated with this username on July 4. What stood out to me even more was that there were 8,444 failed login attempts from IP addresses associated with North Korea, occurring exactly one second apart for over two hours across 100 different IP addresses. After excluding July 4, the user's overall failure rate dropped from 81.99% to 8.94%, which was actually below the company-wide failure rate.

I believe this finding is worth escalating because the consistency and frequency of the attempts suggest that they were automated rather than normal employee activity. However, since all of the foreign attempts failed, there is no direct evidence that unauthorized access occurred. As an additional test, I would review the company's authentication and security monitoring records to determine whether its automated security controls detected and responded to this unusual activity.
