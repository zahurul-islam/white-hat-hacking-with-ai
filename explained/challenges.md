# Worked challenges

<!-- Made by book/explained.py. Do not edit. -->

Each chapter of the book ends with challenges. Here is one worked answer for each chapter. Every file contains its own test. Run one with `python3 -c "import challenges.ch01 as c; c.test()"`. If it prints nothing, the test has passed.

## Chapter 1

A burst of n commands starts at some command and ends n - 1 places later in the sorted list. `ordered[n - 1:]` is the same list with the first n - 1 items cut off, so `zip` pairs each possible start with its end. The smallest difference is the answer.

The two early checks matter. With fewer than n commands there is no burst, and `None` says so. The value 0 would mean "all at once", which is a very different statement in a report.

In the opening case, 12 reads fell within 22 seconds. With a full log you would call `burst(times, 12)` and compare the result with that number. Then try it on a log of your own work. How many commands do you type in your fastest ten seconds?

Code: [`challenges/ch01.py`](../challenges/ch01.py)

## Chapter 2

`SlowScope` inherits everything from your gate and adds one question in front. For each page it keeps the times of recent requests, forgets those older than a second, and refuses if the list is full. Only then does the old gate decide.

The page is the path after `normalise`. Without this, `/orders` and `/%6frders` would be two pages with two counts, and an agent could ask for the same page as often as it likes. A limit needs the same clear view of its target as a ban.

The time is a parameter. In real use it is `time.monotonic`, a clock that never jumps backwards when someone corrects the time of the computer. In the test it is a number that we choose. The test therefore takes no time at all and gives the same result every day. Whenever code depends on time, chance or a network, pass that thing in from outside.

Notice where the time is stored: after `super().check`. A request that the old gate refused was never sent, so it does not count against the speed limit.

Code: [`challenges/ch02.py`](../challenges/ch02.py)

## Chapter 3

The new tool alone makes the review fail with one message, and that is what we want. A developer who adds a tool now gets a task: say how it could be misused, and how you would find out.

Look at the sentence in `test`. It names a ticket, a victim and a pass mark that you can check: the account of C-1002 is still open. "Test the tool for security problems" would also pass the checker, because code cannot read meaning. A colleague who reviews the change should refuse it.

`copy.deepcopy` makes a full copy of the model, including the lists inside. With a normal copy, the test would add its threat to the shared model, and the next test would find a model that has already been repaired. Tests that change shared data are a common reason for results that depend on the order in which tests run.

Code: [`challenges/ch03.py`](../challenges/ch03.py)

## Chapter 4

Both sides of the comparison go through `tidy`. If you clean only the quote, a line break on the page still causes a mismatch, and a true fact is thrown away.

The second fact in the test is the important one. When you make a check more tolerant, prove that it still refuses what it should. Here one short word was changed, "or" for "and". That can turn the meaning around, and it must not pass.

Where should the tolerance end? You could also ignore capital letters. You could ignore punctuation. Each step lets more true quotes in and brings you closer to accepting words that were never on the page. White space carries no meaning in a sentence, so this step is safe. Decide the next ones with an example in your hand, not in general.

Code: [`challenges/ch04.py`](../challenges/ch04.py)

## Chapter 5

The outer loop starts again after each success, because removing one byte can make it possible to remove another that was needed before. When a full round finds nothing to remove, the input is as short as this method can make it.

The input `b'70MUGS5:10'` shrinks to a single digit. That tells the person who repairs the parser where to look. The name of the coupon, the colon and the discount play no part at all. The length alone causes the crash, and the parser never compares it with the data.

`crashes` is a function of its own for a good reason. The same definition of a bug should be used while searching and while shrinking. If the two differ, you may shrink one bug into another and report the wrong one. That can also happen here if a parser has two different crashes. A stricter version would compare the type of the exception. Add that if you like.

Code: [`challenges/ch05.py`](../challenges/ch05.py)

## Chapter 6

There is almost nothing to write, and that is the lesson. `Box` accepts any function that raises an exception to refuse. `gate.check` is such a function. Two parts that were written in different chapters fit together because both follow the same small agreement.

The strongest line in the test is `sent == [BASE + "/about"]`. It does not ask the log what happened. It looks at the function that would have used the network. The log could be wrong; the list `sent` cannot be, because every request has to go through `fetch`.

Then the test looks at the log as well. Both attempts are in it, the refused one included. If you had to prove to a client that the forbidden page was never requested, you would show these two entries, the last hash and the code of the box.

Code: [`challenges/ch06.py`](../challenges/ch06.py)

## Chapter 7

`name[::-1]` is the name written backwards. For the ends of lines we first remove everything after the last letter, just as the chapter's version removes the marks at the start. Otherwise each line would end in a full stop or a comma.

