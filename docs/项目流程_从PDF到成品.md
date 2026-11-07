# 项目流程 · 从 PDF 到全部成品

> 一份**照着做就能复现一册书**的端到端操作说明。
> 起点是官方课本 PDF，终点是仓库里 48 个课目录、每课 4 个可交付文件。
>
> 与 `docs/工程经验与排障手册.md` 分工：**本文讲「应该怎么走」**，手册讲「走歪了怎么查」。
> 字段硬约定以 `tasks/8b/数据契约.md` 为准，本文只讲流转，不重复字段定义。

---

## 0. 一图看懂

```
raw/8b/课本.pdf                      ← 官方 PDF，只读
   │ ① 版本核对 + 正文页定位 + 抽文字层
   ▼
pages/8b/unitNN.txt  ×8              ← 每单元 6 个正文页，带 ===== PDF pNN ===== 分隔
   │ ② 课文整理（默认分包，按单元发）
   ▼
results/8b/unitNN/
   ├── 教材基准.json                 ← 官方逐句 + inferred 推断记录
   ├── 课文数据.json                 ← 6 课 × lines[role/text]
   └── 课文译文.json                 ← 按子句逐条自译
   │ ③ 闸门验收（唯一实现，不合格放 REJECT.md）
   ▼
status.json: accepted
   │
   ├── ④ 语音合成  ──→ results/8b/unitNN/audio/  12 文件（6× mp3 + 6× timeline）
   │
   ├── ⑤ 封面生成  ──→ 1080×1920 竖版 + 1920×1080 抖音横版
   │
   ├── ⑥ 视频渲染  ──→ results/8b/unitNN/video/  6 目录 × 4 文件
   │
   └── ⑦ 入库      ──→ 冀教版/…/第N单元/第N课/  一课一 commit
                         视频.mp4 音频.mp3 封面.png 封面_宽屏.png
```

**一条主线原则**：每一步的产出都是下一步的**唯一输入**，中间不手工改文件。
任何"顺手改一下"都会让下游对不上，而且往往不报错。

---

## 1. 阶段总览

| 阶段 | 做什么 | 默认执行方 | 关键产物 |
|---|---|---|---|
| ① | PDF 版本核对、正文页定位、抽文字层 | 主流程 | `pages/8b/unitNN.txt` ×8 |
| ② | 课文整理：剔练习题、多栏重排、断句合并 | **分包 AI**（unit 级） | 3 份 JSON / 单元 |
| ③ | 逐句译文 + 闸门验收 | 分包产出，主流程验收 | `accepted` / `REJECT.md` |
| ④ | 微软 TTS 合成 + 时间轴 | **主流程**（Actions 中转） | 12 文件 / 单元 |
| ⑤ | 双规格封面 | 主流程 | 2 张 PNG / 课 |
| ⑥ | 字幕渲染成片 | **主流程** | 6 课包 / 单元 |
| ⑦ | 入库、回读、收尾 | 主流程 | 正式目录 + 全册清单 |

**为什么 ④⑥ 不默认分包**：④ 是纯机器活，8 单元并行约 2 分钟，发提示词、给权限、
收 12 文件、扫件验收的协调成本远大于省下的时间；⑥ 是 CPU 密集、且要回传 5–8 MB/课，
要单独算账。真正值得分出去的是 **②**——它要读懂语言、把多栏拦腰截断的句子按语义接回，
判断比机器时间值钱。详见经验手册 §2。

**谁是主流程**：负责 ①、③验收、④、⑤、⑥、⑦，以及 `status.json` 的**唯一写权限**。
分包只写自己 `unitNN/` 目录，不碰 `raw/`、`pages/`、`tasks/`、`冀教版/`、别人单元。

---

## 2. 新开一册书：起步 Checklist

照这个顺序准备，缺一项后面会卡：

