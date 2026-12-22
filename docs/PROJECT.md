# 工程与来源核查

## 产品和工程边界

逐帧 VisionCourt 面向拍摄人手有限的校园球队。以两台设备已拍好的文件为输入，提供本地选镜、对照回看、防抖和候选片段。图标由取景框和篮球构成，橙色标识当前操作。桌面版支持拖入、静音预览、换机位、拖动定位和导出后回看。未实现手机同步录制、实时直播和自动计分。

| 文件 | 负责内容 |
| --- | --- |
| main.py、app.py、启动逐帧.cmd | 统一入口、兼容旧快捷方式、优先本地虚拟环境 |
| studio/window.py、widgets.py、style.qss | 窗口、交互、视频预览、可缩放主题 |
| studio/jobs.py | 参数校验、无 shell 子进程、本地任务目录及日志 |
| studio/library.py | 已完成任务、数据框叠加、事件跳转 |
| director.py、stabilize.py、shots.py | 原有三个处理流程，可独立调用 |
| inference.py、vision.py、balltrack.py、sync_audio.py | 检测推理、轨迹、同步与镜头决策 |
| viewer.py | 可在浏览器本地打开的时间轴复盘页 |
| tools/prepare_data.py、tools/validate_data.py | 按比赛划分、清洗、校验和追溯 |

使用 `python main.py --check` 可以核对实际解释器、依赖与示例文件。本机虚拟环境已安装完整锁定依赖，独立运行时不再优先引入旧的 .deps / .ort。旧目录保留给本机原版脚本。studio.local.json 仅用于本机，设备 1 通过两套模型首帧检查，默认设备 0 曾出现数值不一致。每次启用 DirectML 仍按原程序核对首帧，异常时回退 CPU。首帧通过不能保证所有视频都一致。

## 上游归属与可复核证据

团队确认 H11-22/zhuzhen-basketball 为团队自己的仓库。上游链接为 [GitHub 原始版本](https://github.com/H11-22/zhuzhen-basketball/tree/c1929cad1552d7d4e42795b55d947b72e814791a)。GitHub API 返回 fork=false、默认分支 main、license=null。查询到初始提交 7b2cd5e 和源快照 c1929ca，署名均为 H11-22。未见仓库级 LICENSE。此信息无法单独验证个人贡献比例、第三方授权、既往参赛情况或是否符合大赛原创性要求。

原始 ZIP 摘要为 `f1ad369a53d258f74c3c78a416dd3bd31422b8e27ca13d1141d3842aa38cc878`。修改前核对 ZIP 内全部文件与本地对应文件，差异为零。Git 直连未成功，当前本地历史从核对后的归档快照开始，标签为 `upstream-archive-c1929ca`。本地分支 `feature/visioncourt-studio` 记录本轮工作。用 `git diff upstream-archive-c1929ca HEAD --stat` 查看范围。未上传代码或数据。本地导入提交不等于上游提交，后续合并需先恢复上游历史，避免强推。

## 成果说明

- 既有团队工作包括本地处理管线、音频同步、跟踪与自动选镜、候选导出及复盘。原来已存在的功能不应计作本轮新开发。
- 本轮由 AI 辅助开发了入口、Qt 界面、任务调度层、原创矢量图标、数据治理工具、浏览和事件索引、测试及文档。建议保留本次对话、团队评审与修改记录。
- 使用 OpenCV、NumPy、FFmpeg、Qt for Python、ONNX Runtime、公开 YOLOX 及篮球专项权重，未自行训练权重。模型说明见 [来源清单](../models/SOURCES.md)。发布或打包时逐项核对依赖、模型及媒体许可，保留相应声明。
- 数据来自公开资料，详细来源见 [数据说明](DATA.md)。没有团队实拍录像，没有将预训练模型输出作为新人工真值，未验证真实校园场景的泛化效果。
