"""
Offline tests (no API key, no network, no ComfyUI). Run from the pack folder with
ComfyUI's Python, which has numpy and Pillow:

    python -m unittest discover -s tests -v
"""

import codecs
import importlib.util
import json
import re
import os
import shutil
import sys
import tempfile
import types
import unittest
from unittest import mock

import numpy as np

PACK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = tempfile.mkdtemp(prefix="grok_forge_test_")


def _install_stubs():
    fp = types.ModuleType("folder_paths")
    fp.base_path = TMP
    os.makedirs(os.path.join(TMP, "user"), exist_ok=True)
    fp.get_user_directory = lambda: os.path.join(TMP, "user")
    fp.models_dir = os.path.join(TMP, "models")
    sys.modules["folder_paths"] = fp

    # slarti-prompt is a V3 node; only the parts its module and execute() touch
    latest = types.ModuleType("comfy_api.latest")
    latest.io = types.SimpleNamespace(ComfyNode=object, NodeOutput=lambda *values: values)
    sys.modules["comfy_api"] = types.ModuleType("comfy_api")
    sys.modules["comfy_api.latest"] = latest


def _load_pack():
    os.environ.pop("XAI_API_KEY", None)
    spec = importlib.util.spec_from_file_location(
        "grokpack", os.path.join(PACK, "__init__.py"), submodule_search_locations=[PACK])
    pack = importlib.util.module_from_spec(spec)
    sys.modules["grokpack"] = pack
    with mock.patch("requests.get", side_effect=RuntimeError("no network in tests")):
        spec.loader.exec_module(pack)
    return pack


_install_stubs()
PACK_MODULE = _load_pack()
from grokpack.grok_forge import api, archive, builtin_presets, forge_node, library, models, presets  # noqa: E402
from grokpack.grok_forge import local_models, local_node, person_templates, persons_node  # noqa: E402
from grokpack.grok_forge import slarti_prompt, system_prompt_node, system_prompts, variation  # noqa: E402


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


class FakeResponse:
    def __init__(self, status, body):
        self.status_code = status
        self._body = body
        self.text = json.dumps(body)

    def json(self):
        return self._body


def ok(content, finish="stop"):
    return FakeResponse(200, {
        "choices": [{"message": {"content": content}, "finish_reason": finish}],
        "usage": {"total_tokens": 42, "completion_tokens_details": {"reasoning_tokens": 30}},
    })


class BuiltinPresetTests(unittest.TestCase):
    def test_every_preset_is_complete(self):
        for name, p in builtin_presets.BUILTIN.items():
            with self.subTest(name=name):
                for field in presets.FIELDS:
                    self.assertIn(field, p)
                self.assertEqual(presets.clean(p), {k: p[k] for k in presets.FIELDS})
                self.assertGreaterEqual(p["max_tokens"], 2048, "reasoning needs room")

    def test_every_target_preset_recommends_a_length(self):
        for name, p in builtin_presets.BUILTIN.items():
            if name.startswith(("Generation ▸", "Caption ▸ ")) and "LoRA" not in name and "Describe" not in name:
                self.assertRegex(p["words"], r"\d", name)

    def test_every_preset_has_german_texts(self):
        for name, p in builtin_presets.BUILTIN.items():
            self.assertTrue(p["description_de"], name)
            self.assertEqual(bool(p["words"]), bool(p["words_de"]), name)

    def test_default_preset_exists(self):
        self.assertIn(builtin_presets.DEFAULT_PRESET, builtin_presets.BUILTIN)

    def test_all_requested_targets_present(self):
        names = " ".join(builtin_presets.BUILTIN)
        for target in ("Krea 2", "Qwen-Image 2.1", "Qwen-Image-Edit 2.1", "Z-Image", "FLUX",
                       "Illustrious", "Pony", "SDXL", "Wan 2.2", "Wan 2.7", "Wan 3.0",
                       "MiniMax H3 FL2VA", "MiniMax H3 REF2VA", "Seedream 5.5", "Seedream 5.0",
                       "Seedream 4.5 / 4.0", "Seedream Edit", "Seedance 2.5", "Seedance 2.0",
                       "Seedance 1.5 / 1.0 Pro", "Seedance Reference", "GPT Image", "Nano Banana",
                       "Grok Imagine Image", "Flux 3", "Kling 3.0", "Veo 3.1",
                       "Grok Imagine Video"):
            self.assertIn(f"Generation ▸ {target} · SFW", names)
            self.assertIn(f"Caption ▸ {target} · SFW", names)
        for tool in ("Caption ▸ LoRA training caption", "Caption ▸ Describe image",
                     "Recast ▸ Swap persons"):
            self.assertIn(f"{tool} · SFW", names)
            self.assertIn(f"{tool} · NSFW", names)

    def test_every_preset_has_a_filter_group(self):
        groups = {p["group"] for p in builtin_presets.BUILTIN.values()}
        self.assertEqual(groups, {"image", "edit", "video", "tools"})
        self.assertEqual(builtin_presets.BUILTIN["Generation ▸ Seedream Edit · SFW"]["group"], "edit")
        self.assertEqual(builtin_presets.BUILTIN["Caption ▸ Kling 3.0 · SFW"]["group"], "video")
        self.assertEqual(builtin_presets.BUILTIN["Caption ▸ Describe image · NSFW"]["group"], "tools")
        # the group reaches the browser, also for a saved override of a built-in preset
        user = presets.all_presets()
        self.assertTrue(all(p["group"] for p in user if p["builtin"]))

    def test_prose_targets_ask_for_sentences_with_periods(self):
        for t in builtin_presets.TARGETS:
            prose = t.get("kind", "image") in ("image", "video", "h3")
            for task in ("Generation", "Caption"):
                for name, _ in builtin_presets.target_presets(t, task):
                    system = builtin_presets.BUILTIN[name]["system_prompt"]
                    self.assertEqual("## Sentences" in system, prose, name)
            if prose and t.get("kind") != "h3":
                # the example must follow the rule it is shown with
                example = builtin_presets.EXAMPLES[t["label"]]
                self.assertRegex(example.rstrip(), r'[.!?]"?\)?$', t["label"])
        for key, example in builtin_presets.CONTENT_EXAMPLES.items():
            self.assertRegex(example.rstrip(), r'[.!?]"?\)?$', key)
        self.assertIn("120-250 words", builtin_presets.BUILTIN["Generation ▸ Krea 2 · SFW"]["system_prompt"])

    def test_examples_use_natural_daylight(self):
        # the default light is clear daylight: no example may teach dramatic light
        text = json.dumps([builtin_presets.EXAMPLES,
                           list(builtin_presets.CONTENT_EXAMPLES.values())]).lower()
        for word in ("neon", "lantern", "sunset", "dusk", "golden hour", "candle", "lamplight"):
            self.assertNotIn(word, text)

    def test_api_models_without_negative_prompt(self):
        for target in ("Seedream 5.5", "Seedream 5.0", "Seedance 2.5", "GPT Image", "Nano Banana",
                       "Flux 3", "Grok Imagine Video"):
            self.assertEqual(builtin_presets.BUILTIN[f"Generation ▸ {target} · SFW"]["negative_prompt"], "")

    def test_seedream_5_5_follows_the_byteplus_tutorial(self):
        self.assertEqual(len(builtin_presets.BUILTIN), 116)
        system = builtin_presets.BUILTIN["Generation ▸ Seedream 5.5 · NSFW"]["system_prompt"]
        for phrase in ("up to 10 reference images", "Set a transparent background.", "Image 1"):
            self.assertIn(phrase, system)
        self.assertEqual(builtin_presets.BUILTIN["Generation ▸ Seedream 5.5 · SFW"]["group"], "image")
        edit = builtin_presets.BUILTIN["Generation ▸ Seedream Edit · SFW"]["system_prompt"]
        self.assertIn("Seedream 5.5 (multi-turn editing)", edit)
        self.assertIn("Preserve the identity", edit)

    def test_everything_neutral(self):
        # names that must never ship, rot13-encoded so they don't ship here either
        text = json.dumps(builtin_presets.BUILTIN).lower()
        for encoded in ("z3y4avr", "zrynavr"):
            self.assertNotIn(codecs.decode(encoded, "rot13"), text)

    def test_output_always_english(self):
        for name, p in builtin_presets.BUILTIN.items():
            if p["system_prompt"]:
                self.assertIn("English", p["system_prompt"], name)