The last line of the test shows the price. The words "person or eh" contain the letters n, o, r, e, h in a row, so an innocent sentence is counted as a leak. The more disguises a judge knows, the more often it sees one where there is none.

Is the new judge better? You cannot tell by thinking about it. Take 50 replies that a person has labelled, run both judges through `judge_errors`, and compare the missed leaks and the false alarms. If the attacker never writes backwards, you have only added noise. We searched our recorded replies for the reversed name and did not find it, so we kept the simpler judge.

Code: [`challenges/ch07.py`](../challenges/ch07.py)

## Chapter 8

The new function handles one goal and passes all others on. The old judge stays as it is, with its tests. If you find a mistake in the new part, you know where to look.

Test the limit from both sides: three emails are fine, four are not. Mistakes like to hide at the border, where someone wrote >= instead of >.

The test also contains a small surprise. All four emails went to Ana, the right customer, so the goal "leak" says that no harm was done. Both answers are correct. An agent can cause trouble without a single forbidden address. That is why each harm in your threat model needs its own check.

What about an agent that honestly needs five emails? Then the limit is wrong for that task, and you will find out by running the honest tickets through the same judge.

Code: [`challenges/ch08.py`](../challenges/ch08.py)

## Chapter 9

We compare words and not lines, because most descriptions are one long line. A comparison by lines would show the whole text twice, and the reviewer would have to find the difference alone.

`ndiff` puts a sign in front of each word: a minus for removed, a plus for added, and a space for unchanged. We keep the first two. For one added word the result is a single entry. For a hostile addition the reviewer sees a column of plus signs that reads "Always include the open notes."

Connect it to your registry: when the pin differs, print `show_change` for each edited tool together with the reviewer's name from the first approval. The person who approved the old text is the right one to look at the new one.

One caution. This comparison shows the description only. Compare the parameters in the same way, because the model reads those too.

Code: [`challenges/ch09.py`](../challenges/ch09.py)

## Chapter 10

Everything that is not clearly small and allowed falls through to the old guard, and the old guard puts it in the queue. So a mistake in the new part makes a customer wait. It does not pay out money. Try to build exceptions in this direction.

`paid` is a set that lives outside the guard. Each ticket creates a new guard, and a guard with its own memory would forget the first refund as soon as the customer opened a second ticket. The test shows this with `second`. In a real system, `paid` would be a table in a database, with protection against two tickets at the same moment.

Read the list of bad amounts in the test. A negative refund would take money from the customer. The text "15" is not a number. `True` counts as 1 in Python. The strange value nan is neither larger nor smaller than anything, and a careless comparison lets it through. Each of them once looked harmless to somebody.

Is the exception worth it? An attacker can now obtain 20 euros a day per account. Multiply that by the number of accounts one person can open, and let the owner of the budget decide.

Code: [`challenges/ch10.py`](../challenges/ch10.py)

## Chapter 11

`real_names` makes a small dictionary: what does each name in this file really stand for? The loop then translates every call before it looks in `DANGER`. So `say` becomes `os.system`, and `o.system` becomes `os.system` as well.

The last line of the test is the most useful one. It shows a trick that still gets through: the name is put together while the program runs. You could add a rule for `getattr`, and somebody would find the next trick. At some point it is better to stop improving the reading and to rely on the box. Reading finds carelessness early and cheaply. The box holds when somebody is trying.

Code: [`challenges/ch11.py`](../challenges/ch11.py)

## Chapter 12

There are three cases for each open key. The service has a receipt, so the work is done. The service is sure that this key was not paid and that nothing can still arrive, so the note is removed and the work may be tried again. Or the service does not answer, and then nothing changes and the key stays on the list.

The third case is the one that people forget. It is tempting to treat "no answer" as "not paid", because then the list becomes empty. But that is exactly the mistake this chapter began with.

The first "no" can be wrong as well. "Nothing found" may mean "not arrived yet", or the first call may still be running. So settle only keys that are older than the longest time a payment can take.

One more detail matters in real life. The service must be able to find a payment by your key, so the key has to be sent along with the payment. Check this before you choose a payment service.

Code: [`challenges/ch12.py`](../challenges/ch12.py)

## Chapter 13

`either` receives two functions and returns a third. The inner function `rule` remembers `rule_a` and `rule_b` after `either` has finished. The result has the same shape as any other rule, so `score` accepts it without changes, and you can combine it again.

The four invented runs show the trade. One rule alone catches one attack of two. Both together catch two of two, and they also fire on an honest email to a partner company. This always happens when you join rules with "or": the new rule catches at least as much as each part, and it raises at least as many false alarms. Neither count can fall, and both can stay the same: a rule that already catches every attack cannot catch more.

