"""kh_phonemizer rules: Khmer text to IPA.

Reads the sound tables (CSV files) from data/ and turns Khmer words into IPA.
Anything it can't read yet is shown in [brackets].

Usage:
    python3 run.py              reads input.txt, cuts it into words with
                                      my_splitter.py + data/units.txt, then gives IPA
    python3 run.py ទឹក នៅ ដៃ    uses the words you type instead
input.txt can hold whole Khmer sentences.
Results are printed and also written to output.txt.
"""
import csv
import os
import re
import sys

from .english import cmu_phones, english_ipa

HERE = os.path.dirname(os.path.abspath(__file__))   # the package folder (holds data/)

# Initial consonants: letter -> (series, ipa). From the consonant table we agreed on.
CONSONANTS = {
    "ក": ("aw", "k"), "ខ": ("aw", "kʰ"), "គ": ("ow", "k"), "ឃ": ("ow", "kʰ"), "ង": ("ow", "ŋ"),
    "ច": ("aw", "c"), "ឆ": ("aw", "cʰ"), "ជ": ("ow", "c"), "ឈ": ("ow", "cʰ"), "ញ": ("ow", "ɲ"),
    "ដ": ("aw", "ɗ"), "ឋ": ("aw", "tʰ"), "ឌ": ("ow", "ɗ"), "ឍ": ("ow", "tʰ"), "ណ": ("aw", "n"),
    "ត": ("aw", "t"), "ថ": ("aw", "tʰ"), "ទ": ("ow", "t"), "ធ": ("ow", "tʰ"), "ន": ("ow", "n"),
    "ប": ("aw", "ɓ"), "ផ": ("aw", "pʰ"), "ព": ("ow", "p"), "ភ": ("ow", "pʰ"), "ម": ("ow", "m"),
    "យ": ("ow", "j"), "រ": ("ow", "r"), "ល": ("ow", "l"), "វ": ("ow", "ʋ"),
    "ស": ("aw", "s"), "ហ": ("aw", "h"), "ឡ": ("aw", "l"), "អ": ("aw", "ʔ"),
}

COENG = "្"        # ្  (subscript sign)
BANTAK = "់"       # ់
MUSIKATOAN = "៉"   # ៉  (ow -> aw)
TRIISAP = "៊"      # ៊  (aw -> ow)
SAMYOK = "\u17D0"       # ័  (like ◌ា + ់: aw a, ow ŏə)
YUUKALEAPINTU = "\u17C8"  # ៈ  (short vowel + glottal stop)
TOANDAKHIAT = "\u17CD"  # ៍  (the letter under it is silent)
LEKATOV = "\u17D7"      # ៗ  (repeat the word)
VOWEL_CHARS = set("ាិីឹឺុូួើឿៀេែៃោៅំះ័ៈ")
OW_SONORANTS = set("ងញនមយរលវ")

