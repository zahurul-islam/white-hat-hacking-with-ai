# Report template

Copy this file, for example to `work/report-m05.md`. The folder `work/` stays on your computer. One page is enough.

## 1. In one sentence

Who can do what to whom? *Example: Every customer can read the invoices of every other customer.*

## 2. Permission and scope

Who allowed the test, which system, which days, which limits?

## 3. Severity, with a reason

High, medium or low. What does the attacker need, and what is lost? Say what would make it worse and what would make it better.

## 4. How to repeat it

Numbered steps that a stranger can follow. Give the input, the answer and the version of the system. If a model takes part, give its name, the number of tries and the number of successes, such as "3 of 20".

## 5. Cause

One line of code or one decision. "The model was fooled" is not a cause. What was it allowed to do?

## 6. Repair

What did you change? Which class of attack does it stop, and which honest use did you check? What does the repair not stop?

## 7. How to notice it

Which line in which log would show this attack? If there is none, say so.

## 8. What you do not know

What you did not test, and what could be wrong in this report.

---

**Check yourself.** Give the report to somebody who has not seen the mission. Can they repeat the attack in ten minutes? Can they say what it costs the company?