class StripWrappingTests(unittest.TestCase):
    def test_fences_quotes_and_lone_full_stop(self):
        self.assertEqual(api.strip_wrapping("```\nhello\n```"), "hello")
        self.assertEqual(api.strip_wrapping('"hello"'), "hello")
        self.assertEqual(api.strip_wrapping("1girl, solo, garden\n."), "1girl, solo, garden")
        self.assertEqual(api.strip_wrapping("A cat.\n\nA dog."), "A cat.\n\nA dog.")

    def test_only_the_final_prompt_is_kept(self):
        wrapped = ("**Prompt:**\n```\nA cat sits on a wall.\n```\n\n**Venice settings:**\n"
                   "- Model: wan-3-0\n\n**Variant tip:** use 9:16.")
        self.assertEqual(api.strip_wrapping(wrapped), "A cat sits on a wall.")
        self.assertEqual(api.strip_wrapping("Prompt: A dog runs."), "A dog runs.")
        self.assertEqual(api.strip_wrapping("**Final video prompt (English):** A dog runs."),
                         "A dog runs.")
        # a field label of a real format and the word "prompt" inside the text stay
        h3 = "integrated_multimodal_description: [Shot 1] A prompt card lies on the desk."
        self.assertEqual(api.strip_wrapping(h3), h3)


class PresetStoreTests(unittest.TestCase):
    def setUp(self):
        path = os.path.join(api.user_dir(), "presets.json")
        if os.path.exists(path):
            os.remove(path)

    def test_save_list_delete_user_preset(self):
        presets.save("My Flux", {"system_prompt": "X", "temperature": 5, "max_tokens": "3000",
                                 "bogus": 1})
        p = presets.get("My Flux")
        self.assertEqual(p["system_prompt"], "X")
        self.assertEqual(p["temperature"], 2.0)  # clamped
        self.assertEqual(p["max_tokens"], 3000)
        self.assertNotIn("bogus", p)
        self.assertFalse(p["builtin"])
        self.assertEqual(presets.names()[-1], "My Flux")
        self.assertTrue(presets.delete("My Flux"))
        self.assertIsNone(presets.get("My Flux"))
        self.assertFalse(presets.delete("My Flux"))

    def test_override_and_restore_builtin(self):
        name = builtin_presets.DEFAULT_PRESET
        original = builtin_presets.BUILTIN[name]["system_prompt"]
        presets.save(name, {"system_prompt": "mine"})
        p = presets.get(name)
        self.assertTrue(p["builtin"] and p["overridden"])
        self.assertEqual(p["system_prompt"], "mine")
        self.assertEqual(p["temperature"], builtin_presets.BUILTIN[name]["temperature"])
        self.assertEqual(presets.names().count(name), 1)
        presets.delete(name)
        self.assertEqual(presets.get(name)["system_prompt"], original)

    def test_split_presets_keep_old_names_as_sfw(self):
        self.assertEqual(presets.current_name("Generation ▸ Wan 3.0"), "Generation ▸ Wan 3.0 · SFW")
        self.assertEqual(presets.current_name("Caption ▸ Wan 3.0"), "Caption ▸ Wan 3.0 · SFW")
        self.assertEqual(presets.current_name("Idea ▸ Wan 3.0"), "Generation ▸ Wan 3.0 · SFW")
        with open(os.path.join(api.user_dir(), "presets.json"), "w", encoding="utf-8") as f:
            json.dump({"version": 1, "presets": {"Generation ▸ Wan 3.0": {"temperature": 0.3}}}, f)
        self.assertEqual(presets.get("Generation ▸ Wan 3.0 · SFW")["temperature"], 0.3)
        self.assertIsNone(presets.get("Generation ▸ Wan 3.0"))
        # the browser renames old workflows with this list
        self.assertEqual(presets.get("Generation ▸ Wan 3.0 · SFW")["renamed_from"],
                         ["Generation ▸ Wan 3.0"])

    def test_values_saved_under_the_old_idea_name_carry_over(self):
        with open(os.path.join(api.user_dir(), "presets.json"), "w", encoding="utf-8") as f:
            json.dump({"version": 1, "presets": {
                "Idea ▸ FLUX": {"system_prompt": "old flux"},
                "Idea ▸ Krea 2": {"system_prompt": "old krea"},
                "Generation ▸ Krea 2": {"system_prompt": "new krea"},
                "Idea ▸ my own": {"system_prompt": "mine"}}}, f)
        # "Idea ▸ FLUX" and "Generation ▸ FLUX" both became "Generation ▸ FLUX · SFW" (1.7.0)
        self.assertEqual(presets.get("Generation ▸ FLUX · SFW")["system_prompt"], "old flux")
        self.assertTrue(presets.get("Generation ▸ FLUX · SFW")["overridden"])
        self.assertEqual(presets.get("Generation ▸ Krea 2 · SFW")["system_prompt"], "new krea")
        self.assertIsNone(presets.get("Idea ▸ FLUX"))
        self.assertEqual(presets.get("Idea ▸ my own")["system_prompt"], "mine")  # own name kept
        self.assertTrue(presets.delete("Generation ▸ FLUX · SFW"))  # also removes the old entry
        self.assertFalse(presets.get("Generation ▸ FLUX · SFW")["overridden"])

    def test_empty_name_rejected(self):
        with self.assertRaises(ValueError):
            presets.save("  ", {})

    def test_broken_file_is_ignored(self):
        with open(os.path.join(api.user_dir(), "presets.json"), "w") as f:
            f.write("{nope")
        self.assertEqual(len(presets.names()), len(builtin_presets.BUILTIN))


