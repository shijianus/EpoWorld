# 仓库结构与数据流

EpoWorld 当前收录天空树 Blender 场景及其网页查看器。仓库采用“可审阅源码进入 Git，完整二进制工程进入 GitHub Release”的结构，历史原包保持不变。

```text
EpoWorld/
├── README.md                    项目、实图、快速开始和版本入口
├── CHANGELOG.md                 七版演进、归档类型和下载
├── CONTRIBUTING.md              贡献与验证流程
├── docs/
│   ├── TECHNICAL_SPECIFICATION.md
│   ├── GETTING_STARTED.md       本地恢复、运行和常见问题
│   ├── RELEASING.md             补充旧版、发布和远端核验
│   ├── ATTRIBUTION.md           原作来源与权利状态
│   ├── assets/                  归档原图生成的 WebP 与来源清单
│   ├── specs/v1.json … v7.json  实际规格、媒体清单和证据摘要
│   └── releases/v1.md … v7.md  逐版说明、限制、下载和实图
├── SkyTree/
│   ├── package/                 早期制作脚本与参考索引
│   └── releases/
│       ├── catalog.json         七版权威下载索引
│       ├── history.json         早期同名 ZIP 与备份的对应关系
│       └── V1/ … V7/
│           ├── project/         对应原包中的可审阅文本，保留原字节
│           ├── source_snapshot.json
│           └── *.zip.sha256     原始工程整包摘要
├── tools/                       归档校验、源码提取、发布工具
├── tests/                       工具行为与完整性回归测试
└── .github/                     多平台检查、问题与 PR 模板
```

`project/` 是历史源码快照，不能直接当作完整运行包：它排除了 `.blend`、GLB、影片、原尺寸图片，以及内嵌二进制的大型 HTML。`sources` 从已校验的 ZIP 提取 UTF-8 文本，限制单文件不超过 2 MiB；逐文件路径、字节数、SHA-256 保存在 `source_snapshot.json`。现有快照与原包不一致时工具会停止，避免覆盖后失去来源。

制作流程为 Blender 原生场景 → 分档 GLB、导航数据、PNG／MP4 → `site_source` 网页与离线 HTML → 完整 ZIP。运行阶段，四档网站从已解压包读取分区模型和元数据；离线 HTML 内嵌手机档。原生材质与动画不会自动等价转移到浏览器。

仓库维护流程为原始 ZIP → 校验 → 源码快照／规格／预览 → 文档与检查 → Git 提交和推送 → 固定提交链接的 Release 说明与文档附件 → 远端逐项核验。恢复工程默认写入忽略目录 `.local/skytree/VN/project/`，不污染 Git 工作区。

V7 的 [site_source 重建手册](../SkyTree/releases/V7/project/site_source/README_RECONSTRUCTION.md)和[原生工程手册](../SkyTree/releases/V7/project/README.md)保留制作时的上下文。其中模型、图片和影片的相对路径以完整 ZIP 解压根目录为准，不是 Git 网页上的下载地址。
