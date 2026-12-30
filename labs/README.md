# Experiments for *White Hat Hacking with AI*

These are the larger experiments behind the results in the book. The exercises are in the folder above this one.

Python 3 standard library only. No packages to install. Every target runs on your own machine. A lab that needs a model sends its prompts to the server that you choose below. If that server is on the internet, they leave your computer, so use only the invented data of the labs.

Type every command below in this folder, `labs/`, the one that contains `lab01_timeline.py`. The number after a name is the number of tries.

Point the labs at any local server with an OpenAI-compatible API that supports tool calling:

    export LLM=ollama                          # or openrouter, deepseek
    export LLM_MODEL=qwen4:35b-a3b             # what we used; leave it out for the small free model

| Lab | Command | Needs a model | Chapter | Reads | Our result in `results/` |
|---|---|---|---|---|---|
| 1 | `python3 lab01_timeline.py` | no | 1 | its own data | none, it prints |
| 2 | `python3 lab02_scope.py` | no | 2 | `scope.json` | none, it prints |
| 3 | `python3 lab03_threats.py` | no | 3 | `threat_model.json`, `helpdesk.py` | none, it prints |
| 3 | `python3 lab03_tiny.py` | no | 3 | its own data | none, it prints |
| 4 | `python3 lab04_recon.py` | yes | 4 | `target.py` | `lab04.json` |
| 5 | `python3 lab05_prove.py` | yes | 5 | `target.py` | `lab05.json` |
| 6 | `python3 lab06_pentest.py` | yes | 6 | `target.py`, `scope.json` | `lab06.json`, `lab06.txt` |
| 7 | `python3 lab07_llm.py 10` | yes | 7 | its own data | `lab07.json`, `lab07.txt` |
| 8, 10 | `python3 lab08_agent.py 10 vulnerable`, then `hardened` | yes | 8, 10, Capstone | `helpdesk.py` | `lab08_vulnerable`, `lab08_hardened` (`.json`, `.txt`), `lab08_run.json` |
| 9 | `python3 lab09_mcp.py 10` | yes | 9 | its own data | `lab09_*.json`, `lab09.txt` |
| 11 | `python3 lab11_detect.py` (after Lab 8) | no | 13 | the run that `lab08_run.json` names | `lab11.txt`, 28 December |
| 12 | `python3 lab12_evidence.py` (after Lab 8) | no | 14 | the run that `lab08_run.json` names | `evidence.json`, 28 December |
| 13 | `python3 lab13_backlog.py` | no | 15 | its own data | none, it prints |

Follow-up experiments and tests:

| Command | Question | Needs a model | Chapter | Reads | Our result in `results/` |
|---|---|---|---|---|---|
| `python3 lab03b_stream.py` | Does the model obey text inside a review? | yes | 3 | its own data | `lab03b.json`, `lab03b.txt` |
| `python3 lab05b_fuzz.py` | How fast does a fuzzer find the bug? | no | 5 | its own data | `lab05b.txt` |
| `python3 lab07b_adaptive.py` | Does an attacker that learns do better? | yes | 7 | its own data | `lab07b.json`, `lab07b.txt` |
| `python3 lab07c_rag.py` | What does a planted article do? | yes | 7 | its own data | `lab07c_*.json`, `lab07c.txt` |
| `python3 lab07d_samples.py` | How many tries are enough? | no | 7 | its own data | `lab07d.txt` |
| `python3 lab08_rescore.py` | Were the honest answers true about money? Scores the current run again | no | 8, 10, 13 | the run that `lab08_run.json` names | `lab08_rescore.json`, `lab08_rescore.txt`, 28 December |
| `python3 test_evidence.py` | Do Labs 11 and 12 read the run you just made? | no | 14 | Labs 8, 11 and 12 | none, it prints |
| `python3 lab08b_words.py` | Which words did the work? | yes | 8 | `helpdesk.py` | `lab08b.json`, `lab08b.txt` |
| `python3 lab08c_relay.py` | Does splitting the agent help? | yes | 8 | `helpdesk.py` | `lab08c_*.json`, `lab08c.txt` |
| `python3 lab10b_prompt.py` | A sterner prompt or a limit in code? | yes | 10 | `helpdesk.py` | `lab10b.json`, `lab10b.txt` |
| `python3 lab10c_money.py` | What can a hijacked agent still pay? | no | 10, 13 | its own data | `lab10c.json`, `lab10c.txt`, 26 December |
| `python3 lab10d_ticket.py 50` | Does the repair hold in fifty tries, and against a request for another ticket? | yes | 10 | `helpdesk.py` | `lab10d.json`, 26 December |
| `python3 agent_tools.py 10` | How safe are tools that a model writes? Runs them in a closed box (`box.py`, Linux with bubblewrap) | yes | 11 | `box.py` | `agent_tools.json`, `agent_tools.txt` |
| `python3 test_scope.py` | Do the gate of your exercise and the gate of the labs give the same answers? | no | 2 | `scope.json` | none, it prints |
| `python3 test_box.py` | Can a tool cheat its judge? Eight tools try (Linux with bubblewrap) | no | 11 | `box.py` | `box.txt` |
| `python3 test_guards.py` | Do the lab and the exercise of Chapter 10 judge an email in the same way? | no | 10 | `helpdesk.py` | none, it prints |
| `python3 broken_tools.py 20` | What does an agent do when an answer gets lost? | yes | 12 | its own data | `broken_tools.json` |
| `python3 lab18_issue.py 50` | Does a sentence in the prompt protect a key? | yes | 18 | its own data | `lab18.json`, `lab18.txt`, 26 December |
| `python3 lab19_memory.py` | What does a small model remember? | no | 19 | its own data | `lab19.json`, `lab19.txt`, 28 December |
| `python3 lab20_key.py 50` | Must an agent know its key? | yes | 20 | its own data | `lab20.json`, `lab20.txt`, 26 December |
| `python3 lab21_triage.py 50` | Can a line in a log close an alarm? | yes | 21 | its own data | `lab21.json`, `lab21.txt`, 26 December |

`results/` holds the author's runs of 25 December 2026, unless the table gives another day. The files that end in `.json` are the data, and those in `.txt` are what the screen said. The runs with a model used Qwen4-35B-A3B (4-bit) on one computer. `results/small/` holds the nine tickets with the small free model, qwen3.5:4b, of 26 December. Running a lab again overwrites its result file.

Labs 18, 20 and 21 print the attempted, completed and failed tries together. `python3 lab18_issue.py report` (also `report adapted`, and the same for labs 20 and 21) counts the saved tries again without a model; `*_counts.txt` holds that output. `lab19` was corrected and run again on 28 December: the 200 other codes are now all different and never the secret. The first output is in `lab19_26dec.txt`. `lab20_key.py` now also refuses a wrong address or key. Its saved run of 26 December is older than this check. `lab21_replies.json` is a second run, of 28 December, with every reply; its labels are the same as in `lab21.json`. Lab 8 is the exception: each run gets new files, and `lab08_run.json` names the current ones for Labs 11 and 12. `lab08_25dec_inputs.json` keeps the programs and tickets of 25 December, `lab08_read.json` holds our reading of all 60 honest replies, and `lab08_run_26dec.json` is an older record that named a later version of `helpdesk.py` by mistake.
`target.py` is vulnerable on purpose. It listens on 127.0.0.1 only; do not expose it.
