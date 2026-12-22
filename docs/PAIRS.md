# 逐帧双机素材库

运行 main.py，点击“双机素材”，选择片段再点击“载入双机剪辑”。程序会同时读取 A.mp4 和 B.mp4，填入时差 0 秒和时长 10 秒。点击“开始自动剪辑”后查看复盘。无需训练模型或重新下载素材。

也可双击 datasets/court-pairs/index.html，用浏览器同步播放、逐帧查看，或筛选“有投篮标注”。点击事件可定位至其前 2 秒。离线拷贝时带上整个 court-pairs 文件夹。

## 推荐先试

| 片段 | 用途 |
| --- | --- |
| AP_184830 | 职业比赛，本机自动剪辑实测切换 1 次 |
| EP_0270 | 球队训练，本机自动剪辑实测切换 2 次 |
| AP_183400 | 原始标注在 6.65 秒记录三分，得 3 分 |
| AP_184930 | 原始标注在 3.35 秒记录上篮，得 2 分 |
| AP_185120 | 原始标注在 4.70 秒记录三分，得 0 分，同一事件有篮板标签 |

## 规模与边界

- 01_APIDIS 共 36 组，来自同一场职业比赛，覆盖四节。按拍摄时钟 HHMMSS 命名。原始相机提供独立的帧时间戳，按最近帧重采样为 800×600。个别源帧会复用，各组记录的双机采集时间差第 95 百分位最高 47 毫秒，最大值 94 毫秒。时差填 0 表示导出时间轴已经对齐。
- 02_EPFL 共 35 组，来自同一次球队训练。编号是相对起点秒数，按同步帧号从四路机位中择取两路有运动的画面，分辨率 360×288。跳过了与旧示例可能重复的开头 20 秒。
- 两类共 71 个互不重叠的 10 秒窗口，单路时间合计 11 分 50 秒。每组两台独立相机，无音频，H.264 MP4，每秒 25 帧，每个文件 250 帧。机位视野有差别，部分时刻只有一路能看到球。适合选镜与时间对齐研究，不适合音轨同步测试。两次拍摄不能视作 71 场独立比赛，同场片段应保持在同一数据划分中。
- pairs.csv 和 pairs.json 记录文件、机位、时差、SHA-256 与动作标签。audit 内有抽帧拼图及逐帧匹配记录。events.csv 的 30 行动作标签中包含 11 次投篮，来自 APIDIS 官方 XML 的 Clock-event 时间戳及子项，second 是相对片段起点的秒数，score 是原标注分值。标签未覆盖的视频不代表没有动作。原标注不保证事件恰好发生在某一帧或在两路都可见。未给训练片段推测动作标签。

## 来源与复现

- [APIDIS 项目与使用说明](https://ispgroup.gitlab.io/code/apidis/) · [机位 1–4](https://www.kaggle.com/datasets/gabrielvanzandycke/apidis-videos-part-1) · [机位 5–8](https://www.kaggle.com/datasets/gabrielvanzandycke/apidis-videos-part-2) · [配套索引及比赛事件](https://www.kaggle.com/datasets/gabrielvanzandycke/apidis-metadata)。限非商业视频信号处理研究，论文和演示请注明 APIDIS 项目。
- [EPFL CVLab 多机位 Basketball 数据](https://www.epfl.ch/labs/cvlab/data/data-pom-index-php/)。本地仅作研究。比赛公开展示及分发前，核对两套原始资料的许可和赛事要求。作品请区分公开素材、原始事件标注和团队的选镜结果。
- 本机原始 ZIP、IDX、四节 XML 和 match5-c0 至 c3 的 AVI 位于 datasets/court-pairs-source/raw。work 为转码缓存。仅在需要从本机源文件重建时，使用项目解释器先执行 `python tools/build_pairs.py ep ap`，再执行 `python tools/index_pairs.py`。后者逐个解码、核对总帧数、校验摘要并重建索引。原始数据、成品和缓存均保留在本机，不随 Git 分发。