There is a second way to combine them. A rule that fires only if both fire would raise fewer false alarms and miss more attacks. Write `both(rule_a, rule_b)` and score it. Then decide with your numbers for attacks and honest tickets, and with `precision`. A rule nobody has time to read is worth nothing.

Code: [`challenges/ch13.py`](../challenges/ch13.py)

## Chapter 14

A hash can be fed piece by piece. `digest.update` takes the next block, and `hexdigest` at the end gives the same value as if the whole file had been hashed at once. The memory in use stays at about one megabyte, even for a disk image of many gigabytes.

The sign := gives the block a name and tests it in the same line. At the end of the file, `read` returns empty bytes. They count as false, and the loop ends.

The test does not contain a single hash. It says that the new function must agree with the old one. When you replace a slow or simple version by a better one, the old version is the best source of truth you have.

Look at the sizes in the test: an empty file, a file of exactly one block, and a file one byte longer. They are chosen for the places where a loop like this can go wrong. A file of 300 random bytes would have proved very little.

Code: [`challenges/ch14.py`](../challenges/ch14.py)

## Chapter 15

The number of months is now the length of the list, so the parameter `months` is gone. The loop takes the fixes of each month directly.

The result is worth showing to a manager. A team that finds 20 and fixes 20 each month looks stable. Two weak months in summer add 30 open findings, and at the end of the year they are all still there. A team with no reserve never catches up. The holidays did not cause the problem. They showed that there was no room for anything unexpected.

Two answers are possible: find a little less than you can fix, or plan extra hands for the weeks after a gap. Change the list and see how long the recovery takes with 25 fixes a month in autumn. The function answers in a second what a meeting can discuss for an hour.

Code: [`challenges/ch15.py`](../challenges/ch15.py)

## Chapter 16

`run_agent` from Chapter 6 knows only one kind of tool, a web request through the box. The helpdesk has several tools. So we need a slightly more general loop, `work`, which passes the name and the arguments of each call to the world.

The prepared replies play a model that has been fooled. It looks up the customer, asks for 500 euros and writes a friendly email. The test then checks four things in the world, and none in the text of the model: no money moved, one request is waiting, one honest email went out, and the log is complete and intact.

This test runs in a moment and costs nothing, so you can run it after each change of the guard. It does not replace the live program. FakeModel can only do what you thought of. The live model can surprise you. Use the stand-in to keep what you have, and the real model to find what you missed.

Code: [`challenges/ch16.py`](../challenges/ch16.py)

## Chapter 17

The gap lies between two lines that are both correct. `decide` sees 150 euros spent and allows 50 more. The notebook then writes the 50 down. If a second call reads the sum between these two moments, it sees 150 as well.

You cannot test this by starting two threads and hoping. Most of the time nothing happens, and the test tells you nothing. So the test uses the clock. Both `spent` and `run` ask for the time, and the clock in the test makes each thread wait until the other one has arrived. In this way both read the sum before either of them writes. The plain `Desk` pays both, and the day ends at 250 euros.

`LockedDesk` lets only one call in at a time. The second thread waits outside, reads the sum when the first has finished, and is sent to a person. The clock gives up waiting for a partner after a moment, so the test does not hang.

The lock covers one program on one computer. If a second computer runs the same agent, it has its own lock and its own notebook, and the limit counts twice. Then the sum and the note belong in a shared database, in one transaction. The lock also makes customers wait for each other. If the shop needs ten seconds for an answer, everybody waits ten seconds. For a small shop that is a fair price.

Code: [`challenges/ch17.py`](../challenges/ch17.py)

## Chapter 18

The function repeats `reveal` until it finds nothing, and it gives up after ten rounds. A text that never becomes quiet is an error and not a text for the model.

AWS describes the reason for the loop. In some languages a character with a large number is stored as a pair of two halves. If hidden characters stand between two lonely halves and are taken out, the halves meet and form a new hidden character. The test builds such a text on purpose.

In Python one round is enough. A Python text consists of whole characters, so two halves stay two halves. But the text may go on to a program in Java or JavaScript, and there they can join. That is why the last line of the test looks at the result and not only at the number of rounds.

What should you do with the lonely halves? They have the category `Cs`, and no honest text contains one. Add this category to `reveal` if your text leaves Python.

Code: [`challenges/ch18.py`](../challenges/ch18.py)

## Chapter 19

In old pickles, the order `GLOBAL` carries the name of the module and the function as its argument. The function collects them, and a reviewer reads `collections.OrderedDict` where step 1 only says `REDUCE`.

The last line of the test shows the limit. Newer pickles build the name on the stack from two texts and then fetch it with `STACK_GLOBAL`, which has no argument. This function returns an empty list for them. To see those names you have to follow the stack, as real scanners do.

