# kh-phonemizer

Turns Khmer text into sound symbols (IPA), for Khmer text-to-speech.
Rule-based, careful Phnom Penh reading, following Chuon Nath's dictionary.

```python
from kh_phonemizer import phonemize

phonemize("ខ្ញុំទៅផ្សារ")
# ['k ɲ o m', 't ɨw', 'pʰ s aː']

phonemize("ខ្ញុំទៅផ្សារ", with_words=True)
# [('ខ្ញុំ', 'k ɲ o m'), ('ទៅ', 't ɨw'), ('ផ្សារ', 'pʰ s aː')]
```

Syllables are separated by " . ", sounds by spaces.

## Install

```
pip install kh-phonemizer
```

Or straight from GitHub:

```
pip install git+https://github.com/SetharTyKun/kh-phonemizer.git
```

To work on the code itself:

```
git clone https://github.com/SetharTyKun/kh-phonemizer.git
cd kh-phonemizer
pip install -e .
```

## Try it with a file

Put Khmer text in `input.txt`, then:

```
python3 run.py
```

The sounds are written to `output.txt`, with a Khmer word that has the same vowel,
so you can check by ear.

## What it handles

- Khmer words: both consonant series, vowels, clusters, ់ ៉ ៊ ៍ ័ ៈ ៗ ៌
- Chuon Nath readings for Pali and Sanskrit words (`kh_phonemizer/data/chuon-nath.csv`)
- Numbers (១២៥, 2.5, 1,500,000), phone numbers (+855 / 0...), dates (១៥/០៨/២០២៦)
- English words (`data/english.csv`), otherwise spelled letter by letter

## Which source wins

1. Chuon Nath's dictionary
2. Standard reading rules
3. The author's ear (native Phnom Penh speaker), where 1 and 2 are silent
4. AI reviews only when they quote one of the above

See `docs/sources.md`.

## Tests

```
python3 check_tests.py
```

## Files

| Path | What it is |
|---|---|
| `kh_phonemizer/phonemizer.py` | the rules |
| `kh_phonemizer/my_splitter.py` | cuts text into words |
| `kh_phonemizer/data/` | sound tables, word list, Chuon Nath readings, English |
| `tests/tests.csv` | words with their correct sounds |
| `docs/` | roadmap, sources, review list |

## License

MIT. Copyright (c) 2026 Sethar TyKun.