class ForgeNodeTests(unittest.TestCase):
    def setUp(self):
        self.node = forge_node.GrokPromptForge()
        self.base = dict(preset=builtin_presets.DEFAULT_PRESET, text="eine Katze im Regen",
                         system_prompt="SYS {trigger}", negative_prompt="NEG",
                         model=api.DEFAULT_MODEL, temperature=0.9, top_p=0.95,
                         max_tokens=4096, api_key="test-key")

    def run_node(self, response=None, **kw):
        args = dict(self.base, **kw)
        with mock.patch("requests.post", return_value=response or ok("a cat in the rain")) as post:
            out = self.node.forge(**args)
        return out, post

    def test_basic_request(self):
        out, post = self.run_node()
        self.assertEqual(out, ("a cat in the rain", "NEG"))
        payload = post.call_args.kwargs["json"]
        self.assertEqual(payload["model"], "grok-4.20-0309-reasoning")
        self.assertEqual(payload["top_p"], 0.95)
        self.assertNotIn("presence_penalty", payload)
        system = payload["messages"][0]["content"]
        self.assertTrue(system.startswith("SYS (none)\n\n## The user's input is binding"))
        self.assertNotIn("## Length", system)
        self.assertEqual(payload["messages"][1]["content"], "eine Katze im Regen")

    def test_custom_system_prompt_wins_and_trigger(self):
        _, post = self.run_node(custom_system_prompt="CUSTOM {trigger}", trigger_word="ohwx")
        system = post.call_args.kwargs["json"]["messages"][0]["content"]
        self.assertTrue(system.startswith("CUSTOM ohwx\n\n"))
        self.assertIn(forge_node.BINDING_RULE, system)

    def test_empty_system_prompt_still_gets_rules(self):
        _, post = self.run_node(system_prompt="", min_words=10, max_words=20)
        system = post.call_args.kwargs["json"]["messages"][0]["content"]
        self.assertTrue(system.startswith("## The user's input is binding"))
        self.assertIn("between 10 and 20 words", system)

    def test_length_rule_variants(self):
        rule = forge_node.length_rule
        self.assertEqual(rule(0, 0), "")
        self.assertIn("between 30 and 80 words", rule(80, 30))  # swapped
        self.assertIn("at least 50 words", rule(50, 0))
        self.assertIn("at most 120 words", rule(0, 120))
        self.assertIn("overrides any length given above", rule(1, 2))

    def test_empty_custom_prompt_is_ignored(self):
        _, post = self.run_node(custom_system_prompt="   ")
        self.assertTrue(post.call_args.kwargs["json"]["messages"][0]["content"].startswith("SYS"))

    def test_top_p_one_not_sent(self):
        _, post = self.run_node(top_p=1.0)
        self.assertNotIn("top_p", post.call_args.kwargs["json"])

    def test_images_keep_slot_numbers(self):
        img = np.zeros((2, 8, 8, 3), dtype=np.float32)
        _, post = self.run_node(image_1=img, image_3=img, image_4=img)
        content = post.call_args.kwargs["json"]["messages"][1]["content"]
        texts = [c["text"] for c in content if c["type"] == "text"]
        self.assertEqual(texts[0], "Attached images: Image 1, Image 3, Image 4.")
        self.assertIn("Image 4:", texts)
        self.assertEqual(sum(c["type"] == "image_url" for c in content), 3)
        self.assertTrue(texts[-1].endswith("eine Katze im Regen"))

    def test_image_without_text(self):
        img = np.zeros((1, 8, 8, 3), dtype=np.float32)
        out, post = self.run_node(text="", image_1=img)
        self.assertEqual(out[0], "a cat in the rain")
        content = post.call_args.kwargs["json"]["messages"][1]["content"]
        self.assertIn("no text", content[-1]["text"])

    def test_nothing_to_do(self):
        out, post = self.run_node(text="  ")
        self.assertEqual(out, ("", "NEG"))
        post.assert_not_called()

    def test_fallback_on_error(self):
        out, _ = self.run_node(response=FakeResponse(403, {"error": "no"}))
        self.assertEqual(out, ("eine Katze im Regen", "NEG"))
        with self.assertRaises(RuntimeError):
            self.run_node(response=FakeResponse(403, {"error": "no"}), fallback_to_input=False)

    def test_reasoning_used_up_max_tokens(self):
        with self.assertRaisesRegex(RuntimeError, "Raise max_tokens"):
            self.run_node(response=ok("", finish="length"), fallback_to_input=False)

    def test_rejected_param_is_stripped_and_resent(self):
        rejected = FakeResponse(400, {"error": "Model x does not support parameter topP."})
        with mock.patch("requests.post", side_effect=[rejected, ok("fine")]) as post:
            out = self.node.forge(**self.base)
        self.assertEqual(out[0], "fine")
        self.assertNotIn("top_p", post.call_args.kwargs["json"])

    def test_input_types_and_validation(self):
        spec = forge_node.GrokPromptForge.INPUT_TYPES()
        self.assertEqual(spec["required"]["preset"][0], presets.names())
        self.assertEqual(spec["required"]["model"][1]["default"], "grok-4.20-0309-reasoning")
        self.assertEqual(spec["required"]["model"][0][0], "grok-4.20-0309-reasoning")
        for n in (1, 2, 3, 4):
            self.assertEqual(spec["optional"][f"image_{n}"][0], "IMAGE")
        for f in ("min_words", "max_words"):
            self.assertEqual(spec["optional"][f][1]["default"], 0)
        # widget order of 3.0.x must stay a prefix, or saved workflows shift
        v300 = ["preset", "text", "system_prompt", "negative_prompt", "model", "temperature",
                "top_p", "max_tokens", "seed", "custom_system_prompt", "image_1", "image_2",
                "image_3", "trigger_word", "max_side", "api_key", "api_key_file", "base_url",
                "fallback_to_input", "timeout_seconds"]
        order = list(spec["required"]) + list(spec["optional"])
        self.assertEqual(order[:len(v300)], v300)
        v310 = v300 + ["min_words", "max_words"]
        self.assertEqual(order[:len(v310)], v310)
        # person_5 / person_6 follow person_4 since 1.8.0 (the JS reads older workflows
        # in the old order, with both right after "safe")
        self.assertEqual(order[len(v310):], ["person_1", "person_2", "person_3", "person_4",
                                             "person_5", "person_6",
                                             "image_n_is_person_n", "style_1", "style_2",
                                             "archive", "image_4", "persons", "system",
                                             "light", "safe", "variation"])
        self.assertTrue(forge_node.GrokPromptForge.VALIDATE_INPUTS(
            "unknown", "unknown", person_1="Nobody", person_6="Gone too", style_2="Gone"))
        # persons 5 and 6 have no image input of their own
        self.assertIn("no image of its own", spec["optional"]["person_5"][1]["tooltip"])
        self.assertNotIn("no image of its own", spec["optional"]["person_4"][1]["tooltip"])
        self.assertIn("Locked while a System Prompt Library",
                      spec["required"]["system_prompt"][1]["tooltip"])


def _reset_user_files():
    for name in ("library.json", "archive.jsonl", "system_prompts.json"):
        path = os.path.join(api.user_dir(), name)
        if os.path.exists(path):
            os.remove(path)


