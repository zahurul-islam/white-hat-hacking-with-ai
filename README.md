# White Hat Hacking with AI: the code

Exercises for the book *White Hat Hacking with AI* by Dr. Mohammad Zahurul Islam. Each exercise describes a problem and gives you starter code. You finish it, and a checker tells you when it works. There are 26 chapters and 123 steps. In Chapter 17 you write a safe AI agent of your own, attack it, and decide whether it may go live. Chapters 18 to 21 take the same method to four larger fields, and Chapters 22 to 26 add the open-source tools of the profession. After the chapters come twelve missions and a final exam, where nobody tells you which tool to use.

**You need:** Python 3.10 or newer. Nothing to install with pip for the checker, the steps and the missions. The 123 steps and the twelve missions need no language model, no account and no internet connection.

| For this | You also need | We ran it with |
|---|---|---|
| Checker, steps, missions, exam, `identity/`, `range/`, incident | nothing | Python 3.10.22 and 3.14.4 |
| Live programs with a model | one of three [services](#use-a-real-model) | Ollama 0.40 |
| Code of a model in a box (Chapters 11 and 21), closed room (6) | Linux, bubblewrap, and socat for the room | bubblewrap 0.11.1, socat 1.8.1.1 |
| [Intercepting proxy](yard/PROXY.md), first part | Python 3.12 or newer | mitmproxy 12.3.2 |
| [Professional labs](pro/README.md) | Python 3.11 to 3.14; Node.js 22.22.2 for Promptfoo | garak 0.18.0, PyRIT 1.2.1, Promptfoo 0.128.0 |
| [Scanners](yard/README.md) | one program each; Python 3.11 or 3.12 for those from pip | the versions listed there |

## Start

```
git clone --branch edition-1 https://github.com/zahurul-islam/white-hat-hacking-with-ai
cd white-hat-hacking-with-ai
python3 check.py 1            # chapter 1
python3 check.py 1 --step 2   # one step
python3 check.py              # everything
python3 -m missions.mark 1    # mission 1
python3 progress.py           # where you are on the path
```

The tag `edition-1` is the code that the first edition of the book prints. Git then says that you are in a "detached HEAD" state, which does no harm. Without Git, take [the ZIP of this tag](https://github.com/zahurul-islam/white-hat-hacking-with-ai/archive/refs/tags/edition-1.zip), unpack it, and open a terminal in the folder that contains `check.py`.

For each step:

1. Read the problem in `problems/ch01.md`. The list "Done when" says everything the checker will ask.
2. Open `exercises/ch01.py` and find the `TODO`. Write your code and delete the line with `NotImplementedError`.
3. Run the checker. If you are stuck, the problem page has hints, from gentle to concrete.
4. Only then compare with `solutions/ch01.py`. Yours may be different and still right.

To start a chapter again: `git restore exercises/ch01.py`. With the ZIP, unpack it again in another place and copy that one file from it. Both ways delete what you wrote in the file, so keep a copy if you may want it back.

## Chapters

| | Problem | Starter code | You build | Steps |
|---|---|---|---|---|
| 1 | [Problem](problems/ch01.md) | [Start](exercises/ch01.py) | rebuild an intrusion timeline and test the headline | 4 |
| 2 | [Problem](problems/ch02.md) | [Start](exercises/ch02.py) | a scope file that code can enforce | 4 |
| 3 | [Problem](problems/ch03.md) | [Start](exercises/ch03.py) | a threat model that code can check for gaps | 4 |
| 4 | [Problem](problems/ch04.md) | [Start](exercises/ch04.py) | reconnaissance you can defend, on pages that lie | 4 |
| 5 | [Problem](problems/ch05.md) | [Start](exercises/ch05.py) | the model proposes, a proof decides | 7 |
| 6 | [Problem](problems/ch06.md) | [Start](exercises/ch06.py) | an agent in a box | 5 |
| 7 | [Problem](problems/ch07.md) | [Start](exercises/ch07.py) | measure an attack on a language model properly | 6 |
| 8 | [Problem](problems/ch08.md) | [Start](exercises/ch08.py) | attack an agent and judge it by what it does | 6 |
| 9 | [Problem](problems/ch09.md) | [Start](exercises/ch09.py) | approve a tool once, and notice when it changes | 4 |
| 10 | [Problem](problems/ch10.md) | [Start](exercises/ch10.py) | limits that hold when the model is fooled | 5 |
| 11 | [Problem](problems/ch11.md) | [Start](exercises/ch11.py) | a gate for tools that an agent has written | 5 |
| 12 | [Problem](problems/ch12.md) | [Start](exercises/ch12.py) | keep an agent working when things fail | 5 |
| 13 | [Problem](problems/ch13.md) | [Start](exercises/ch13.py) | turn an attack into a detection and score it | 6 |
| 14 | [Problem](problems/ch14.md) | [Start](exercises/ch14.py) | an evidence pack that others can check | 5 |
| 15 | [Problem](problems/ch15.md) | [Start](exercises/ch15.py) | numbers for the budget meeting | 4 |
| 16 | [Problem](problems/ch16.md) | [Start](exercises/ch16.py) | from attack to signed evidence, in one program | 4 |
| 17 | [Problem](problems/ch17.md) | [Start](exercises/ch17.py) | **your own safe agent**, from an almost empty file to a release decision | 8 |
| 18 | [Problem](problems/ch18.md) | [Start](exercises/ch18.py) | hold an agent that reads the web and writes code | 5 |
| 19 | [Problem](problems/ch19.md) | [Start](exercises/ch19.py) | check a model before you trust it | 4 |
| 20 | [Problem](problems/ch20.md) | [Start](exercises/ch20.py) | know for whom an agent acts, and with which rights | 4 |
| 21 | [Problem](problems/ch21.md) | [Start](exercises/ch21.py) | let AI help the defender, and check its work | 4 |
| 22 | [Problem](problems/ch22.md) | [Start](exercises/ch22.py) | know the machine under the agent: doors, rights, root jobs, cloud policy | 4 |
| 23 | [Problem](problems/ch23.md) | [Start](exercises/ch23.py) | read scanners, compare scans, and find who sees too much | 4 |
| 24 | [Problem](problems/ch24.md) | [Start](exercises/ch24.py) | check a scanner, order the repairs, compare parts lists | 4 |
| 25 | [Problem](problems/ch25.md) | [Start](exercises/ch25.py) | rebuild one night from logs and network traffic | 4 |
| 26 | [Problem](problems/ch26.md) | [Start](exercises/ch26.py) | give the tools to an agent, on a short leash | 4 |

## Missions: break it, then repair it

In [`missions/`](missions/README.md) you are the red team of an invented parcel company, and then its blue team. You attack twelve small systems: a website, a build job, a model file, and agents that read labels, use tools, remember notes and pay money. Your attack has to bring back a secret that is new in every run. Your repair has to stop hidden attacks while honest customers can still work. No model needed, and nothing leaves your computer.

If you like, a real model can join, on your own computer or at a provider that then receives the prompts: as the victim (`python3 -m missions.duel`), or as the colleague who writes the repair (`python3 -m missions.aipatch`).

**[The path](PATH.md)** puts chapters, missions and exam in one order, with four levels, a plan for fourteen weeks, and work that you can show at each level.

## An incident of your own

`python3 -m yard.incident new` writes the logs of one night into `work/incident/`. The attacker, the way in, the clocks and the numbers are chosen by chance, and `case.txt` keeps the number that makes the same case again. You answer nine questions, write one detection rule, and `python3 -m yard.incident mark` marks both. Your rule has to fire before the attacker is inside, and stay silent on everybody else: staff who work from home, robots that find nothing, and a planned scan. It is also tried on five other nights with the same way in, so a pass says nothing about other ways. Best after Chapter 25.

## The app that an AI wrote

[A small shop](yard/SHOP.md) works well and has eight holes. You close them one at a time, and `python3 -m yard.shop_check work/shop_app.py` uses the shop as honest people do and then attacks it. It belongs to the workshop near the end of the book and needs only Python.

## Three larger labs

- **[An intercepting proxy](yard/PROXY.md).** Watch the traffic of the practice portal, repeat one user's request with the session of another, and clean the recording before you pass it on. The first part needs mitmproxy, which needs Python 3.12. The marked part needs nothing. Best after Chapter 23.
- **[The directory of a company](identity/README.md).** An invented company, chosen by chance. Find the ways from an ordinary employee to the top, and close them without stopping honest work. Best after Chapter 22.
- **[Fennmoor Hire](range/README.md).** A larger site with several firms and roles. Nobody tells you how many flaws it has, and the marker does not tell you either until you say that you are done. Best after Chapter 23, and good practice before the exam.

## Final exam

The folder [`exam/`](exam/README.md) holds an agent that you have never seen. Nobody tells you where its flaws are. You test it with permission, prove what you find, and `python3 -m exam.mark` marks your work. Do not open `exam/answers.py` before you have tried.

## Folders

| Folder | What is in it |
|---|---|
| `problems/` | The task of every step, with hints |
| `exercises/` | Starter code. You write here. |
| `solutions/` | Finished versions. Try first, then look. |
| `explained/` | Every step with examples, the code line by line and a common mistake. [Worked challenges](explained/challenges.md) and [the shared code](explained/shared-code.md) are here too. |
| `pro/` | Labs with professional tools: garak, PyRIT, Promptfoo. See [its README](pro/README.md). |
| `yard/` | A staff portal that is vulnerable on purpose, a code project, the logs of one night, and a command for each of 23 open-source tools. For 21 of them there is a saved result. The other two, Lynis and `ss`, read your own computer, so we keep none. See [its README](yard/README.md), and [PORTAL.md](yard/PORTAL.md) for the portal by hand, with a sample report. [SHOP.md](yard/SHOP.md) is the workshop on an app that an AI wrote. |
| `tests/` | What the checker asks. You may read it at any time. |
| `missions/` | Twelve systems to break and repair, with briefs, hints and a [report template](missions/REPORT.md) |
| `identity/` | An invented company directory, chosen by chance, with a marker |
| `range/` | A larger practice site without a list of its flaws. `range/checks.py` gives answers away. |
| `exam/` | The final exam: test an agent you have never seen |
| `challenges/` | Worked answers for one challenge per chapter, each with its own test |
| `live/` | One program per chapter that uses the finished functions on real data or a real model |
| `live/results/` | What we got, so that you can follow without a model. `free/` holds the runs with the small free model. |
| `labs/` | The larger experiments behind the results in the book |
| `wha/` | Shared parts: practice shop, helpdesk agent, stand-in model, model client, closed box |

## Use a real model

The live programs show a real agent being attacked. Choose one of three ways:

| | Cost | Set |
|---|---|---|
| [Ollama](https://ollama.com), on your computer | free | `LLM=ollama` after `ollama pull qwen3.5:4b` (about 3.4 GB) |
| [OpenRouter](https://openrouter.ai), on the internet | free models, with daily limits | `LLM=openrouter` and `OPENROUTER_API_KEY` |
| [DeepSeek](https://platform.deepseek.com) V4.1 Flash | a small price per run | `LLM=deepseek` and `DEEPSEEK_API_KEY` |

```
export LLM=ollama
python3 -m wha.llm        # tests the connection, and whether the model can use tools
python3 -m live.run08     # attack the helpdesk agent
```

On Windows PowerShell write `$env:LLM="ollama"`, and `py` in place of `python3`.

`LLM_MODEL` selects another model. For your own server set `LLM_URL`, and `LLM_KEY` if it needs a key. `LLM_EXTRA` may hold more settings as JSON. `run01`, `run02`, `run13`, `run14`, `run15`, `run19` and `run22` to `run25` need no model. Never write a key into a file here. With a model on the internet, every prompt goes to its provider, so send only the invented data of this book. The licence does not allow you to share the code: for a program that sends source code, such as `missions.aipatch`, use a model on your own computer.

The live programs use the finished solutions. Change `solutions` to `exercises` in the import line to use your own code, but not in a line marked "keep this line": it uses a later chapter. Answers of a model vary, so your numbers will differ from ours.

`run11` and `run21` run code that a model has just written. They do so only inside a closed box and need Linux and `bubblewrap`. Before they ask the model anything, they test the box, and stop if it is missing or has a hole. You can run the same test with `python3 -m wha.box`. `live/results/run11_tools.json` holds the programs the model wrote: read them, but do not run them outside the box.

## Safety

- The practice shop, the portal and the shop in `yard/`, and the site in `range/` are **vulnerable on purpose**. They listen only on 127.0.0.1. Do not change that, and do not run them on a server.
- Test only systems that you own or have written permission to test. In many countries it is a crime to test without permission, even if you break nothing.
- All people, companies and addresses in the code are invented. Do not put real customer data into it.

## Copyright

Copyright © 2026-2027 Dr. Mohammad Zahurul Islam. All rights reserved. Readers of the book may run and change the code for their own learning. Any other use needs written permission. See `LICENSE`.
