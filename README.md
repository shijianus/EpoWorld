# EpoWorld · 天空树

![仓库检查](https://github.com/shijianus/EpoWorld/actions/workflows/check-repository.yml/badge.svg)
[![最新发布](https://img.shields.io/github/v/release/shijianus/EpoWorld)](https://github.com/shijianus/EpoWorld/releases/latest)

天空树是参照《摩尔庄园》电影与电视动画搭建的 Blender 三维场景。你可以沿院落小路走进树下的活动室，也可以打开原生工程，调整树冠、天气、家具和灯光。当前版本 **V7** 保留 V5 的折叠叶形，把低冠延伸到主干，并为整棵树加入渐变金光。

![V7 环境全景，可见巨树、树屋、院落和外围小路](docs/assets/v7/overview.webp)

[下载 V7 完整工程（ZIP，517.4 MiB）](https://github.com/shijianus/EpoWorld/releases/download/skytree-v7/SkyTree_Blender_Complete.zip) · [历史版本与下载](CHANGELOG.md) · [完整图集](docs/gallery.md)

[快速开始与排错](docs/GETTING_STARTED.md) · [完整技术规格](docs/TECHNICAL_SPECIFICATION.md) · [仓库架构](docs/ARCHITECTURE.md) · [文档导航](docs/README.md)

## 功能与交付

- **原生三维场景**：巨树、树屋、地面活动室、院落与外围小路；保留建模脚本、参数、参考映射和制作记录。
- **环境与金冠**：原生工程提供十种预设，以及昼夜、四季、降水和全冠金光动画；浏览器提供适合实时展示的近似效果。
- **网页与离线查看器**：V5–V7 提供四档 GLB 与分区加载，离线单页内嵌手机档；桌面和触屏均有操作入口。
- **完整历史交付**：V1–V7 各自拥有规格、实图、源码快照与独立下载；V2 明确作为检查点恢复版。

Git 保存可审阅源码和文档；完整 `.blend`、GLB、离线 HTML、原尺寸图像与影片在各版 Release 中。直接克隆仓库后，使用下方的 `restore` 恢复完整运行包。

## 打开工程

1. 下载并解压上方的完整工程。手工核验时，用 `Get-FileHash -Algorithm SHA256 SkyTree_Blender_Complete.zip`（PowerShell）或 `sha256sum SkyTree_Blender_Complete.zip`（Linux）与 [V7 校验文件](https://github.com/shijianus/EpoWorld/releases/download/skytree-v7/SkyTree_Blender_Complete.zip.sha256) 比对。
2. **直接漫游**：用支持 WebGL 2 的浏览器打开包根目录的 `SkyTree_Local_Viewer.html`。单文件内嵌手机档四个分区，可离线使用。桌面用 WASD 移动、鼠标转头，手机用摇杆与拖动。
3. **编辑模型**：用 Blender 打开 `SkyTree_Master.blend`。第 1 帧是基准状态，第 901 帧是金冠预设。要在其他软件使用静态几何，可导入 `exports/SkyTree_Base.glb`，对应 PC 普通档。
4. **比较四档画质**：在解压后的工程根目录运行以下命令，再打开 [本地查看器](http://127.0.0.1:8765/viewer.html)。按 Ctrl+C 停止服务。

```sh
python site_source/scripts/serve_local.py --package . --version V7 --port 8765
```

## V7 技术规格

制作环境为 **Blender 4.3.2**；浏览器需要 **WebGL 2**；仓库工具需要 **Python 3.11+**，无需第三方 Python 包。更高 Blender 版本的全部兼容性、所有手机的性能尚未逐项验证。[软件条件、坐标、动画与媒体边界](docs/TECHNICAL_SPECIFICATION.md)

| 项目 | 交付规格 |
| --- | --- |
| 原生工程 | Blender 4.3.2，Eevee Next，默认输出 1920 × 1080，时间线 60 fps |
| 坐标与尺度 | 米制，Blender Z 向上、glTF Y 向上。Ultra GLB 中全树宽 33.79 m、深 34.71 m、垂直跨度 34.78 m |
| 几何 | 4,321 个物件，含 2,961 个网格物件。主树共 33,789 片叶，其中 23,261 片为 V7 新增 |
| 环境与漫游 | 10 个原生环境预设，支持昼夜、四季、降水和全冠金光。第一人称原生路线位于第 5001–7400 帧，约 40 秒 |
| 浏览器 | WebGL 2。按主树、室内、院落与远景分区加载；导航使用单层高度场与固定障碍，上部树屋可从外部观察 |
| 成品媒体 | 6 张 1080p 主视角、10 张同机位预设图、4 张正交结构图、2 张 7680 × 4320 静图和 4 段影片。漫游影片为 1280 × 720、12 fps、20 秒 |

| GLB 画质 | 三角面 | 主树叶片 | 完整 GLB 字节数 | 查看器帧率目标 |
| --- | ---: | ---: | ---: | ---: |
| 手机 | 423,203 | 22,883 | 19,024,544 | 30 fps |
| PC 普通 | 693,151 | 28,239 | 31,719,208 | 60 fps |
| PC 高 | 1,038,001 | 33,037 | 47,130,288 | 60 fps |
| PC 超高 | 1,528,792 | 33,789 | 68,620,588 | 60 fps |

四档数据来自实际导出。查看器帧率是设计目标，设备实测帧率会随硬件和画布尺寸变化。完整程序材质、体积天气与原生动画保存在 `.blend` 中。[分档导出报告](SkyTree/releases/V7/project/reports/v7/runtime_asset_report.json) · [几何测量](SkyTree/releases/V7/project/proportions_v7.json) · [成品媒体记录](SkyTree/releases/V7/project/reports/v7/completed_delivery_media.json)

| 主活动室 | 全冠金光 |
| --- | --- |
| ![V7 主活动室，可见沙发、中央木桌和板面](docs/assets/v7/interior.webp) | ![V7 金冠状态，主树叶片整体转为金黄色](docs/assets/v7/golden.webp) |

活动室依据《谁动了神奇笔》同集的 TV007–TV009 三帧重建。家具的可见位置与配色有画面依据，树腔尺寸和背面结构属于工程推定；金冠是本项目的设计扩展。上图取自 V7 发布包内的实际渲染。[参考映射](SkyTree/releases/V7/project/references/reference_mapping_v7.json) · [原图路径、尺寸与 SHA-256](docs/assets/media.json)

## 历史版本与实图

| 版本 | 主要变化 | 包类型与规格 |
| --- | --- | --- |
| [V7](docs/releases/v7.md) | 33,789 片叶、低冠下延、同集动画室内与全冠金光 | 原始包 · [实际规格](docs/specs/v7.json) |
| [V6](docs/releases/v6.md) | 36,826 片叶、连续浓荫与田园陈设 | 原始包 · [实际规格](docs/specs/v6.json) |
| [V5](docs/releases/v5.md) | 暖色漫画、10,528 片叶、四档与地面导航 | 原始包 · [实际规格](docs/specs/v5.json) |
| [V4](docs/releases/v4.md) | 枝叶层级、木构与主活动室 | 原始包 · [实际规格](docs/specs/v4.json) |
| [V3](docs/releases/v3.md) | 木体、入口、室内通道与院落修补 | 原始包 · [实际规格](docs/specs/v3.json) |
| [V2](docs/releases/v2.md) | 修补前检查点与查看器恢复 | 恢复包 · [实际规格](docs/specs/v2.json) |
| [V1](docs/releases/v1.md) | 首次完整场景与十组原生环境预设 | 原始包 · [实际规格](docs/specs/v1.json) |

| V1 首次交付 | V4 枝叶层级 · Workbench 材质色 |
| --- | --- |
| ![V1 原包环境全景](docs/assets/history/v1.webp) | ![V4 原包 Workbench 环境全景](docs/assets/history/v4.webp) |

| V5 暖色树冠 | V6 田园活动室 |
| --- | --- |
| ![V5 原包环境全景](docs/assets/history/v5.webp) | ![V6 原包田园室内 Cycles 渲染](docs/assets/history/v6-interior.webp) |

以上均来自对应归档，各自机位与渲染方式不同。每版 Release 另附 `SkyTree_VN_Release_Docs.zip`，集中提供说明、规格、来源清单和预览。原始工程包继续使用原来的下载地址和 SHA-256。V4、V6 的原包元数据遗留问题已在版本页说明。

## 从 Git 检出恢复指定版本

Git 保存脚本、报告、版本索引和预览图。完整的 `.blend`、GLB、离线 HTML 与原尺寸媒体随各版 Release 的 ZIP 分发。仓库工具使用 Python 3.11 或更高版本的标准库：

```sh
git clone https://github.com/shijianus/EpoWorld.git
cd EpoWorld
python tools/release.py list
python tools/release.py check
python tools/release.py restore V7
```

`restore` 优先使用已存在的对应 ZIP，否则下载并校验整包与包内文件，默认写入 `.local/skytree/V7/project/`。把版本号换为 `V1`–`V6` 即可恢复旧版。已有下载可单独运行 `python tools/release.py verify V3 --archive SkyTree_Blender_Complete_V3.zip`。**V2 是检查点恢复版**，包含保存的原生场景和重新导出的模型。[各版本说明](CHANGELOG.md)

## 仓库导航

| 位置 | 内容 |
| --- | --- |
| [版本变更与下载](CHANGELOG.md) · [机器可读目录](SkyTree/releases/catalog.json) | V1–V7 的版本差异、ZIP 名称、字节数与 SHA-256 |
| [工程文档与制作脚本](SkyTree/releases/V7/project) | V7 原始交付中的文本文件。工程手册里的模型、视频等相对路径以解压后的包根目录为准 |
| [早期建模脚本](SkyTree/package/scripts) · [影视参考索引](SkyTree/package/references/mole_film_animation_scenes) | 建模起点以及参考素材的原始出处 |
| [版本工具](tools) · [维护说明](CONTRIBUTING.md) | 校验归档、恢复工程、维护版本页和预览 |
| [七版源码快照](SkyTree/releases) · [架构](docs/ARCHITECTURE.md) | 按原包保留可审阅文本，逐文件记录字节数与摘要 |
| [技术规格](docs/TECHNICAL_SPECIFICATION.md) · [发布流程](docs/RELEASING.md) | 逐版数据来源、运行边界、Release 同步与远端验证 |
| [工作区补充包](https://github.com/shijianus/EpoWorld/releases/download/skytree-v7/EpoWorld_Workspace_Supplement.zip) | 80 个早期制作文件，含中性材质底模、检查图与参考资料 |
| [网站重建说明](SkyTree/releases/V7/project/site_source/README_RECONSTRUCTION.md) · [原始展示站](https://skytree-blender-studio-20261130.myteam-2246.chatgpt.site/) | 本地运行与原站入口 |

## 维护与许可

本地运行 `python tools/release.py check` 和 `python -m unittest discover -s tests -v`；提交会触发多平台仓库检查。[贡献指南](CONTRIBUTING.md)说明维护约定，问题请附具体版本与复现步骤。

本项目参照《摩尔庄园》影视素材，当前没有覆盖全部代码、模型、渲染与第三方参考的统一开放许可；下载与再使用的权利边界见[素材来源与权利说明](docs/ATTRIBUTION.md)。
