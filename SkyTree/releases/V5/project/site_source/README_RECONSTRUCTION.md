# 从完整 ZIP 重建天空树 V5 网站

本目录包含当前网页、原生 WebGL 查看器、离线手机档演示 HTML、Worker 模板和构建产物、发布元数据工具、本地服务器、可读查看器源码与导航契约。模型与媒体由解压包内相邻目录提供，不需要从公开网站再次下载当前 V5 资产。

## 直接打开离线演示

双击 `demo.html`，或包根目录的 `SkyTree_Local_Viewer.html`。它们包含同一组实际手机档资源，四个分区按需解码；不读取 file:// 相邻文件，也不请求外部脚本。高／超高在该单文件里明确不可用。完整 Blender 环境与编辑功能仍在 `.blend` 中。

## 启动全部四档的本地网站

需要 Python 3.10 或更新版本，使用标准库，无安装依赖。在 `site_source/` 中运行：

```bash
python scripts/serve_local.py --package .. --version V5 --port 8765
```

打开 `http://127.0.0.1:8765/`。点击“开始浏览器探索”后才加载三维资源；全部四档从 `../runtime/` 读取，独立 GLB 位于 `../exports/`。服务器只绑定本机 127.0.0.1，按 Ctrl-C 停止。不会修改 Master、GLB 或当前媒体。

手机默认低档，桌面默认普通。网页第一人称使用导出的共享高度／阻塞数据；低档不会重新定义门洞或碰撞骨架。电脑用 WASD 和鼠标，触屏用左侧摇杆移动、右侧拖动转头。自由观景支持拖动与双指缩放／平移。影图、顶点明暗与网页大气均按实际档位标明。

## 当前与历史 ZIP 下载

当前 V5 外层 ZIP 不能递归收入它自己。需要在本地 Release 区同时提供当前 ZIP 下载时，使用已经下载的原始外层文件：

```bash
python scripts/serve_local.py --package .. --version V5 --port 8765 \
  --current-zip /path/to/SkyTree_Blender_Complete.zip
```

服务器只读计算该外部 ZIP 的真实大小、SHA-256 和文件数，在内存中提供下载信息。省略此参数仍能使用当前页面、模型、媒体、四档资源和离线演示。

V3 原始 ZIP 保存在包内 `../history/releases/v3/` 时，本地站点直接提供它。V4 历史下载使用原来已经发布的绝对地址，明确需要联网；不把 332 MB V4 包再次嵌入 V5。这不影响当前 V5 的离线使用。

## 可编辑源码

- `index.html`：项目、实际预览、下载与 Release 界面。
- `viewer.html`：完整内联查看器，不依赖外部 JavaScript。
- `viewer_source/runtime_v5.js`：输入、导航、分区加载、影图、像素控制与性能记录。
- `viewer_source/geometry_v5.js`：GLB 解码、空间批次、实例与顶点颜色。
- `viewer_source/viewer_shell.html`：触屏及桌面界面。
- `viewer_source/viewer_template.html`：可嵌入离线资源的完整模板。
- `viewer_source/contract_v5.json`：导出与导航契约，示例值不代表实际模型统计。
- `scripts/create_local_viewer.py`：从实际手机档分区重建离线 demo。
- `scripts/release_metadata.py`、`sync_release_metadata.py`、`rebuild_local_metadata.py`：发布和本地数据构造。
- `scripts/build_worker.py`、`upload_release.py`、`serve_local.py`、`bundle_site_source.py`：构建、授权上传、本地服务和源码归档。
- `worker/index.template.js`、`worker/index.js`、`dist/server/index.js`：托管程序源与构建产物。
- `.openai/hosting.json`：保留原项目声明与 R2 绑定，不包含访问令牌。

文件是否实际收入以及各自哈希，以 `source_manifest.json` 为准。

## 修改后的构建

在本目录运行：

```bash
python scripts/rebuild_local_metadata.py --package .. --version V5
python scripts/build_worker.py
```

如修改查看器的可读源码，可先生成新的离线演示：

```bash
python scripts/create_local_viewer.py
```

该命令从相邻模型包读取实际 runtime 清单与手机档 GLB，把 `viewer_source/` 中三份源码组合为模板，并生成新的 `demo.html`。需要重新发布在线查看器时，将相同组合后的模板保存为 `viewer.html`，再运行 Worker 构建。源码包清单和主 ZIP 应在最终内容确定后重新生成，旧哈希不能继续代表新文件。

## 发布边界

本地运行不需要托管账号。公开发布仍需有权限的实际 Sites／R2 流程。源包不包含凭据、Git 元数据或缓存，也不会编造已经发布的域名。

当前 ZIP 最终哈希在封装后产生，因此包内本地元数据不递归嵌入自身 ZIP 哈希。最终公开 metadata 在包外生成；详细步骤见 `HOSTING.md`。

## 性能记录

“记录10秒表现”只在用户点击后开始，并提供实际 JSON 下载。它记录当前浏览器、档位和取景，排除隐藏页面时间；空闲绘制降频属于实际行为。它不是自动验收或所有设备的帧率保证。
