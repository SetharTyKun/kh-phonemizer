"""kh_phonemizer: Khmer text to sound symbols (IPA), rule-based, following Chuon Nath.

    from kh_phonemizer import phonemize
    phonemize("ខ្ញុំទៅផ្សារ")   # ['k ɲ om', 't ɨw', 'pʰ s aː']
"""
from .phonemizer import phonemize, phonemize_word, split_words

__version__ = "0.2.3"
__all__ = ["phonemize", "phonemize_word", "split_words"]