class RulesAndSystemPromptTests(unittest.TestCase):
    def setUp(self):
        _reset_user_files()
        self.node = forge_node.GrokPromptForge()
        self.base = dict(preset=builtin_presets.DEFAULT_PRESET, text="zwei Menschen im Bett",
                         system_prompt="PRESET SYSTEM", negative_prompt="", model=api.DEFAULT_MODEL,
                         temperature=0.8, top_p=0.95, max_tokens=8192, api_key="k")

    def system_of(self, **kw):
        with mock.patch("requests.post", return_value=ok("result")) as post:
            self.node.forge(**dict(self.base, **kw))
        return post.call_args.kwargs["json"]["messages"][0]["content"]

    def test_light_defaults_to_free_and_can_force_a_light_or_mood(self):
        self.assertNotIn("## Light", self.system_of())  # old workflows too
        self.assertNotIn("## Medium", self.system_of())
        self.assertIn("clear, white, natural daylight", self.system_of(light="daylight"))
        night = self.system_of(light="night")
        self.assertIn("deep night", night)
        self.assertIn("one single, faint light source", night)
        for mood, phrase in (("redlight", "sensual and erotic"), ("rundown", "worn down and neglected"),
                             ("threatening", "tense and menacing")):
            system = self.system_of(light=mood)
            self.assertIn(phrase, system)
            self.assertIn("- Indoors:", system)
            self.assertIn("- Outdoors:", system)
        # the photographic default only applies with forced daylight and without a style block
        self.assertIn("## Medium", self.system_of(light="daylight"))
        library.save("style", "Sketch", {"text": "Rough graphite pencil sketch."})
        with_style = self.system_of(style_1="Sketch", light="daylight")
        self.assertNotIn("## Medium", with_style)
        self.assertNotIn("photorealistic photograph", with_style)
        self.assertIn("A style block is selected.", with_style)
        spec = forge_node.GrokPromptForge.INPUT_TYPES()["optional"]
        self.assertEqual(spec["light"][0], ["free", "daylight", "night", "redlight", "rundown",
                                            "threatening"])
        self.assertEqual(spec["light"][1]["default"], "free")
        self.assertFalse(spec["safe"][1]["default"])

    def test_explicit_by_default_safe_on_request(self):
        explicit = self.system_of()
        self.assertIn("## Adult content", explicit)
        self.assertIn("body fluids", explicit)
        self.assertIn("All persons in nude or sexual content are adults", explicit)
        self.assertNotIn("## Safe mode", explicit)
        safe = self.system_of(safe=True)
        self.assertIn("## Safe mode", safe)
        self.assertIn("only implied", safe)
        self.assertNotIn("## Adult content", safe)
        self.assertIn("All persons in intimate scenes are adults", safe)

    def test_content_variants_bring_their_own_rules(self):
        sfw = builtin_presets.BUILTIN["Generation ▸ Wan 3.0 · SFW"]
        nsfw = builtin_presets.BUILTIN["Generation ▸ Wan 3.0 · NSFW"]
        self.assertEqual((sfw["content"], nsfw["content"]), ("sfw", "nsfw"))
        self.assertIn("## Content: SFW", sfw["system_prompt"])
        self.assertIn("## Content: NSFW", nsfw["system_prompt"])
        self.assertIn("never only by its name", nsfw["system_prompt"])
        self.assertIn("the visible reaction of the bodies", nsfw["system_prompt"])
        # "adult" instead of an invented age; an age only as the input states it
        for variant in (sfw, nsfw):
            self.assertIn('"an adult woman"', variant["system_prompt"])
            self.assertIn("invent no ages", variant["system_prompt"])
        for example in builtin_presets.CONTENT_EXAMPLES.values():
            self.assertIn("An adult woman", example)
            self.assertNotRegex(example, r"\b(twenties|thirties|forties)\b")
        self.assertIn("Caption ▸ Wan 3.0 · NSFW", builtin_presets.BUILTIN)
        self.assertNotIn("Generation ▸ Wan 3.0", builtin_presets.BUILTIN)
        self.assertEqual(builtin_presets.BUILTIN["Custom system prompt"]["content"], "")
        # each variant shows its own example
        self.assertIn("salsa", sfw["system_prompt"])
        self.assertIn("missionary", nsfw["system_prompt"])
        self.assertNotIn("salsa", nsfw["system_prompt"])

        explicit = self.system_of(system_prompt=nsfw["system_prompt"])
        self.assertNotIn("## Adult content", explicit)
        self.assertNotIn("## Safe mode", explicit)
        safe = self.system_of(system_prompt=nsfw["system_prompt"], safe=True)
        self.assertIn("## Safe mode", safe)  # safe on still wins
        self.assertIn('overrides the "Content: NSFW" section', safe)
        for on in (False, True):
            dressed = self.system_of(system_prompt=sfw["system_prompt"], safe=on)
            self.assertNotIn("## Adult content", dressed)
            self.assertNotIn("## Safe mode", dressed)

    def test_every_family_has_its_own_sfw_and_nsfw_section(self):
        B = builtin_presets.BUILTIN
        section = lambda name: B[name]["system_prompt"].split("## Content: ", 1)[1].split("## Example")[0]
        # every preset except "Custom system prompt" is a content variant
        self.assertEqual({p["content"] for n, p in B.items() if n != "Custom system prompt"}, {"sfw", "nsfw"})
        # the strictly filtered API models are SFW only; Grok Imagine Video captions have both
        for label in builtin_presets.SFW_ONLY:
            self.assertNotIn(f"Generation ▸ {label} · NSFW", B)
            self.assertNotIn(f"Caption ▸ {label} · NSFW", B)
        self.assertNotIn("Generation ▸ Grok Imagine Video · NSFW", B)
        self.assertIn("Caption ▸ Grok Imagine Video · NSFW", B)
        # tag models: rating and explicit Danbooru tags, no tag that marks a minor
        pony = section("Generation ▸ Pony · NSFW")
        self.assertIn("rating_explicit", pony)
        self.assertIn("loli, shota, child", pony)
        self.assertIn("rating_safe", section("Generation ▸ Pony · SFW"))
        self.assertIn("nsfw, explicit", section("Caption ▸ Illustrious · NSFW"))
        # still images describe one moment, videos a sequence with sound (Wan 2.2 is silent)
        self.assertIn("one visible moment", section("Generation ▸ Krea 2 · NSFW"))
        self.assertIn("sequence of visible actions", section("Generation ▸ Seedance 2.5 · NSFW"))
        self.assertIn("- Sound:", section("Generation ▸ Wan 2.7 · NSFW"))
        self.assertNotIn("- Sound:", section("Generation ▸ Wan 2.2 · NSFW"))
        self.assertIn("descriptive fields of the format", section("Generation ▸ MiniMax H3 FL2VA · NSFW"))
        self.assertIn("Undressing", section("Generation ▸ Qwen-Image-Edit 2.1 · NSFW"))
        # tools
        self.assertIn("only for persons who are clearly adults",
                      section("Caption ▸ LoRA training caption · NSFW"))
        self.assertIn("Adapt the anatomy", section("Recast ▸ Swap persons · NSFW"))
        self.assertIn("safe for work", section("Caption ▸ Describe image · SFW"))
        for name, p in B.items():
            if p["content"] == "nsfw" and p["group"] != "tools" and "Pony" not in name \
                    and "Illustrious" not in name:
                self.assertIn('"an adult woman"', p["system_prompt"], name)
        # the examples invent no ages and show no children
        text = json.dumps(builtin_presets.EXAMPLES).lower()
        for word in ("about eight", "about ten", "granddaughter", "in his forties", "in her fifties",
                     "a young woman", "an elderly fisherman"):
            self.assertNotIn(word, text)

    def test_video_presets_speak_only_when_asked(self):
        B = builtin_presets.BUILTIN
        for name in ("Generation ▸ Wan 3.0 · SFW", "Generation ▸ Seedance 2.5 · NSFW",
                     "Caption ▸ Kling 3.0 · SFW", "Generation ▸ MiniMax H3 REF2VA · SFW"):
            system = B[name]["system_prompt"]
            self.assertIn("## Dialogue (binding)", system, name)
            self.assertIn("only when the input quotes them or asks for speech", system, name)
        self.assertNotIn("## Dialogue", B["Generation ▸ Krea 2 · NSFW"]["system_prompt"])
        self.assertIn("spoken lines or lyrics that the input quotes", builtin_presets.COMMON)
        self.assertNotIn("right there", json.dumps(list(builtin_presets.CONTENT_EXAMPLES.values())))

    def test_variation_follows_the_seed_and_the_content(self):
        nsfw = builtin_presets.BUILTIN["Generation ▸ Wan 3.0 · NSFW"]
        run = lambda **kw: self.system_of(**dict(dict(preset=builtin_presets.DEFAULT_PRESET,
                                                      variation=True, seed=7), **kw))
        first = run()
        self.assertIn("## Variation for this run", first)
        self.assertEqual(first, run())  # same seed, same variation
        variations = {run(seed=n).split("## Variation")[1] for n in range(1, 9)}
        self.assertGreater(len(variations), 4)  # new seeds, new scenes
        self.assertNotIn("## Variation", run(variation=False))
        self.assertNotIn("## Variation", self.system_of())  # old workflows: off
        # NSFW lists only with an NSFW preset and safe off; video gets a camera move
        explicit = run(preset="Generation ▸ Wan 3.0 · NSFW", system_prompt=nsfw["system_prompt"])
        pick = lambda text: text.split("Interaction of two or more persons: ")[1].split(".\n")[0]
        self.assertIn(pick(explicit) + ".", "\n".join(i + "." for i in variation.INTERACTIONS["nsfw"]))
        self.assertIn("- Camera movement:", explicit)
        tame = run(preset="Generation ▸ Wan 3.0 · NSFW", system_prompt=nsfw["system_prompt"], safe=True)
        self.assertIn(pick(tame) + ".", "\n".join(i + "." for i in variation.INTERACTIONS["sfw"]))
        # faithful presets get none
        for preset in ("Caption ▸ Krea 2 · SFW", "Generation ▸ Seedream Edit · NSFW",
                       "Recast ▸ Swap persons · NSFW", "Caption ▸ LoRA training caption"):
            self.assertNotIn("## Variation", run(preset=preset), preset)

    def test_bodies_rule_in_every_family(self):
        B = builtin_presets.BUILTIN
        for name, phrase in (("Generation ▸ Krea 2 · SFW", "anatomically correct, with well-formed hands"),
                             ("Generation ▸ Krea 2 · NSFW", "anatomically correct, with well-formed hands"),
                             ("Generation ▸ SDXL · NSFW", '"anatomically correct, well-formed hands"'),
                             ("Generation ▸ Wan 2.2 · NSFW", "keep natural proportions throughout the motion"),
                             ("Generation ▸ Qwen-Image-Edit 2.1 · SFW", "keep the body proportions and hands natural"),
                             ("Generation ▸ Pony · NSFW", "a placement tag for every hand and leg")):
            self.assertIn(phrase, B[name]["system_prompt"], name)
        self.assertIn("assign each limb to its person", B["Generation ▸ Seedance 2.5 · SFW"]["system_prompt"])
        self.assertNotIn("- Bodies:", B["Caption ▸ Describe image · NSFW"]["system_prompt"])

    def test_final_answer_rule_is_always_last(self):
        for kw in ({}, {"system_prompt": builtin_presets.BUILTIN["Generation ▸ Wan 3.0 · NSFW"][
                "system_prompt"]}, {"min_words": 50, "max_words": 90}):
            system = self.system_of(**kw)
            self.assertTrue(system.rstrip().endswith(forge_node.FINAL_RULE), kw)
        self.assertIn('label such as "Prompt:"', builtin_presets.COMMON)

    def test_system_input_appends_or_replaces(self):
        own = {"label": "Mine", "text": "ALWAYS MENTION THE CAT", "mode": "append"}
        system = self.system_of(system=own)
        self.assertTrue(system.startswith("PRESET SYSTEM\n\n## Additional instructions (binding)\n"
                                          "ALWAYS MENTION THE CAT"))
        system = self.system_of(system=dict(own, mode="replace"))
        self.assertTrue(system.startswith("ALWAYS MENTION THE CAT"))
        self.assertNotIn("PRESET SYSTEM", system)
        self.assertTrue(self.system_of(system=dict(own, text="  ")).startswith("PRESET SYSTEM"))
        self.system_of(system=own)
        self.assertEqual(archive.entries()[0]["system_prompt"], "Mine")
        self.assertEqual(archive.entries()[0]["light"], "free")

    def test_system_prompt_library_defaults_and_keeps_builtins(self):
        spec = system_prompt_node.PromptWriterSystemPrompt.INPUT_TYPES()["required"]
        # the 1.5.0 widget order stays, so saved workflows load unchanged
        self.assertEqual(list(spec), ["label", "text", "mode", "save"])
        self.assertEqual(spec["mode"][1]["default"], "replace")
        self.assertIn("append", spec["mode"][0])
        builtin = "Generation ▸ Krea 2 · SFW"
        with self.assertRaises(ValueError):
            system_prompts.save(builtin, "mine now")
        node = system_prompt_node.PromptWriterSystemPrompt()
        (out,) = node.build(label=builtin, text="edited", mode="replace", save=True)
        self.assertEqual(out["text"], "edited")  # used for the run, never saved
        self.assertEqual(system_prompts.load(), {})
        # the library's mark for own prompts is never part of a label
        system_prompts.save("★ My rules", "be brief")
        self.assertEqual(system_prompts.load(), {"My rules": "be brief"})
        self.assertTrue(system_prompts.delete("★ My rules"))

    def test_system_prompt_node_saves_only_when_asked(self):
        node = system_prompt_node.PromptWriterSystemPrompt()
        (out,) = node.build(label="Temp", text="just this run", mode="replace", save=False)
        self.assertEqual(out, {"label": "Temp", "text": "just this run", "mode": "replace"})
        self.assertIsNone(system_prompts.get("Temp"))
        node.build(label=" Kept ", text="keep me", mode="append", save=True)
        self.assertEqual(system_prompts.load(), {"Kept": "keep me"})
        self.assertTrue(system_prompts.delete("Kept"))
        self.assertFalse(system_prompts.delete("Kept"))
        with self.assertRaises(ValueError):
            system_prompts.save("", "text")
        with self.assertRaises(ValueError):
            system_prompts.save("Empty", "   ")