- [ ] `raw/8b/课本.pdf` 入库，确认**自带文字层**（无需 OCR）；记录页数、大小
- [ ] 写 `raw/8b/版本核对.md`：确认版次、单元数、每单元板块数、开篇课标说明、旧版排除
- [ ] 实测**正文页定位规律**，导出 8 个 `pages/8b/unitNN.txt`
- [ ] `tasks/8b/数据契约.md` 按新册确认字段名、切分正则、音色表
- [ ] `tasks/8b/自检_课文整理.py`、`音频/自检.py`、`video/自检.py` 三份闸门副本就位
- [ ] 预生成 `tasks/8b/audio/data_unitNN.json` ×8（每行已带 `voice`，对方不用猜）
- [ ] `tasks/8b/提示词_8份.md` 单元号与路径全部写死，无占位符
- [ ] `results/8b/status.json` 初始化 8 个单元为 `pending`
- [ ] 渲染器**一份**（`渲染_unit01.py`），后续单元只复制改路径常量
- [ ] 正式目录名定死：`冀教版/冀教版{年级}{上|下}册({版本}版)/`

> **版本名别臆造**：电子版没收录版权页时，只写「2026春版」这类可佐证的口径，
> 不补月份、印次、ISBN。八下就是这么处理的。

---

## 3. 阶段① · PDF → 正文页纯文本

### 3.1 输入

`raw/8b/课本.pdf`（八下实测 13.5 MB / 152 页 / 自带完整文字层）。**只读，任何人不得修改。**

### 3.2 版本核对（必须先做，错了整册白干）

写进 `raw/8b/版本核对.md`，至少确认五项：

| 检查 | 八下实测 |
|---|---|
| 课标依据 | 《致同学》明确「2022 年版课标」 |
| 结构 | 「共八个单元，每单元主体六个部分」 |
| 目录 | 8 单元 × 6 板块，教材 P1–112 |
| 首单元首课 | U1 *Spring is coming!* / L1 *Planting trees* |
| 旧版标记 | 无「衔接三年级起点」、无 *Back to school*、无 Lessons 1~48 连号 |

后续闸门还会用**官方 PDF 逐句命中 ≥60%、词覆盖 ≥0.95** 再兜一次底；
命中率低于阈值直接判「版本不符」并阻断，不进入生产。

### 3.3 正文页定位规律（最值钱的一步）

```
单元扉页：U1 = PDF p5，U2..U8 依次为 p20/34/48/62/76/90/104（每单元 +14）
六个板块正文页 = 扉页 + 1 / 3 / 5 / 7 / 9 / 11
例 U1：p6 L1、p8 L2、p10 L3、p12 L4、p14 L5、p16 单元拓展
```

偶数间隔页是练习、语法、项目活动与自我评价，**不含语篇正文，不导出**。
单元扉页的 `Towards the end of this unit…` 学习目标也不导出。

### 3.4 导出格式

每单元一个 `pages/8b/unitNN.txt`，**每页前加分隔标记**便于回溯页码：

```
===== PDF p6 =====
<该页文字层，保持原顺序>
===== PDF p8 =====
...
```

共 8 个文件、48 个正文页。写 `pages/8b/README.md` 说明导出口径。

### 3.5 流转

`pages/` 对分包**只读**。它同时是阶段③「PDF 逐句命中率」校验的比对源。

---

## 4. 阶段②③ · 课文整理 + 逐句译文（分包）

### 4.1 发活

按 **unit 级**分发，一人一目录、零冲突。发的是
`tasks/8b/提示词_unitNN.txt` 的**整段文本**（不是文件），对方自己去仓库读白板：

```
读   tasks/8b/任务包_课文整理.md
     tasks/8b/数据契约.md（第 4–6 节必读）
     tasks/8b/dispatch.md 里自己那一行
     pages/8b/unitNN.txt
验   python tasks/8b/自检_课文整理.py unitNN
写   results/8b/unitNN/ 下恰好 3 个 JSON
```

**建议先只发 1 份试跑**，成了再发其余 7 份——失败只污染一个目录。

### 4.2 对方要做的判断（这是分包的真正价值）

- **只留语篇正文**：剔除练习题指令、A/B/C/D 选项、T/F、表格字段、词表、语法栏、
  配图说明、页眉页脚、单元扉页目标、书信的 `Dear …`/署名/`Date`/`Weather`
  （**正文照留**，包括 `What can I do?` 这类问句）
