"""English words in Khmer text: CMUdict sounds -> our sound symbols.

CMUdict (data/cmudict.txt.gz) is Copyright (C) 1993-2015 Carnegie Mellon University,
BSD 2-clause license: see data/cmudict-LICENSE.txt. Only the first pronunciation of
each word is kept.

The sounds are mapped to the nearest Khmer sounds, the way a Khmer speaker says the
word (bank = ɓ ɛː ŋ k). Khmer has no g, v, z, sh, th sounds, so they become k, ʋ, s, s, tʰ.
"""

import gzip
import os

HERE = os.path.dirname(os.path.abspath(__file__))
_CMU = {}

VOWELS = {
    "AA": "aː", "AE": "ɛː", "AO": "ɑː", "AW": "aw", "AY": "aj", "EH": "eː", "ER": "əː",
    "EY": "eː", "IH": "i", "IY": "iː", "OW": "ou", "OY": "ɑ j", "UH": "u", "UW": "uː",
    # AH depends on stress: stressed a (cup = kʰ a p), unstressed ə (data = ɗ eː . tʰ ə)
}
# consonant: (at the start of a syllable, at the end of a syllable)
CONSONANTS = {
    "P": ("pʰ", "p"), "T": ("tʰ", "t"), "K": ("kʰ", "k"), "B": ("ɓ", "p"), "D": ("ɗ", "t"),
    "G": ("k", "k"), "CH": ("c", "c"), "JH": ("c", "c"), "F": ("f", "f"), "V": ("ʋ", "f"),
    "TH": ("tʰ", "t"), "DH": ("ɗ", "t"), "S": ("s", "s"), "Z": ("s", "s"), "SH": ("s", "s"),
    "ZH": ("s", "s"), "HH": ("h", ""), "M": ("m", "m"), "N": ("n", "n"), "NG": ("ŋ", "ŋ"),
    "L": ("l", "l"), "R": ("r", ""), "W": ("ʋ", "w"), "Y": ("j", "j"),
}
# consonant groups an English syllable can start with
ONSETS = {tuple(o.split()) for o in """
P R|T R|K R|B R|D R|G R|F R|TH R|SH R|P L|K L|B L|G L|F L|S L|S P|S T|S K|S M|S N|S W|
T W|K W|D W|S P R|S T R|S K R|S P L|S K W|P Y|K Y|B Y|M Y|F Y|V Y|HH Y|N Y|L Y|S K Y""".replace("\n", "").split("|")}


def _load():
    path = os.path.join(HERE, "data", "cmudict.txt.gz")
    if not _CMU and os.path.exists(path):
        with gzip.open(path, "rt", encoding="utf-8") as f:
            for line in f:
                word, phones = line.rstrip("\n").split("\t")
                _CMU[word] = phones.split()


def cmu_phones(word):
    _load()
    return _CMU.get(word.lower())


def _syllables(phones):
    """Cut CMU phones into syllables: [(onset, vowel, coda), ...]."""
    nuclei = [i for i, p in enumerate(phones) if p[-1].isdigit()]
    if not nuclei:
        return []
    sylls = [[[], phones[v], []] for v in nuclei]
    # consonants before the first vowel are its onset, after the last vowel its coda
    sylls[0][0] = phones[:nuclei[0]]
    sylls[-1][2] = phones[nuclei[-1] + 1:]
    # consonants between two vowels: the longest group that can start a syllable goes right
    for n in range(len(nuclei) - 1):
        mid = phones[nuclei[n] + 1:nuclei[n + 1]]
        cut = len(mid)
        for k in range(len(mid) + 1):
            rest = tuple(mid[k:])
            if len(rest) <= 1 or rest in ONSETS:
                cut = k
                break
        sylls[n][2] = mid[:cut]
        sylls[n + 1][0] = mid[cut:]
    return sylls


def english_ipa(word):
    """bank -> 'ɓ ɛː ŋ k'. None if the word is not in CMUdict."""
    phones = cmu_phones(word)
    if not phones:
        return None
    out = []
    for onset, vowel, coda in _syllables(phones):
        parts = []
        for j, c in enumerate(onset):
            sound = CONSONANTS[c][0]
            if j > 0 and onset[j - 1] == "S" and c in ("P", "T", "K"):
                sound = sound[0]             # no puff of air after s: school = s k uː l
            parts.append(sound)
        base, stress = vowel[:-1], vowel[-1]
        if base == "AH":
            parts.append("a" if stress == "1" else "ə")
        else:
            parts.append(VOWELS[base])
        for c in coda:
            sound = CONSONANTS[c][1]
            if sound:
                parts.append(sound)
        out.append(" ".join(parts))
    return " . ".join(out)
