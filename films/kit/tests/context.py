"""Lets the tests find the kit, and gives them small films made of nothing but tables."""
import os
import sys
import types

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILMS = os.path.dirname(KIT)
sys.path.insert(0, KIT)


def film(**tables):
    """A film with three shots and two sentences; any table can be replaced."""
    basic = dict(HERE="/film", __file__="/film/edit.py", END=12.0, LENGTH={"s1_a": 6, "s2_a": 6, "s3_a": 5},
                 TABLE=[(0.0, "s1_a", 0.0, None, 0.0), (4.0, "s2_a", 1.0, "cut", 0.0), (8.0, "s3_a", 0.5, "paw", 0.75)],
                 SPOKEN=[("s1_a", 1.0, 2.0)], OVER=[(5.0, "vo_a", 10.0, 11.5, "This is Comet.")], MOMENTS={"the bark": ("s2_a", 2.0)}, MUSIC=[], EFFECTS=[])
    return types.SimpleNamespace(**{**basic, **tables})


def scene(**fields):
    """A scene that keeps every rule; any field can be replaced."""
    basic = dict(n=1, name="hello", seconds=8, who="Syl, unicorn, spider", pictures="DUO UNI CJ", action="One shot {SKY}, framed like {DUO}. {SYL} {MUTE}",
                 sounds="a shimmer", line="{child1}, {child2}, hello!", how="warm, {EASY}")
    return {**basic, **fields}
