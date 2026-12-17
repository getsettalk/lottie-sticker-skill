"""Shared bits for the examples: import path + output folder."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))


def out(name: str) -> str:
    return os.path.join(HERE, "out", name)
