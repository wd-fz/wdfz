import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from web.build import AUDIO_READY, own_sound


class WebSoundTests(unittest.TestCase):
    def test_the_engine_hands_its_voices_over_or_the_build_stops(self):
        engine = f"init:function(){{const ctx=1;{AUDIO_READY}return 2}}"
        self.assertIn(f"{AUDIO_READY}globalThis.campusSound?.attach(GodotAudio);return 2", own_sound(engine))
        for broken in ["", engine + engine]:
            with self.subTest(broken=broken), self.assertRaises(ValueError):
                own_sound(broken)

    def test_the_page_knows_every_effect_the_game_tells_it(self):
        page = (ROOT / "tools/web/sound.js").read_text(encoding="utf-8")
        game = (ROOT / "game/presentation/audio/web_sound.gd").read_text(encoding="utf-8")
        effects = page[page.index("const EFFECTS = {"):page.index("// A room's answer")]
        told = set(re.findall(r'"kind": "(\w+)"', game))
        self.assertEqual(told, set(re.findall(r"^    (\w+)\(\) \{$", effects, re.M)))
        launcher = (ROOT / "tools/web/play.html").read_text(encoding="utf-8")
        self.assertLess(launcher.index('src="sound.js"'), launcher.index('src="index.js"'))


if __name__ == "__main__":
    unittest.main()
