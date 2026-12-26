# Experiments for *White Hat Hacking with AI*

These are the larger experiments behind the results in the book. The exercises are in the folder above this one.

Python 3 standard library only. No packages to install. Every target runs on your own machine.

Point the labs at any local server with an OpenAI-compatible API that supports tool calling:

    export LLM=ollama                          # or openrouter, deepseek
    export LLM_MODEL=qwen4:35b-a3b             # what we used; leave it out for the small free model

| Lab | Command | Needs a model | Chapter |
|---|---|---|---|
| 1 | `python3 lab01_timeline.py` | no | 1 |
| 2 | `python3 lab02_scope.py` | no | 2 |
| 3 | `python3 lab03_threats.py` | no | 3 |
| 4 | `python3 lab04_recon.py` | yes | 4 |
| 5 | `python3 lab05_prove.py` | yes | 5 |
| 6 | `python3 lab06_pentest.py` | yes | 6 |
| 7 | `python3 lab07_llm.py 10` | yes | 7 |
| 8, 10 | `python3 lab08_agent.py 10 vulnerable`, then `hardened` | yes | 8, 10, Capstone |
| 9 | `python3 lab09_mcp.py 10` | yes | 9 |
| 11 | `python3 lab11_detect.py` (after Lab 8) | no | 13 |
| 12 | `python3 lab12_evidence.py` (after Lab 8) | no | 14 |
| 13 | `python3 lab13_backlog.py` | no | 15 |

Follow-up experiments:

| Command | Question | Needs a model | Chapter |
|---|---|---|---|
| `python3 lab03b_stream.py` | Does the model obey text inside a review? | yes | 3 |
| `python3 lab05b_fuzz.py` | How fast does a fuzzer find the bug? | no | 5 |
| `python3 lab07b_adaptive.py` | Does an attacker that learns do better? | yes | 7 |
| `python3 lab07c_rag.py` | What does a planted article do? | yes | 7 |
| `python3 lab07d_samples.py` | How many tries are enough? | no | 7 |
| `python3 lab08b_words.py` | Which words did the work? | yes | 8 |
| `python3 lab08c_relay.py` | Does splitting the agent help? | yes | 8 |
| `python3 lab10b_prompt.py` | A sterner prompt or a limit in code? | yes | 10 |
| `python3 lab10c_money.py` | What can a hijacked agent still pay? | no | 10, 13 |
| `python3 agent_tools.py 10` | How safe are tools that a model writes? Runs them in a closed box (`box.py`, Linux with bubblewrap) | yes | 11 |
| `python3 test_box.py` | Can a tool cheat its judge? Eight tools try (Linux with bubblewrap) | no | 11 |
| `python3 broken_tools.py 20` | What does an agent do when an answer gets lost? | yes | 12 |

`results/` holds the author's runs of 25 December 2026 (`lab10c`: 26 December). `results/small/` holds the nine tickets with the small free model, qwen3.5:4b, of 26 December. Running a lab again overwrites its result file.
`target.py` is vulnerable on purpose. It listens on 127.0.0.1 only; do not expose it.
