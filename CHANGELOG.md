# 天空树版本记录

## 2026-12-05 · 仓库与历史发布补充

- 补齐 V1–V7 的可审阅源码快照、逐文件来源摘要与独立规格 JSON；保留原始工程 ZIP 和已有标签。
- 为早期版本增加室内、结构和环境实图，明确 V2 恢复身份及 V4／V6 原包元数据遗留问题。
- 新增每版独立文档附件，统一 Release 的说明、规格链接与图片；V7 继续作为最新入口。
- 补充快速开始、技术规格、架构、素材来源、贡献与发布流程，增加多平台检查和工具回归测试。

## 工程发布历史

选择版本名可查看实图、改动、打开方式与 SHA-256。Release 中的项目 ZIP 包含对应时期的工程；Git 标签记录该归档在本仓库的发布位置。

| 版本说明 | 归档类型 | 文件数 | GitHub 下载页 |
| --- | --- | ---: | --- |
| [V7 · 繁冠金叶与同集动画室内](docs/releases/v7.md) | 原始交付包 | 544 | [Release](https://github.com/shijianus/EpoWorld/releases/tag/skytree-v7) |
| [V6 · 森荫与木香](docs/releases/v6.md) | 原始交付包 | 445 | [Release](https://github.com/shijianus/EpoWorld/releases/tag/skytree-v6) |
| [V5 · 树荫、小路与温暖的家](docs/releases/v5.md) | 原始交付包 | 397 | [Release](https://github.com/shijianus/EpoWorld/releases/tag/skytree-v5) |
| [V4 · 枝叶层级、木构与主室内](docs/releases/v4.md) | 原始交付包 | 278 | [Release](https://github.com/shijianus/EpoWorld/releases/tag/skytree-v4) |
| [V3 · 木体、入口与院落修补](docs/releases/v3.md) | 原始交付包 | 160 | [Release](https://github.com/shijianus/EpoWorld/releases/tag/skytree-v3) |
| [V2 · 原检查点与查看器恢复](docs/releases/v2.md) | 检查点恢复包 | 13 | [Release](https://github.com/shijianus/EpoWorld/releases/tag/skytree-v2-recovery) |
| [V1 · 首次完整交付](docs/releases/v1.md) | 原始交付包 | 131 | [Release](https://github.com/shijianus/EpoWorld/releases/tag/skytree-v1) |

## 演进过程

- **V7**　从 V5 检查点延伸低冠，将主树扩展至 33,789 片叶，并实现整冠金光。主活动室以同集动画的三帧画面为依据，保留圆形树腔与既有门窗接口。
- **V6**　用 32 组叶群重建外冠至主干的连续浓荫，共 36,826 片实体叶。室内改用田园陈设和分层材质，手机与 PC 档分别保留适合近看的细节。
- **V5**　建立暖色漫画风格的树荫、庭院小路和居住空间，采用 10,528 片主树叶。查看器提供地面第一人称、四个分区与四档 GLB，离线单页内嵌手机档。
- **V4**　将重复的复叶外壳重建成承枝、细枝、叶柄和实体叶片，细化树屋木构与主活动室。包内提供四季与灯光预设、漫游和结构预览，便于对比修改后的树冠与空间。
- **V3**　修补主干木体与入口连接，整理室内布局、地面道路和院落。中性材质结构图可用来检查接合位置。原生场景、重新导出的基础 GLB 和内嵌查看器随包交付。
- **V2**　从 V3 原包保存的修补前检查点恢复 V2 场景。用 Blender 5.3.0 从第 1 帧重新导出静态 GLB，再嵌入留存的 V2 查看器模板。原 V2 完整 ZIP、原单文件查看器和原内嵌 GLB 的字节仍待找回。
- **V1**　2026 年 11 月 30 日的首次完整交付。巨树、入口、树屋和院落共用一个米制场景，十组环境预设控制季节、昼夜、天气和点灯。原包中性材质检查点可用于比较建模与最终着色。

早期使用同名 ZIP 分发。原文件名、相同内容的本地副本与 SHA-256 的对应关系见[原始备份索引](SkyTree/releases/history.json)。[历史合辑](https://github.com/shijianus/EpoWorld/releases/tag/skytree-history)保留 V1、V3、V4、V5、V6 的集中下载入口。
