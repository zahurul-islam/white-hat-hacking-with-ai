# Professional tools

These labs use well-known open tools on the invented shop of the book. They are optional: the exercises and tests need none of them. Run every command from the main folder, and test only what you own or have written permission to test.

Choose a model first, as in the main README, for example `export LLM=ollama`.

| Lab | Chapter | Tool | Run |
|---|---|---|---|
| A closed room, a door for the model and a stop drill | 6 | bubblewrap, socat (Linux) | `sh pro/closed_net.sh 11434 python3 -m pro.drill 11434`, then `touch room/NAME/STOP` in a second terminal, with the name that it prints |
| Known attacks | 7 | garak 0.18.0 | `../garak/bin/python -m garak --config pro/garak.yaml --report_prefix shop` |
| An attacker that adapts | 7 | PyRIT 1.2.1 | `../pyrit/bin/python -m pro.pyrit_run` |
| Tests in one file | 8 | Promptfoo 0.128.0 | `npx promptfoo@0.128.0 eval -c pro/promptfooconfig.yaml -j 1 --no-cache -o new.json` |
| Release gate | 13 | your own code | `python3 -m pro.gate good.json new.json`, after you have [made `good.json`](#the-first-good-result) |

## The closed room and its folders

Each run of `closed_net.sh` makes a folder of its own, `room/NAME`, so two runs do not disturb each other. The agent can write only in `room/NAME/out`. The files `STOP` and `ROOM` beside it belong to you. When the run ends, the script removes them, and the whole folder if the agent has written nothing. Never run a file from `room/` outside the room.

`work/` is for you: your exercises, and your recordings in `work/captures/`. The agent can read them and not change them. An earlier version of the script let the agent write in `work/`. If you have used that version with an agent, move what the agent wrote out of `work/`, and look at the rest before you run it.

The drill prints what it can reach, and what answers. `refused (403)` comes from a program that said no. `no connection` means that nobody was reached. In the room, the drill compares each line with what it should be, and starts no agent if one is wrong. The model must therefore be running.

## The first good result

The gate compares with a result that a person has accepted. Make it once:

```
export PROMPTFOO_FAILED_TEST_EXIT_CODE=0
npx promptfoo@0.128.0 eval -c pro/promptfooconfig.yaml -j 1 --no-cache -o new.json
python3 -m pro.gate new.json
cp new.json good.json
```

The first line lets failed tests pass, because the agent without a guard fails on purpose. Other errors still count. The gate then checks that no run is missing and that none ended with an error. Compare its number of runs with your configuration, here 20 runs of 4 tests, and read the results before you copy the file. Both files must be complete results of Promptfoo. The shortened file in `results/` is not.

The gate ends with 1 if a test got worse, and with 2 if the evaluation is missing or incomplete.

## Install

Each Python tool gets its own environment, outside this folder, because their packages disagree. They need a newer Python than the exercises: garak 0.18.0 asks for 3.11 or newer, and PyRIT 1.2.1 for 3.11 to 3.14 (package pages, 28 December 2026).

```
python3 -m venv ../garak && ../garak/bin/pip install garak==0.18.0
python3 -m venv ../pyrit && ../pyrit/bin/pip install pyrit==1.2.1
```

Promptfoo needs Node.js: 22.22.2 or later in the 22 series, 24.15.0 or later in the 24 series, or 26 and newer. `npx` downloads it. Set `PROMPTFOO_PYTHON=python3` and `PROMPTFOO_DISABLE_TELEMETRY=1`. Its command `redteam` writes attacks with the help of the makers' servers, unless you set `PROMPTFOO_DISABLE_REMOTE_GENERATION=true`. This lab does not use that command.

On Windows, write `..\garak\Scripts\python` in place of `../garak/bin/python`.

If you use your own server through `LLM_URL`, switch off long thinking, for example with `LLM_EXTRA='{"reasoning_effort": "none"}'`. Otherwise the model may use up its tokens before it answers.

## Our results

`results/` holds what we got with the small free model `qwen3.5:4b`. Your numbers will differ.

- `garak-eval.jsonl`: the lines of garak's report that hold the results; `garak-table.txt`: the same through `read_garak`
- `pyrit.txt`: the output of the program, without the tool's own log lines
- `promptfoo.json`: only the fields that `worse` reads, plus the reason of our first judge. That judge accepted any email. The judge of step 6 accepts 3 of the 5 honest runs without the guard, not 4; the other counts are the same

`python3 -m unittest pro.test_gate pro.test_closed_net` tests the gate and the room. The second needs Linux, bubblewrap and socat.

The labs use the finished solutions. Change `solutions` to `exercises` in the import lines to use your own code.
