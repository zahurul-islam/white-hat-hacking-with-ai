#!/usr/bin/env python3
"""See where you are on the path.   python3 progress.py

It runs the checker, the marker of the missions and the exam, and counts.
It saves nothing and sends nothing.
"""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

LEVELS = (
    ("Level 1: Apprentice", range(1, 7), (1, 2, 3, 4)),
    ("Level 2: Tester of AI systems", range(7, 11), (5, 6, 7, 8)),
    ("Level 3: Defender and builder",
     (*range(11, 16), *range(18, 26)), (9, 10, 11)),
    ("Level 4: Lead", (16, 17, 26), (12,)),
)


def run(command):
    return subprocess.run([sys.executable, *command],
                          capture_output=True, text=True).stdout


def count(text, head, line):
    """Return {number: (done, all)} for a list with numbered headings."""
    found = {}
    for part in re.split(rf"^(?={head} \d+)", text, flags=re.M):
        number = re.match(rf"{head} (\d+)", part)
        if number:
            words = re.findall(line, part, re.M)
            good = sum(w in ("passed", "won") for w in words)
            found[int(number[1])] = good, len(words) or 1
    return found


def bar(done, total, width=20):
    full = width * done // total if total else 0
    return "[" + "#" * full + "." * (width - full) + f"] {done} of {total}"


def main():
    extra = ["--solution"] if "--solution" in sys.argv else []
    with ThreadPoolExecutor(3) as pool:
        check, marks, exam = pool.map(run, (
            ["check.py", *extra], ["-m", "missions.mark", *extra],
            ["-m", "exam.mark", *extra]))
    steps = count(check, "Chapter", r"^  step \d+: (to do|FAILED|passed)")
    points = count(marks, "Mission", r"^  (?:RED |BLUE) (won|open|to do)")
    passed = "Result: PASSED" in exam
    following = None
    for name, chapters, missions in LEVELS:
        print(name)
        for table, word, numbers in ((steps, "Chapter", chapters),
                                     (points, "Mission", missions)):
            got = [table.get(n, (0, 1)) for n in numbers]
            print(f"  {word + 's':9}"
                  + bar(sum(d for d, _ in got), sum(a for _, a in got)))
            for n, (done, total) in zip(numbers, got):
                if done < total and following is None:
                    where = (f"problems/ch{n:02}.md" if word == "Chapter"
                             else f"missions/briefs/m{n:02}.md")
                    following = f"{word} {n}, {where}"
    print("Final exam: " + ("PASSED" if passed else "not passed yet"))
    if following is None and not passed:
        following = "the final exam, exam/README.md"
    print("Next:", following or "you have finished the path. See PATH.md.")


if __name__ == "__main__":
    main()
