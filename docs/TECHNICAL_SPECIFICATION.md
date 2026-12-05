# 天空树技术规格

本规格按实际归档、原生场景记录、导出报告和媒体文件整理，适用于 V1–V7 的交付说明。逐版数据位于 [specs](specs)，来源文件及其 SHA-256 记录在各版 JSON 的 `evidence` 中。2026 年 12 月 5 日补充文档时没有改写原始工程 ZIP，也没有重新运行建模和全量渲染。

## 运行与交付边界

| 用途 | 条件 | 入口与边界 |
| --- | --- | --- |
| 编辑原生工程 | 原始工程由 Blender 4.3.2 制作 | 解压后打开 `SkyTree_Master.blend`；V2 打开 `checkpoints/05_V2_Before_Spatial_Repair.blend` |
| V2 恢复产物 | Blender 5.3.0 执行恢复 | 检查点、派生 GLB 与重新渲染的概览分别记录来源，不代替缺失的原始 V2 ZIP |
| 单文件漫游 | 支持 WebGL 2 的浏览器 | 包根目录 `SkyTree_Local_Viewer.html`；V5–V7 内嵌手机档分区，其他画质需本地网站 |
| 四档本地网站 | V5–V7 完整 ZIP + Python 3.11+ | 包根目录运行 `python site_source/scripts/serve_local.py --package . --version V7 --port 8765`；版本号对应实际包 |
| 仓库维护工具 | Python 3.11+，标准库 | `tools/release.py`、`tools/publish_releases.py`；不要求安装 Blender |
| 完整离线素材 | 对应版本 Release 工程 ZIP | Git 中主要保存可审阅文本与预览；`.blend`、GLB、完整影片和原尺寸图通过 Release 分发 |

Blender 的较新版本可能改变程序材质、渲染器与 API；本仓库没有完成所有版本组合的兼容性测试。未设定未经实测的最低显卡、内存或手机型号要求。

## 坐标、尺度与导航

- 米制。Blender Z 向上，glTF Y 向上，坐标变换为 `(x, y, z) → (x, z, −y)`。
- V7 Ultra GLB 的主树实际几何极值：水平宽 33.79 m、深 34.71 m、垂直跨度 34.78 m。数值来自 [proportions_v7.json](../SkyTree/releases/V7/project/proportions_v7.json)，不是碰撞体尺寸。
- V5–V7 浏览器采用共享单层高度场与固定障碍，按主树、室内、院落、远景分区加载。地面活动室可进入；上部树屋主要从外部观察，未实现通用多层室内寻路。
- 浏览器静态 PBR、局部补光、金光过渡与 Blender 原生程序材质／体积效果存在差异。V7 网页灯光使用近似响应，不等同于原生全局照明。

## 历史版本规格矩阵

| 版本 | 原生物件 / 网格物件 | 时间线 | 原生路线 | 基础 GLB 字节数 | 交付定位 |
| --- | ---: | --- | --- | ---: | --- |
| [V1](releases/v1.md) | 5,728 / 4,738 | 24 fps | 2001–2720，30 秒 | 10,208,268 | 首次完整交付，单档 GLB |
| [V2](releases/v2.md) | 不沿用后续版本统计 | 恢复报告未重测 | 保留检查点 | 14,911,548 | 恢复交付，原始 V2 整包缺失 |
| [V3](releases/v3.md) | 8,189 / 7,093 | 60 fps | 5001–7400，40 秒 | 23,409,708 | 木体、入口、通道与院落修补 |
| [V4](releases/v4.md) | 8,693 / 7,543 | 60 fps | 5001–7400，40 秒 | 26,197,484 | 枝叶层级、木构与室内 |
| [V5](releases/v5.md) | 3,691 / 2,542 | 60 fps | 5001–7400，40 秒 | 13,392,792 | 暖色画风，四档和分区加载 |
| [V6](releases/v6.md) | 3,962 / 2,665 | 60 fps | 5001–7400，40 秒 | 36,356,312 | 浓荫、田园室内和分层材质 |
| [V7](releases/v7.md) | 4,321 / 2,961 | 60 fps | 5001–7400，40 秒 | 31,719,208 | 从 V5 延伸低冠与全冠金光 |

