# -*- coding: utf-8 -*-
"""按 tools/narration.json 逐段合成口播，产物写 tmp/narration/，由 workflow 提交回仓库。"""
import asyncio, json, os, sys
import edge_tts

cfg = json.load(open('tools/narration.json', encoding='utf-8'))
os.makedirs('tmp/narration', exist_ok=True)
manifest = []

async def one(text, voice, out):
    last = None
    for attempt in range(3):
        try:
            await edge_tts.Communicate(text, voice, rate='-5%').save(out)
            if os.path.getsize(out) > 1000:
                return
            raise RuntimeError('产物过小')
        except Exception as e:
            last = e
            await asyncio.sleep(2 + attempt * 2)
    raise RuntimeError(f'{out} 三次失败: {last}')

async def main():
    for form in cfg['forms']:
        for i, sc in enumerate(form['scenes']):
            voice = cfg['voices'][sc['v']]
            name = f"{form['id']}_{i:02d}.mp3"
            out = os.path.join('tmp/narration', name)
            await one(sc['t'], voice, out)
            manifest.append({'file': name, 'form': form['id'], 'scene': i,
                             'voice': voice, 'text': sc['t'],
                             'bytes': os.path.getsize(out)})
            print(f"  OK {name}  {os.path.getsize(out)} B  [{voice}]", flush=True)
    json.dump(manifest, open('tmp/narration/manifest.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)
    print(f'共 {len(manifest)} 段', flush=True)

asyncio.run(main())
