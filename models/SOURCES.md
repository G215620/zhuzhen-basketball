# 篮球检测权重

## 当前适配的 YOLOX-S

- [ortizeg/basketball-yolox-s-800 模型卡](https://huggingface.co/ortizeg/basketball-yolox-s-800) 标明 Apache-2.0。固定修订为 [0f420424e1f7574a471d8d7ff0ef20c83f2c1f24](https://huggingface.co/ortizeg/basketball-yolox-s-800/tree/0f420424e1f7574a471d8d7ff0ef20c83f2c1f24)。原始 ONNX 为 35,902,341 字节，SHA-256 为 `dc5a5afe11ac75ba9c80f1975cb1f7dc8bc738a6a37a8a4ecfb78fa196b3b425`。
- 安装根目录的 requirements.txt 后，可在项目根目录运行 `python models/download.py` 分段下载并校验。模型已存在且摘要匹配时不会重复下载。代码默认读取本地模型，推理不上传视频。
- [训练集说明](https://github.com/ortizeg/object-detection-eval/blob/main/docs/dataset.md) 记录训练图来自三个 NBA 转播场次，数据集标注为 CC BY 4.0。与校园随手拍、低清远景的视频差异较大。模型卡未给出该权重的篮球测试集分数。
- 预处理采用 BGR、原始像素范围、左上角对齐、填充值 114，float32 NCHW 形状为 1×3×800×800。输出为 1×13125×15，每行包含解码后的中心、宽高、目标置信度和十个类别分数。
- [原始类别表](https://github.com/ortizeg/object-detection-eval/blob/main/benchmarks/basketball/conf/taxonomy/raw10.yaml) 的 0 和 1 合为球，3 至 7 合为球员，9 为篮筐。忽略 2 号球衣号码与 8 号裁判。项目内部 ID 依次为 32、0、33。球在篮筐中的图像检测没有经过投篮事件判定。
- 本项目新增的是本地推理、映射和处理流程，未自行训练该权重。若将权重打包分发，请保留适用的 [Apache-2.0 许可文本](https://www.apache.org/licenses/LICENSE-2.0) 及相关声明，并另行检查素材展示授权。

## 仅供比较的研究权重

另有 [aiden-guan/courtvision 的 nba-student.onnx](https://github.com/aiden-guan/courtvision/blob/581f67e82c9e271751baffb62046cee4e1e94902/courtvision/server/static/nba-student.onnx)，SHA-256 为 `90337566bb352ddb7ac97df952ec2ad0fd4d4349564de1d0636983e16bf54ec1`。仓库标示为[仅研究与评估用途](https://github.com/aiden-guan/courtvision/blob/581f67e82c9e271751baffb62046cee4e1e94902/models/research/README.md)，未接入当前流程，也不由下载脚本获取。请勿随产品打包分发。

## 通用模型

yolox.onnx 来自 [OpenCV Zoo YOLOX](https://github.com/opencv/opencv_zoo/tree/main/models/object_detection_yolox)，原模型文件名为 object_detection_yolox_2022nov.onnx。两份模型权重未修改，附 [Apache-2.0 许可](Apache-2.0.txt)。