- **多栏 / VS 版式重排**：PDF 文字层会把右栏气泡甩到末尾，按对垒语义接回
  （主张→主张→反驳→反驳→收尾），**文字一字未改**
- **超 170 字符**按句末标点拆成朗读单元，避免竖版字幕折行溢出
- **表外人物**统一 NARRATOR，不硬凑分声
- **教材原字**（讲字形时的「鱼(fish)」「贩」）原样保留，在 `inferred` 声明 `allow_cjk`
- 所有推断、剔除、说话人判断、标题差异**逐条写进 `教材基准.json` 的 `inferred`**

> 「只剔指令，不剔正文动词」：`They loved to listen to the singing of the birds.` 是课文；
> 句首冠词 `A`（`A driver stopped…`）不是选项 A。这两条曾反复误判，已写进契约 §5.2。

### 4.3 三份 JSON

| 文件 | 内容 | 硬约束 |
|---|---|---|
| `教材基准.json` | `canonical[]` 官方逐句 + `page` + `inferred` | **`canonical` 与 `课文数据.lines[].text` 逐字完全一致** |
| `课文数据.json` | 6 课 × `lines[{role,text}]` | `role` 必须来自音色表；`lines` 非空 |
| `课文译文.json` | `items[{no,en,zh}]` 按**子句**逐条自译 | `en` 必须逐字等于切分正则切出的每一段 |

三份都 UTF-8、缩进 2、纯 JSON，**不要 Markdown 代码块、不要解释文字、不要夹带脚本**。

### 4.4 子句切分：唯一口径

译文粒度是**子句**，不是朗读单元，也不按语感断。渲染器、闸门、自检共用同一条正则：

```python
import re
SENT = re.compile(r'(?<=[.!?])\s+(?=[A-Z“"]I?)')
clauses = [s.strip() for line in lines
           for s in SENT.split(line["text"]) if s.strip()]
```

**按正则切，不按语义切**。易错点：

| 原文 | 结果 |
|---|---|
| `Jules G. Verne takes us on…` | 切 2 条（缩写点后跟大写，**期望行为**，别合并） |
| `“What are you doing here?” The giant…` | 切 2 条 |
| `Here it is. (He puts the packet…)` | **不切**，括号不在字符类里，舞台说明留同条 |

条数差 1，后面**全部整体错位**，画面不报错、只是慢半拍。unit06 英文一字不差，
就因 146/144 条切分不符被退回。

### 4.5 闸门验收（主流程）

用**唯一一份实现** `自检_课文整理.py`（对方提交前跑同一份副本），逐项验：

| 检查 | 标准 | 类型 |
|---|---|---|
| 结构 | 6 板块齐全、`role` 合法 | 硬错 |
| 一致性 | `canonical` 与 `lines[].text` 逐字一致 | 硬错 |
| 版本 | PDF 逐句命中 ≥60%、词覆盖 ≥0.95 | 硬错 |
| 中文混入 | 无中文；教材原字按 `allow_cjk` 豁免 | 硬错 / 豁免 |
| 拆句 | >170 字符能切必须切；切不动则折行 ≤12 行 | 硬错 / 提醒 |
| 译文 | 条数 = 正则子句数、`en` 逐条逐字相等、`no` 连续 | 硬错 |
| 清洁度 | 无练习题指令、表格字段、词表、页码残留 | 硬错 |

**不合格**：在该单元放 `REJECT.md`（判定 + **完整期望清单** + 最小改动 + 自检命令），
`status` 置 `rejected`。只改那 3 个 JSON 重交，不影响其他单元。
**通过之前不进合成**，脏数据不会污染成片。

**通过**：`status=accepted`，写 `clauses` / `translation_items` / `pdf_hit` / `word_cover`，
撤销旧 `REJECT.md`。八下最终 7 通过 / 1 退回（unit06 待重交译文）。

---

## 5. 阶段④ · 语音合成

### 5.1 输入（主流程预生成，别让对方整理）

`tasks/8b/audio/data_unitNN.json`：6 课 × `lines[{role,text,voice,sex}]`。
`voice` 已按音色表映射好，**每行照走，不自己挑、不按 role 猜**。