class LibraryTests(unittest.TestCase):
    def setUp(self):
        _reset_user_files()

    def test_save_rename_delete(self):
        library.save("person", " Alice ", {"trigger": "ohwx woman", "description": "red hair",
                                           "voice": "", "bogus": "x"})
        self.assertEqual(library.names("person"), [library.NONE, "Alice"])
        self.assertEqual(library.get("person", "Alice"),
                         {"name": "", "gender": "", "trigger": "ohwx woman",
                          "description": "red hair", "voice": ""})
        library.save("person", "Alice", {"name": "4lice", "gender": "Female"})
        self.assertEqual(library.get("person", "Alice")["gender"], "f")  # normalised
        library.save("person", "Alice", {"gender": "x"})
        self.assertEqual(library.get("person", "Alice")["gender"], "")
        library.save("person", "Alice B.", {"trigger": "ohwx"}, old_name="Alice")
        self.assertEqual(library.names("person"), [library.NONE, "Alice B."])
        self.assertTrue(library.delete("person", "Alice B."))
        self.assertFalse(library.delete("person", "Alice B."))
        self.assertIsNone(library.get("person", library.NONE))

    def test_reserved_and_empty_names(self):
        for bad in ("", "  ", library.NONE):
            with self.assertRaises(ValueError):
                library.save("style", bad, {"text": "x"})

    def test_templates_are_added_once_and_never_overwrite(self):
        library.save("person", "Kenji", {"description": "my own Kenji"})
        self.assertEqual(library.import_entries(person_templates.TEMPLATES), (32, 0, 1))  # 15 persons + 17 styles
        self.assertEqual(library.get("person", "Kenji")["description"], "my own Kenji")
        self.assertEqual(library.import_entries(person_templates.TEMPLATES), (0, 0, 33))
        entries = person_templates.TEMPLATES["persons"]
        self.assertEqual(len(entries), 16)
        self.assertEqual(entries["Kenji"]["name"], "K3nji")
        for label, entry in entries.items():
            group = forge_node.is_group(entry)
            self.assertEqual(group, label.startswith("Group of "), label)
            # no measurements image models can't show, no voice, a gender for every entry
            self.assertNotRegex(entry["description"], r"\b\d+\b", label)
            self.assertFalse(entry["voice"], label)
            self.assertIn(entry["gender"], ("m", "f"), label)
            self.assertEqual(entry["trigger"], "" if group else entry["name"], label)
            if not group:
                # the label is the real name, the prompt name has a digit and opens the description
                self.assertNotRegex(label, r"\d", label)
                self.assertRegex(entry["name"], r"\d", label)
                self.assertTrue(entry["description"].startswith(entry["name"]), label)
        self.assertEqual([e["gender"] for e in entries.values()].count("f"), 3)  # 2 women + group
        # the prompt name swaps only the first a, e, i or o of the label
        digits = {"a": "4", "e": "3", "i": "1", "o": "0"}
        for label, entry in entries.items():
            if not forge_node.is_group(entry):
                pos = next(i for i, c in enumerate(label) if c.lower() in digits)
                expected = label[:pos] + digits[label[pos].lower()] + label[pos + 1:]
                self.assertEqual(entry["name"], expected, label)

    def test_style_templates(self):
        styles = person_templates.TEMPLATES["styles"]
        self.assertEqual(len(styles), 17)
        for label in ("Natural daylight", "Van Gogh", "Rembrandt", "Simpsons", "Pixar", "GTA VI",
                      "Manga", "Hentai"):
            self.assertIn(label, styles)
        made = ("painted", "drawn", "inked", "computer-", "cgi", "render", "digitally")
        for label, entry in styles.items():
            text = entry["text"]
            self.assertLess(len(text.split()), 65, label)  # short and concrete
            # only positive words: a negated "realistic" would still pull towards realism
            self.assertNotRegex(text, r"(?i)\b(not|no|non|never|without|realis\w*|photoreal\w*)\b",
                                label)
            if label not in ("Natural daylight", "Vintage film photo"):
                self.assertTrue(any(m in text.lower() for m in made), label)  # says how it is made
        library.import_entries(person_templates.TEMPLATES)
        self.assertIn("Cartoon", library.names("style"))

    def test_hentai_style_shows_adults(self):
        text = person_templates.TEMPLATES["styles"]["Hentai"]["text"]
        self.assertIn("Adult characters", text)
        self.assertIn("fully grown adult body proportions", text)

    def test_outdated_style_texts_are_updated_own_edits_kept(self):
        outdated = next(t for t in person_templates._OUTDATED_STYLES if t.startswith("Hand-drawn 2D"))
        library.save("style", "Cartoon", {"text": outdated})       # first 1.5.0 template text
        library.save("style", "Oil painting", {"text": "my own oil painting"})
        added, updated, kept = person_templates.add_to_library()
        self.assertEqual((added, updated, kept), (31, 1, 1))
        self.assertEqual(library.get("style", "Cartoon")["text"],
                         person_templates.TEMPLATES["styles"]["Cartoon"]["text"])
        self.assertEqual(library.get("style", "Oil painting")["text"], "my own oil painting")
        self.assertEqual(person_templates.add_to_library(), (0, 0, 33))

    def test_template_groups(self):
        entries = person_templates.TEMPLATES["persons"]
        for n in ("I", "II", "III", "IV", "V"):
            entry = entries[f"Group of men {n}"]
            self.assertTrue(entry["description"].startswith("A group of six "), n)
            self.assertEqual(entry["gender"], "m", n)
            # six members, each named with one digit for a letter
            self.assertEqual(len(re.findall(r"(?<![\w-])(?=\w*\d)\w+ is\b",
                                            entry["description"])), 6, n)
        self.assertIn("falls loose over his shoulders", entries["Group of men I"]["description"])
        self.assertIn("early twenties", entries["Group of men V"]["description"])
        self.assertIn("well-groomed", entries["Group of men II"]["description"])
        self.assertIn("Group of women I", entries)

    def test_outdated_group_text_is_updated_own_edits_kept(self):
        (old_ii,) = person_templates._OUTDATED_GROUPS["Group of men II"]
        self.assertIn("unkempt", old_ii)
        library.save("person", "Group of men II", {"description": old_ii, "gender": "m"})
        library.save("person", "Group of men III", {"description": "A group of my own.",
                                                    "gender": "m"})
        added, updated, kept = person_templates.add_to_library()
        self.assertEqual((added, updated, kept), (31, 1, 1))
        self.assertEqual(library.get("person", "Group of men II")["description"],
                         person_templates.TEMPLATES["persons"]["Group of men II"]["description"])
        self.assertEqual(library.get("person", "Group of men III")["description"],
                         "A group of my own.")
        self.assertEqual(person_templates.add_to_library(), (0, 0, 33))

    def test_old_group_labels_are_renamed_with_own_edits(self):
        (old_men,) = person_templates._OUTDATED_GROUPS["Group of men I"]
        library.save("person", "Group_of_men", {"description": old_men, "gender": "m"})
        library.save("person", "Group_of_women", {"description": "A group of my own women.",
                                                  "gender": "f"})
        added, updated, kept = person_templates.add_to_library()
        self.assertEqual((added, updated), (31, 2))
        names = library.names("person")
        self.assertNotIn("Group_of_men", names)
        self.assertNotIn("Group_of_women", names)
        # the unchanged old template text gets the new one, an own edit stays
        self.assertEqual(library.get("person", "Group of men I")["description"],
                         person_templates.TEMPLATES["persons"]["Group of men I"]["description"])
        self.assertEqual(library.get("person", "Group of women I")["description"],
                         "A group of my own women.")
        # a workflow that still selects the old label finds the renamed group
        ((slot, name, entry),) = forge_node.selected_persons({"person_1": "Group_of_women"})
        self.assertEqual((slot, name, entry["description"]),
                         (1, "Group of women I", "A group of my own women."))
        self.assertEqual(person_templates.add_to_library(), (0, 0, 33))

    def test_style_rule_asks_for_positive_words_only(self):
        rule = forge_node.styles_rule([("Cartoon", {"text": "Hand-drawn cartoon."})])
        self.assertIn("only in positive terms", rule)
        self.assertIn("Open the prompt with the medium and technique", rule)
        self.assertIn("Describe every element in the language of the style", rule)
        self.assertEqual(forge_node.styles_rule([("Empty", {"text": ""})]), "")
        self.assertIn("never name a quality that is left out", rule)
        self.assertIn("- Hand-drawn cartoon.", rule)
        light = forge_node.LIGHT_RULES["daylight"]
        self.assertIn("never name the kinds of light that are left out", light)
        self.assertIn("or the style block names other light", light)

    def test_import_keeps_or_replaces(self):
        library.save("style", "Film", {"text": "mine"})
        payload = {"styles": {"Film": {"text": "theirs"}, "Noir": {"text": "dark"}},
                   "persons": {"Bob": {"trigger": "sks man"}, "": {"trigger": "x"}}}
        self.assertEqual(library.import_entries(payload), (2, 0, 2))
        self.assertEqual(library.get("style", "Film")["text"], "mine")
        self.assertEqual(library.import_entries(payload, overwrite=True), (0, 3, 1))
        self.assertEqual(library.get("style", "Film")["text"], "theirs")
        with self.assertRaises(ValueError):
            library.import_entries(["not", "a", "dict"])


