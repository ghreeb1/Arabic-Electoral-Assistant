from __future__ import annotations
import re
import logging

logger = logging.getLogger(__name__)


# Compiled regex patterns (run once at import)

_RE_ACUTE = re.compile(r"[\u00B4]+")
_RE_DIGIT_IN_WORD = re.compile(
    r"([\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF])"
    r"(\d+)"
    r"([\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF])"
)


_LIGATURE_FIXES = [
    (re.compile(r"\bامل(?=[بتثجحخدذرزسشصضطظعغفقكلمنهوي])"), "الم"),
    (re.compile(r"\bاخل(?=[بتثجحخدذرزسشصضطظعغفقكلمنهوي])"), "الخ"),
    (re.compile(r"\bايل\b"), "إلى"),
    (re.compile(r"\bعيل\b"), "على"),
    (re.compile(r"\bاليت\b"), "التي"),
    (re.compile(r"\bالتى\b"), "التي"),
    (re.compile(r"\bاالن(?=[تسص])"), "الان"),
    (re.compile(r"\bاال(?=[سن])"), "الا"),
]


_RE_MULTI_SPACE = re.compile(r"[ \t]{2,}")
_RE_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def clean_arabic_text(text: str) -> str:

    if not text:
        return text

    text = _RE_CONTROL.sub("", text)
    text = _RE_ACUTE.sub("", text)


    for _ in range(3):
        new_text = _RE_DIGIT_IN_WORD.sub(r"\1\3", text)
        if new_text == text:
            break
        text = new_text

    # Fix common ligature misreads
    for pattern, replacement in _LIGATURE_FIXES:
        text = pattern.sub(replacement, text)

    # Normalize whitespace
    text = _RE_MULTI_SPACE.sub(" ", text)
    
    # Trim each line
    lines = text.split("\n")
    lines = [line.strip() for line in lines]
    text = "\n".join(lines)

    return text.strip()