音色表（9 个 role → 5 种语音）：

| role | voice |
|---|---|
| NARRATOR / WANG MEI | `en-US-AriaNeural` |
| JENNY / LI LIN | `en-US-JennyNeural` |
| LI MING | `en-US-GuyNeural` |
| BRIAN / DANNY / SONG HUA | `en-GB-RyanNeural` |
| MS LIU | `en-GB-SoniaNeural` |

### 5.2 参数（写死，零猜测）

| 项 | 值 |
|---|---|
| 引擎 | `edge-tts==7.3.1`（微软神经语音），Python ≥3.9 |
| 语速 | `rate='-10%'` |
| 拼接 | 16 kHz 单声道 PCM 中间文件，**每条朗读单元后插 0.75 s 静音** |
| 响度 | `loudnorm=I=-17:TP=-1.5:LRA=11` |
| 编码 | `libmp3lame -q:a 2`；最终容器 **48000 Hz 单声道**（loudnorm 重采样，正常） |
| 重试 | 每句 4 次，退避 2/4/6 秒 |

### 5.3 标准命令

仓库根目录操作，跑的是**原样 `worker.py`**：

```
pip install edge-tts==7.3.1 imageio-ffmpeg
cp tasks/8b/audio/data_unit01.json data.json
python tasks/8b/audio/worker.py          # 产出 output/ 下 12 个文件
python tasks/8b/audio/自检.py unit01      # 全绿才收
```

把 12 个文件搬到 `results/8b/unitNN/audio/`：

```
U01_Lesson1.mp3  U01_Lesson1.timeline.json
... 共 6 课 × 2
U01_CX.mp3       U01_CX.timeline.json
```

### 5.4 `timeline.json` 是最关键契约

顶层 7 字段：`key / no / title / title_zh / kind / timeline[] / total`。硬规则：

- `timeline` 条数 = 该课 `lines` 条数；`text`、`role` 逐字一致（弯引号 `’` 不许改 `'`）
- `start[0]==0`、`start[i]==end[i-1]`、`end[i]>start[i]`
- **`end[i] = start[i] + 该句音频时长 + 0.75`**（静音必须真的拼进 MP3）
- `total == timeline[-1].end` ≈ MP3 时长（容差 1 秒）

> 渲染器用 `朗读时长 = (end−start) − 0.75` 反推每句发声长度。
> 少插半秒，整课字幕全程慢半拍，**不报错**。这是全项目最难查的一类问题。

### 5.5 主流程默认路径：Actions 中转

本机直连微软端点被出网代理拦截（实测 403 / WSS 502）。标准解法：

1. 建**临时中转仓库**（用完即删）
2. 推入原样 `worker.py` + `data.json`（= `data_unitNN.json` 副本）+ `tts.yml`
3. `workflow_dispatch` 一次跑完多个单元，产物落在中转仓 `out/`
4. 取回、跑闸门、写回主仓、删中转仓

八下 unit05–08 四个单元 271 句一次跑完，约 7.7 分钟。
**分包直连是可选加速，不是默认路径**；两条路产出的指纹必须一致。

### 5.6 加严验收（主流程）

在 `自检.py` 之外再验四项：

1. **句末 0.75s 窗口落在真实静音区间内**（用「窗口被静音段覆盖」，别按精确起点找——
   TTS 句尾自带停顿会与插入静音合并成长静音段）
2. `text`/`role` 同时对齐 `data_unitNN.json` 与 `课文数据.json`，零漂移
3. 指纹：48 kHz 单声道、62–68 kbps、`Lavf61.1.100`、−17 LUFS
4. `total` 与 MP3 时长偏差（实测 ≤0.042 秒）

八下最终 **8 单元 / 48 课 / 576 朗读单元，句末静音 576/576 命中**。

> **音频只用 `课文数据.json` 的 `lines`，完全不碰译文。**
> 所以 unit06 音频可以验收通过，但它的视频仍要等译文 144/146 修好——两者不冲突。

---

## 6. 阶段⑤ · 封面生成

每课**两张**，与视频同配色、同信息层级，不是互相拉伸：

