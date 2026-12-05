# 历史版本补充与发布

本流程维护已有 V1–V7 和历史合辑，原始工程 ZIP 与既有标签保留其身份。新增的是可审阅源码、实际规格、预览与独立的 `SkyTree_VN_Release_Docs.zip` 文档附件；V7 继续作为最新版本。

V2 以恢复预发布（Prerelease）状态提供，其余六版为正式发布。同步与核验会保留这个区别；恢复预发布不会取代 V7 最新入口。

## 1. 归档与本地资料

1. 在 [catalog.json](../SkyTree/releases/catalog.json)确认版本、归档类型、标签、文件名、字节数、SHA-256 和文件数。原始字节使用 `original`，检查点恢复使用 `recovery`。
2. 对对应 ZIP 执行 `python tools/release.py verify V4 --archive "SkyTree_Blender_Complete_V4.zip"`，不要把同名的不同历史包混用。
3. 执行 `python tools/release.py sources V4 --archive "SkyTree_Blender_Complete_V4.zip"`，将原包文本保存到独立版本目录，生成源码清单与整包校验文件。遇到已有文件与原包不同时会停止；快照不用于直接编辑。
4. 更新 [版本页](releases)、[逐版规格](specs)、[版本记录](../CHANGELOG.md)和 [技术规格](TECHNICAL_SPECIFICATION.md)。规格来源应是本版报告，不沿用旧的根目录 `release_info.json`。
5. 从对应 ZIP 的实际渲染 PNG 生成 WebP，登记到 [media.json](assets/media.json)，保留原图路径、尺寸和转换前后 SHA-256。人工检查图片是否正常显示、标签是否准确、是否混用旧版。

```sh
python tools/release.py check
python -m unittest discover -s tests -v
python tools/publish_releases.py plan
```

`plan` 只生成本地资料，无需 GitHub 登录。结果在 `.local/publishing/<HEAD>/`：七版说明、文档 ZIP、同名 `.sha256`、历史合辑说明和 `plan.json`。文档 ZIP 含版本说明、技术规格、源码快照清单、原包摘要、实际预览及逐文件文档摘要。ZIP 固定文件顺序与时间戳，同一提交可重复构建。

## 2. 提交与同步

先检查差异，提交并推送到远端，再运行：

```sh
python tools/publish_releases.py publish
python tools/publish_releases.py check-remote
```

工具从 `GH_TOKEN`／`GITHUB_TOKEN` 或 Git 的凭据管理器读取现有身份，不把凭据写入发布计划或输出。账号必须有仓库 Release 写入权限。`publish` 要求干净工作区；实际使用的内容和固定提交链接应先推送到远端。

`publish` 仅维护已经存在的 Release，先核对原始 ZIP 的远端摘要、大小和 `.sha256` 内容，再上传文档附件、更新说明。只有同名文档附件内容变化时才替换该文档附件，不删除或重传原始工程 ZIP，不移动标签。它会明确设置 V7 为最新版本，并更新历史合辑说明。工具不修改原展示站或部署网站。

`check-remote` 比对七版名称、说明、原始 ZIP 摘要、摘要文件实际内容、文档附件大小和摘要，并实际下载新文档附件核对字节。最后确认最新入口仍是 V7，输出 `verified.json`。这些文件保存在 `.local/`，不会把登录资料带入 Git。

## 3. 交付检查

```sh
git fetch origin --tags
git status --short --branch
git rev-parse HEAD
git rev-parse origin/main
git ls-remote --tags origin
```

确认本地与远端提交相同、无待提交修改、已有标签未改变；查看当前提交的 GitHub Actions 检查结果。维护源码快照、规格证据与图片摘要的检查在 Windows／Linux、Python 3.11／3.14 上执行，不下载数百 MiB 模型。

若只部分 Release 更新成功，修正失败原因后重跑同一提交即可。若需要回退说明或文档附件，检出已推送且拥有完整维护工具的旧提交，重新计划、发布和核验；原工程归档和标签无需回退。
