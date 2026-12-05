# SkyTree 网站 · 版本发布与重建

当前站点使用现有 Sites 项目与 R2 `BUCKET`。源码修改、模型包和网站发布分开处理；发布流程使用官方 Sites 生命周期完成构建推送、部署和上传。本目录不保存访问令牌，不另建项目或改变已有托管标识。

## Release 区

`index.html` 的 Release 区提供版本切换、每版固定下载／大小／SHA-256、改动列表，以及逐问题的成因、处理、预防和证据。当前已定义 CROWN-01—04、HOUSE-01—03、INTERIOR-01—04、SITE-01；实际内容优先读取包根目录 `release_notes_v4.json`，缺失值保留待定。问题状态只描述其具体范围，不能自动推为全场景零碰撞或实时性能结论。

当前画廊只接纳 V4 库存中的已完成真实 Blender 画面；旧版媒体不混入。历史 V3 ZIP 保留其既有字节、大小与 SHA-256，并公开在 `/releases/v3/SkyTree_Blender_Complete.zip`。V4 成品位于 `/releases/v4/`；`downloads/`、`exports/` 和 `previews/v4/` 保留最新入口。

版本目录对象写入后不覆盖。上传器对已有版本文件仅在服务器 SHA-256 与当前输入完全相同时复用；不同字节需要新版本路径。`releases/catalog.json` 与 `data.json` 是可变索引，在资产上传完成后更新。

## 完整源码进入 ZIP

网站源文件与模型位于不同目录，必须显式执行源码打包。最终 GLB、根目录内嵌 HTML、V4 原生报告、预览与库存完成后，在此 checkout 执行：

```bash
python scripts/bundle_site_source.py --package /absolute/package --version V4
```

输出 `package/site_source/`：页面、优化查看器、真实模型内嵌 `demo.html`、Worker 模板和可重建产物、所有构建／上传／元数据／本地服务脚本、非秘密托管配置、版本 schema、历史记录、源码清单和重建说明。`demo.html` 是当前根目录 `SkyTree_Local_Viewer.html` 的逐字节副本。`--source-only` 可在模型制作时准备代码，但会明确记录演示 HTML 尚未入包。

只复制固定源码清单；Git 元数据、凭据、环境令牌、pip/npm 缓存不会进入源码包。源码包内 `data.json` 和版本目录由包内库存派生，**不包含当前 ZIP 最终大小／SHA-256，也不包含对其自身文件清单的循环哈希**。

完整说明先嵌入 Master，随后生成模型库存、打包网站源码，再写实际文件清单并封装一个完整 `SkyTree_Blender_Complete.zip`。源码目录或演示 HTML 在 ZIP 完成后变化，就必须重新封装。

## 封装后生成公开元数据

```bash
python scripts/sync_release_metadata.py \
  --package /absolute/package --version V4 \
  --zip-metadata /absolute/release_metadata.json \
  --historical-v3-zip /absolute/retained-v3/SkyTree_Blender_Complete.zip \
  --upload-list /absolute/site_uploads_v4.json
```

它仅写此 checkout 的 `data.json`、`releases/catalog.json`、单版本 JSON 和外部上传列表，不改 package。当前 ZIP 的大小与哈希只能在这个阶段注入 live metadata；不要把这些 live JSON 再复制回原包。

上传列表与现有 `scripts/upload_release.py` 的 `files:[{path,key}]` 格式兼容。版本文件先上传，catalog 随后，data.json 最后。历史 V3 输入必须匹配已保留文件的原始哈希。制作期间可用 `--allow-pending` 准备界面数据；不要将 pending 版本 JSON 上传到固定版本路径。

## 构建、托管和大文件

```bash
python scripts/build_worker.py
```

该命令将轻量 `index.html` 与 `viewer.html` 嵌入 Worker，生成 `worker/index.js` 与 `dist/server/index.js`，复制非秘密托管声明。它不将大型 demo.html 或 ZIP 塞入 Worker 源代码。

完整 ZIP、GLB、Blender、离线演示和预览使用现有 R2。大文件分段上传后成为一个完整对象，GET／HEAD／Range 直接流式返回，用户不需要拼接分卷。这样保留全部交付资产，避免静态单文件 25 MiB 限制。上传令牌仅通过隐藏 stdin 进入上传脚本，实际站点 URL 只采用 Sites 返回的地址。

首页、在线查看器、最新 GLB 和数据索引禁用缓存；固定版本文件使用不可变缓存。ZIP、blend、下载区域 HTML 作为附件返回，`/viewer.html` 正常显示。Worker 只允许任务交付相关路径，拒绝目录穿越与覆盖历史版本文件。

## 离线重建

在解压包的 `site_source/` 中：

```bash
python scripts/serve_local.py --package .. --port 8765
```

访问 `http://127.0.0.1:8765/`。Python 3.10+ 标准库即可，无需 npm/CDN。服务在内存中根据包内库存重建页面元数据，映射真实模型、图片、说明和证据，不改 Master。需要持久化本地 JSON 时可运行 `python scripts/rebuild_local_metadata.py --package .. --version V4`。

历史 V3 完整包原样保存于 `../history/releases/v3/SkyTree_Blender_Complete.zip`，本地 Release 下载直接读取该文件。需要同时提供当前 V4 完整包时，为启动命令加入 `--current-zip /path/to/SkyTree_Blender_Complete.zip`；这份外层 ZIP 不递归收入自身，其大小、哈希和文件数在启动时只读生成。

单独双击 `demo.html` 即可查看实际模型；完整页面使用本地服务器以读取相邻资产。天气、四季与完整编辑在 .blend 中使用。更多细节见 `README_RECONSTRUCTION.md`。


## 大批量上传清单

`sync_release_metadata.py --upload-list /absolute/upload_list.json` 会生成仅含文件路径与对象键的上传清单，不含凭证。上传文件较多时，可向 `upload_release.py` 的隐藏标准输入传入一行 `{"origin":"实际部署地址","token":"本次临时上传令牌","files_manifest":"/absolute/upload_list.json"}`。令牌仅在本次进程输入中使用；清单文件不包含令牌。此方式避免把整个大型文件数组作为终端的一行输入。原有 `files` 数组输入方式仍支持，二者只选一种。
