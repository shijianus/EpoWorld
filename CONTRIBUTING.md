# 维护天空树归档

## 本地检查

在仓库根目录用 Python 3.11 或更高版本运行以下命令，无需安装第三方包：

```sh
python tools/release.py list
python tools/release.py check
```

`check` 检查版本页、下载地址、预览摘要和仓库文档的相对链接。修改归档记录时，还需用真实 ZIP 运行 `verify`；需要检查打开路径时，用 `restore` 解压到新目录：

```sh
python tools/release.py verify V7 --archive SkyTree_Blender_Complete.zip
python tools/release.py restore V7 --archive SkyTree_Blender_Complete.zip --output .local/review-v7
```

## 收录一个版本

1. 在 [catalog.json](SkyTree/releases/catalog.json) 登记版本、标签、附件名、字节数、包内文件数、整包 SHA-256 以及说明和预览的路径。确认原始字节可用时使用 `original`，从检查点重新整理的交付使用 `recovery`，并记录原件与派生文件的来源。
2. 在 [docs/releases](docs/releases) 添加版本说明，列出改动、解压后的入口、已知缺失、固定下载链接和校验值。在[版本记录](CHANGELOG.md)加入入口。保留已发布版本的标签和原始 ZIP，使旧链接继续可用。
3. 从对应版本渲染输出生成展示图，写入 [docs/assets](docs/assets)，在[图像清单](docs/assets/media.json)登记原图与缩图的路径、分辨率和 SHA-256。新增影视参考时在来源清单保留作品、时间码、出处与证据范围。
4. 执行本地检查，将 ZIP 和同名 `.sha256` 附到对应的 GitHub Release 草稿，核对远端附件名、大小与摘要后发布。回填旧版时保留 V7 的最新版本入口。提交源代码、校验资料与文档；大体积模型和成品媒体通过 Release 分发。
