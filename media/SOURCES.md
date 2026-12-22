# 篮球测试素材

## GitHub 单路样本

本地使用 FFmpeg 完整解码，三段均为 H.264 + AAC。三者分别来自不同仓库，不构成同一场比赛的多视角记录。未确认视频本身有独立的再发布许可。仓库代码许可不能证明赛事画面可再发布。这些片段仅供本地技术测试，提交比赛或公开仓库时请替换为自行拍摄、已获授权的素材。

| 本地文件 | 来源 | 时长 | 分辨率 / FPS | 音频均值 |
|---|---|---:|---|---:|
| video0.mp4 | [abdullahtarek/basketball_analysis](https://github.com/abdullahtarek/basketball_analysis/blob/main/input_videos/video_1.mp4) | 3.94 s | 1280×720 / 30 | −91 dB，近静音 |
| video2.mp4 | [Basket-Analytics/BasketTracking](https://github.com/Basket-Analytics/BasketTracking/blob/master/resources/Short4Mosaicing.mp4) | 9.47 s | 1280×720 / 25 | −33.4 dB |
| video3.mp4 | [brettfazio/CVBallTracking](https://github.com/brettfazio/CVBallTracking/blob/main/sample_data/davis.mp4) | 5.94 s | 854×480 / 29.97 | −22.0 dB |

在项目根目录使用 PowerShell，按需执行以下命令获取缺失文件。

```powershell
curl.exe -fL https://raw.githubusercontent.com/abdullahtarek/basketball_analysis/main/input_videos/video_1.mp4 -o media/video0.mp4
curl.exe -fL https://raw.githubusercontent.com/Basket-Analytics/BasketTracking/master/resources/Short4Mosaicing.mp4 -o media/video2.mp4
curl.exe -fL https://raw.githubusercontent.com/brettfazio/CVBallTracking/main/sample_data/davis.mp4 -o media/video3.mp4
```
