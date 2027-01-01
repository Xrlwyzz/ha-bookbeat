"""Check the integration's translation files without a running HA instance."""
import ast
import json
from pathlib import Path
import unittest


COMPONENT = Path(__file__).resolve().parents[1] / "custom_components" / "bookbeat"
TRANSLATIONS = COMPONENT / "translations"


def unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate translation key")
    return result


def read(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)


def paths(tree, prefix=""):
    for key, value in tree.items():
        path = prefix + key
        if isinstance(value, dict) and value:
            yield from paths(value, path + ".")
        elif isinstance(value, str) and value.strip():
            yield path
        else:
            raise ValueError(f"Missing translation at {path}")


class TranslationTests(unittest.TestCase):
    def test_country_label_in_both_flows(self):
        steps = read(TRANSLATIONS / "en.json")["config"]["step"]
        for step in ("user", "reauth_confirm"):
            self.assertIn("country", steps[step]["data"])

    def test_locales_match_english(self):
        expected = set(paths(read(TRANSLATIONS / "en.json")))
        locales = {path.stem for path in TRANSLATIONS.glob("*.json")}
        supported = "cs da de en es fi fr it ja nb nl pl pt pt-BR ru sv tr uk zh-Hans"
        self.assertFalse(set(supported.split()) - locales)
        for locale in sorted(locales):
            with self.subTest(locale=locale):
                self.assertEqual(expected, set(paths(read(TRANSLATIONS / f"{locale}.json"))))

    def test_sensor_names_and_states(self):
        # Read the keys of the sensor definitions without importing Home Assistant.
        tree = ast.parse((COMPONENT / "sensor.py").read_text(encoding="utf-8"))
        keys = {
            ast.literal_eval(key)
            for node in tree.body if isinstance(node, ast.Assign)
            for target in node.targets if isinstance(target, ast.Name)
            and target.id in {"PROFILE", "ACCOUNT"}
            for key in node.value.keys
        }
        sensors = read(TRANSLATIONS / "en.json")["entity"]["sensor"]
        self.assertEqual(set(sensors), keys)
        for key in keys:
            self.assertIn("name", sensors[key])
        for key in ("status", "renewal"):
            self.assertEqual(set(sensors[key]["state"]), {"active", "not_renewing"})
        self.assertEqual(set(sensors["projection"]["state"]), {"exhausted", "through_period"})
