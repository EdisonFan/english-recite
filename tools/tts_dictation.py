# -*- coding: utf-8 -*-
"""按 tools/dictation_narration.json 逐段合成，产物写 tmp/dictation/。"""
import asyncio, json, os
import edge_tts

cfg = json.load(open('tools/dictation_narration.json', encoding='utf-8'))
os.makedirs('tmp/dictation', exist_ok=True)
manifest = []

async def one(text, voice, out):
    last = None
    for attempt in range(3):
        try:
            await edge_tts.Communicate(text, voice, rate='-12%').save(out)
            if os.path.getsize(out) > 1000: return
            raise RuntimeError('产物过小')
        except Exception as e:
            last = e
            await asyncio.sleep(2 + attempt * 2)
    raise RuntimeError(f'{out} 三次失败: {last}')

async def main():
    for s in cfg['segments']:
        voice = cfg['voices'][s['voice']]
        out = f"tmp/dictation/{s['id']}.mp3"
        await one(s['text'], voice, out)
        manifest.append({'id': s['id'], 'voice': voice, 'text': s['text'],
                         'bytes': os.path.getsize(out)})
        print(f"  OK {s['id']:>8s}  {os.path.getsize(out):>6d} B", flush=True)
    json.dump(manifest, open('tmp/dictation/manifest.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)
    print(f'共 {len(manifest)} 段', flush=True)

asyncio.run(main())
