"""Small, dependency-free wildcard engine for slarti-prompt.

Supported syntax
----------------
{a|b|c}        pick one option (nesting allowed, empty options allowed)
{text}         braces without a top-level "|" are kept as literal text
__name__       pick one line from <wildcard_dir>/name.txt (subfolders: __dir/name__)
\\{ \\} \\|      escaped characters are emitted literally
"""

from __future__ import annotations

import logging
import os
import random
import re

log = logging.getLogger("slarti-prompt")

MAX_DEPTH = 20
WILDCARD_RE = re.compile(r"__([A-Za-z0-9_\-./ ]+?)__")
_ESCAPES = {"\\{": "{", "\\}": "}", "\\|": "|"}
EMPTY = "\x00"  # placeholder for an empty choice, removed by tidy()


def _split_group(text: str, start: int):
    """Return (end_index, top_level_options) for the brace group opening at start.

    Returns (None, None) when the group is never closed.
    """
    level = 1
    parts = []
    cur = start + 1
    i = start + 1
    n = len(text)
    while i < n:
        c = text[i]
        if c == "\\":
            i += 2
            continue
        if c == "{":
            level += 1
        elif c == "}":
            level -= 1
            if level == 0:
                parts.append(text[cur:i])
                return i, parts
        elif c == "|" and level == 1:
            parts.append(text[cur:i])
            cur = i + 1
        i += 1
    return None, None


class WildcardResolver:
    def __init__(self, rng: random.Random, wildcard_dir: str | None = None):
        self.rng = rng
        self.wildcard_dir = wildcard_dir
        self.missing: set[str] = set()
        self._file_cache: dict[str, list[str] | None] = {}

    # public ---------------------------------------------------------------
    def process(self, text: str) -> str:
        out = self._resolve(text, 0)
        for esc, plain in _ESCAPES.items():
            out = out.replace(esc, plain)
        return out

    # internals ------------------------------------------------------------
    def _resolve(self, text: str, depth: int) -> str:
        if depth > MAX_DEPTH or not text:
            return text
        text = self._resolve_braces(text, depth)
        if self.wildcard_dir and "__" in text:
            text = WILDCARD_RE.sub(lambda m: self._resolve_file(m, depth), text)
        return text

    def _resolve_braces(self, text: str, depth: int) -> str:
        out = []
        i = 0
        n = len(text)
        while i < n:
            c = text[i]
            if c == "\\" and i + 1 < n:
                out.append(text[i:i + 2])
                i += 2
                continue
            if c == "{":
                end, options = _split_group(text, i)
                if end is None:
                    out.append(c)
                    i += 1
                    continue
                if len(options) == 1:
                    # no "|" at top level: literal braces (e.g. JSON), resolve inside only
                    out.append("{" + self._resolve(options[0], depth + 1) + "}")
                else:
                    chosen = self._resolve(self.rng.choice(options), depth + 1)
                    # mark an empty pick so tidy() can drop the comma next to it
                    out.append(EMPTY if not chosen.replace(EMPTY, "").strip() else chosen)
                i = end + 1
                continue
            out.append(c)
            i += 1
        return "".join(out)

    def _load_file(self, name: str) -> list[str] | None:
        if name in self._file_cache:
            return self._file_cache[name]
        lines = None
        base = os.path.realpath(self.wildcard_dir)
        path = os.path.realpath(os.path.join(base, name.strip() + ".txt"))
        if os.path.commonpath([base, path]) == base and os.path.isfile(path):
            try:
                with open(path, "r", encoding="utf-8-sig") as f:
                    lines = [
                        ln.strip() for ln in f
                        if ln.strip() and not ln.lstrip().startswith("#")
                    ]
            except OSError as e:
                log.warning("[slarti-prompt] cannot read wildcard file %s: %s", path, e)
        self._file_cache[name] = lines
        return lines

    def _resolve_file(self, match: re.Match, depth: int) -> str:
        name = match.group(1)
        lines = self._load_file(name)
        if not lines:
            self.missing.add(name)
            return match.group(0)
        return self._resolve(self.rng.choice(lines), depth + 1)


_MULTI_SPACE = re.compile(r"[ \t]{2,}")
_SPACE_BEFORE_COMMA = re.compile(r"[ \t]+,")
_REPEATED_COMMA = re.compile(r",(?:[ \t]*,)+")
_LEADING_COMMA = re.compile(r"^[ \t]*,[ \t]*")
_COMMA_BEFORE_EMPTY = re.compile(r"[ \t]*,[ \t]*" + EMPTY)
_COMMA_AFTER_LEADING_EMPTY = re.compile(r"^[ \t]*" + EMPTY + r"[ \t]*,[ \t]*")


def tidy(text: str) -> str:
    """Clean up gaps left behind by empty options (stray commas, double spaces)."""
    lines = []
    for line in text.split("\n"):
        if EMPTY in line:
            # "a, <empty>, b" -> "a, b"   "a, <empty>" -> "a"   "<empty>, b" -> "b"
            line = _COMMA_BEFORE_EMPTY.sub(EMPTY, line)
            line = _COMMA_AFTER_LEADING_EMPTY.sub("", line)
            line = line.replace(EMPTY, "")
        line = _REPEATED_COMMA.sub(",", line)
        line = _SPACE_BEFORE_COMMA.sub(",", line)
        line = _MULTI_SPACE.sub(" ", line)
        line = _LEADING_COMMA.sub("", line)
        lines.append(line.rstrip())
    return "\n".join(lines)


def resolve_text(text: str, seed: int, salt: str, wildcard_dir: str | None) -> tuple[str, set[str]]:
    """Resolve wildcards in text. The salt keeps fields independent of each other."""
    rng = random.Random(f"{seed}:{salt}")
    resolver = WildcardResolver(rng, wildcard_dir)
    return tidy(resolver.process(text)), resolver.missing
