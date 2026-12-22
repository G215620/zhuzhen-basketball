# 篮球数据集 v1

## 对象检测

本机目录为 `datasets/ebard-v1`。训练工具使用其中的 `data.yaml`。原始归档 `datasets/raw/ebard.zip` 保留不动。

数据来自 Gabriele Giudici 等的 [E-BARD 原始检测数据](https://huggingface.co/datasets/GabrieleGiudici/E-BARD-detection)，本机使用 [ilkinalis 整理的 Kaggle 包](https://www.kaggle.com/datasets/ilkinalis/ebard-basketball-detection)，该下载条目标注 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。沿用原有标注并进行以下改动。数据条目标注不能替代对原始赛事转播画面展示及分发范围的核查。

| 集合 | 比赛 | 帧 | 篮球 | 篮筐 | 球员 | 裁判 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| train | 48 | 1440 | 1196 | 1259 | 12255 | 3123 |
| val | 6 | 180 | 156 | 154 | 1556 | 374 |
| test | 6 | 180 | 144 | 152 | 1484 | 356 |
| 合计 | 60 | 1800 | 1496 | 1565 | 15295 | 3853 |

原始包中所有 60 个比赛编号跨集合出现，配置文件还交换了 val 与 test 路径。本地按比赛编号加固定前缀做稳定排序，按场重分。三组之间比赛编号及图片 SHA-256 互斥。8 个越界框裁到图内，1 个无效框被剔除，共 22209 个框。类别顺序为 0 篮球、1 篮筐、2 球员、3 裁判。每行使用 YOLO 的类别、中心横纵坐标、宽高，坐标相对图片尺寸归一化。模型输出 ID 与训练标签 ID 不能直接混用。

`frames.json` 记录每帧来源、比赛、分组、尺寸、摘要与框数，`summary.json` 记录清洗明细与统计。测试集仅用于最终评估。不能排除外部预训练模型曾见过这些比赛。场次代表真实比赛抽帧来源，不代表有 60 场完整录像。数据准备与训练是两项工作，本次未训练模型。

## 独立短片和事件

另从 [basketball_analysis](https://github.com/abdullahtarek/basketball_analysis/tree/main/input_videos) 和 [CVBallTracking](https://github.com/brettfazio/CVBallTracking/tree/main/sample_data) 收集 5 段比赛、2 段训练录像。每段位置见 `datasets/footage`，各自源链接和 SHA-256 见 [清单](../assets/footage.json)。原有“素材视频”中的三个 MP4 与原有 video0、video2、video3 字节相同，不另计入。衍生抖动、裁切、合成音轨样片不计为真实新比赛。

[事件表](../assets/events.json)记录 11 处动作，时间基为原始视频从零开始的解码帧号。start/end 为动作观察窗口（包含端点），frame 为定位参考帧，未保证精确到离手或入筐瞬间。made / missed 为目视命中 / 未中，unknown 为遮挡、截断等无法判断，na 为传球等不适用事件。AI 抽帧目视初标，未经人工复核，不能用作最终命中率真值。这些短片没有混入检测集，且未核实独立的再发布授权，限本地技术核验。原有 79 条球心标注仍在 evaluation/labels.json，单独保留。

## 复现与验收

在项目根目录使用项目解释器。新机器先按上面的来源下载数据包到 `datasets/raw/ebard.zip`，再运行 `python tools/prepare_data.py`。脚本校验原始包摘要、仅读取图片和标签、按临时目录构建，保留已有版本。录像清单列出每个文件的下载位置。完整校验命令为 `python tools/validate_data.py`，逐帧核验图片、清单、标注合法性、组间重复、类别计数、录像摘要及事件范围。

今后加入授权校园素材时，同一场不同机位及其剪辑版本共享比赛 ID。保留原始录像哈希、机位、采集时间、授权范围、标注者、复核状态。建议将新球场整场留作外部测试，禁止从同场随机拆帧。
