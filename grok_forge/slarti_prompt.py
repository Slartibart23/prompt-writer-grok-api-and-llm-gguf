"""slarti-prompt v1.0.0 (https://github.com/Slartibart23/slarti-prompt), bundled in
Prompt Writer – Grok API & LLM GGUF with its own node ID and name, so it runs side by side with the
original pack. Wildcard files are shared: ComfyUI/user/slarti-prompt/wildcards/."""

from __future__ import annotations

import logging
import os

import folder_paths
from comfy_api.latest import io

from .slarti_wildcards import resolve_text

log = logging.getLogger("slarti-prompt")

MAX_INSERTS = 10
SEPARATOR = "\n\n"

# (combo id, field prefix, default count, tooltip position)
INSERT_AREAS = (
    ("inserts_before", "before", "0", "before part_1"),
    ("inserts_middle", "middle", "1", "between part_1 and part_2"),
    ("inserts_after", "after", "0", "after part_2"),
)

EXAMPLE_FILE = "haircolor.txt"
EXAMPLE_CONTENT = """# slarti-prompt example wildcard file.
# Use it in a prompt as __haircolor__ - one random line is picked.
# Empty lines and lines starting with # are ignored.
brown hair
blonde hair
red hair
black hair
{short|long} silver hair
"""


def wildcard_dir() -> str:
    return os.path.join(folder_paths.get_user_directory(), "slarti-prompt", "wildcards")


def ensure_wildcard_dir() -> None:
    path = wildcard_dir()
    if os.path.isdir(path):
        return
    try:
        os.makedirs(path, exist_ok=True)
        with open(os.path.join(path, EXAMPLE_FILE), "w", encoding="utf-8") as f:
            f.write(EXAMPLE_CONTENT)
        log.info("[slarti-prompt] created wildcard folder %s", path)
    except OSError as e:
        log.warning("[slarti-prompt] could not create wildcard folder %s: %s", path, e)


def _wildcard_dir_signature() -> tuple:
    """Changes whenever a wildcard file is added, removed or edited."""
    path = wildcard_dir()
    sig = []
    for root, _dirs, files in os.walk(path):
        for name in files:
            if name.lower().endswith(".txt"):
                full = os.path.join(root, name)
                try:
                    st = os.stat(full)
                    sig.append((full, st.st_mtime_ns, st.st_size))
                except OSError:
                    pass
    return tuple(sorted(sig))


def _text_input(name: str, tooltip: str) -> io.String.Input:
    return io.String.Input(name, multiline=True, default="", dynamic_prompts=False, tooltip=tooltip)


def _insert_area(combo_id: str, prefix: str, default: str, where: str) -> io.DynamicCombo.Input:
    def fields(count: int) -> list[io.Input]:
        return [_text_input(f"{prefix}_{i}", f"Insert {i}, placed {where}.") for i in range(1, count + 1)]

    return io.DynamicCombo.Input(
        combo_id,
        options=[io.DynamicCombo.Option(str(n), fields(n)) for n in range(0, MAX_INSERTS + 1)],
        tooltip=f"Number of insert fields {where}.",
        extra_dict={"default": default},
    )


def _wildcards_enabled(wildcards) -> bool:
    return wildcards in (True, "on", "true", "True")


def _area_texts(area: dict | None, combo_id: str, prefix: str) -> list[tuple[str, str]]:
    area = area or {}
    try:
        count = int(area.get(combo_id, 0))
    except (TypeError, ValueError):
        count = 0
    return [(f"{prefix}_{i}", area.get(f"{prefix}_{i}", "")) for i in range(1, count + 1)]


class SlartiPrompt(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        before, middle, after = (_insert_area(*a) for a in INSERT_AREAS)
        return io.Schema(
            node_id="PromptWriterSlartiPrompt",
            display_name="Prompt Writer · slarti-prompt",
            category="Prompt Writer",
            description=(
                "Builds a prompt from part_1 and part_2 plus up to 10 inserts before, between and after them. "
                "Parts are joined with a blank line, empty parts are skipped. "
                "Supports {a|b|c} choices and __name__ wildcard files."
            ),
            search_aliases=["prompt", "positive", "wildcard", "insert", "slarti"],
            inputs=[
                before,
                _text_input("part_1", "First part of the prompt."),
                middle,
                _text_input("part_2", "Second part of the prompt."),
                after,
                io.Boolean.Input(
                    "wildcards", default=True, label_on="on", label_off="off",
                    tooltip="Resolve {a|b|c} choices and __name__ wildcard files. "
                            "When off, text passes through unchanged, the seed is hidden and frozen.",
                ),
                io.Int.Input(
                    "seed", default=0, min=0, max=0xFFFFFFFFFFFFFFFF, control_after_generate=True,
                    tooltip="Seed for wildcard choices. Same seed and text give the same result. "
                            "Only used when wildcards is on.",
                ),
            ],
            outputs=[io.String.Output("positive", display_name="positive")],
        )

    @classmethod
    def fingerprint_inputs(cls, wildcards=None, **kwargs):
        # Re-run when wildcard files change on disk.
        return _wildcard_dir_signature() if _wildcards_enabled(wildcards) else ""

    @classmethod
    def execute(cls, part_1: str, part_2: str, wildcards: bool = True, seed: int = 0,
                inserts_before: dict | None = None, inserts_middle: dict | None = None,
                inserts_after: dict | None = None) -> io.NodeOutput:
        fields = _area_texts(inserts_before, "inserts_before", "before")
        fields.append(("part_1", part_1))
        fields += _area_texts(inserts_middle, "inserts_middle", "middle")
        fields.append(("part_2", part_2))
        fields += _area_texts(inserts_after, "inserts_after", "after")

        enabled = _wildcards_enabled(wildcards)
        seed = int(seed or 0) if enabled else 0
        wc_dir = wildcard_dir()
        parts = []
        missing: set[str] = set()
        for name, text in fields:
            text = "" if text is None else str(text)
            if enabled and text:
                text, miss = resolve_text(text, seed, name, wc_dir)
                missing |= miss
            text = text.strip()
            if text:
                parts.append(text)

        if missing:
            log.warning(
                "[slarti-prompt] wildcard file(s) not found in %s: %s",
                wc_dir, ", ".join(sorted(missing)),
            )
        return io.NodeOutput(SEPARATOR.join(parts))
