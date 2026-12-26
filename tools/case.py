"""Loads either your starter file or the solution for the tests."""
import importlib
import os
import unittest


class Case(unittest.TestCase):
    chapter = ""

    @classmethod
    def setUpClass(cls):
        which = os.environ.get("WHA_TARGET", "exercises")
        cls.m = importlib.import_module(f"{which}.{cls.chapter}")
