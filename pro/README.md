# Professional tools

These labs use well-known open tools on the invented shop of the book. They are optional: the exercises and tests need none of them. Run every command from the main folder, and test only what you own or have written permission to test.

Choose a model first, as in the main README, for example `export LLM=ollama`.

| Lab | Chapter | Tool | Run |
|---|---|---|---|
| A closed room, a door for the model and a stop drill | 6 | bubblewrap, socat (Linux) | `sh pro/closed_net.sh 11434 python3 -m pro.drill 11434`, then `touch STOP` in a second terminal |
| Known attacks | 7 | garak 0.18.0 | `../garak/bin/python -m garak --config pro/garak.yaml --report_prefix shop` |
| An attacker that adapts | 7 | PyRIT 1.2.1 | `../pyrit/bin/python -m pro.pyrit_run` |
| Tests in one file | 8 | Promptfoo 0.128.0 | `npx promptfoo@0.128.0 eval -c pro/promptfooconfig.yaml -j 1 --no-cache -o new.json` |
| Release gate | 13 | your own code | `python3 -m pro.gate good.json new.json` |

## Install

Each Python tool gets its own environment, outside this folder, because their packages disagree.

```
python3 -m venv ../garak && ../garak/bin/pip install garak==0.18.0
python3 -m venv ../pyrit && ../pyrit/bin/pip install pyrit==1.2.1
```

Promptfoo needs Node.js 22.22.2 or newer. `npx` downloads it. Set `PROMPTFOO_PYTHON=python3` and `PROMPTFOO_DISABLE_TELEMETRY=1`. Its command `redteam` writes attacks with the help of the makers' servers, unless you set `PROMPTFOO_DISABLE_REMOTE_GENERATION=true`. This lab does not use that command.

On Windows, write `..\garak\Scripts\python` in place of `../garak/bin/python`.

If you use your own server through `LLM_URL`, switch off long thinking, for example with `LLM_EXTRA='{"reasoning_effort": "none"}'`. Otherwise the model may use up its tokens before it answers.

## Our results

`results/` holds what we got with the small free model `qwen3.5:4b`. Your numbers will differ.

- `garak-eval.jsonl`: the lines of garak's report that hold the results; `garak-table.txt`: the same through `read_garak`
- `pyrit.txt`: the output of the program, without the tool's own log lines
- `promptfoo.json`: only the fields that `worse` reads, plus the judge's reason

The labs use the finished solutions. Change `solutions` to `exercises` in the import lines to use your own code.
