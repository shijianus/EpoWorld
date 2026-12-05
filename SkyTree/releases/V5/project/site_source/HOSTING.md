# 天空树 V5 站点与大文件发布

本站继续使用原 Sites 项目及 `.openai/hosting.json` 中的 R2 `BUCKET` 声明。项目 ID 保持不变。源代码不包含账号凭据、上传令牌或 Git 数据。公开发布由具备现有权限的发布流程执行。

## 网站与运行资源

`index.html` 是项目与 Release 页面，三维内容由用户点击后才启动。`viewer.html` 为原生 WebGL 2 查看器，不引用 CDN。运行清单读取 `/runtime/runtime_manifest.json`，需要 `version: V5`、米制 Y-up、四档各四分区和共享导航骨架。

默认手机使用 `mobile`，桌面使用 `standard`；`high`、`ultra` 由用户主动选择。档位改变实际 GLB 资源、像素预算和距离范围，不只修改按钮或时间设置。手机关闭影图，普通使用 1024 方向光影图，高／超高使用 2048；顶点颜色在实例与静态合并时都保留。

实际导出的 `runtime/<quality>/<zone>.glb` 与完整 `exports/SkyTree_{Mobile,Standard,High,Ultra}.glb` 保存在包内。`SkyTree_Base.glb` 对应普通档。导航 `height_grid` 的 blocked mask 已在导出端膨胀，网页不再二次膨胀；门户遮挡只有 `occlusion_enabled: true` 时开启。

## 固定发布路径与 R2

Worker 通过 R2 流式供应完整 ZIP、模型和媒体，避免把大文件放进轻量静态部署产物；既有单文件 25 MiB 的静态限制不通过删模型来处理。

- `/releases/v5/…`：当前版本固定资产，写入后不可覆盖。
- `/releases/v3/…`、`/releases/v4/…`：保留已有历史资产。
- `/downloads/…`、`/exports/…`、`/runtime/…`、`/previews/v5/…`：当前入口。
- `/data.json`、`/releases/catalog.json`：当前发布清单。

模型和 runtime 当前入口不缓存；版本资产采用不可变缓存。HTML 以 no-store 返回。公开下载 HTML 使用 attachment，在线 `/viewer.html` 正常显示。上传器通过标准输入读取令牌，不写入源包。

## 生成离线手机档

在模型包根目录运行：

```bash
python scripts/create_local_viewer.py
```

它读取实际 `runtime/runtime_manifest.json` 与 `runtime/mobile/` 四个分区，输出 `SkyTree_Local_Viewer.html` 和 `viewer/embedded_model.json`。HTML 的四段 base64 是惰性数据，仅在分区需要时解码。其他档位不会被伪装成离线可用；完整本地网站可以读取全部四档。

## 主 ZIP 封装之前

在网站源码目录运行：

```bash
python scripts/bundle_site_source.py --package /absolute/package --version V5
```

它生成 `package/site_source/`，包括页面、真实手机档 `demo.html`、Worker 模板和产物、发布／本地启动／离线演示构建工具、可读查看器源码、导航契约、托管声明和 Release 历史。`source_manifest.json` 对实际源码文件列出大小与 SHA-256，不对自身递归哈希。`--source-only` 只准备代码，会明确标记尚未加入演示模型。

V3 原样 ZIP 可随当前包离线保存。V4 保留已发布绝对地址，历史包需联网，不再把 332 MB 历史包重复嵌入 V5。当前 V5 模型、媒体、页面和导航均来自包内文件。

## 完整 ZIP 封装之后

```bash
python scripts/sync_release_metadata.py \
  --package /absolute/package \
  --version V5 \
  --zip-metadata /absolute/release_metadata.json \
  --upload-list /absolute/site_uploads_v5.json
python scripts/build_worker.py
```

同步器只写网站 checkout 与外部上传清单，不回写最终包。它先列出共用导航 JSON 与对应分区，再列 runtime 清单；发布 catalog 和 data.json 放在相应资产之后。V4 历史资产不重新上传或改写。

Worker 构建把实际页面嵌入轻量源代码，不把 GLB 或大型 demo.html 写进 Worker 程序。原站凭据、原生 Sites 发布及大文件上传由发布负责人处理。

## 实际性能记录

查看器提供用户主动触发的“记录10秒表现”，生成 JSON 下载链接，包含实际档位、绘制帧间隔 p50/p95、绘制 FPS、画布尺寸、已加载 GLB 和几何缓冲字节数。隐藏页面时间不计入，切换画质或图形上下文中断会取消当前记录。此功能不自动运行，不作为交付门槛，也不保证其他设备达到同样帧率。

## 本次採用的公開平台限制

截至2026-11-30，Cloudflare Workers官方文件列出的單個靜態資產上限為25 MiB。本站完整ZIP使用已配置的R2綁定，透過Worker串流下載；上傳器以16 MiB分塊處理大型檔案，避免單次要求承載整包。R2多段上傳支援遠大於本專案的物件；實際檔案大小由發布清單記錄。

- Workers限制：https://developers.cloudflare.com/workers/platform/limits/
- R2限制：https://developers.cloudflare.com/r2/platform/limits/
- R2分段上傳：https://developers.cloudflare.com/r2/objects/upload-objects/
