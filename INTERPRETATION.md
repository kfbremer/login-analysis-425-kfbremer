# Findings and Interpretation

**Course/NetID:** ACC 425, kfbremer

This file is entirely yours — `bot.py` never reads or writes it. `FACTS.md`, the CSVs, and the charts are the computed half of this lab; this file is the judgment half. Replace every bracketed placeholder below with your actual answer. A few sentences per item is normally enough.

## Part 2 — Logins by day of week

The pattern of login attempts makes sense to me since most employees are expected to work Monday through Friday rather than on the weekends. I found the chart helpful because it made it much easier to visualize how significantly login activity dropped on Saturday and Sunday compared to the rest of the week. Overall, the pattern seems reasonable for a typical workweek.

## Part 3 — The failure-rate list

The first thing that stood out to me was the Admin username, which had a 100% failure rate across 1,277 login attempts and was not listed in the employee file. I found this suspicious because it could indicate that someone was repeatedly trying to gain unauthorized access to the system. EJeanneau51 also stood out to me because their failure rate of 81.99% was significantly higher than the overall failure rate of 19.85%. Although neither finding necessarily confirms unauthorized activity, I think both are worth investigating further.

**Post-termination logins:** [A sentence or two describing what you found.]

**Inactive accounts (30+ days, not terminated):** [A sentence or two describing what you found.]

**Non-employee logins:** [A sentence or two describing what you found.]

## Part 4 — Who deleted the records

Your candidate and one-sentence reasoning:

[Your answer and reasoning.]

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 5 — Holidays

Your baseline/expectation and what the bot found:

[What did you expect, and what did the bot compute?]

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
