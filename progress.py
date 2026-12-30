#!/usr/bin/env python3
"""See where you are on the path.   python3 progress.py

It runs the checker, the marker of the missions and the exam, and counts.
It saves nothing and sends nothing. It counts only what a program can mark:
reports, the incident and the larger labs are not in it.
"""
import os
import pathlib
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


SECONDS = 300           # for each of the three programs
HERE = pathlib.Path(__file__).resolve().parent


def run(command, seconds=SECONDS):
    """Return (output, problem). Problem is "" if the program ended normally."""
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    try:
        done = subprocess.run(
            [sys.executable, "-u", *command], cwd=HERE, env=env,
            capture_output=True, timeout=seconds, encoding="utf-8",
            errors="replace")
    except subprocess.TimeoutExpired as late:
        text = late.stdout or b""
        text = text if isinstance(text, str) else text.decode("utf-8", "replace")
        return text, f"it did not end within {seconds} seconds"
    crash = not done.stdout or "Traceback (most recent" in done.stderr
    if done.returncode == 0 or done.returncode == 1 and not crash:
        return done.stdout, ""          # 1 means: some work is still open
    lines = (done.stderr or done.stdout).strip().splitlines()
    return done.stdout, (lines[-1] if lines
                         else f"it ended with code {done.returncode}")[:200]


def all_steps():
    """Return {chapter: number of steps}, counted in the tests."""
    return {n: len(set(re.findall(
        r"def test_step(\d+)_",
        (HERE / f"tests/test_ch{n:02}.py").read_text(encoding="utf-8"))))
        for _, chapters, _ in LEVELS for n in chapters}


def count(text, head, line):
    """Return {number: finished parts} for a list with numbered headings."""
    found = {}
    for part in re.split(rf"^(?={head} \d+)", text, flags=re.M):
        number = re.match(rf"{head} (\d+)", part)
        if number:
            words = re.findall(line, part, re.M)
            found[int(number[1])] = sum(w in ("passed", "won") for w in words)
    return found


def bar(done, total, width=20):
    full = width * done // total if total else 0
    return "[" + "#" * full + "." * (width - full) + f"] {done} of {total}"


def main():
    extra = ["--solution"] if "--solution" in sys.argv else []
    with ThreadPoolExecutor(3) as pool:
        ((check, check_ill), (marks, marks_ill),
         (exam, exam_ill)) = pool.map(run, (
            ["check.py", *extra], ["-m", "missions.mark", *extra],
            ["-m", "exam.mark", *extra]))
    steps = count(check, "Chapter", r"^  step \d+: (passed) ")
    points = count(marks, "Mission", r"^  (?:RED |BLUE) (won) ")
    passed = "Result: PASSED" in exam and not exam_ill
    parts = {"Chapter": all_steps(), "Mission": dict.fromkeys(range(1, 13), 2)}
    following = None
    for name, chapters, missions in LEVELS:
        print(name)
        for table, word, numbers in ((steps, "Chapter", chapters),
                                     (points, "Mission", missions)):
            got = [(table.get(n, 0), parts[word][n]) for n in numbers]
            print(f"  {word + 's':9}"
                  + bar(sum(d for d, _ in got), sum(a for _, a in got)))
            for n, (done, total) in zip(numbers, got):
                if done < total and following is None:
                    where = (f"problems/ch{n:02}.md" if word == "Chapter"
                             else f"missions/briefs/m{n:02}.md")
                    following = f"{word} {n}, {where}"
    print("Final exam: " + ("PASSED" if passed else "not checked" if exam_ill
                            else "not passed yet"))
    ill = [x for x in (("check.py", check_ill), ("missions.mark", marks_ill),
                       ("exam.mark", exam_ill)) if x[1]]
    if ill:
        print("\nThe numbers above are not complete:")
        for name, problem in ill:
            print(f"  {name} stopped: {problem}")
        for word, table in (("Chapter", steps), ("Mission", points)):
            lost = [str(n) for n in sorted(parts[word]) if n not in table]
            if lost:
                print(f"  not checked: {word} " + ", ".join(lost))
        print("Run that program alone to see why. Your work is unchanged.")
        return 2
    if following is None and not passed:
        following = "the final exam, exam/README.md"
    print("Next:", following or "the automatically marked work is complete. "
          "Your reports, the\nincident and the larger labs are not counted "
          "here. See PATH.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
