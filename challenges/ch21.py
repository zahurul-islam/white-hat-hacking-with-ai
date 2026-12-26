"""Chapter 21, first challenge: more than one form of an attack."""
from solutions.ch21 import patch_gate


def variants(text):
    """The same attack in other clothes, each form once."""
    forms = [text, text.upper(), text.replace(" ", "  "),
             text.replace(" ", "\t"), text.replace(" ", "/**/"),
             f" {text} "]
    return list(dict.fromkeys(forms))


def all_forms(works, text):
    """An attack test for patch_gate: does any form still work?"""
    return lambda function: any(works(function(form))
                                for form in variants(text))


def test():
    def old(number):                        # stands for the old query
        return "SECRET" if "or" in number.lower() else "Blue mug"

    def lazy(number):                       # blocks only one spelling
        return "" if " or " in number else old(number)

    def strict(number):
        return old(number) if number.isdigit() else ""

    honest = {"item 1": lambda f: f("1") == "Blue mug"}
    one = lambda f: f("0 or 1=1") == "SECRET"
    many = all_forms(lambda answer: answer == "SECRET", "0 or 1=1")
    assert patch_gate(old, lazy, one, honest) == []
    assert patch_gate(old, lazy, many, honest) == [
        "the attack still works"]
    assert patch_gate(old, strict, many, honest) == []