| 用途 | 尺寸 | 文件名 | 版式 |
|---|---|---|---|
| 抖音竖版 9:16 | 1080×1920 | `封面.png` | 沿用八上 48 课同款：两行阶梯主标题、课次色块、课文名、三条特点 |
| 抖音横版 16:9 | **1920×1080** | `封面_宽屏.png` | **横向重新排版**：左栏主标题＋课文信息，右栏课次色块，底部教材信息 |

- 单元拓展显示 `EX / CULTURE`，其余显示 `LESSON NN / 第 N 课`
- 标题超宽用自动缩字号（实测 1100px 标题缩后排版正常）
- 重要文字放**中央安全区**，别贴边（平台在不同位置会二次裁切）
- 字体用随包 `wqy-microhei.ttc` + DejaVu 两款，不依赖系统字体

**补图不用重渲视频**：已有成片只补 `封面_宽屏.png` 时，纯生成 PNG 追加即可。

---

## 7. 阶段⑥ · 视频渲染

### 7.1 输入

```
tasks/8b/video/data_unitNN.json          6 课元信息 + 逐课译文（由三份 JSON 按 SENT 切片生成）
tasks/8b/video/fonts/                    三款字体，随包
results/8b/unitNN/audio/*.mp3            已验收音频
results/8b/unitNN/audio/*.timeline.json  已验收时间轴
```

`data_unitNN.json` 生成时必须断言：**每条 `en` 与子句切片逐字相等、每条 `zh` 非空、
总条数用尽 `items`**。八下 U7 实测 122/122、U8 99/99。

### 7.2 渲染器

**全册只有一份实现**。新单元的做法是复制 `渲染_unit01.py` → `渲染_unitNN.py`，
**只改 4 处路径常量**（`DATA` / `AUDIO_DIR` / `OUT_DIR` / 头部注释里的 key 示例），
版式函数 `make_bg / make_cover / make_cover_wide / paginate / build_ass / build_flow / wrap`
**逐字不动**。

```
python tasks/8b/video/渲染_unit08.py                  # 6 课全跑
python tasks/8b/video/渲染_unit08.py --only U08_CX    # 断后补单课
python 自检_unit08.py                                 # 6 课 × 4 文件
```

### 7.3 成片规格与版式

```
1080×1920 / 24fps / H.264 + AAC / ultrafast crf24 / yuv420p / +faststart
```

定稿版式六要素：**分页锚定、页内零位移、逐句点亮、蓝竖条贴齐文字墨迹、
横线上方译文条、头部⑤版**（只删 `Unit N …` 行，其余上提）。

每句字幕由 `timeline` 的 `(end−start)−0.75` 定位；静音检测拿真实句间停顿；
分页按 `PAGE_LIMIT=620` 累加折行高度，超了换页，页内不滚动。

### 7.4 依赖（两个不报错的坑）

- ffmpeg **必须带 `libass`**，缺了字幕整个不显示且不报错
- 字体用 `git clone/pull` 拉，**别用 REST 单文件下载** >1 MB 的 blob（会返回空内容却不报错）

### 7.5 长文本处理

- 英文长句：按 `wrap()` 实测折行，≤12 行放行。U7 第 6 课 215 字符单句折 10 行 = 820px，
  落在 962px 窗口内，抽帧确认完整
- 译文条 `zh_wrap`：≤44 字维持 22 字/行；**>44 字按总长均分两行 + `\fs28` 缩字号，绝不丢字**
  （旧版固定 `s[:22]+s[22:44]` 会静默截断，U7 那条 54 字译文就是这样少了尾巴）

### 7.6 自检（6 课 × 4 文件）

```
视频.mp4   分辨率/帧率/编码、全帧解码 0 错误、音画时长差 ≤1s、与 timeline.total 对齐
音频.mp3   sha256 与源逐字一致（原样复制，不重编码）
封面.png   1080×1920 PNG
封面_宽屏.png  1920×1080 PNG
ASS       译文事件数 = 子句数
```

**自检全过还要抽帧目视**：逐句点亮、蓝竖条、译文条、教材原字、长句折行，
这些"看得见"的东西没有 assert 能兜住。

