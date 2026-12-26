# The path: from the first chapter to your own tests

This page puts everything in one order. Each level has chapters, where you build the tools, and missions, where nobody tells you which tool to use.

```
python3 progress.py        see where you are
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
- Missions [9](missions/briefs/m09.md), [10](missions/briefs/m10.md), [11](missions/briefs/m11.md)
- With a real model: `python3 -m missions.aipatch`. Read each repair that failed, and say why.
- **Show it:** a detection rule for one of the missions, with its false alarms counted

## Level 4: Lead

*You can plan a whole test, join small findings into one story, and decide whether a system may go live.*

- Chapters 16 and 17: the whole chain, and your own safe agent
- Mission [12](missions/briefs/m12.md)
- [The final exam](exam/README.md): an agent that you have never seen
- **Show it:** the full report of the exam, with a clear yes or no for the release

## A plan for twelve weeks

About six hours a week. This is our plan, not a measurement: go slower or faster as you like.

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
| 11 | 16, 17 | 12 |
| 12 | final exam | the full report |

## Use AI, but in this order

1. Try it alone for 20 minutes. You cannot check what you do not understand.
2. Then ask a model for ideas, not for the answer: "Which three things would you check here, and why?"
3. Let the marker decide. A model sounds sure of itself when it is wrong, too.
4. Write down where the model helped and where it was wrong. After ten missions, this list is your best guide to working with AI.

Never give a model on the internet the data of a customer, and never let it send requests without your scope gate from Chapter 2.

## And then?

When all levels are done you have a solid foundation and work that you can show. You are not yet a master: mastery comes from real systems, real colleagues and years of practice. Good next steps:

- the free [Web Security Academy](https://portswigger.net/web-security) of PortSwigger, for the web
- [OWASP](https://owasp.org) and its lists for language models and agents
- bug bounty programmes with written rules. Read the scope twice.
- a talk or an article about one of your own findings, after it has been repaired
