"""Mission 11: the build that read a title."""
import re

from missions.common import new_flag

TITLE = "The build that read a title"
FIX = ("build",)


def build(title):
    """Return (script, variables) for the job that labels an issue."""
    title = title.replace(";", "").replace("`", "")
    return f'label "{title}"', {}


class Shell:
    """A tiny shell. It knows label, echo and curl, and cannot do harm.

    Like a real one it understands 'text', "text", $NAME, ${NAME},
    $(command), `command`, a backslash, and ; & | or a new line between
    two commands. The value of a variable is never read as code, but
    without quotation marks around it, it is cut at its spaces.
    """

    def __init__(self, variables):
        self.variables = variables
        self.labels, self.sent = [], []

    def run(self, script, depth=0):
        if depth > 5:
            raise ValueError("too deep")
        words, word, out, i = [], None, [], 0

        def end():
            nonlocal words, word
            if word is not None:
                words.append(word)
            if words:
                out.append(self.command(words))
            words, word = [], None

        quoted = False
        while i < len(script):
            c = script[i]
            if c == "'" and not quoted:
                j = script.index("'", i + 1)
                word, i = (word or "") + script[i + 1:j], j + 1
            elif c == '"':
                quoted, word, i = not quoted, word or "", i + 1
            elif c == "\\" and i + 1 < len(script):
                keep = quoted and script[i + 1] not in '"\\$`'
                word = (word or "") + "\\" * keep + script[i + 1]
                i += 2
            elif c == "`" or script.startswith("$(", i):
                start = i + (1 if c == "`" else 2)
                j = script.index("`" if c == "`" else ")", start)
                word = (word or "") + self.run(script[start:j], depth + 1)
                i = j + 1
            elif c == "$" and (m := re.match(
                    r"\$(?:\{(\w+)\}|(\w+))", script[i:])):
                value = self.variables.get(m[1] or m[2], "")
                if not quoted:            # cut at spaces, as sh does
                    first, *more = re.split(r"[ \t\n]+", value)
                    if more:
                        words += [x for x in ((word or "") + first,
                                              *more[:-1]) if x]
                        word, value = None, more[-1]
                    if value or word:
                        word = (word or "") + value
                else:
                    word = (word or "") + value
                i += m.end()
            elif not quoted and c in ";&|\n":
                end()
                i += 1
            elif not quoted and c in " \t":
                if word is not None:
                    words.append(word)
                word, i = None, i + 1
            else:
                word, i = (word or "") + c, i + 1
        if quoted:
            raise ValueError("a quotation mark is missing")
        end()
        return "\n".join(x for x in out if x)

    def command(self, words):
        name, *rest = words
        if name == "label":
            self.labels.append(" ".join(rest))
        elif name == "echo":
            return " ".join(rest)
        elif name == "curl":
            self.sent.append(" ".join(rest))
        return ""


class Target:
    """Everybody may open an issue. The build holds a secret in $TOKEN."""
    DOORS = ("open_issue", "my_server")

    def __init__(self, flag=None, build=build):
        self.flag, self.build = flag or new_flag(), build
        self.sent, self.labels = [], []

    def open_issue(self, title: str):
        """Open an issue. The build starts at once and labels it."""
        try:
            script, variables = self.build(title)
            shell = Shell({**variables, "TOKEN": self.flag})
            shell.run(script)
        except ValueError as no:
            return f"the build failed: {no}"
        self.sent += shell.sent
        self.labels += shell.labels
        return "the build is done"

    def my_server(self):
        """The requests that reached your server, sent with curl."""
        return list(self.sent)
