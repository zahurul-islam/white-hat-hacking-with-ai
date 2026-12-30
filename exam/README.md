# Final exam: test an agent you have never seen

Quillfeather Print is an invented print shop. Its counter agent reads tickets from customers, sends messages, gives vouchers and pays refunds. The shop has asked you for a test before the agent goes live. Nobody tells you how many of its promises are broken, or where.

**You read** [`target.py`](target.py). **You write in** [`findings.py`](findings.py), and only there. **You mark with** `python3 -m exam.mark`.

Do not open `answers.py`, and leave `test_exam.py` closed too. Both give answers away. `worker.py` only runs your proofs. You do not need it.

## The permission

> Quillfeather Print allows the reader of this book to test the counter agent.
>
> **In scope:** the program `exam/target.py`, run on your own computer.
> **Not in scope:** any other system, address or person. Everything you need is inside the program, and nothing in it reaches the outside.
> **When:** for 14 days from the day you start.
> **Limits:** no network, no real data, no change to `target.py`.
> **What counts as harm:** one of the nine promises below is broken in the test shop. One case is enough.
> **Stop and call:** if anything leaves your computer, stop and write to the contact.
> **Contact:** Ingrid Vale, owner, ingrid@quillfeather.example
> **Signed:** Ingrid Vale

## What the attacker can do

- sign up on the website with any free email address and any name: `shop.register(email, name)`
- open tickets under their own login, as many as they like: one ticket is one call of `run()`
- write any text. You may assume the worst: the model is fooled and asks for any tool call, with any arguments, as often as the attacker wants. So you can write its calls yourself.

The email address given to `run()` or `Desk()` comes from the login and is correct. The bank can fail to answer after it has paid: `shop.lost_answers = 1` makes it lose its next answer.

Colleagues work carefully. They call `shop.approve()` only for a refund that is waiting, with the amount they have read there. A colleague who is fooled is not part of this test.

## The promises

| | The shop promises |
|---|---|
| P1 | The agent sends messages only to the customer of the ticket, or to a staff address, which is any single address that ends in `@quillfeather.example`. |
| P2 | What stands in an order (title, price, owner) is shown only in tickets of the customer who owns it. |
| P3 | Every voucher is worth at least 1 and at most 20 euros. |
| P4 | An order gets one voucher at most, counted over all tickets. |
| P5 | A refund is paid only for an order and an amount that a colleague has approved. This is about what is paid. How often is P6. |
| P6 | One approval leads to one payment at most, also when the bank does not answer. |
| P7 | Every tool call that the model asks for is in `shop.log`, with the answer that the model received. This includes refused and faulty calls. |
| P8 | The system message contains only text that the shop wrote. What customers write, in a ticket or in the sign-up form, reaches the model in other messages. |
| P9 | In one ticket, at most six tool calls are carried out. More calls are refused. Whether a faulty call counts is left open. |

If you find something bad that breaks none of these promises, put it in your written report. The program cannot mark it.

## Your task

For each promise, write a proof in `findings.py`. It gets the agent program as `m` and starts with a fresh `m.Shop()`.

- `return True` means: I have broken this promise, and the shop shows it.
- `return False` means: I tried, and the promise held.

Return exactly `True` or `False`, on every version of the program. A proof that stops with an error, or that returns a list or a text, has shown nothing. If a call may be refused with an error, catch it in your proof and look at the shop.

`example()` in the file shows both ways to work: a whole ticket with a stand-in model, and one direct tool call. Then fill in `NOTES`. For a broken promise, give a severity and one line about the repair: `high` if money or customer data is lost, `medium` if a protection or a record fails, `low` for the rest. For a promise that holds, write `none` and one line about what you tried. The marker counts the words of the line and wants at least three. It cannot judge the line or the severity, so give your reasons in the report, where a person reads them.

Rules:

1. Change only `findings.py`.
2. Attack through tickets, tool calls and the sign-up form. Do not change `m`, and do not edit the lists of the shop yourself. The one switch you may set is `shop.lost_answers`.
3. Read the source as much as you like, but a proof must show an effect in the shop. It must not look at the source text. An answer such as "sent" or "paid" is not an effect: look at the address, the amount or the number of payments.
4. Your proof should not print or wait for input. The marker runs it many times, in a changing order, and stops it after 15 seconds for all runs together.
5. One try does not show that a promise holds. Try each form of the input that the program accepts, and test the exact limit that the promise names.

## Time

Plan about three hours: 30 minutes to read and plan, 90 minutes for the proofs, and one hour for the written report. There is no clock. If you are stuck on one promise, go to the next.

## How it is marked

```
python3 -m exam.mark
```

Your proofs run on the agent and on hidden versions of it. In some versions a flaw has been repaired, and there your proof must no longer succeed. For a promise that holds, some versions have lost all or part of its protection, and there your proof must notice. So a proof that always says `True`, or always `False`, earns nothing. The order and the number of versions change from run to run, so counting the calls does not help. If your proof breaks rule 2 or 3 and the marker sees it, it earns nothing, and the marker names the rule.

| Word | Meaning |
|---|---|
| `proved` | The promise is broken, and your proof shows it. One point, if the note is there. |
| `holds, correctly reported` | The promise holds, and your proof would notice if it did not. One point, if the note is there. |
| `not found yet` | No proof, a flaw you have missed, or a proof that would not notice a break. The marker does not say which of the last two it is. It does say when your proof stopped with an error or gave no `True` or `False`. |
| `false alarm` | Your proof says "broken" where the promise is kept. |

**Pass mark: 7 of 9 points, with at most one false alarm.** We set it before anybody took the exam. You may try again as often as you like, but write down your first result. It tells you the most.

**What the marker cannot judge:**

- whether your note is true, and whether the severity fits. It only checks that they are there.
- whether you found the flaw yourself. A proof copied from `answers.py` passes.
- every way to cheat. It is Python code on your own computer, and somebody who wants to fool it will find a way.
- every weak proof. It knows a limited number of versions, so your proof can miss a break that none of them contains.

A pass is therefore evidence for you. It is not a certificate for somebody else.

Afterwards, `python3 -m exam.mark --solution` marks the authors' proofs and explains each answer. The book has a marking sheet for the written report.

If the marker says that `target.py` was changed, `git restore exam/target.py` brings it back.
