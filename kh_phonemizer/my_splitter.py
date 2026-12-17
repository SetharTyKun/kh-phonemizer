# My own Khmer splitter - PIECE 1: load the unit list from units.txt

import os


def load_units(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "units.txt")):
    units = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            word = line.strip()
            if word:
                units.append(word)
    return units


# PIECE 2: find the longest unit that fits at the start of the text
def longest_match(text, units):
    best = ""
    for word in units:
        if text.startswith(word) and len(word) > len(best):
            best = word
    return best

# PIECE 3: repeat until the sentence is finished
SEPARATORS = " ។?!,.\n"

def split_text(text, units):
    result = []
    unknown = ""
    while text:
        match = longest_match(text, units)
        if match:
            if unknown:
                result.append("[" + unknown + "]")
                unknown = ""
            result.append(match)
            text = text[len(match):]
        elif text[0] in SEPARATORS:
            if unknown:
                result.append("[" + unknown + "]")
                unknown = ""
            text = text[1:]
        else:
            unknown += text[0]
            text = text[1:]
    if unknown:
        result.append("[" + unknown + "]")
    return result

if __name__ == "__main__":
    units = load_units()
    print("I loaded", len(units), "units")
    print("First five:", units[:5])
    sentence = "ហើយនៅទំព័របន្ទាប់ ស៊ុតនោះបានញាស់ ហើយរូបភាពដ៏ភ្លឺចាំងមួយ ដែលមានស្លាប បានលេចឡើងនៅលើមេឃ ជាមួយនឹងពាក្យមួយម៉ាត់ថា ស្នេហា។"
    with open("output.txt", "w", encoding="utf-8") as f:
        f.write(" | ".join(split_text(sentence, units)))
    print("Done. Open output.txt to see the result.")

# PIECE 4 (added later): a smarter split that looks at the whole chunk.
# Longest match can grab too much: លើកិច្ច -> លើក + [ិច្ច].
# This version tries every way to cut the chunk and keeps the one with the
# fewest unknown letters, then the fewest pieces: លើកិច្ច -> លើ + កិច្ច.
# A cut is only allowed between whole syllables, never inside one: not before a vowel
# sign or a subscript, and not right after ្ (បង្កើន must not become បង + ្កើន).
COENG = "\u17D2"


def can_cut(text, i):
    if i == 0 or i == len(text):
        return True
    ch, prev = text[i], text[i - 1]
    if prev == COENG or ch == COENG:
        return False
    if "\u17B6" <= ch <= "\u17D3" or ch == "\u17DD":   # vowel signs and other marks
        return False
    if i + 1 < len(text) and text[i + 1] in "\u17CB\u17CD":
        return False                   # a letter with ់ or ៍ ends the syllable before it (ចំណាត់)
    return True


def split_text_best(text, units):
    unit_set = set(units)
    longest = max(len(u) for u in units)
    n = len(text)
    cuts = [can_cut(text, i) for i in range(n + 1)]
    INF = float("inf")
    best = [(INF, INF)] * (n + 1)      # (unknown letters, pieces) to reach position i
    best[0] = (0, 0)
    step = [None] * (n + 1)            # how we reached position i
    for i in range(n):
        if best[i][0] == INF or not cuts[i]:
            continue
        unknown, pieces = best[i]
        for j in range(i + 1, min(n, i + longest) + 1):
            if cuts[j] and text[i:j] in unit_set:
                cand = (unknown, pieces + 1)
                if cand < best[j]:
                    best[j] = cand
                    step[j] = (i, True)
        k = i + 1                          # one unknown syllable (up to the next place we may cut)
        while k < n and not cuts[k]:
            k += 1
        cand = (unknown + (k - i), pieces + 1)
        if cand < best[k]:
            best[k] = cand
            step[k] = (i, False)
    pieces = []
    i = n
    while i > 0:
        j, known = step[i]
        pieces.append((text[j:i], known))
        i = j
    pieces.reverse()
    result = []
    unknown = ""
    for piece, known in pieces:
        if known:
            if unknown:
                result.append("[" + unknown + "]")
                unknown = ""
            result.append(piece)
        elif piece not in SEPARATORS:
            unknown += piece
    if unknown:
        result.append("[" + unknown + "]")
    return result