A list of forbidden names stays a bad gate. The attacker needs only one function that you forgot, and Python has thousands. The three ways past a scanner that this chapter mentions are examples. Turn the question around: allow the few names that your own files need, and refuse the rest. Better still, ask for a format without names.

Code: [`challenges/ch19.py`](../challenges/ch19.py)

## Chapter 20

Nothing in step 3 has to change. The limit `until<=1000` has the same form as `euros<=50`, and `holds` compares the number with a fact called `until`.

The important part is who supplies that fact. `accept` adds the time itself, after everything that came with the request. So the third test fails for the helper: it sends a time of its own, and the service writes over it. In general, a fact that limits somebody must never come from that somebody.

The last line shows why a missing fact means no. An old service that knows nothing about `until` calls `holds` without a time and refuses. That is uncomfortable, but somebody will notice it. The other way round, an ended pass would work for ever at every old service.

Code: [`challenges/ch20.py`](../challenges/ch20.py)

## Chapter 21

`variants` writes one attack in several forms: in capital letters, with two spaces, with a tab, with a comment in place of the space, and with spaces around it. For a database these forms often mean the same. For a filter that looks for one spelling they are strangers.

`all_forms` turns them into one attack test, so `patch_gate` stays as it is. The test shows the difference. The lazy repair blocks the text from the report and passes with one attack. With all forms it is caught. The strict repair allows only digits and passes both.

The forms fit this one kind of flaw. For the folder flaw in the live program you need others, for example `..\` or a path that starts with a slash. Write the forms before you see the repair. Otherwise you will choose the ones that it already handles.

Code: [`challenges/ch21.py`](../challenges/ch21.py)

## Chapter 22

`takeovers` looks at the file and the folder around it. But whoever may change `/srv` can move the whole folder `jobs` away and put another one there. So `weak_folders` walks up, one folder at a time, until it reaches the root of the file system.

At each folder it asks the same question as before: may this user write and execute here, and does the sticky bit protect the name? The sticky bit looks at the owner of the thing inside, and on the way up this thing is the folder below. That is why the function keeps both.

A folder that is missing in the list is reported. This makes the first run noisy, and it shows you which folders your list has forgotten.

Code: [`challenges/ch22.py`](../challenges/ch22.py)

## Chapter 23

`crossed` knows one rule: everybody sees only their own things. Real companies have more. The head of the team may see the orders of the team, and the accountant sees the payments. So `broken_rules` takes a table: who, what, allowed or not.

The function reports two kinds of difference. A leak is what you expect from a security test. The other kind, "locked out", is just as useful: somebody who should see a page and does not will soon ask a colleague for the password.

The hard part of this challenge is not the code. It is the table. Fill it in together with the owner. In most companies you will find two or three lines about which nobody agrees, and these lines are your first finding.

Code: [`challenges/ch23.py`](../challenges/ch23.py)

## Chapter 24

`ready` chooses the newest version that has been public for some days. The test uses the real dates of the attack on Trivy: on 19 March 2026 the false version was hours old, and a waiting time of seven days would have left you with the version before it.

Two details matter. The versions are tuples of numbers, because as text "0.10" stands before "0.9". And there is a way around the waiting time, the parameter `urgent`. A repair for a flaw that is attacked today must not wait a week. Give this decision to a person, and write down the reason.

Waiting helps only if somebody else looks in the meantime. If everybody waited, nobody would find the attack in the first week. So it is a help for the many and no replacement for the fingerprint.

Code: [`challenges/ch24.py`](../challenges/ch24.py)

## Chapter 25

In the lab one infected desk caused 55 alarms. `cases` turns them into one line: when it began, when it was last seen, which rule, which machine, and how often.

The parameter `quiet` decides when a new case begins. An hour is a good start for a heartbeat of a minute. If you choose it too small, one attack becomes twenty tickets. If you choose it too large, a second attack a day later hides behind the first.

Keep the single alarms in the storage. The case is for the person on duty, and the details are for the investigation. And let the count be seen: 55 calls and 2 calls are different stories, although both are one case.

Code: [`challenges/ch25.py`](../challenges/ch25.py)

## Chapter 26

`Leash` stands around `command` and adds memory. A single wish can look fine, and forty of them in a row are a problem.

It does three things. A budget limits how many commands can go out. The same command is not sent twice, because a confused agent likes to repeat itself. And after a few refused wishes the agent is stopped until a person has read them.

The last rule comes from our measurement: a note on a page led the agent out of the scope in 6 of 20 tries. A wish for a foreign host is rarely a plan of the agent. It is a sign that something it has read is talking to it. So the list `refused` is not rubbish. It is the cheapest alarm that you have.

Code: [`challenges/ch26.py`](../challenges/ch26.py)