class PersonRuleTests(unittest.TestCase):
    def setUp(self):
        _reset_user_files()
        library.save("person", "Alice", {"trigger": "ohwx woman", "description": "short red hair",
                                         "voice": "warm alto"})
        library.save("person", "Bob", {"trigger": "", "description": "grey beard"})
        library.save("style", "Film", {"text": "shot on 35mm film, grain"})
        self.node = forge_node.GrokPromptForge()
        self.base = dict(preset=builtin_presets.DEFAULT_PRESET, text="beide im Café",
                         system_prompt="SYS", negative_prompt="", model=api.DEFAULT_MODEL,
                         temperature=0.8, top_p=0.95, max_tokens=8192, api_key="k")

    def system_of(self, **kw):
        with mock.patch("requests.post", return_value=ok("result")) as post:
            self.node.forge(**dict(self.base, **kw))
        return post.call_args.kwargs["json"]["messages"][0]["content"]

    def test_persons_and_styles_are_appended(self):
        system = self.system_of(person_1="Alice", person_3="Bob", style_2="Film")
        self.assertIn("## Persons (binding)", system)
        self.assertIn("NAME must appear in the result", system)
        self.assertIn("Person 1:\n- Name: Alice", system)
        self.assertIn("Trigger: ohwx woman", system)
        self.assertIn("Voice: warm alto", system)
        self.assertIn("Person 3:\n- Name: Bob", system)
        self.assertNotIn("labels only", system)
        self.assertIn("- shot on 35mm film, grain", system)
        self.assertLess(system.index("## Persons"), system.index("## Style block (binding"))

    def test_prompt_uses_the_name_not_the_label(self):
        library.save("person", "Peter with glasses", {"name": "P3ter", "gender": "m",
                                                      "description": "P3ter wears round glasses"})
        library.save("person", "Peter with beard", {"name": "P3ter", "gender": "m",
                                                    "description": "P3ter has a full beard"})
        system = self.system_of(person_1="Peter with beard")
        self.assertIn("Person 1:\n- Name: P3ter - write it exactly like this.", system)
        self.assertIn("- Gender: male", system)
        self.assertIn("P3ter has a full beard", system)
        self.assertNotIn("Peter with", system)  # the label never reaches the prompt
        # an entry from before 1.4.0 has no name: its label is the name, no gender line
        system = self.system_of(person_1="Bob")
        self.assertIn("- Name: Bob", system)
        self.assertNotIn("- Gender:", system)

    def test_image_link_follows_slots_and_switch(self):
        img = np.zeros((1, 8, 8, 3), dtype=np.float32)
        system = self.system_of(person_1="Alice", person_2="Bob", image_1=img,
                                image_n_is_person_n=True)
        self.assertIn("Image 1 shows this person", system)
        self.assertNotIn("Image 2 shows", system)
        system = self.system_of(person_1="Alice", image_1=img, image_n_is_person_n=False)
        self.assertNotIn("shows this person", system)
        system = self.system_of(person_4="Bob", image_4=img, image_n_is_person_n=True)
        self.assertIn("Image 4 shows this person", system)  # person 4 has an image now
        spec = forge_node.GrokPromptForge.INPUT_TYPES()
        self.assertFalse(spec["optional"]["image_n_is_person_n"][1]["default"])  # off for new nodes

    def test_name_that_is_the_trigger_is_not_repeated(self):
        library.save("person", "Zed", {"trigger": "zed", "description": "tall"})
        system = self.system_of(person_2="Zed")
        self.assertIn("- Name: Zed", system)
        self.assertIn("The name is also the trigger.", system)
        self.assertNotIn("Trigger: zed", system)

    def test_unknown_person_is_skipped(self):
        system = self.system_of(person_1="Nobody")
        self.assertNotIn("## Persons", system)

    def test_persons_alone_are_enough_input(self):
        with mock.patch("requests.post", return_value=ok("result")) as post:
            out = self.node.forge(**dict(self.base, text="", person_1="Alice"))
        self.assertEqual(out[0], "result")
        self.assertIn("selected persons", post.call_args.kwargs["json"]["messages"][1]["content"])

    def test_is_changed_follows_edited_description(self):
        before = forge_node.GrokPromptForge.IS_CHANGED(person_1="Alice")
        library.save("person", "Alice", {"trigger": "ohwx woman", "description": "long hair"})
        self.assertNotEqual(before, forge_node.GrokPromptForge.IS_CHANGED(person_1="Alice"))

    def test_archive_written_and_searchable(self):
        self.system_of(person_1="Alice", text="Alice am Strand")
        self.system_of(archive=False, text="nicht archivieren")
        entries = archive.entries()
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["persons"], ["Alice"])
        self.assertEqual(entries[0]["prompt"], "result")
        self.assertEqual(len(archive.entries(query="STRAND")), 1)
        self.assertEqual(archive.entries(query="mond"), [])

    def test_persons_node_feeds_the_writer_and_locks_its_own_persons(self):
        img = np.zeros((1, 8, 8, 3), dtype=np.float32)
        (cast,) = persons_node.PromptWriterPersons().select(
            person_1=library.NONE, person_2="Bob", person_3="Alice", person_4="Nobody")
        self.assertEqual([(slot, name) for slot, name, _ in cast], [(2, "Bob"), (3, "Alice")])
        # the writer's own person_1 is ignored while the input is connected
        system = self.system_of(persons=cast, person_1="Alice", image_3=img,
                                image_n_is_person_n=True)
        self.assertIn("Person 2:\n- Name: Bob", system)
        self.assertIn("Person 3:\n- Name: Alice", system)
        self.assertNotIn("Person 1:", system)
        self.assertIn("Image 3 shows this person", system)  # slot numbers carry over
        # an empty Persons node means: no persons, even if the writer has some selected
        self.assertNotIn("## Persons", self.system_of(persons=[], person_1="Alice"))

    def test_persons_node_reruns_after_an_edited_description(self):
        before = persons_node.PromptWriterPersons.IS_CHANGED(person_1="Alice")
        library.save("person", "Alice", {"trigger": "ohwx woman", "description": "long hair"})
        self.assertNotEqual(before, persons_node.PromptWriterPersons.IS_CHANGED(person_1="Alice"))
        self.assertTrue(persons_node.PromptWriterPersons.VALIDATE_INPUTS(person_1="Gone"))

    def test_six_persons_and_the_last_two_have_no_image(self):
        spec = persons_node.PromptWriterPersons.INPUT_TYPES()["required"]
        self.assertEqual(list(spec), [f"person_{n}" for n in range(1, 7)])
        (cast,) = persons_node.PromptWriterPersons().select(person_5="Alice", person_6="Bob")
        self.assertEqual([(slot, name) for slot, name, _ in cast], [(5, "Alice"), (6, "Bob")])
        img = np.zeros((1, 8, 8, 3), dtype=np.float32)
        system = self.system_of(person_6="Bob", image_4=img, image_n_is_person_n=True)
        self.assertIn("Person 6:\n- Name: Bob", system)
        self.assertNotIn("Image 6", system)

    def test_group_entry_introduces_its_members_not_its_label(self):
        library.save("person", "Group of men I",
                     person_templates.TEMPLATES["persons"]["Group of men I"])
        system = self.system_of(person_1="Group of men I", person_2="Alice")
        self.assertIn('Person 1 - a GROUP (label "Group of men I", never write it)', system)
        self.assertIn("Introduce every member once by name", system)
        self.assertIn("B0ris", system)
        self.assertIn("- All members are male.", system)
        self.assertNotIn("- Name: Group of men I", system)
        self.assertIn("Person 2:\n- Name: Alice", system)

    def test_recast_preset(self):
        p = builtin_presets.BUILTIN["Recast ▸ Swap persons · NSFW"]
        self.assertIn("Persons", p["system_prompt"])
        self.assertLessEqual(p["temperature"], 0.3)


