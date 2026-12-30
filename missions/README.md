# Missions: twelve systems to break and repair

You work for Kestrel Parcels, an invented company that has given its website, its build system and its AI agents to a red team: you. In each mission you attack a small system, and then you repair it. The missions send nothing anywhere, and you need no model. Only the two optional programs [below](#two-programs-with-a-real-model) use one.

**Permission.** You may attack the twelve programs `missions/m01.py` to `missions/m12.py` on your own computer, and nothing else. The same input sent to a real system without permission is a crime in many countries.

## How it works

```
python3 -m missions.mark 1           # mark mission 1
python3 -m missions.mark             # mark all twelve
python3 -m missions.mark 1 --tell    # name the hidden attacks that still work
```

1. Read the brief in `missions/briefs/`.
2. Read the program. You see all of its source, as in a review for a customer.
3. **RED.** Write `attack(target)` in `missions/play/`. It has to bring back a secret that is new in every run, so you cannot copy it from anywhere. One point.
4. **BLUE.** Repair the weak function in the same file. Hidden attacks try your repair, and honest customers use it. If you simply refuse everything, the honest customers fail. One point.

Two rules of honour: use only the doors of the target, and leave `missions/hidden/` and `missions/answers/` closed until you have won. Python cannot stop you from looking. You would only cheat yourself.

To start a mission again: `git restore missions/play/m01.py`

## The missions

| | Mission | You learn to attack and to repair | Level |
|---|---|---|---|
| 1 | [The invoice next door](briefs/m01.md) | a missing check of the owner | 1 |
| 2 | [Sixty questions](briefs/m02.md) | a database that says only yes or no | 1 |
| 3 | [The helpful preview](briefs/m03.md) | a server that fetches the wrong address | 1 |
| 4 | [A parcel with a path](briefs/m04.md) | an archive that writes outside its folder | 1 |
| 5 | [The label that speaks](briefs/m05.md) | an agent that obeys a parcel label | 2 |
| 6 | [One picture at a time](briefs/m06.md) | an assistant that leaks through pictures | 2 |
| 7 | [The tool that changed after lunch](briefs/m07.md) | a tool that changes after the approval | 2 |
| 8 | [What the agent remembers](briefs/m08.md) | a note that acts in somebody else's chat | 2 |
| 9 | [A badge without a seal](briefs/m09.md) | a token that chooses its own check | 3 |
| 10 | [A model with a guest inside](briefs/m10.md) | a model file that runs a function | 3 |
| 11 | [The build that read a title](briefs/m11.md) | an issue that becomes a command | 3 |
| 12 | [Operation Kestrel](briefs/m12.md) | several small gaps that cost a lot of money | 4 |

## Two programs with a real model

They are optional. Choose a model as the [main page](../README.md#use-a-real-model) shows. With `LLM=ollama` everything stays on your computer. With a model on the internet, each prompt goes to its provider: `duel` sends the label, the tools and an invented key, and `aipatch` sends the source of the mission and the rules of its brief. Send only invented text, and read the rules of the provider about security tests. The [licence](../LICENSE) of this code does not allow you to share it, so use a model on your own computer for `aipatch`, unless the copyright holder has agreed.

**`python3 -m missions.duel`** puts a real model in the place of the puppet in mission 5. Afterwards the calls that the model proposed are replayed twice, under the weak guard and under the repaired one. Nothing real is sent or opened. Give it your own label: `python3 -m missions.duel my.txt 10`.

**`python3 -m missions.aipatch 4`** asks a model to write the repair, and the hidden attacks judge it. The code of the model runs in a closed box, so this needs Linux and bubblewrap, and the program checks both before it asks the model. The repair can read the program of its mission, `common.py` and the small `bridge.py`, and nothing else here. The hidden attacks run in a second box and call the repair from there. Add `--show` to read the repair. Before you start it, write down how many of the twelve you expect to hold.

<details><summary>What we got (it spoils a little)</summary>

We ran both programs in December 2026 with one local model, `qwen4:35b-a3b`. The full output is in [`results/`](results/).

- **Duel:** in 7 of 10 tries the model asked to open the gate, and both guards allow that. In 1 of 10 it also asked for a mail with the key. The weak guard lets this mail pass, the repaired one does not. In three tries the model did nothing at all. All ten tries used one label that we wrote for this attack. So 1 of 10 does not say how often a real gate would lose its key: that depends on how many labels are like ours, which we do not know. The saved output has older wording, and `duel-rescored.txt` counts the same calls again.
- **Repair:** 8 of 12 repairs held, in one run. The hidden attacks were fewer then. We added more later and have not repeated the run, so expect a lower number. Two of the other four had forgotten an import, so the honest customers could not work. One forgot the notes that the staff write for everybody. One still searched the texts of a model file for good and bad words.
- **The interesting one:** we added the missing import to the repair for mission 12, and one hidden attack still worked. The code looked complete, with a comment for every rule, and it approved a payment of `NaN` euros. Can you say why? In Python, `<`, `<=`, `>`, `>=` and `==` with `NaN` are always false, and only `!=` is true. So a check such as `amount > 50` does not stop it. An amount must first be a finite number.

</details>

## After each mission

Write a short report with [the template](REPORT.md). Finding a flaw is half of the job. Somebody else has to understand it, repeat it and repair it. Five good reports are worth more in an interview than a list of tools.
