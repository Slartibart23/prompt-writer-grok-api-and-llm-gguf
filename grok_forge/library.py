"""Your library of persons and style blocks for Prompt Writer · Grok API.

Stored in ComfyUI/user/grok_prompt_forge/library.json - never in the node
pack, so personal characters stay on your machine and survive updates.

    person: label -> {"name", "gender", "trigger", "description", "voice"}
    style:  label -> {"text"}

The label is what the selection boxes show ("Peter with glasses"). A person's
"name" is what the prompt writes ("P3ter"); several entries may share it. An
entry without a name (from before 1.4.0) uses its label as the name. gender is
"m", "f" or "" (unknown)."""

import base64
import hashlib
import json
import os
import threading

from .api import user_dir

NONE = "(none)"
KINDS = {
    "person": {"key": "persons", "fields": ("name", "gender", "trigger", "description", "voice")},
    "style": {"key": "styles", "fields": ("text",)},
}
MAX_NAME = 80

_lock = threading.Lock()


def _path():
    return os.path.join(user_dir(), "library.json")


def load():
    with _lock:
        return _read()


def _read():
    try:
        with open(_path(), "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        data = {}
    except Exception as e:
        print(f"[Prompt Writer] library.json unreadable, ignoring it: {e}")
        data = {}
    if not isinstance(data, dict):
        data = {}
    out = {}
    for kind, spec in KINDS.items():
        entries = data.get(spec["key"])
        out[spec["key"]] = {n: _clean(kind, v) for n, v in entries.items()
                            if isinstance(v, dict)} if isinstance(entries, dict) else {}
    return out


def _write(data):
    path = _path()
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"version": 1, **data}, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def _clean(kind, values):
    out = {f: str(values.get(f) or "").strip() for f in KINDS[kind]["fields"]}
    if "gender" in out:
        out["gender"] = {"m": "m", "male": "m", "f": "f", "female": "f"}.get(out["gender"].lower(), "")
    return out


def prompt_name(label, entry):
    """The name a person entry writes into the prompt."""
    return entry.get("name") or label


def _check_name(name):
    name = (name or "").strip()
    if not name:
        raise ValueError("Name is empty.")
    if name == NONE:
        raise ValueError(f'"{NONE}" is reserved.')
    if len(name) > MAX_NAME:
        raise ValueError(f"Name is longer than {MAX_NAME} characters.")
    return name


def names(kind):
    return [NONE] + sorted(load()[KINDS[kind]["key"]], key=str.lower)


def get(kind, name):
    if not name or name == NONE:
        return None
    return load()[KINDS[kind]["key"]].get(name)


def save(kind, name, values, old_name=None):
    """Create or update an entry; old_name renames it."""
    name = _check_name(name)
    key = KINDS[kind]["key"]
    with _lock:
        data = _read()
        if old_name and old_name != name:
            data[key].pop(old_name, None)
            if kind == "person":
                _move_image(old_name, name)
        data[key][name] = _clean(kind, values)
        _write(data)
    return name


def delete(kind, name):
    key = KINDS[kind]["key"]
    with _lock:
        data = _read()
        if name not in data[key]:
            return False
        del data[key][name]
        _write(data)
        if kind == "person":
            _remove_image(name)
    return True


# ------------------------------------------------------------ person photos
# One small JPEG per person label in ComfyUI/user/grok_prompt_forge/person_images/.
# The file name is a hash of the label, so no label ever needs escaping. The photos
# stay on your machine: they are not part of the library export or of the node pack.
MAX_IMAGE_BYTES = 2 * 1024 * 1024


def _image_path(label):
    digest = hashlib.sha1(label.encode("utf-8")).hexdigest()[:20]
    return os.path.join(user_dir(), "person_images", digest + ".jpg")


def image_file(label):
    """Path of the photo of a person label, or None."""
    path = _image_path(label)
    return path if label and os.path.isfile(path) else None


def image_labels(labels):
    return [n for n in labels if image_file(n)]


def save_image(label, data_url):
    """Store a photo sent as a data URL (the page has already scaled it to a JPEG)."""
    label = _check_name(label)
    head, _, payload = str(data_url or "").partition(",")
    if not head.startswith("data:image/jpeg") or not payload:
        raise ValueError("The photo must be a JPEG.")
    raw = base64.b64decode(payload, validate=True)
    if len(raw) > MAX_IMAGE_BYTES:
        raise ValueError("The photo is larger than 2 MB.")
    if not raw.startswith(b"\xff\xd8"):
        raise ValueError("The photo is not a JPEG.")
    path = _image_path(label)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(raw)
    os.replace(tmp, path)


def _remove_image(label):
    path = image_file(label)
    if path:
        os.remove(path)
        return True
    return False


def delete_image(label):
    return _remove_image(label)


def _move_image(old, new):
    src = image_file(old)
    if src:
        os.replace(src, _image_path(new))


def import_entries(payload, overwrite=False):
    """Merge an exported library. Existing names are kept unless overwrite.
    Returns (added, replaced, skipped)."""
    if not isinstance(payload, dict):
        raise ValueError("Not a Prompt Writer library file.")
    added = replaced = skipped = 0
    with _lock:
        data = _read()
        for kind, spec in KINDS.items():
            entries = payload.get(spec["key"])
            if not isinstance(entries, dict):
                continue
            for name, values in entries.items():
                if not isinstance(values, dict):
                    continue
                try:
                    name = _check_name(name)
                except ValueError:
                    skipped += 1
                    continue
                if name in data[spec["key"]]:
                    if not overwrite:
                        skipped += 1
                        continue
                    replaced += 1
                else:
                    added += 1
                data[spec["key"]][name] = _clean(kind, values)
        _write(data)
    return added, replaced, skipped
