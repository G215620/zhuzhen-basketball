# 逐帧 VisionCourt

本地篮球影像工作台。用两个机位拍摄同一场球赛，自动选择画面并导出连续视频。复盘页同步展示机位对照、评分和切镜时间轴。也支持单机防抖和投篮候选提取。

**[下载 Windows 免安装版](https://github.com/G215620/zhuzhen-basketball/releases/latest/download/VisionCourt-Windows-x64.zip)**　·　[全部版本](https://github.com/G215620/zhuzhen-basketball/releases)

## Windows 10 / 11 x64

1. 下载上面的 `VisionCourt-Windows-x64.zip`，完整解压到可写目录。
2. 双击 **启动逐帧.cmd**。便携版附带 Python、模型及依赖，默认使用 CPU。
3. 拖入同场的两段录像，点 **开始自动剪辑**。两路没有共同音轨时，请填写同一动作在 B 和 A 中的时间差。已同步时填 0。
4. 结束后点 **查看复盘**。自动成片保存在 `results/run_*/director.mp4`，交互复盘页为同一目录的 `index.html`。

## 暂时没有录像

确认符合 [EPFL CVLab 的使用条件](https://www.epfl.ch/labs/cvlab/data/data-pom-index-php/) 后，可在便携版中双击 **获取双机研究样例.cmd**。脚本从原站下载四路球队训练视频，校验文件并在本地生成 35 组双机片段。请留出 2 GB 空间，下载和转码完成后重新打开程序，点“双机素材”选片。已有队内素材库时无需重复执行。

公开版没有打包第三方比赛、训练录像、数据集和历史成片。需要完整队内库时，可从团队内部副本复制 `datasets/court-pairs` 和 `datasets/ebard-v1` 到相同相对位置。71 组双机片段涉及一次职业比赛和一次训练，不能按 71 场独立比赛统计。投篮候选须人工复核。视频只在本机分析。

## 开发

GitHub 的 Code → Download ZIP 是源码。使用 Python 3.12 x64，在项目根目录运行以下命令。已有便携版的开发者也可直接用 PyCharm 打开解压目录，选择 `runtime/python.exe` 解释器。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock-windows.txt
.\.venv\Scripts\python.exe fetch_samples.py --model-only
.\.venv\Scripts\python.exe models/download.py
.\.venv\Scripts\python.exe main.py
```

使用 `python -m unittest discover` 执行测试。部分测试需要本地研究视频或 Node.js。项目基于团队仓库 [H11-22/zhuzhen-basketball](https://github.com/H11-22/zhuzhen-basketball) 的源码快照开发。模型、第三方组件和素材各自遵循原始许可。

[模型说明](models/SOURCES.md) · [双机配对](docs/PAIRS.md) · [数据来源](docs/DATA.md) · [项目记录](docs/PROJECT.md)
