# -*- coding: utf-8 -*-
"""只重合成精简后的片头一句，产物写 tmp/dictation_intro/intro.mp3。
其余 21 段英音沿用本地已有音轨，不重复合成。
"""
import asyncio, json, os
import edge_tts

TEXT = "七年级上册，第一单元，第一课，单词听写。"
VOICE = "zh-CN-YunjianNeural"
RATE = "-10%"
OUT = 'tmp/dictation_intro'
os.makedirs(OUT, exist_ok=True)


async def main():
    path = OUT + '/intro.mp3'
    last = None
    for attempt in range(3):
        try:
            await edge_tts.Communicate(TEXT, VOICE, rate=RATE).save(path)
            if os.path.getsize(path) > 1000:
                break
            raise RuntimeError('产物过小')
        except Exception as e:
            last = e
            await asyncio.sleep(2 + attempt * 2)
    else:
        raise RuntimeError(f'三次失败: {last}')
    json.dump({'id': 'intro', 'voice': VOICE, 'rate': RATE, 'text': TEXT,
               'bytes': os.path.getsize(path)},
              open(OUT + '/manifest.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)
    print(f'OK intro.mp3 {os.path.getsize(path)} B [{VOICE} {RATE}]', flush=True)
    print(TEXT, flush=True)


asyncio.run(main())