### 7.7 耗时

渲染耗时 ≈ 成片时长 × 0.8，几乎只跟帧数走。一课 1～2 分钟，
全册 48 课串行约 60 分钟。本机 2 核已吃满，再开并行只会互抢核。

---

## 8. 阶段⑦ · 入库与全册收尾

### 8.1 正式目录

```
冀教版/冀教版八年级英语下册(2026春版)/第{N}单元/{第一课…第五课|单元拓展}/
    视频.mp4  音频.mp3  封面.png  封面_宽屏.png
```

- 单元用中文数字；`单元拓展` 单独一类，不硬编成「第六课」
- **每课恰好 4 个文件**，不塞字幕、文稿、压缩包
- `.srt` 与纯英文文稿留本地工作目录，按需取用

### 8.2 上传

走 `api.github.com` 的 Git Data API，**一课一 commit**：

```
blobs（4 个文件）
  → POST /git/trees 带 base_tree（保留仓库已有文件）
  → POST /git/commits（parents = 当前 main）
  → PATCH /git/refs/heads/main
```

凭证只从环境变量 `GH_TOKEN` 读，不写进脚本或文件。批量脚本带**状态文件**，
中断后重跑自动跳过已完成课次（幂等）。

**上传前二次核验这一份**：全帧解码 + 音画时长差 + 音频 sha256 与源一致 + 视频 >20 秒。
曾有一课被并发实例覆盖成 0.92 秒零流残件，就是靠这道复查兜住的。

### 8.3 状态更新

`results/8b/status.json` **仅主流程写**，改之前先读远端最新版本（别信本地缓存）。
每单元推进时更新：

```json
{
  "status": "accepted",
  "clauses": 122, "translation_items": 122,
  "pdf_hit": 0.919, "word_cover": 0.997,
  "audio": "accepted", "audio_submitted": true,
  "audio_source": "主流程 GitHub Actions / 分包（已验收）",
  "video": "accepted", "video_submitted": true,
  "video_source": "...", "video_note": "..."
}
```

状态机：`pending → claimed/submitted → accepted | rejected → ready → accepted`。
退回时附 `REJECT.md`；修复后撤销，不留在目录里。

### 8.4 全册收尾清单

- [ ] 全仓回读：每单元 **24 个文件**（6 课 × 4），宽屏封面 6 张
- [ ] 每课抽 1 个文件用 git blob 直读 + `ffprobe` 复核（时长、分辨率、全帧解码）
- [ ] 抽查 sha256：仓库 vs 本地，mp4 / 宽屏封面 / mp3 逐字一致
- [ ] 生成全册清单（标题 / 时长 / 译文数 / commit），jsDelivr CDN 抽查魔数
- [ ] `status.json` 全部 `accepted`，`note` 写明剩余遗留
- [ ] **删除中转仓库**；清理本地临时 mp4 / ASS / 音频副本
- [ ] **撤销对话里贴过的 token**，换最小权限凭证

---

## 9. 数据文件字典（谁产生、谁消费）

| 文件 | 产生 | 消费 | 备注 |
|---|---|---|---|
| `raw/8b/课本.pdf` | 人工 | ① | 只读，永不修改 |
| `raw/8b/版本核对.md` | ① | ③ | 版次判据、页码规律 |
| `pages/8b/unitNN.txt` | ① | ②③ | 只读，`===== PDF pNN =====` 分隔 |
| `results/8b/unitNN/教材基准.json` | ② | ③ | `canonical` + `inferred` |
| `results/8b/unitNN/课文数据.json` | ② | ③④⑦ | `lines[role/text]` |
| `results/8b/unitNN/课文译文.json` | ② | ③⑥ | `items[no/en/zh]` |
| `results/8b/unitNN/REJECT.md` | ③ | ② | 退回意见，修复后撤销 |
| `tasks/8b/audio/data_unitNN.json` | 主流程 | ④ | 预生成，每行带 `voice` |
| `results/8b/unitNN/audio/*.mp3` | ④ | ⑥⑦ | 原样复制进成品 |
| `results/8b/unitNN/audio/*.timeline.json` | ④ | ⑥ | **0.75s 静音硬契约** |
| `tasks/8b/video/data_unitNN.json` | 主流程 | ⑥ | 由三份 JSON 按 SENT 切片 |
| `results/8b/unitNN/video/<key>/×4` | ⑥ | ⑦ | 中间课包 |
| `冀教版/…/<课次>/×4` | ⑦ | 交付 | 正式成品 |
| `results/8b/status.json` | 主流程 | 全员只读 | 调度唯一真相 |