物件数量来自最终原生记录；GLB 三角面是实际导出的另一种统计，不与原生网格多边形数混用。V4 `release_info.json` 沿用 V3、V6 沿用 V5 的字段，识别时优先使用本版 `native_scene_vN.json` 和 `release_notes_vN.json`。旧标签表示归档发布位置，不承诺是当时制作时的开发提交。

## V7 四档模型

| 画质 | 三角面 | 主树叶片 | 完整 GLB 字节数 | 纹理边长 |
| --- | ---: | ---: | ---: | --- |
| mobile | 423,203 | 22,883 | 19,024,544 | 常规材质 256 px，画像 256 px |
| standard | 693,151 | 28,239 | 31,719,208 | 常规材质 512 px，画像 512 px |
| high | 1,038,001 | 33,037 | 47,130,288 | 常规材质 1024 px，画像 512 px |
| ultra | 1,528,792 | 33,789 | 68,620,588 | 常规材质 1024 px，画像 512 px |

来源：[实际导出报告](../SkyTree/releases/V7/project/reports/v7/runtime_asset_report.json)。这里的字节数是完整 GLB，不是首次分区下载量。手机 30 fps、PC 60 fps 为设计目标，没有被表述为所有设备已达到的测量结果。

## 环境、动画与媒体

V7 原生工程保存 Eevee Next、1920 × 1080 默认输出与 60 fps 时间线。`ENV_Control` 支持昼夜、季节、云雾、风、降雨、降雪、覆雪、湿润和金光；`illustration_finish`、`surface_noise_filter` 只影响原生渲染像素。完整参数、范围与操作见[原生手册](../SkyTree/releases/V7/project/README.md)。

| V7 预设 | 帧 | V7 演示段 | 帧范围 |
| --- | ---: | --- | --- |
| Film_Base / Spring_Morning | 1 / 101 | 昼夜 | 2501–3101 |
| Summer_Day / Autumn_Sunset | 201 / 301 | 四季 | 3251–3851 |
| Winter_Snow / Clear_Night | 401 / 501 | 全冠金光 | 4001–4601 |
| Cloudy_Day / Mist_Morning | 601 / 701 | 第一人称原生路线 | 5001–7400 |
| Rain_After / Film_LightsOn | 801 / 901 | 雨至雨后 | 7501–8101 |

| V7 实际交付媒体 | 规格 | 表现方式 |
| --- | --- | --- |
| 6 张主视角 | 1920 × 1080 | Cycles，64–128 样本 |
| 10 张预设 | 640 × 360 | Cycles，同机位对比 |
| 4 张正交结构图 | 1280 × 960 | Workbench 中性灰 |
| 漫游影片 | 1280 × 720，12 fps，20 秒 | Workbench 材质色，非完整光照美术片 |
| 3 段变化影片 | 640 × 360，12 fps，每段 4 秒 | Cycles，昼夜／四季／金光 |
| 2 张 8K 静图 | 7680 × 4320 | 结构图与 Cycles 美术图各一张，另附缩图 |

8K 表示静图像素尺寸。部分图通过原生视锥分块渲染后原尺寸拼合，未使用升频；拼缝和 Glare 的限制见[生产记录](../SkyTree/releases/V7/project/render_production_v7.json)。V3/V4 的保存输出设置不能被当作所有成品媒体的实际规格；每版 JSON 列出 ZIP 中真实存在的 PNG 尺寸与视频记录。

## 参考、已知限制与核验方法

V7 活动室参考《摩尔庄园》电视动画《谁动了神奇笔》的 TV007–TV009；可见家具与配色有画面依据，遮挡结构、背面和尺度含工程推定，全冠金光是设计扩展。[参考映射](../SkyTree/releases/V7/project/references/reference_mapping_v7.json)区分可见证据与推定；[来源与权利说明](ATTRIBUTION.md)说明素材边界。

`python tools/release.py check` 检查七版身份、规格证据、源码快照、图像摘要与维护文档链接；`verify` 另外校验整个 ZIP 及包内文件。它们属于仓库与归档完整性检查，不代表 Blender 重开、全部场景碰撞、手机性能或完整渲染验收。远端发布检查见[发布流程](RELEASING.md)。
