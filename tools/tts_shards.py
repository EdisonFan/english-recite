# -*- coding: utf-8 -*-
"""云端分片合成：按 shard 索引取 tools/tts_request.json 的一个单元，
产物写 tmp/shards/<key>/，由 workflow 一次性提交回仓库。
"""
import asyncio, json, os, sys
import edge_tts

idx=int(sys.argv[1])
cfg=json.load(open('tools/tts_request.json',encoding='utf-8'))
S=cfg['shards'][idx];key=S['key']
outdir=f'tmp/shards/{key}'
os.makedirs(outdir,exist_ok=True)
sem=asyncio.Semaphore(6)

async def one(text,voice,rate,out):
    last=None
    for a in range(3):
        try:
            async with sem:
                await edge_tts.Communicate(text,voice,rate=rate).save(out)
            if os.path.getsize(out)>1000:return
            raise RuntimeError('产物过小')
        except Exception as e:
            last=e;await asyncio.sleep(2+a*2)
    raise RuntimeError(f'{out} 三次失败: {last}')

async def main():
    await asyncio.gather(*[one(s['text'],cfg['voices'][s['voice']],
                              cfg['rate'][s['voice']],
                              os.path.join(outdir,s['id']+'.mp3'))
                           for s in S['segments']])
    print(key,'合成',len(S['segments']),'段',flush=True)

asyncio.run(main())