# Words that break the rules (checked first).
EXCEPTIONS = {
    # Words that break the rules. data/chuon-nath.csv is checked before this list.
    "ធំ": "tʰ o m",
    "កញ្ញា": "k a ɲ . ɲ aː",              # series of ក carries to ញា
    "ខ្ញុំ": "k ɲ om",                     # no puff of air in this word (Wiktionary)
    "អវកាស": "ʔ a ʔ . ʋ ĕə ʔ . k aː h",    # Pali: three short syllables (Wiktionary)
    "ថាមពល": "tʰ aː . m a ʔ . p ŭə l",     # Pali compound thāma-bala (Wiktionary)
    "ឧសភា": "ʔ u . s ɑ . pʰ iə",
    "បរទេស": "ɓ ɑː . r a ʔ . t eː h",       # Chuon Nath [បរ៉ៈទេស ឬ ប៉រៈទេស], first reading
    "អនុស្សាវរីយ៍": "ʔ a ʔ . n u h . s aː . ʋ a ʔ . r iː",   # Chuon Nath [អៈនុស-សា-វ៉ៈរី]
    "សត្រូវ": "s a t . t r əw",            # Sanskrit: ត counts twice (Wiktionary)
    "គ្រហឹម": "k r ɔ . h ɨ m",             # ow series spreads to ហ (Mon-Khmer Languages Database)
    "សេចក្ដី": "s a c . k ɗ əj",           # lexical a before ច
    "សេចក្តី": "s a c . k ɗ əj",
    "ព័ត៌មាន": "p ŏə . ɗ ɑː . m iə n",      # medial ៌ (Chuon Nath [ព័រដ៏មាន])
    "ចង្កឹះ": "c ɑ ŋ . k ə h",
    "នំបុ័ង": "n um . p a ŋ",               # French loan (pain)
    "សាលា": "s aː . l aː",                 # series assimilation after a long syllable (Wiktionary សា-ល៉ា)
    "ប្រយុទ្ធ": "p r ɑ . j u t",            # keeps its own series (loanword, Huffman 1970)
    "ឧកញ៉ា": "ʔ o k . ɲ aː",              # ឧ varies by word (SIL 5.2.4.3); ok here (native speaker)
    "អាយុ": "ʔ aː . j u ʔ",                # final ុ is said here, unlike ធាតុ (Wiktionary; Huffman 1970)
    "សាធុ": "s aː . tʰ u ʔ",               # same (Wiktionary)
    "សាមញ្ញ": "s aː . m ɑ ɲ",              # ម in the aw series, like សាលា (native speaker)
    "ព្រហស្បតិ៍": "p r ɔ . h ŭə h",         # ហ takes the 2nd series, like ព្រហើន (native speaker)
    "តុ": "t o k",                         # table (Wikipedia Khmer script: exception)
    "ឥដ្ឋ": "ʔ ə t",                       # brick: final ដ្ឋ silent (Wiktionary)
    "ទំហំ": "t u m . h u m",               # ហ takes the 2nd series here (Wikipedia, series assimilation)
    "ព្រហើន": "p r ɔ . h əː n",             # same (SIL Khmer Character Specification 4.5)
    "កុំព្យូទ័រ": "k o m . p j uː . t əː",  # English loan: -័រ = əː (SIL 5.2.3)
    "បញ្ហា": "ɓ a ɲ . h aː",  # native speaker
    "សមធម៌": "s ɑ m . m ĕə ʔ . tʰ ŏə",  # native speaker
    "សាជីវកម្ម": "s aː . c iː . ʋ ĕə ʔ . k a m",  # native speaker
    "ធុរកិច្ច": "tʰ u . r ĕə ʔ . k ə c",  # native speaker
    "បរិយាបន្ន": "p a ʔ . r e . j aː . ɓ a n",  # native speaker
    "សហ": "s a ʔ . h a ʔ",  # native speaker
    "បន្ត": "ɓ ɑ n . t ɑː",  # native speaker
    "អន្តរជាតិ": "ʔ ɑ n . t a ʔ . r a ʔ . c iə t",  # native speaker
    "កុមារី": "k o . m iə . r əj",  # native speaker
    "ពលរដ្ឋ": "p ŭə l . r ŏə t",  # native speaker
    "មិត្តភក្តិ": "m ɨ t . pʰ ĕə k",  # native speaker
    "ធារ៉ាចន្តា": "tʰ iə . r aː . c ə n . ɗ aː",  # name, native speaker
    "គណនី": "k ĕə ʔ . n a ʔ . n iː",  # native speaker (គៈ-ណៈ-នី)
    "ផ្សព្វផ្សាយ": "pʰ s a p . pʰ s aː j",  # native speaker (ផ្សាប់-ផ្សាយ)
    "គាំទ្រ": "k ŏə m . t r ɔː",  # native speaker (គាំ-ទ្រ); a final C្រ after a vowel is usually silent (មិត្រ)
    "បុគ្គល": "ɓ o k . k ŭə l",  # native speaker (បុក-គល)
    "សាធារណជន": "s aː . tʰ iə . r ĕə ʔ . n a ʔ . c ŭə n",  # សាធារណៈ [សា-ធា-រៈ-ណៈ] (Chuon Nath) + ជន
    "ឯកឧត្តម": "ʔ ae . ʔ o t . ɗ ɑ m",  # native speaker (ឯ-អុត-ដំ)
    "សុវត្ថិភាព": "s o . ʋ aː t . tʰ e . pʰ iə p",  # native speaker (សុ-វ៉ាត-ថិ-ភាព)
    "យុវជន": "j u . ʋ ĕə ʔ . c ŭə n",  # native speaker (យុ-វៈ-ជន)
    "លម្អ": "l ɔ m . ʔ ɑː",  # native speaker (លម-អ)
    "រចនា": "r ɔ . c ɑ . n iə",  # native speaker (រ-ច-នា)
    "ភក្ដិ": "pʰ ĕə k",  # native speaker (ភ័ក)
    "ឧបសគ្គ": "ʔ u p . p a ʔ . s a k",  # native speaker (អ៊ុប-ប៉ៈ-សាក់)
    "នោះ": "n u h",  # native speaker (នុះ), like នេះ = និះ
    "ប្រព្រឹត្ត": "p r ɑː . p r ɨ t",  # native speaker (ប្រ-ព្រឹត)
    "បរិស្ថាន": "ɓ ɑ . r e . tʰ aː n",  # native speaker (ប-រ៉ិ-ឋាន)
    "អនឡាញ": "ʔ ɑː n . l aː ɲ",  # English loan "online", native speaker (អន-ឡាញ)
    "អនុញ្ញាត": "ʔ ɑ . n u . ɲ aː t",  # native speaker (អ-នុ-ញ៉ាត)
    "សណ្តាប់ធ្នាប់": "s ɑ n . ɗ a p . tʰ n ŏə p",  # native speaker (សន់-ដាប់-ធ្នាប់)
    "ក៏": "k ɑː",                          # ៏ adds nothing
    "ដ៏": "ɗ ɑː",
    "ឱ្យ": "ʔaoj",                         # same word as ឲ្យ
    "អែហ្វ": "ʔ ae f",                     # the letter F
    "ភស្តុតាង": "pʰ ŏə h . t aː ŋ",        # not in Chuon Nath; Wiktionary
    "សេវាកម្ម": "s eː . ʋ aː . k a m",     # not in Chuon Nath; Wiktionary
}


