# -*- coding: utf-8 -*-
"""按 tools/unit_narration.json 逐段合成单元版口播 → tmp/unit/。"""
import asyncio, json, os
import edge_tts

cfg = json.load(open('tools/unit_narration.json', encoding='utf-8'))
os.makedirs('tmp/unit', exist_ok=True)
manifest = []
sem = asyncio.Semaphore(4)

async def one(text, voice, rate, out):
    last = None
    for attempt in range(3):
        try:
            async with sem:
                await edge_tts.Communicate(text, voice, rate=rate).save(out)
            if os.path.getsize(out) > 1000: return
            raise RuntimeError('产物过小')
        except Exception as e:
            last = e
            await asyncio.sleep(2 + attempt * 2)
    raise RuntimeError(f'{out} 三次失败: {last}')

async def main():
    tasks = []
    for s in cfg['segments']:
        k = s['voice']
        out = f"tmp/unit/{s['id']}.mp3"
        tasks.append((s, cfg['voices'][k], cfg['rate'][k], out))
    await asyncio.gather(*[one(s['text'], v, r, o) for s, v, r, o in tasks])
    for s, v, r, o in tasks:
        manifest.append(dict(id=s['id'], voice_key=s['voice'], voice=v,
                             rate=r, text=s['text'], bytes=os.path.getsize(o)))
    json.dump(manifest, open('tmp/unit/manifest.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('共', len(manifest), '段', flush=True)

asyncio.run(main())
