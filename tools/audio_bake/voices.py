#!/usr/bin/env python3
"""Make the few spoken lines (the broadcast, the whisper behind you, the roll) as synthetic Mandarin.

    pip install --no-deps kokoro==0.9.4 misaki==0.9.4   (plus their pure-Python dependencies)
    python tools/audio_bake/voices.py <folder of hexgrad/Kokoro-82M-v1.1-zh>

Kokoro-82M is Apache-2.0. The voices are model presets, not a copy of anybody's voice. The recipes
only use these files after heavy processing (horn loudspeaker, whisper, crowd).
"""
import glob
import os
import sys

import soundfile as sf
import torch

from space import CACHE

# name: (voice, speed, text)
LINES = {
    # anomaly.broad — the caption's own words.
    "broad": ("zf_001", .84, "高二，二班的同学，请你，留在原地。不要走动。"),
    # anomaly.repeat — the desk behind.
    "homework_f": ("zf_022", .78, "你作业，交了吗？"),
    "homework_m": ("zm_010", .78, "你作业，交了吗？"),
    # Broken-off station speech for radios and loudspeakers.
    "station_a": ("zm_025", .95, "各班同学请注意，今天的晚自习，照常进行。请不要离开教室。"),
    "station_b": ("zf_001", .95, "下面播送一则通知。请以下同学，到教务处来一趟。"),
    "station_c": ("zf_040", .9, "请各班同学，回到自己的座位。"),
    # Whispered scraps, later reversed and cut so that no word survives.
    "scrap_a": ("zf_022", .9, "嘘，别出声。它还在外面。"),
    "scrap_b": ("zf_040", .9, "不要回头。不要回头。"),
    "scrap_c": ("zm_010", .9, "你听见了吗？你听见了吗？"),
    # anomaly.exercise — the count of the morning exercises, one word at a time so that it can be put on the beat.
    **{f"count_{i + 1}": ("zm_010", .9, w + "！") for i, w in enumerate("一二三四五六七八")},
    # death.misread / death.voice — a register being read.
    "reader": ("zm_025", .82, "下一个。到讲台上来。"),
    "call_a": ("zm_025", 1.0, "喂——"),
    "call_b": ("zf_001", 1.0, "哎——"),
}
# The roll: many voices over one another; common surnames with a plain syllable, unintelligible in the mix.
ROLL = ["张一", "王平", "李文", "赵小", "陈安", "周明", "吴青", "郑好", "孙可", "林一", "何文", "高远"]
ROLL_VOICES = ["zf_001", "zf_022", "zf_040", "zm_010", "zm_025", "zf_003", "zf_004", "zm_009"]


def main():
    model_dir = sys.argv[1]
    from kokoro.model import KModel
    from misaki import zh
    model = KModel(repo_id="hexgrad/Kokoro-82M-v1.1-zh", config=f"{model_dir}/config.json",
                   model=glob.glob(f"{model_dir}/*.pth")[0]).eval()
    g2p = zh.ZHG2P(version="1.1")
    out = os.path.join(CACHE, "voices")
    os.makedirs(out, exist_ok=True)

    def say(name, voice, speed, text):
        phones, _ = g2p(text)
        pack = torch.load(f"{model_dir}/voices/{voice}.pt", weights_only=True)
        torch.manual_seed(0)
        with torch.inference_mode():
            audio = model(phones, pack[len(phones) - 1], speed, return_output=True).audio
        sf.write(f"{out}/{name}.wav", audio.numpy(), 24000)

    only = set(sys.argv[2:])
    for name, (voice, speed, text) in LINES.items():
        if not only or name in only:
            say(name, voice, speed, text)
    if only:
        return
    for i, voice in enumerate(ROLL_VOICES):
        have = os.path.exists(f"{model_dir}/voices/{voice}.pt")
        order = ROLL[i % 4:] + ROLL[:i % 4]
        say(f"roll_{i}", voice if have else "zf_001", .9 + .03 * (i % 4), "，".join(order) + "。")


if __name__ == "__main__":
    main()