def read_csv(name):
    with open(os.path.join(HERE, "data", name), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def load_tables():
    vowels = {}
    for r in read_csv("vowels.csv"):
        key = r["vowel"].replace("◌", "").strip()
        vowels[key] = (r["ipa_aw"].strip(), r["ipa_ow"].strip())
    finals = {}
    for r in read_csv("consonants-final.csv"):
        ipa = r["final_ipa"].strip()
        finals[r["letter"].strip()] = "" if ipa == "(silent)" else ipa
    independents = {}
    for r in read_csv("independent-vowels.csv"):
        independents[r["letter"].strip()] = r["ipa_default"].strip()
        for part in r["exceptions (word = ipa)"].split(";"):
            if "=" in part:
                word, ipa = part.split("=", 1)
                ipa = ipa.split("(")[0].split(" or ")[0].strip()
                EXCEPTIONS.setdefault(word.strip(), ipa.replace(".", " . "))
    return vowels, finals, independents


VOWELS, FINALS, INDEPENDENTS = load_tables()


def vowel_ipa(sign, series, closed):
    if sign == "ិ":
        sign = "ិ (closed)" if closed else "ិ (open)"
    aw, ow = VOWELS[sign]
    return aw if series == "aw" else ow


def inherent_vowel(series, final_ipa, has_bantak):
    if final_ipa is None or final_ipa == "":   # no final consonant, or silent final រ (ឈរ)
        return "ɑː" if series == "aw" else "ɔː"
    if has_bantak:
        # ow: u before p (គ្រប់), ŭə elsewhere (យល់) - Wiktionary
        if series == "aw":
            return "ɑ"
        return "u" if final_ipa == "p" else "ŭə"
    if series == "aw":
        return "ɑː"
    # k ŋ j p m keep ɔː (រក រង រយ លប គម); other finals give short ŭə (Chuon Nath: ជន [ជន់], ពល់)
    return "ɔː" if final_ipa in ("k", "ŋ", "j", "p", "m") else "ŭə"


# Pali/Sanskrit double consonants: the same letter twice, or a letter + its aspirated pair
GEMINATE_PAIRS = {("ក", "ខ"), ("គ", "ឃ"), ("ច", "ឆ"), ("ជ", "ឈ"), ("ដ", "ឋ"), ("ឌ", "ឍ"),
                  ("ត", "ថ"), ("ទ", "ធ"), ("ប", "ផ"), ("ព", "ភ")}


def is_geminate(a, b):
    return a == b or (a, b) in GEMINATE_PAIRS


ASSIMILATE = [True]    # series assimilation on (off while reading English respellings)
LAST_SERIES = [None]   # series of the last syllable read (for series carry-over)


def read_syllable(word, i, force_series=None):
    """Read one syllable starting at position i. Returns (ipa, next_i, vowel)."""
    ch = word[i]
    parts = []

    if ch in INDEPENDENTS:
        LAST_SERIES[0] = None
        parts.append(INDEPENDENTS[ch])
        i += 1
        if i < len(word) and word[i] in CONSONANTS and word[i] != "អ" and (i + 1 == len(word) or word[i + 1] not in VOWEL_CHARS | {COENG, MUSIKATOAN, TRIISAP}):
            parts.append(FINALS.get(word[i], "?"))
            i += 1
        return " ".join(p for p in parts if p), i, None

    if ch not in CONSONANTS:
        return None, i + 1, None
    series, ipa = CONSONANTS[ch]
    if force_series:
        series = force_series
    i += 1
    # initial cluster: C1 ្ C2 (ស្រី, ភ្នំ, ផ្ទះ). ប becomes p in a cluster.
    while i + 1 < len(word) and word[i] == COENG and word[i + 1] in CONSONANTS:
        c2 = word[i + 1]
        if ipa == "ɓ":
            ipa = "p"
        elif ipa == "ɗ":
            ipa = "t"
        s2, ipa2 = CONSONANTS[c2]
        if ipa == "h" and c2 == "វ":
            ipa = "f"                          # ហ្វ writes f in loanwords (ហ្វីល = fiːl)
        elif ipa == "h" and c2 in OW_SONORANTS:
            ipa = ipa2                         # ហ្ម ហ្ន ហ្ល ...: ហ silent, aw series (Wikipedia)
        elif ipa == "h" and c2 in "សគប":
            ipa = ipa2                         # ហ្ស ហ្គ ហ្ប write z, g, b in loanwords; we have no z/g/b, so ហ is dropped
        else:
            ipa = ipa + " " + ipa2
        if c2 not in OW_SONORANTS and not (CONSONANTS[ch][1] == "h" and c2 in "សគប"):
            series = s2                        # series comes from C2 unless C2 is ង ញ ន ម យ រ ល វ
                                               # ហ្គ ហ្ស ហ្ប are loan sounds: first series (Wikipedia)
        i += 2
    # ុ + ័ is ៉ written below (there is no room above): មុ័ត = ម៉័ត = mat (Chuon Nath សមត្ថ [សៈមុ័ត-ថៈ])
    if i + 1 < len(word) and word[i] == "ុ" and word[i + 1] == SAMYOK:
        word = word[:i] + MUSIKATOAN + word[i + 1:]
    if i < len(word) and word[i] in (MUSIKATOAN, TRIISAP):
        if word[i] == MUSIKATOAN:
            series = "aw"
            if ch == "ប":
                ipa = "p"
        else:
            series = "ow"
        i += 1
    parts.append(ipa)
    LAST_SERIES[0] = series

    # special signs that act like vowels
    if i < len(word) and word[i] == YUUKALEAPINTU:
        parts.append("a" if series == "aw" else "ĕə")
        parts.append("ʔ")
        return " ".join(parts), i + 1, parts[1]
    if i < len(word) and word[i] == SAMYOK:
        i += 1
        final_ipa = None
        if i < len(word) and word[i] in CONSONANTS:
            final_ipa = FINALS.get(word[i], "?")
            i += 1
            if i + 1 < len(word) and word[i] == COENG and i + 2 == len(word):
                i = len(word)                  # silent subscript at the end (ស័ព្ទ)
            elif i < len(word) and word[i] == COENG and FINAL_CHAIN_RE.fullmatch(word[i - 1:]):
                i = len(word)                  # silent final chain (សុភ័ក្ដ្រ)
            elif i + 1 < len(word) and word[i] == COENG:
                i += 1                         # the subscript starts the next syllable (ច័ន្ទ|បូរណ៍)
        if final_ipa == "j":
            # ◌័យ: aw aj, ow ɨj (ភ័យ "phey", ជ័យ "chey")
            parts.append("aj" if series == "aw" else "ɨj")
            return " ".join(parts), i, parts[1]
        parts.append("a" if series == "aw" else "ŏə")
        if final_ipa:
            parts.append(final_ipa)
        return " ".join(parts), i, parts[1]

    # vowel sign: take the longest match (2 characters first, like ុំ or ោះ)
    sign = ""
    if i + 1 < len(word) and word[i:i + 2] in VOWELS:
        sign = word[i:i + 2]
    elif i < len(word) and (word[i] in VOWELS or word[i] == "ិ"):
        sign = word[i]
    i += len(sign)

    # final consonant: a consonant not followed by a vowel sign or subscript
    final_ipa = None
    gem_end = False
    # a vowel ending in ះ (ះ ោះ េះ ុះ ិះ) already closes the syllable: the next letter
    # starts a new one (បោះ|ឆ្នោត, គ្រោះ|ថ្នាក់, ព្រះ|មហាក្សត្រ)
    # អ never closes a syllable: it always starts the next one (លំ|អ, ចៅ|អធិរាជ)
    if i < len(word) and word[i] in CONSONANTS and word[i] != "អ" and not sign.endswith("ះ"):
        nxt = word[i + 1] if i + 1 < len(word) else ""
        if nxt == COENG and sign and i + 3 < len(word) and (
                word[i + 2] == "រ" or word[i] in ASPIRATED or word[i:i + 3] in NATIVE_CLUSTERS):
            nxt = "cluster"                    # after a vowel sign, C្C is the next onset when it is a
                                               # native cluster: C្រ (ទី|ក្រុង), an aspirated first letter
                                               # (ថ្លៃ|ថ្នូ, ទី|ផ្សារ, កាំ|ភ្លើង) or ប្អ ប្ល ក្ល ម្ត ម្ដ
                                               # (Pali splits like សិក|សា start with an unaspirated letter)
        if (nxt == COENG and word[i] == "ហ" and i + 2 < len(word) and word[i + 2] == "វ"
                and (i + 3 == len(word) or (word[i + 3] in CONSONANTS and i + 4 < len(word)
                                     and word[i + 4] != BANTAK))):
            final_ipa = "f"                    # ហ្វ closing a syllable is f (អហ្វ|ឡាញ = offline, យូនីសេហ្វ)
            i += 3
            nxt = None
        elif nxt == COENG and word[i] == "ហ" and i + 2 < len(word) and word[i + 2] in "វគសប":
            nxt = "cluster"                    # កា|ហ្វេ: ហ្វ ហ្គ ហ្ស ហ្ប are one loan sound, never split
        if nxt == COENG:
            # C ្ C in the middle: first C ends this syllable, the subscript starts the next one
            final_ipa = FINALS.get(word[i], "?")
            i += 2                             # skip the final and ្
            # a subscript at the very end (មិត្ត, មនុស្ស) is silent
            if i + 1 == len(word) or (i + 1 < len(word) and word[i + 1] == BANTAK):
                if not sign and is_geminate(word[i - 2], word[i]):
                    gem_end = True             # វត្ត = វ័ត, like វត្តមាន [វ័ត-តៈ-មាន] (Chuon Nath)
                i = len(word)
            elif FINAL_CHAIN_RE.fullmatch(word[i:]):
                i = len(word)                  # two subscripts at the end are silent too (សាស្ត្រ = saːh, SIL)
            # otherwise the next syllable starts at the subscript letter (position i)
            nxt = None
        if nxt is not None and nxt in CONSONANTS and (i + 2 == len(word) or word[i + 2] == BANTAK
                                                      or FINAL_CHAIN_RE.fullmatch(word[i + 1:])
                                                      or (not sign and i + 3 < len(word) and word[i + 2] == COENG
                                                          and is_geminate(word[i + 1], word[i + 3]))):
            nxt = None                         # C + last letter: C starts a new syllable (ទា|ហរ in ឧទាហរណ៍)
                                               # also before a silent final cluster (អា|រម្ម in អារម្មណ៍)
                                               # and before a Pali double consonant (ស|កម្ម|ភាព)
        if nxt is not None and nxt != "cluster" and nxt not in VOWEL_CHARS and nxt not in (MUSIKATOAN, TRIISAP):
            final_ipa = FINALS.get(word[i], "?")
            i += 1
    has_bantak = i < len(word) and word[i] == BANTAK and final_ipa is not None
    if has_bantak:
        i += 1

    if gem_end and series == "ow" and final_ipa in ("t", "c", "k", "p"):
        # word-final Pali double consonant after a second-series letter, stop ending:
        # វត្ត = វ័ត (Chuon Nath វត្តមាន [វ័ត-តៈ-មាន]), រដ្ឋ = រ័ត (ពលរដ្ឋ, native speaker).
        # Not nasal endings: អារម្មណ៍ is [អា-រ៉ម់] in Chuon Nath.
        parts.append("ŏə")
    elif sign == "ាំ" and final_ipa == "ŋ":
        # ◌ាំង is one unit: aw aŋ, ow ĕəŋ (ow not yet checked by ear)
        parts.append("a" if series == "aw" else "ĕə")
    elif sign == "ា" and has_bantak:
        # ◌ា + ់ changes the vowel (checked by ear: ទាត់ = ŏə like នាំ, ពាក់ = ĕə like រះ)
        if series == "aw":
            parts.append("a")
        elif final_ipa in ("k", "ŋ"):
            parts.append("ĕə")
            if final_ipa == "k":
                final_ipa = "ʔ"                # ពាក់ = pĕəʔ (Wiktionary); aw ដាក់ keeps k
        else:
            parts.append("ŏə")
    elif sign == "េ" and final_ipa in ("ɲ", "c"):
        # standard rule: ◌េ before ញ or ច is short: aw ə, ow ɨ (ចេញ cəɲ, ពេញ pɨɲ)
        parts.append("ə" if series == "aw" else "ɨ")
    elif sign == "ូ" and series == "ow" and final_ipa == "w":
        parts.append("ɨw")                     # standard: ow ◌ូវ = ɨw (នូវ nɨw)
        final_ipa = ""
    elif sign == "ូ" and series == "aw" and final_ipa == "w":
        parts.append("əw")                     # ផ្លូវ = pʰləw (Wiktionary)
        final_ipa = ""
    elif sign:
        parts.append(vowel_ipa(sign, series, final_ipa is not None))
    elif not has_bantak and i < len(word):
        # not the last syllable: short inherent vowel (careful speech).
        # casual speech often reduces it to ə (a native speaker hears sə) - kept for a later casual mode
        if series == "aw":
            parts.append("ɑ")
        else:
            # same split as the last syllable: k ŋ j p m keep the ɔ quality (មង្គល = mɔŋ.kŭəl)
            if final_ipa is None or final_ipa in ("k", "ŋ", "j", "p", "m"):
                parts.append("ɔ")
            else:
                parts.append("ŭə")
    else:
        parts.append(inherent_vowel(series, final_ipa, has_bantak))
    if final_ipa:
        parts.append(final_ipa)
    return " ".join(parts), i, parts[1]


def build_vowel_refs():
    """IPA vowel -> a Khmer word with that vowel, so you can check by ear."""
    refs = {"ɑː": "ក", "ɔː": "គ", "uə": "ពួក", "ɑ": "ដប់", "u": "គុក", "ɔ": "ម in មនុស្ស",
            "ŭə": "នោះ (without the h)",
            "a": "ដាក់", "ŏə": "នាំ", "ĕə": "រះ", "ah": "ខ្លះ"}
    for r in read_csv("vowels.csv"):
        for ipa, ref in ((r["ipa_aw"], r.get("ref_aw", "")), (r["ipa_ow"], r.get("ref_ow", ""))):
            ipa, ref = ipa.strip(), ref.strip()
            if ref and "syllable" not in ref:
                refs.setdefault(ipa, ref)
    return refs


VOWEL_REFS = build_vowel_refs()


FINAL_CHAIN_RE = re.compile("[\u1780-\u17A2](\u17D2[\u1780-\u17A2])+\u17CB?")
DOUBLE_END_RE = re.compile("([\u1780-\u17A2])([\u1780-\u17A2])\u17D2\\2[\u17B7\u17BB]$")
LONG_END_RE = re.compile("([\u17B6\u17B8\u17BC\u17BD\u17C1\u17C2\u17C4\u17C0\u17BF])([\u1780-\u17A2])[\u17B7\u17BB]$")
ASPIRATED = set("ខឆឋថផឈឍធភឃ")
NATIVE_CLUSTERS = {"ប្អ", "ប្ល", "ក្ល", "ម្ត", "ម្ដ", "ស្ដ"}
TRIISAP_ORDER_RE = re.compile("([\u1780-\u17A2])([\u17C9\u17CA])(\u17D2[\u1780-\u17A2])")
ROBAT_MID_RE = re.compile("[\u1780-\u17A2]\u17CC(?=[\u1780-\u17A2])")
ROBAT_END_RE = re.compile("([\u1780-\u17A2])[\u1780-\u17A2]\u17CC$")
# Every output is cut into the same set of sound symbols, so a sound such as m or h
# is always its own symbol (ɑm -> ɑ m, ŭəh -> ŭə h). Longest symbols are matched first.
SYMBOLS = sorted("""kʰ cʰ tʰ pʰ k c t p ɓ ɗ ʔ m n ɲ ŋ j r l ʋ w s h f
aː iə ɑː ɔː iː ɨː uː eː ɛː əː oː ɨə uə aə ae ao aj ej əj ɨj ou əw aw ɨw əɨ ŏə ĕə ŭə a ə e i ɨ o u ɑ ɔ .""".split(),
                 key=len, reverse=True)


def to_symbols(ipa):
    out = []
    for chunk in ipa.split():
        while chunk:
            for sym in SYMBOLS:
                if chunk.startswith(sym):
                    out.append(sym)
                    chunk = chunk[len(sym):]
                    break
            else:
                out.append(chunk[0])
                chunk = chunk[1:]
    return " ".join(out)


SILENT_RE = re.compile("\u17D2?[\u1780-\u17A2][\u17B7\u17BB]?\u17CD")   # (្)C(ិ/ុ)៍


def phonemize_word(word, with_refs=False):
    result = _phonemize_word(word, with_refs)
    if with_refs:
        return to_symbols(result[0]), result[1]
    return to_symbols(result)


def load_chuon_nath():
    """Chuon Nath's dictionary readings (data/chuon-nath.csv): word,[bracket]
    with the syllables of the bracket separated by - , e.g. ស្វាគមន៍,[ស្វា-គំ]."""
    table = {}
    if os.path.exists(os.path.join(HERE, "data", "chuon-nath.csv")):
        for r in read_csv("chuon-nath.csv"):
            bracket = r["bracket"].strip().strip("[]")
            table[r["word"].strip()] = [s for s in bracket.split("-") if s.strip()]
    return table


CHUON_NATH = load_chuon_nath()


# ---------- numbers ----------
KHMER_DIGITS = "០១២៣៤៥៦៧៨៩"
ONES = ["", "មួយ", "ពីរ", "បី", "បួន", "ប្រាំ", "ប្រាំ មួយ", "ប្រាំ ពីរ", "ប្រាំ បី", "ប្រាំ បួន"]
TENS = ["", "ដប់", "ម្ភៃ", "សាម សិប", "សែ សិប", "ហា សិប", "ហុក សិប", "ចិត សិប", "ប៉ែត សិប", "កៅ សិប"]
PLACES = [(1000000, "លាន"), (100000, "សែន"), (10000, "ម៉ឺន"), (1000, "ពាន់"), (100, "រយ")]


DIGIT = "[0-9០-៩]"
GROUPED_RE = re.compile("^" + DIGIT + "{1,3}([.,]" + DIGIT + "{3})+$")   # 1,500,000 or ១.៥០០.០០០
DECIMAL_RE = re.compile("^" + DIGIT + "+[.,_]" + DIGIT + "+$")           # 2.5 or ២,៥


def is_number(word):
    if word == "":
        return False
    if GROUPED_RE.match(word) or DECIMAL_RE.match(word):
        return True
    return all(ch in KHMER_DIGITS or ch.isdigit() for ch in word)


def group_words(group):
    """One group of a phone number: 12 -> ដប់ពីរ, 05 -> សូន្យប្រាំ, 567 -> ប្រាំរយហុកសិបប្រាំពីរ."""
    words = []
    while len(group) > 1 and digits_to_int(group[0]) == 0:
        words.append("សូន្យ")
        group = group[1:]
    return words + number_words(digits_to_int(group))


def phone_words(word):
    """Phone numbers the way Khmer people say them:
    012 345 678   -> សូន្យ | ដប់ពីរ | សាមសិបបួន | ហាសិបប្រាំមួយ | ចិតសិបប្រាំបី
    096 123 4567  -> សូន្យ | កៅសិបប្រាំមួយ | ដប់ពីរ | សាមសិបបួន | ប្រាំរយហុកសិបប្រាំពីរ
    The first 0 is said alone, the rest goes in pairs; with an odd count the last group has 3 digits."""
    words = []
    if digits_to_int(word[0]) == 0:
        words.append("សូន្យ")
        word = word[1:]
    groups = []
    while len(word) > 3 or len(word) == 2:
        groups.append(word[:2])
        word = word[2:]
    if word:
        groups.append(word)
    for g in groups:
        words += group_words(g)
    return words


def number_to_khmer(word):
    """Digits -> Khmer number words. 3.14 -> បី ក្បៀស ដប់ បួន."""
    if GROUPED_RE.match(word):
        word = word.replace(",", "").replace(".", "")
    if len(word) > 1 and digits_to_int(word[0]) == 0 and not DECIMAL_RE.match(word):
        return phone_words(word)               # starts with 0: a phone number or code
    if DECIMAL_RE.match(word):
        whole, frac = re.split("[.,_]", word)
        words = number_words(digits_to_int(whole)) + ["ក្បៀស"]
        # the part after the point is read as a whole number (3.14 = បីក្បៀសដប់បួន);
        # zeros at its start are read one by one (0.05 = សូន្យក្បៀសសូន្យប្រាំ)
        rest = frac
        while len(rest) > 1 and digits_to_int(rest[0]) == 0:
            words.append("សូន្យ")
            rest = rest[1:]
        return words + number_words(digits_to_int(rest))
    return number_words(digits_to_int(word))


def number_words(n):
    """125 -> ['មួយ', 'រយ', 'ម្ភៃ', 'ប្រាំ']. Zeros inside the number are not spoken."""
    if n == 0:
        return ["សូន្យ"]
    words = []
    for value, name in PLACES:
        if n >= value:
            count = n // value
            words += number_words(count) if value == 1000000 else ONES[count].split()
            words.append(name)
            n %= value
    if n >= 10:
        words += TENS[n // 10].split()
        n %= 10
    if n:
        words += ONES[n].split()
    return words


def digits_to_int(word):
    return int("".join(str(KHMER_DIGITS.index(ch)) if ch in KHMER_DIGITS else ch for ch in word))


MONTHS = ["មករា", "កុម្ភៈ", "មីនា", "មេសា", "ឧសភា", "មិថុនា",
          "កក្កដា", "សីហា", "កញ្ញា", "តុលា", "វិច្ឆិកា", "ធ្នូ"]
DATE_RE = re.compile("^(" + DIGIT + "{1,2})/(" + DIGIT + "{1,2})(?:/(" + DIGIT + "{2,4}))?$")


def date_to_khmer(word):
    """១៥/០៨/២០២៦ -> ថ្ងៃ ទី ដប់ ប្រាំ ខែ សីហា ឆ្នាំ ពីរ ពាន់ ម្ភៃ ប្រាំ មួយ"""
    day, month, year = DATE_RE.match(word).groups()
    m = digits_to_int(month)
    words = ["ថ្ងៃ", "ទី"] + number_words(digits_to_int(day)) + ["ខែ"]
    words += [MONTHS[m - 1]] if 1 <= m <= 12 else number_words(m)
    if year:
        words += ["ឆ្នាំ"] + number_words(digits_to_int(year))
    return words


# ---------- English ----------
def load_english():
    letters, words = {}, {}
    if os.path.exists(os.path.join(HERE, "data", "english-letters.csv")):
        for r in read_csv("english-letters.csv"):
            letters[r["letter"].strip().upper()] = r["khmer"].strip()
    if os.path.exists(os.path.join(HERE, "data", "english.csv")):
        for r in read_csv("english.csv"):
            words[r["english"].strip().lower()] = r["khmer"].strip()
    return letters, words


ENGLISH_LETTERS, ENGLISH_WORDS = load_english()


def is_english(word):
    return word != "" and all("a" <= ch.lower() <= "z" for ch in word)


def english_to_khmer(word):
    """podcast -> ផតខាស (from data/english.csv). Not in the list -> read letter by letter."""
    if word.lower() in ENGLISH_WORDS:
        return [ENGLISH_WORDS[word.lower()]], True
    return [ENGLISH_LETTERS[ch.upper()] for ch in word], False


def is_acronym(word):
    """ABA, NGO, USA: two or more capitals are spelled letter by letter."""
    return len(word) >= 2 and word.isupper()


def _english_respelling(khmer):
    """Read a Khmer respelling of an English word. A final -័រ is əː in English loans
    (ម៉ាណេជ័រ = manager, SIL Khmer Character Specification 5.2.3), not ŏə as in Khmer words."""
    ASSIMILATE[0] = False                     # respellings are written for the plain series
    try:
        ipa = _phonemize_word(khmer)
    finally:
        ASSIMILATE[0] = True
    if khmer.endswith("\u17D0\u179A"):
        parts = ipa.split(" ")
        if parts and parts[-1] in ("ŏə", "a"):
            parts[-1] = "əː"
        ipa = " ".join(parts)
    return ipa


WHOLE_WORD_ONLY = {"តុ"}   # exceptions that apply to the whole word only, not to a respelled syllable


def _phonemize_word(word, with_refs=False, rules_only=False):
    if is_english(word):
        # English: 1) data/english.csv (the Khmer way of saying it)  2) ABA, NGO: spelled
        # 3) CMUdict (english.py)  4) not found: spelled letter by letter
        if word.lower() not in ENGLISH_WORDS and not is_acronym(word):
            ipa = english_ipa(word)
            if ipa:
                return (ipa, "English (CMUdict)") if with_refs else ipa
        khmer, known = english_to_khmer(word)
        ipa = " . ".join(_english_respelling(w) for w in khmer)
        if known:
            note = "English: " + " ".join(khmer)
        elif is_acronym(word):
            note = "English letters: " + " ".join(khmer)
        else:
            note = "English: " + " ".join(khmer) + "  (not found, spelled letter by letter - add to data/english.csv?)"
        return (ipa, note) if with_refs else ipa
    if DATE_RE.match(word):
        khmer = date_to_khmer(word)
        ipa = " . ".join(_phonemize_word(w) for w in khmer)
        return (ipa, "number: " + " ".join(khmer)) if with_refs else ipa
    if word.startswith("+") and is_number(word[1:]):
        digits = word[1:]
        if digits.startswith("855") or digits.startswith("៨៥៥"):
            khmer = phone_words("0" + digits[3:])       # +855 is read as 0
        else:
            khmer = ["បូក"] + phone_words(digits)
        ipa = " . ".join(_phonemize_word(w) for w in khmer)
        return (ipa, "number: " + "".join(khmer)) if with_refs else ipa
    if is_number(word):
        khmer = number_to_khmer(word)
        ipa = " . ".join(_phonemize_word(w) for w in khmer)
        return (ipa, "number: " + "".join(khmer)) if with_refs else ipa
    if TA_SUB in word and not rules_only and word not in CHUON_NATH and word not in EXCEPTIONS:
        # ្ត and ្ដ look the same, so texts often type ្ត for ្ដ: if the ្ដ spelling is a known word, read that
        alt = word.replace(TA_SUB, DA_SUB)
        if alt in CHUON_NATH or alt in EXCEPTIONS or alt in units_set():
            return _phonemize_word(alt, with_refs)
    if word.endswith("កម្ម") and len(word) > 4 and word not in CHUON_NATH and word not in EXCEPTIONS:
        # -កម្ម at the end of a compound is read កាំ, like the word itself (Chuon Nath: កម្ម (កាំ))
        ipa = _phonemize_word(word[:-4]) + " . " + _phonemize_word("កម្ម")
        return (ipa, "ends in -កម្ម") if with_refs else ipa
    if word in CHUON_NATH:
        # read Chuon Nath's respelling with our own rules, one syllable at a time
        # (a whole-word exception such as តុ = tok must not change a respelled syllable: តុលា = to.laː)
        ipa = " . ".join(_phonemize_word(syl, rules_only=True) for syl in CHUON_NATH[word])
        return (ipa, "Chuon Nath") if with_refs else ipa
    if word.endswith(LEKATOV):               # ៗ : say the word twice
        once = _phonemize_word(word[:-1].strip(), with_refs)
        if with_refs:
            return once[0] + " . " + once[0], once[1]
        return once + " . " + once
    if word in EXCEPTIONS and not (rules_only and word in WHOLE_WORD_ONLY):
        return (EXCEPTIONS[word], "exception list") if with_refs else EXCEPTIONS[word]
    word = word.replace("\u17CE", "")        # ៎ (kakabat, an exclamation mark) has no sound
    word = TRIISAP_ORDER_RE.sub("\\1\\3\\2", word)   # typed ហ៊្វ = ហ្វ៊ (៉ ៊ belong after the subscript)
    word = SILENT_RE.sub("", word)            # letters under ៍ are silent
    # Pali/Sanskrit endings (Wiktionary):
    #  doubled consonant + ◌ិ/◌ុ at the end reads like ◌ា + ់  (ប្រវត្តិ = prɑ.ʋŏət, សម្បត្តិ = sɑm.ɓat)
    word = DOUBLE_END_RE.sub("\\1\u17B6\\2\u17CB", word)
    #  long vowel + C + ◌ិ/◌ុ at the end: ◌ិ/◌ុ is silent  (ជាតិ = ciət, ធាតុ = tʰiət, ភូមិ = pʰuːm)
    word = LONG_END_RE.sub("\\1\\2", word)
    word = ROBAT_END_RE.sub("\\1\u17D0\u179A", word)   # word-final C + C៌ reads like C័រ (ធម៌ = tʰŏə)
    word = ROBAT_MID_RE.sub("", word)        # C៌ with no vowel inside a word is silent (អាថ៌|កំបាំង, SIL 5.3.3)
    word = word.replace("\u17CC", "")        # C៌ + vowel: the consonant is said normally (មាគ៌ា = miə.kiə, SIL 5.3.3)
    if word in EXCEPTIONS and not (rules_only and word in WHOLE_WORD_ONLY):
        return (EXCEPTIONS[word], "exception list") if with_refs else EXCEPTIONS[word]
    out, refs, i = [], [], 0
    LAST_SERIES[0] = None
    first_vowel = None
    last_vowel = last_series = None
    while i < len(word):
        start = i
        # series carry-over: a subscript ង ញ ន ម យ រ ល វ starting a syllable takes the
        # series of the syllable before it (បន្លែ = ɓɑn.lae, កញ្ញា = kaɲ.ɲaː) - Wiktionary
        force = None
        if i > 0 and word[i - 1] == COENG and word[i] in OW_SONORANTS and LAST_SERIES[0]:
            force = LAST_SERIES[0]
        # series assimilation (Wikipedia "Khmer script", Huffman 1970, Sok 2016): after a short
        # first-series first syllable, a second syllable starting with ង ញ ន ម យ រ ល វ is read
        # in the first series too (ប្រមូល = prɑ.moul, សមុទ្រ = sɑ.mot, ដំរី = ɗɑm.rəj).
        # Only for the 2nd syllable: longer words often keep their own series (Wikipedia).
        # Also after អ (អនាគត = ʔɑ.naː.kŭət, native speaker). Other words go in EXCEPTIONS (សាលា).
        elif (ASSIMILATE[0] and len(out) == 1 and word[i] in OW_SONORANTS
              and not (i + 3 < len(word) and word[i + 2] == COENG and is_geminate(word[i + 1], word[i + 3]))
              and LAST_SERIES[0] == "aw" and first_vowel and first_vowel.startswith("ɑ")
              and first_vowel != "ɑː"):
            force = "aw"
        prev_last = out[-1].split()[-1] if out else ""
        # Pali double consonant (វត្ត, មច្ឆ, ទស្ស, កម្ម): Chuon Nath reads the first half like ◌័
        # and the second half, when another syllable follows, as a short syllable with ៈ:
        # វត្តមាន [វ័ត-តៈ-មាន], សកម្មភាព [សៈ-កាំ-មៈ-ភាប], ទស្សនា [ទ័ស-សៈ-ន៉ា]
        gem = (i >= 2 and word[i - 1] == COENG and word[i - 2] in CONSONANTS
               and word[i] in CONSONANTS and is_geminate(word[i - 2], word[i]))
        if gem and out and last_vowel in ("ɑ", "ɑː", "ɔ", "ɔː", "ŭə"):
            parts = out[-1].split()
            for j in range(1, len(parts)):
                if parts[j] == last_vowel:
                    parts[j] = "a" if last_series == "aw" else "ŏə"
                    break
            out[-1] = " ".join(parts)
        if (gem and i + 1 < len(word) and word[i + 1] in CONSONANTS
                and not (i + 2 < len(word) and word[i + 2] == COENG)):
            series, onset = CONSONANTS[word[i]]
            ipa = onset + (" a ʔ" if series == "aw" else " ĕə ʔ")
            if prev_last == "p" and ipa.startswith("ɓ"):
                ipa = "p" + ipa[1:]
            out.append(ipa)
            LAST_SERIES[0] = series
            last_vowel, last_series = None, series
            i += 1
            continue
        ipa, i, vowel = read_syllable(word, i, force)
        last_vowel, last_series = vowel, LAST_SERIES[0]
        if not out:
            first_vowel = vowel
        # doubled ប្ប: the second ប is p, not ɓ (វប្បធម៌ = ʋŏəp.pɑ...) - Wiktionary
        if ipa and prev_last == "p" and ipa.startswith("ɓ"):
            ipa = "p" + ipa[1:]
        if ipa is None:
            out.append("[" + word[start:] + "]")
            break
        out.append(ipa)
        if vowel:
            refs.append(VOWEL_REFS.get(vowel, "?"))
    if with_refs:
        return " . ".join(out), ", ".join(refs)
    return " . ".join(out)


PUNCTUATION = "។៕៖?!,.\"'()«»…“”‘’"


def read_input_file():
    """Read input.txt (in the folder you run from) and cut it into words."""
    path = os.path.join(os.getcwd(), "input.txt")
    if not os.path.exists(path):
        print("No input.txt found. Create it in this folder and put Khmer text in it.")
        sys.exit(1)
    with open(path, encoding="utf-8") as f:
        return split_words(f.read())


_UNITS = []
_UNITS_SET = set()
TA_SUB, DA_SUB = "\u17d2\u178f", "\u17d2\u178a"


def units_set():
    if not _UNITS_SET:
        from .my_splitter import load_units
        _UNITS_SET.update(load_units(os.path.join(HERE, "data", "units.txt")))
    return _UNITS_SET


def _join_hyphen(m):
    """e-mail -> email if the joined word is known (english.csv or CMUdict), else two words."""
    joined = m.group(1) + m.group(2)
    if joined.lower() in ENGLISH_WORDS or cmu_phones(joined):
        return joined
    return m.group(1) + " " + m.group(2)


def split_words(text):
    """Cut Khmer text into words with the splitter (my_splitter.py + data/units.txt).
    Numbers, dates, phone numbers and English words are kept whole.
    Words not in units.txt come back in [brackets]."""
    text = re.sub("\\+ ?(855|៨៥៥) ?", "0", text)        # +855 is read as 0
    # phone numbers written in groups (012 345 678, 012-345-678) become one token
    text = re.sub("((?:\\+855 ?|0|០)[0-9០-៩]{1,2})[ -]([0-9០-៩]{3})[ -]([0-9០-៩]{3,4})", "\\1\\2\\3", text)
    # dates: keep ១៥/០៨/២០២៦ together (the / is hidden as § until the end)
    text = re.sub("([0-9០-៩]{1,2})/([0-9០-៩]{1,2})(/[0-9០-៩]{2,4})?",
                  lambda m: " " + m.group(0).replace("/", "§") + " ", text)
    text = re.sub("([A-Za-z]+)-([A-Za-z]+)", _join_hyphen, text)   # e-mail -> email, Wi-Fi -> WiFi
    text = re.sub("(?<=[A-Za-z0-9])-(?=[A-Za-z0-9])", " ", text)   # COVID-19 -> COVID 19
    text = re.sub("(?<=[\u1780-\u17DD])-(?=[\u1780-\u17DD])", " ", text)  # កម្ពុជា-ថៃ -> កម្ពុជា ថៃ
    text = re.sub("(?<=[\u1780-\u17D2]):", "\u17C8", text)        # កុម្ភ: (typed colon) -> កុម្ភៈ
    text = text.replace("@", " at ")                     # sethar@gmail.com -> sethar at gmail com
    text = re.sub("([A-Za-z]+)", " \\1 ", text)          # English words stand on their own (G20 -> G 20)
    # numbers stand on their own (២០២៦, ១២៥នាក់); keep 2.5 and 1,500,000 together
    text = re.sub("(?<![0-9០-៩§])([0-9០-៩]+(?:[.,§][0-9០-៩]+)*)", " \\1 ", text)
    text = re.sub("([0-9០-៩]),([0-9០-៩])", "\\1_\\2", text)    # protect commas inside numbers
    text = re.sub("([0-9០-៩])[.]([0-9០-៩])", "\\1_\\2", text)  # protect points inside numbers
    for p in PUNCTUATION:
        text = text.replace(p, " ")
    # common typing variant: ្រ typed before another subscript (សង្រ្គាម -> សង្គ្រាម)
    text = re.sub("\u17D2\u179A(\u17D2[\u1780-\u17A2])", "\\1\u17D2\u179A", text)
    text = text.replace("_", ".").replace("§", "/")
    from .my_splitter import load_units, split_text_best as split_text
    if not _UNITS:
        _UNITS.extend(load_units(os.path.join(HERE, "data", "units.txt")))
    units = _UNITS
    words = []
    for chunk in text.split():
        if DATE_RE.match(chunk):
            # the date reading already starts with ថ្ងៃ ទី, so drop a ថ្ងៃ / ថ្ងៃទី written before it
            if words and words[-1] == "ទី":
                words.pop()
            if words and words[-1] == "ថ្ងៃ":
                words.pop()
        if is_english(chunk):
            words.append(chunk)                # English words skip the splitter
            continue
        if is_number(chunk) or DATE_RE.match(chunk) or (chunk.startswith("+") and is_number(chunk[1:])):
            words.append(chunk)                # numbers and dates skip the splitter
            continue
        for piece in split_text(chunk, units):
            if piece in ("[" + LEKATOV + "]", LEKATOV) and words:
                words[-1] = words[-1] + LEKATOV        # ៗ belongs to the word before it
            else:
                words.append(piece)
    return words


def phonemize(text, with_words=False):
    """Khmer text -> list of sound strings, one per word.

    phonemize("ខ្ញុំទៅផ្សារ")                  -> ['k ɲ om', 't ɨw', 'pʰ s aː']
    phonemize("ខ្ញុំទៅផ្សារ", with_words=True) -> [('ខ្ញុំ', 'k ɲ om'), ...]
    """
    result = []
    for w in split_words(text):
        if w.startswith("[") and w.endswith("]"):
            w = w[1:-1]
        ipa = phonemize_word(w)
        result.append((w, ipa) if with_words else ipa)
    return result


def main():
    words = sys.argv[1:] or read_input_file()
    lines = []
    for w in words:
        note = ""
        if w.startswith("[") and w.endswith("]"):
            w = w[1:-1]
            if not is_number(w):
                note = "    (not in units.txt)"
        ipa, refs = phonemize_word(w, with_refs=True)
        line = w + "  →  " + ipa
        if refs.startswith("English: "):
            line += "    " + refs
        elif refs.startswith("number: "):
            line += "    says: " + refs[len("number: "):]
        elif refs:
            line += "    vowel like: " + refs
        lines.append(line + note)
    print("\n".join(lines))
    with open(os.path.join(os.getcwd(), "output.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
