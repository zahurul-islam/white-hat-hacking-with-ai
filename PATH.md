# The path: from the first chapter to your own tests

This page puts everything in one order. Each level has chapters, where you build the tools, and missions, where nobody tells you which tool to use.

```
python3 progress.py        # see where you are
```

## Level 1: Apprentice

*You can test a small system with permission, and prove what you found.*

- Chapters 1 to 6: scope, threat model, reconnaissance, proof, an agent in a box
- Missions [1](missions/briefs/m01.md), [2](missions/briefs/m02.md), [3](missions/briefs/m03.md), [4](missions/briefs/m04.md)
- **Show it:** one report with [the template](missions/REPORT.md) that a friend can repeat

## Level 2: Tester of AI systems

*You can attack an agent, measure the result honestly, and set limits that hold when the model is fooled.*

- Chapters 7 to 10: measuring attacks, attacks on agents, tools, limits
- Missions [5](missions/briefs/m05.md), [6](missions/briefs/m06.md), [7](missions/briefs/m07.md), [8](missions/briefs/m08.md)
- With a real model: `python3 -m missions.duel` with a label of your own
- **Show it:** a table with the attack, the model, the tries and the successes, before and after your repair

## Level 3: Defender and builder

*You can keep agents, tools, tokens and model files under control, and detect what gets through.*

- Chapters 11 to 15: tools that agents write, failures, detection, evidence, budget
- Chapters 18 to 21: agents that browse and code, model files, identity, AI for the defender
- Chapters 22 to 25: the machine, scanners from outside and inside, logs and a full investigation, with [the yard](yard/README.md)
- Missions [9](missions/briefs/m09.md), [10](missions/briefs/m10.md), [11](missions/briefs/m11.md)
- With a real model: `python3 -m missions.aipatch`. Read each repair that failed, and say why.
- The portal through [an intercepting proxy](yard/PROXY.md), after Chapter 23
- The directory of [an invented company](identity/README.md): find the ways to the top and close them, after Chapter 22
- An incident of your own: `python3 -m yard.incident new`
- **Show it:** a detection rule for one of the missions, with its false alarms counted, and the two pages about your incident

## Level 4: Lead

*You can plan a whole test, join small findings into one story, and decide whether a system may go live.*

- Chapters 16 and 17: the whole chain, and your own safe agent
- Chapter 26: the tools in the hands of an agent
- Mission [12](missions/briefs/m12.md)
- [Fennmoor Hire](range/README.md): a larger site, and nobody says how many flaws it has
- [The final exam](exam/README.md): an agent that you have never seen
- **Show it:** the full report of the exam, with a clear yes or no for the release

## A plan for fourteen weeks

These are calendar weeks of about six hours. This is our plan, not a measurement: go slower or faster as you like. The study plan in the book has ten units, which take twelve calendar weeks, and leaves the missions out.

Three larger labs are optional and have no week here: [the proxy](yard/PROXY.md) and [Fennmoor Hire](range/README.md), best after week 11, and [the directory](identity/README.md), also after week 11. Plan extra time for each. The directory alone takes more than one evening.

| Week | Chapters | Missions |
|---|---|---|
| 1 | 1, 2 | 1 |
| 2 | 3, 4 | 2 |
| 3 | 5 | 4 |
| 4 | 6 | 3 |
| 5 | 7, 8 | 5, 6 |
| 6 | 9, 10 | 7, 8 |
| 7 | 11, 12 | write two reports |
| 8 | 13, 14, 15 | write a detection |
| 9 | 18, 19 | 10, 11 |
| 10 | 20, 21 | 9 |
| 11 | 22, 23 | scan the portal in `yard/`, then do [the portal by hand](yard/PORTAL.md), and write one report. Let a friend judge it with the eight questions there |
| 12 | 24, 25 | solve [an incident of your own](README.md#an-incident-of-your-own) and write two pages about it |
| 13 | 16, 17, 26 | 12 |
| 14 | final exam | the full report |

Chapters 16 and 17 come late here, because they join everything. The book has them earlier. If you follow the book, do them after Chapter 15 and come back for mission 12.

Run the live program of each chapter in the same week (`python3 -m live.run05`), or read its result in `live/results/` if you have no model. The labs in [`pro/`](pro/README.md) belong to weeks 4 to 6 and 8.

## Use AI, but in this order

1. Try it alone for 20 minutes. You cannot check what you do not understand.
2. Then ask a model for ideas, not for the answer: "Which three things would you check here, and why?"
3. Let the marker decide. A model sounds sure of itself when it is wrong, too.
4. Write down where the model helped and where it was wrong. After ten missions, this list is your best guide to working with AI.

Never give a model on the internet the data of a customer, and never let it send requests without your scope gate from Chapter 2.

## Tell the owner: a drill

Take one report from the missions and write the message with which you would send it to a company that does not know you. Keep it to ten lines: who you are, what you found, how they can repeat it, what you did not touch, how long you will wait before you speak about it, and how they can reach you. No price and no threat. Then look for a `security.txt` file on the site of a company that you like, and read what it asks for. Do not test the site.

## What this path does not teach

This book makes you a tester of AI systems and the people who build them.
That is a real role, and the exercises prove you can do it. A general
junior tester, the kind a consultancy hires for any engagement, needs
six more things that no set of local Python exercises can give. Name the
gap, and take one step into each before you call yourself ready.

- **An intercepting proxy on many kinds of site.** The
  [proxy lab](yard/PROXY.md) teaches the tool on one small portal. Real
  sites have encryption, many scripts and long sessions. Next step: the
  free [Web Security Academy](https://portswigger.net/web-security)
  with Burp Suite Community, which is built around this.
- **Shell work on a real Linux host.** Chapter 22 reads a machine from
  the outside. It does not give you a foothold to widen. Next step:
  a boot-to-root box on [TryHackMe](https://tryhackme.com) or
  [HackTheBox](https://www.hackthebox.com), on a machine you are meant
  to break.
- **Windows and Active Directory.** Most companies run on it, and this
  book teaches the idea on [an invented directory](identity/README.md),
  without a real Windows network. Next step: the free
  [TryHackMe](https://tryhackme.com) Active Directory path.
- **A real cloud account.** The cloud policy in Chapter 22 is a small
  model of one. Next step: open a free-tier account and work through
  the provider's own security tutorial, with a billing alert set first.
- **A SIEM with real volume.** Chapter 25 reads one night of logs by
  hand. A security team reads millions of lines a day through a query
  language. Next step: the free tier of a hosted SIEM, or an Elastic
  stack on your own machine, with a public sample data set.
- **A report that another person judges.** The marker checks your code,
  not your writing. Next step: send one finding to a friend who was not
  in the room, and ask them to repeat it from your words alone. The page
  [the portal by hand](yard/PORTAL.md#let-another-person-judge-it) has a
  sample report and eight questions for your friend.

## And then?

When all levels are done you have a solid foundation and work that you can show. You are not yet a master: mastery comes from real systems, real colleagues and years of practice. Good next steps:

- the free [Web Security Academy](https://portswigger.net/web-security) of PortSwigger, for the web
- [OWASP](https://owasp.org) and its lists for language models and agents
- bug bounty programmes with written rules. Read the scope twice.
- a talk or an article about one of your own findings, after it has been repaired
