#!/usr/bin/env python3
"""Write assets/audio/CREDITS.md from sources.json: every recording, voice and head response in the bank."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), "assets", "audio", "CREDITS.md")
PLACES = {"anomaly": "异象", "beds": "环境循环", "common": "共用", "death": "死亡", "event": "铃声与事件", "foley": "动作", "scene": "过场与设备", "road": "开车",
          "steps": "脚步", "threat": "威胁", "ui": "界面与音乐", "world": "零星环境声", "material": "共用", "space": "空间"}


def cell(text):
    return " ".join(str(text).split()).replace("|", "\\|").replace("[", "(").replace("]", ")")


def main():
    with open(os.path.join(HERE, "sources.json"), encoding="utf-8") as f:
        src = json.load(f)
    head = src["head"][0]
    lines = [
        "# 声音素材来源", "",
        "本目录的声音由 [`tools/audio_bake/`](../../tools/audio_bake/) 离线制作：录音只取接触的那一刻，经裁切、滤波、变速、叠加，再放进按房间尺寸计算的空间里；"
        "其余成分（低频冲击、金属共振、灯管嗡鸣、风与房间尾音等）由脚本计算。成品随仓库使用同一许可证，原始录音不随仓库分发。", "",
        f"- **录音**：{len(src['clips'])} 段，全部为 Freesound 上以 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 发布的录音，"
        "经 [FSD50K](https://zenodo.org/records/4060432) 数据集取得，逐段核对 SHA-256。CC0 不要求署名，这里仍逐条列出。",
        f"- **头部传递函数**：[{head['title']}](https://www.york.ac.uk/sadie-project/database.html)，{head['author']}，Apache-2.0。整段场景的左右耳方位由它计算。",
        "- **人声**：广播、点名和耳边低语由 [Kokoro-82M-v1.1-zh](https://huggingface.co/hexgrad/Kokoro-82M-v1.1-zh)（Apache-2.0）合成后再加工，不含真人身份。", "",
        "| 编号 | 录音 | 作者 | 用在 |", "| --- | --- | --- | --- |"]
    for i, c in sorted(src["clips"].items(), key=lambda x: int(x[0])):
        lines.append(f"| [{i}]({c['url']}) | {cell(c['title'])} | {cell(c['author'])} | {'、'.join(dict.fromkeys(PLACES[u] for u in c['used_in']))} |")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"{len(src['clips'])} recordings listed in {os.path.relpath(OUT)}")


if __name__ == "__main__":
    main()
