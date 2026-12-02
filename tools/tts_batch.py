# -*- coding: utf-8 -*-
"""在 Actions runner 上按 shard 合成口播，产物打包成 shard_XX.zip。
用法：python tools/tts_batch.py <shard> <total>
"""
import asyncio, json, os, sys, zipfile
import edge_tts

shard, total = int(sys.argv[1]), int(sys.argv[2])
data = json.load(open('tools/batch_data.json', encoding='utf-8'))
VOICES, RATES = data['voices'], data['rates']
lessons = [L for i, L in enumerate(data['lessons']) if i % total == shard]
outdir = f'tmp/tts/{shard:02d}'
os.makedirs(outdir, exist_ok=True)
print(f'shard {shard}/{total} → {len(lessons)} 课', flush=True)

sem = asyncio.Semaphore(4)


async def one(text, voice, rate, path):
    last = None
    for attempt in range(3):
        try:
            async with sem:
                await edge_tts.Communicate(text, voice, rate=rate).save(path)
            if os.path.getsize(path) > 1000:
                return
            raise RuntimeError('产物过小')
        except Exception as e:
            last = e
            await asyncio.sleep(2 + attempt * 2)
    raise RuntimeError(f'{path} 三次失败: {last}')


async def main():
    tasks = []
    for L in lessons:
        d = os.path.join(outdir, L['key'])
        os.makedirs(d, exist_ok=True)
        for s in L['segments']:
            key = s['voice']
            tasks.append(one(s['text'], VOICES[key], RATES[key],
                             os.path.join(d, s['id'] + '.mp3')))
    await asyncio.gather(*tasks)
    print(f'  合成 {len(tasks)} 段', flush=True)

    zp = f'tmp/tts/shard_{shard:02d}.zip'
    with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(outdir):
            for fn in sorted(files):
                p = os.path.join(root, fn)
                z.write(p, os.path.relpath(p, outdir))
    print(f'  打包 {zp} {os.path.getsize(zp)} B', flush=True)


asyncio.run(main())
