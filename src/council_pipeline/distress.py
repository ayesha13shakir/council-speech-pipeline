"""Step 6 - dictionary-based measure of fiscal and political distress language.

A transparent baseline: it counts terms that signal financial strain or
political instability in each speaking turn. Every term and its category is
listed below and in docs/codebook.md, so results can be checked and the
dictionary extended. It is a starting point for, not a replacement of,
supervised text models.
"""

from __future__ import annotations

import re
import unicodedata

import pandas as pd

from .align import UNKNOWN

# term label -> (category, regular expression). Patterns are matched on
# lower-case text without accents; plural forms are included.
LEXICON = {
    "it": {
        "debito fuori bilancio": ("fiscal", r"\bdebit[oi] fuori bilancio\b"),
        "disavanzo": ("fiscal", r"\bdisavanz[oi]\b"),
        "dissesto": ("fiscal", r"\b(?:pre)?dissest[oi]\b"),
        "riequilibrio": ("fiscal", r"\briequilibri[oi]\b"),
        "squilibrio": ("fiscal", r"\bsquilibri[oi]\b"),
        "deficit": ("fiscal", r"\bdeficit\b"),
        "anticipazione di tesoreria": ("fiscal", r"\banticipazion[ei] di tesoreria\b"),
        "sentenza sfavorevole": ("fiscal", r"\bsentenz[ae] sfavorevol[ei]\b"),
        "sfiducia": ("political", r"\bsfiducia\b"),
        "dimissioni": ("political", r"\bdimission[ei]\b"),
        "commissariamento": ("political", r"\bcommissariament[oi]\b"),
        "scioglimento": ("political", r"\bscioglimento\b"),
        "crisi": ("political", r"\bcrisi\b"),
    },
    "en": {
        "off-budget debt": ("fiscal", r"\boff[- ]budget debts?\b"),
        "deficit": ("fiscal", r"\bdeficits?\b"),
        "default": ("fiscal", r"\b(?:financial )?(?:default|insolvency|bankruptcy)\b"),
        "rebalancing": ("fiscal", r"\brebalancing\b"),
        "imbalance": ("fiscal", r"\bimbalances?\b"),
        "unfavourable ruling": ("fiscal", r"\bunfavou?rable (?:rulings?|judgments?|sentences?)\b"),
        "no confidence": ("political", r"\bno[- ]confidence\b"),
        "resignation": ("political", r"\bresign(?:ation|ations|ed|s)?\b"),
        "commissioner": ("political", r"\bcommissioner\b"),
        "dissolution": ("political", r"\bdissolution\b"),
        "crisis": ("political", r"\bcris[ie]s\b"),
    },
}


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def count_terms(text: str, lang: str) -> dict[str, int]:
    clean = normalise(text)
    return {term: len(re.findall(pattern, clean)) for term, (_, pattern) in LEXICON[lang].items()}


def by_turn(turns: pd.DataFrame, lang: str) -> pd.DataFrame:
    """One row per turn with the count of each term, fiscal / political totals."""
    lex = LEXICON[lang]
    counts = pd.DataFrame([count_terms(t, lang) for t in turns["text"]], index=turns.index)
    out = turns[["turn_id", "speaker", "start", "end", "n_words"]].join(counts)
    for cat in ("fiscal", "political"):
        out[f"{cat}_terms"] = counts[[t for t, (c, _) in lex.items() if c == cat]].sum(axis=1)
    out["distress_terms"] = out["fiscal_terms"] + out["political_terms"]
    return out


def summary(turn_counts: pd.DataFrame, lang: str) -> tuple[pd.DataFrame, dict]:
    """Per-speaker rates and meeting-level totals."""
    att = turn_counts[turn_counts["speaker"] != UNKNOWN]
    spk = att.groupby("speaker")[["n_words", "fiscal_terms", "political_terms", "distress_terms"]].sum()
    spk["distress_per_1000_words"] = (1000 * spk["distress_terms"] / spk["n_words"].where(spk["n_words"] > 0)).round(2)
    spk = spk.reset_index().sort_values("distress_terms", ascending=False)

    terms = list(LEXICON[lang])
    totals = turn_counts[terms].sum()
    words = int(turn_counts["n_words"].sum())
    meeting = {
        "lexicon_language": lang,
        "fiscal_terms": int(turn_counts["fiscal_terms"].sum()),
        "political_terms": int(turn_counts["political_terms"].sum()),
        "distress_per_1000_words": round(float(1000 * turn_counts["distress_terms"].sum() / words), 2) if words else None,
        "turns_with_distress_terms": int((turn_counts["distress_terms"] > 0).sum()),
        "term_counts": {t: int(n) for t, n in totals.items() if n > 0},
    }
    return spk, meeting