**三份闸门副本**（只读、只运行、不修改、不复制进提交）：

```
tasks/8b/自检_课文整理.py        阶段②③
tasks/8b/audio/自检.py           阶段④
tasks/8b/video/自检.py           阶段⑥
```

---

## 10. 数量核算（核数用）

以一册 8 单元为例：

| 项 | 数量 |
|---|---|
| 正文页 txt | 8 个文件 / 48 页 |
| 课文整理 JSON | 8 × 3 = 24 |
| 音频产物 | 8 × 12 = 96（48 mp3 + 48 timeline） |
| 中间课包 | 8 × 6 × 4 = 192 |
| **正式成品** | **8 × 6 = 48 课 / 192 文件** |
| 封面 | 48 竖版 + 48 横版 |
| commit | 每课 1 条 + 若干文档/状态提交 |

任何一个数对不上，先查是不是某单元卡在 `rejected` 或某课上传被中断。

---

## 11. 最小可跑命令序列

```
# ① PDF（本地，一次性）
python 提取正文页.py            → pages/8b/unitNN.txt
# 写 raw/8b/版本核对.md

# ②③ 发包 → 收件 → 验收（逐单元）
<发 tasks/8b/提示词_unitNN.txt>
python tasks/8b/自检_课文整理.py unitNN        # 闸门
python 复核_PDF命中.py unitNN                  # 版本兜底

# ④ 合成（主流程 / 中转仓库 Actions）
cp tasks/8b/audio/data_unitNN.json data.json
python tasks/8b/audio/worker.py
python tasks/8b/audio/自检.py unitNN
# 产物 → results/8b/unitNN/audio/（12 文件）

# ⑤⑥ 封面 + 渲染
python 生成_data_unitNN.py                    # 三份 JSON → data_unitNN.json，带断言
python tasks/8b/video/渲染_unitNN.py
python 自检_unitNN.py                          # 6 课 × 4 文件

# ⑦ 入库
python 入库_unitNN.py                          # 一课一 commit，幂等
python 全册回读.py                             # 24 文件/单元 + sha256 抽查
```

> `提取正文页.py / 复核_PDF命中.py / 生成_data_unitNN.py / 自检_unitNN.py /
> 入库_unitNN.py / 全册回读.py` 是**主流程本地脚本**，不入库；
> 入库的是它们的**产物**和对外公开的自检副本。

---

## 12. 与其余文档的关系

| 文档 | 看什么 |
|---|---|
| 本文 `项目流程_从PDF到成品.md` | 正向 SOP：每一步做什么、产物往哪走 |
| `docs/工程经验与排障手册.md` | 反向排障：症状速查、缺陷台账、环境限制、工程纪律 |
| `tasks/8b/数据契约.md` | 字段硬约定、切分正则、豁免规则、闸门标准 |
| `tasks/8b/README.md` | 分包协作白板：目录权限、铁律、状态口径 |
| `tasks/8b/audio/音频合成_任务包.md` | ④ 的参数与输出契约 |
| `tasks/8b/video/视频渲染_任务包.md` | ⑥ 的环境与输出契约 |
| `results/8b/status.json` | 当前每个单元的真实进度 |

> **已知口径漂移**：契约与音频任务包末尾仍写着「阶段④已开放分包」「三件套」，
> 那是早期快照。以本文为准：**④ 默认主流程 Actions、分包为可选；每课 4 文件**。
> 这两处待同步修订。

---

## 13. 一句话

**输入只有一份 PDF，输出只有一种课包；
中间每一步都留可回溯的文件、都过同一把尺子，谁都不用猜。**