class ShowPromptTests(unittest.TestCase):
    def test_passes_text_through_and_shows_it(self):
        cls = PACK_MODULE.NODE_CLASS_MAPPINGS["GrokShowPrompt"]
        self.assertTrue(cls.OUTPUT_NODE)
        self.assertEqual(list(cls.INPUT_TYPES()["required"]), ["text"])
        out = cls().show("a, b. c!")
        self.assertEqual(out, {"ui": {"text": ["a, b. c!"]}, "result": ("a, b. c!",)})
        self.assertEqual(cls().show(None)["result"], ("",))


class FakeLlama:
    """Stand-in for llama_cpp.Llama: records calls, answers with thinking + result."""
    instances = []

    def __init__(self, model_path, n_gpu_layers, n_ctx, chat_handler, verbose):
        self.args = dict(model_path=model_path, n_gpu_layers=n_gpu_layers, n_ctx=n_ctx)
        self.handler = chat_handler
        self.calls = []
        self.closed = False
        self.reply = "<think>\nplanning the prompt\n</think>\n\nA fox in the forest."
        self.finish = "stop"
        FakeLlama.instances.append(self)

    def create_chat_completion(self, **kw):
        self.calls.append(kw)
        return {"choices": [{"message": {"role": "assistant", "content": self.reply},
                             "finish_reason": self.finish}], "usage": {"total_tokens": 99}}

    def close(self):
        self.closed = True


class FakeHandler:
    def __init__(self, mmproj_path, verbose):
        self.mmproj_path = mmproj_path
        self.extra_template_arguments = {}

    def close(self):
        pass


def _fake_llama_cpp():
    llama_cpp = types.ModuleType("llama_cpp")
    llama_cpp.Llama = FakeLlama
    chat_format = types.ModuleType("llama_cpp.llama_chat_format")
    chat_format.Qwen35ChatHandler = FakeHandler
    return {"llama_cpp": llama_cpp, "llama_cpp.llama_chat_format": chat_format}


class LocalModelTests(unittest.TestCase):
    def setUp(self):
        _reset_user_files()
        shutil.rmtree(local_models.models_root(), ignore_errors=True)
        local_models.LOADED.unload()
        FakeLlama.instances.clear()
        self.entry = local_models.CATALOG[0]

    def fake_download(self):
        """Put empty model + mmproj files where the download would put them."""
        d = local_models.entry_dir(self.entry)
        os.makedirs(d, exist_ok=True)
        for name in (self.entry["file"], self.entry["mmproj"]):
            open(os.path.join(d, name), "wb").close()

    def run_node(self, **kw):
        p = presets.get("Generation ▸ FLUX · NSFW")
        args = dict(preset="Generation ▸ FLUX · NSFW", text="ein Fuchs im Wald", system_prompt=p["system_prompt"],
                    negative_prompt="", model=self.entry["label"], temperature=0.7, top_p=0.95,
                    max_tokens=8192, fallback_to_input=False)
        args.update(kw)
        with mock.patch.dict(sys.modules, _fake_llama_cpp()):
            return local_node.LocalPromptForgeGGUF().forge(**args)

    def test_catalog_labels_and_lookup(self):
        labels = local_models.model_labels()
        self.assertEqual(len(labels), len(local_models.CATALOG))
        self.assertFalse(any(l.startswith(local_models.DOWNLOADED) for l in labels))
        self.fake_download()
        self.assertTrue(local_models.model_labels()[0].startswith(local_models.DOWNLOADED))
        self.assertIs(local_models.find(local_models.model_labels()[0]), self.entry)
        self.assertIs(local_models.find(self.entry["label"]), self.entry)
        self.assertIsNone(local_models.find("nope"))
        for e in local_models.CATALOG:
            self.assertTrue(e["mmproj"].startswith("mmproj"), e["label"])

    def test_download_only_missing_files(self):
        calls = []

        def fake_hub(repo, name, local_dir):
            calls.append(name)
            path = os.path.join(local_dir, name)
            open(path, "wb").close()
            return path

        hub = types.ModuleType("huggingface_hub")
        hub.hf_hub_download = fake_hub
        with mock.patch.dict(sys.modules, {"huggingface_hub": hub}):
            model, mmproj = local_models.ensure_files(self.entry)
            self.assertEqual(calls, [self.entry["mmproj"], self.entry["file"]])
            self.assertTrue(model.endswith(self.entry["file"]))
            self.assertEqual(os.path.dirname(model), os.path.dirname(mmproj))
            local_models.ensure_files(self.entry)
            self.assertEqual(len(calls), 2)  # nothing downloaded twice

    def test_split_thinking(self):
        split = local_models.split_thinking
        self.assertEqual(split("<think>a</think>\n\nResult.", True, "stop"), "Result.")
        self.assertEqual(split("reasoning only\n</think>\nResult.", True, "stop"), "Result.")
        self.assertEqual(split("Direct answer.", False, "stop"), "Direct answer.")
        with self.assertRaisesRegex(RuntimeError, "still thinking"):
            split("thinking without end", True, "length")

    def test_run_strips_thinking_and_unloads(self):
        self.fake_download()
        out = self.run_node(person_1="(none)")
        self.assertEqual(out, ("A fox in the forest.", ""))
        llm = FakeLlama.instances[-1]
        self.assertTrue(llm.closed)  # unload_after_run defaults to on
        self.assertEqual(llm.args["n_gpu_layers"], "auto")
        self.assertEqual(llm.args["n_ctx"], 32768)
        self.assertTrue(llm.handler.mmproj_path.endswith(self.entry["mmproj"]))
        call = llm.calls[0]
        self.assertEqual(call["top_k"], 20)
        self.assertTrue(call["messages"][0]["content"].startswith("You are an expert prompt writer for FLUX"))
        self.assertIn("## Example of a good result", call["messages"][0]["content"])
        self.assertIn("## The user's input is binding", call["messages"][0]["content"])
        self.assertTrue(llm.handler.extra_template_arguments["enable_thinking"])
        self.assertEqual(archive.entries()[0]["model"], self.entry["label"])

    def test_model_stays_loaded_when_asked(self):
        self.fake_download()
        self.run_node(unload_after_run=False, thinking=False)
        self.run_node(unload_after_run=False, thinking=False, text="noch einer")
        self.assertEqual(len(FakeLlama.instances), 1)  # loaded once, used twice
        self.assertFalse(FakeLlama.instances[0].closed)
        self.assertFalse(FakeLlama.instances[0].handler.extra_template_arguments["enable_thinking"])
        local_models.LOADED.unload()
        self.assertTrue(FakeLlama.instances[0].closed)

    def test_images_and_persons_reach_the_model(self):
        self.fake_download()
        library.save("person", "Alice", {"trigger": "ohwx woman", "description": "red hair"})
        img = np.zeros((1, 8, 8, 3), dtype=np.float32)
        self.run_node(image_1=img, person_1="Alice")
        call = FakeLlama.instances[-1].calls[0]
        self.assertIn("- Name: Alice", call["messages"][0]["content"])
        content = call["messages"][1]["content"]
        self.assertEqual(sum(c["type"] == "image_url" for c in content), 1)

    def test_missing_llama_cpp_is_explained(self):
        self.fake_download()
        with mock.patch.dict(sys.modules, {"llama_cpp": None}):
            with self.assertRaisesRegex(RuntimeError, "LOCAL_GGUF.md"):
                local_node.LocalPromptForgeGGUF().forge(
                    preset="Generation ▸ FLUX", text="x", system_prompt="S", negative_prompt="",
                    model=self.entry["label"], temperature=0.7, top_p=0.95, max_tokens=512,
                    fallback_to_input=False)
            out = local_node.LocalPromptForgeGGUF().forge(
                preset="Generation ▸ FLUX", text="x", system_prompt="S", negative_prompt="N",
                model=self.entry["label"], temperature=0.7, top_p=0.95, max_tokens=512)
            self.assertEqual(out, ("x", "N"))  # fallback_to_input keeps batch runs alive

    def test_input_types(self):
        spec = local_node.LocalPromptForgeGGUF.INPUT_TYPES()
        names = list(spec["required"]) + list(spec["optional"])
        for gone in local_node.API_ONLY:
            self.assertNotIn(gone, names)
        for new in ("thinking", "unload_after_run", "context_length", "gpu_layers", "top_k"):
            self.assertIn(new, spec["optional"])
        # image_4 (1.2.0) comes after the local options, so their saved values keep their place
        self.assertEqual(names[-11:], [*local_node.LOCAL_OPTIONS, "image_4", "persons", "system",
                                       "light", "safe", "variation"])
        self.assertEqual(names[names.index("person_4") + 1:][:2], ["person_5", "person_6"])
        self.assertEqual(spec["required"]["model"][0], local_models.model_labels())
        self.assertTrue(local_node.LocalPromptForgeGGUF.VALIDATE_INPUTS("x", "y", person_1="z"))

    def test_moss_image_and_anima(self):
        B = builtin_presets.BUILTIN
        moss = B["Generation ▸ MOSS-Image · SFW"]
        self.assertIn("English natural language", moss["system_prompt"])
        self.assertIn('("FRI-SUN\\nPIER 7")', moss["system_prompt"])  # a literal \n for the model
        self.assertIn("## Sentences", moss["system_prompt"])
        self.assertIn("anatomically correct, with well-formed hands", moss["system_prompt"])
        self.assertTrue(moss["negative_prompt"].startswith("nsfw, worst quality"))
        self.assertEqual(B["Generation ▸ MOSS-Image · NSFW"]["negative_prompt"], builtin_presets.NEG_MOSS)
        anima = B["Generation ▸ Anima · NSFW"]["system_prompt"]
        self.assertIn("masterpiece, best quality, score_7", anima)
        self.assertIn("the safety tag explicit", anima)
        self.assertIn("written with @", anima)
        self.assertNotIn("## Sentences", anima)  # tags first, then a few sentences of its own
        self.assertIn("the safety tag safe", B["Caption ▸ Anima · SFW"]["system_prompt"])
        self.assertEqual(B["Generation ▸ Anima · NSFW"]["negative_prompt"], builtin_presets.NEG_ANIMA)
        self.assertTrue(B["Generation ▸ Anima · SFW"]["negative_prompt"].startswith("nsfw, explicit, "))
        self.assertEqual(B["Generation ▸ Anima · SFW"]["group"], "image")
        # new in 1.9.0: no old name without suffix to rename
        for name in ("Generation ▸ MOSS-Image", "Caption ▸ Anima"):
            self.assertNotIn(name, builtin_presets.RENAMED)
        self.assertEqual(B["Generation ▸ Anima · SFW"]["renamed_from"], [])

    def test_every_target_has_an_example(self):
        for t in builtin_presets.TARGETS:
            self.assertIn(t["label"], builtin_presets.EXAMPLES)


