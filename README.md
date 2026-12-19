# kh-phonemizer

[![PyPI](https://img.shields.io/pypi/v/kh-phonemizer)](https://pypi.org/project/kh-phonemizer/)
[![Python](https://img.shields.io/pypi/pyversions/kh-phonemizer)](https://pypi.org/project/kh-phonemizer/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![Demo on Hugging Face](https://img.shields.io/badge/%F0%9F%A4%97%20Demo-Hugging%20Face-yellow)](https://huggingface.co/spaces/sethartykun/kh-phonemizer)

**Convert Khmer text to IPA.** A Khmer phonemizer (grapheme-to-phoneme, G2P) for Khmer text-to-speech (TTS).
Rule-based, careful Phnom Penh reading, following Chuon Nath's dictionary.

Use it to get the pronunciation of Khmer (Cambodian) words as IPA phonetic transcription, to prepare text for
a Khmer TTS voice, or to study how Khmer is read. Pure Python, no dependencies, MIT license.

**Try it in your browser, no install needed:** [kh-phonemizer demo on Hugging Face](https://huggingface.co/spaces/sethartykun/kh-phonemizer)

**Want to hear it?** [kh-tts](https://github.com/SetharTyKun/kh-tts) uses kh-phonemizer to speak Khmer:
`pip install kh-tts` · [try the voice in your browser](https://huggingface.co/spaces/sethartykun/kh-tts)

```python
from kh_phonemizer import phonemize

phonemize("ខ្ញុំទៅផ្សារ")
# ['k ɲ o m', 't ɨw', 'pʰ s aː']

phonemize("ខ្ញុំទៅផ្សារ", with_words=True)
# [('ខ្ញុំ', 'k ɲ o m'), ('ទៅ', 't ɨw'), ('ផ្សារ', 'pʰ s aː')]
```

## Install

```
pip install kh-phonemizer
```

Or the latest version straight from GitHub:

```
pip install git+https://github.com/SetharTyKun/kh-phonemizer.git
```

Python 3.9 or newer. No other packages needed.

## Usage

```python
from kh_phonemizer import phonemize, phonemize_word, split_words

phonemize("ថ្ងៃនេះក្ដៅណាស់")      # whole text -> one sound string per word
phonemize_word("សៀវភៅ")           # one word   -> 's iə w . pʰ ɨw'
split_words("ថ្ងៃនេះក្ដៅណាស់")    # only cut the text into words
```

Output format: sounds are separated by spaces, syllables by ` . `.

| Input | Output |
|---|---|
| `ទឹក` | `t ɨ k` |
| `មនុស្ស` | `m ĕə ʔ . n u h` |
| `២០២៦` | `p iː . p ŏə n . m pʰ ɨj . p r a m . m uə j` |
| `012 345 678` | read as សូន្យ ដប់ពីរ សាមសិបបួន ហាសិបប្រាំមួយ ចិតសិបប្រាំបី |
| `podcast` | `pʰ ɑ t . kʰ aː h` |

Words the splitter does not know are still read by the rules.

## What it handles

- Khmer words: both consonant series, vowels, clusters, ់ ៉ ៊ ៍ ័ ៈ ៗ ៌
- Chuon Nath readings for Pali and Sanskrit words
- Numbers (១២៥, 2.5, 1,500,000), phone numbers (+855 / 0...), dates (១៥/០៨/២០២៦)
- English words: the Khmer way of saying common loanwords (`english.csv`), about 126,000 words from CMUdict, acronyms like ABA spelled letter by letter

## Which source wins

1. Chuon Nath's dictionary
2. Standard reading rules
3. The author's ear (native Phnom Penh speaker), where 1 and 2 are silent
4. AI reviews only when they quote one of the above

See [`docs/sources.md`](docs/sources.md).

## Limitations

- Careful reading style. Casual Phnom Penh speech (dropped r, reduced syllables) is not modelled yet.
- The word list (`units.txt`) has about 1,400 words, so rare words may be split into pieces.
- Many Pali and Sanskrit words still need Chuon Nath readings.
- English words are mapped to the nearest Khmer sounds (no g, v, z, sh), and names not in CMUdict are spelled letter by letter.

## Working on the code

```
git clone https://github.com/SetharTyKun/kh-phonemizer.git
cd kh-phonemizer
pip install -e .
```

Try it with a file: put Khmer text in `input.txt` (in the project folder), then

```
python3 run.py
```

The sounds are written to `output.txt`, each with a Khmer word that has the same vowel,
so a native speaker can check them by ear.

Run the tests after any change:

```
python3 check_tests.py
```

## Contributing

Most fixes are a line in a data file:

| To fix... | Edit |
|---|---|
| a word that is split wrongly | `kh_phonemizer/data/units.txt` (one word per line) |
| a Pali/Sanskrit word read wrongly | `kh_phonemizer/data/chuon-nath.csv`: `word,[bracket]` with Chuon Nath's full reading, syllables split by `-` (e.g. `ស្វាគមន៍,[ស្វា-គំ]`) |
| an English word | `kh_phonemizer/data/english.csv` (how Khmer speakers say it, in Khmer letters) |

Add the word and its correct sound to `tests/tests.csv`, run `python3 check_tests.py`,
then open a pull request.

## Files

| Path | What it is |
|---|---|
| `kh_phonemizer/phonemizer.py` | the rules |
| `kh_phonemizer/my_splitter.py` | cuts text into words |
| `kh_phonemizer/data/` | sound tables, word list, Chuon Nath readings, English |
| `tests/tests.csv` | words with their correct sounds |
| `docs/sources.md` | sources and which one wins |

## License

MIT. Copyright (c) 2026 Sethar TyKun.

The English pronunciations come from [CMUdict](https://github.com/cmusphinx/cmudict), Copyright (C) 1993-2015 Carnegie Mellon University, BSD 2-clause license (see `kh_phonemizer/data/cmudict-LICENSE.txt`).
