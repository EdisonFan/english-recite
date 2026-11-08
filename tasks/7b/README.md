# 七下 unit01 · GitHub Actions 端到端试跑

云端一次跑完 ④ 微软 TTS 合成 → ⑤⑥ 渲染与双封面 → 自检 → 写回白板。

触发：`Actions → 7b-unit01-e2e → Run workflow`（main）。

| 文件 | 作用 |
|---|---|
| `worker.py` | 八下音频分包同一份实现，逐字未改；输入 `data.json` |
| `data.json` | 6 课 / 108 句，每行带微软音色 |
| `data_unit01.json` | 渲染输入：逐句英文 + 逐句中文译文 + 音色表 |
| `渲染_unit01.py` | 八下定稿渲染器副本，仅改 4 处路径常量；出 4 文件/课 |
| `自检.py` | 6 课 × 4 文件、全帧解码、音画对齐、sha256、双封面尺寸 |
| `fonts/` | workflow 运行时从 `tasks/8b/video/fonts/` 复制，不入库 |

产物：`results/7b/unit01/audio/`（6 mp3 + 6 timeline）、`results/7b/unit01/video/`（6 课 × 4 文件）。

本地沙盒直连微软 TTS 两条链路都不通（网关 403 / 反滥用 401），所以这一步放在云端跑。