class ModelListTests(unittest.TestCase):
    def test_refresh_puts_default_first_and_caches(self):
        body = {"models": [{"id": "grok-9"}, {"id": "grok-4.20-0309-reasoning"}, {"id": "grok-1"},
                           {"id": "grok-4.20-multi-agent-0309"}]}
        with mock.patch.dict(os.environ, {"XAI_API_KEY": "k"}), \
                mock.patch("requests.get", return_value=FakeResponse(200, body)):
            result = models.refresh()
        self.assertEqual(result, ["grok-4.20-0309-reasoning", "grok-1", "grok-9"])
        with open(os.path.join(api.user_dir(), "models.json")) as f:
            self.assertEqual(json.load(f)["models"], result)
        self.assertEqual(models.model_list(), result)


class PackTests(unittest.TestCase):
    def test_nodes_and_names(self):
        self.assertEqual(PACK_MODULE.NODE_DISPLAY_NAME_MAPPINGS, {
            "GrokPromptForge": "Prompt Writer · Grok API",
            "LocalPromptForgeGGUF": "Prompt Writer · LLM GGUF",
            "GrokShowPrompt": "Prompt Writer · Show Prompt",
            "PromptWriterPersons": "Prompt Writer · Persons",
            "PromptWriterSystemPrompt": "Prompt Writer · System Prompt Library",
            "GrokSystemPromptLoader": "Prompt Writer · System Prompt Loader",
            "GrokTextFileLoader": "Prompt Writer · Text File Loader",
            "PromptWriterSlartiPrompt": "Prompt Writer · slarti-prompt",
        })
        for cls in PACK_MODULE.NODE_CLASS_MAPPINGS.values():
            if cls is not slarti_prompt.SlartiPrompt:  # V3 node, category lives in its schema
                self.assertEqual(cls.CATEGORY, "Prompt Writer")
        self.assertNotIn("GrokTextRefine", PACK_MODULE.NODE_CLASS_MAPPINGS)

    def test_text_file_loader(self):
        folder = os.path.join(TMP, "texts")
        os.makedirs(folder, exist_ok=True)
        for name in ("file10.txt", "file2.txt"):
            with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
                f.write(name)
        loader = PACK_MODULE.NODE_CLASS_MAPPINGS["GrokTextFileLoader"]()
        self.assertEqual(loader.load(folder, 0)[:2], ("file2.txt", "file2"))  # natural order
        self.assertEqual(loader.load(folder, 3, loop_at_end=True)[1], "file10")

    def test_system_prompt_loader_finds_the_example(self):
        loader = PACK_MODULE.NODE_CLASS_MAPPINGS["GrokSystemPromptLoader"]()
        self.assertIn("LoRA training", loader.load("example_caption_refine.txt")[0])


class SlartiPromptTests(unittest.TestCase):
    def run_node(self, **kw):
        return slarti_prompt.SlartiPrompt.execute(**kw)[0]

    def test_joins_parts_and_resolves_wildcards(self):
        out = self.run_node(part_1="Portrait, {green|green} dress, {glasses|}", part_2="soft light", seed=3,
                            inserts_middle={"inserts_middle": "2", "middle_1": "blonde hair", "middle_2": ""})
        self.assertIn(out, ("Portrait, green dress, glasses\n\nblonde hair\n\nsoft light",
                            "Portrait, green dress\n\nblonde hair\n\nsoft light"))

    def test_wildcards_off_passes_text_through(self):
        out = self.run_node(part_1="{a|b} __haircolor__", part_2="", wildcards=False, seed=5)
        self.assertEqual(out, "{a|b} __haircolor__")
        self.assertEqual(slarti_prompt.SlartiPrompt.fingerprint_inputs(wildcards=False), "")

    def test_wildcard_file_in_user_folder(self):
        self.assertTrue(os.path.isfile(os.path.join(slarti_prompt.wildcard_dir(), "haircolor.txt")))
        out = self.run_node(part_1="__haircolor__", part_2="", seed=1)
        self.assertTrue(out.endswith("hair"), out)


if __name__ == "__main__":
    unittest.main()
