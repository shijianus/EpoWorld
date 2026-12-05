# 从完整 ZIP 重建天空树 V6 网站

本目录包含当前网页、原生 WebGL 查看器、离线手机档演示 HTML、Worker 模板和构建产物、发布元数据工具、本地服务器、可读查看器源码与导航契约。模型与媒体由解压包内相邻目录提供，不需要从公开网站再次下载当前 V6 资产。

## 直接打开离线演示

双击 `demo.html`，或包根目录的 `SkyTree_Local_Viewer.html`。它们包含同一组实际手机档资源，四个分区按需解码；不读取 file:// 相邻文件，也不请求外部脚本。高／超高在该单文件里明确不可用。完整 Blender 环境与编辑功能仍在 `.blend` 中。

## 启动全部四档的本地网站

需要 Python 3.10 或更新版本，使用标准库，无安装依赖。在 `site_source/` 中运行：

```bash
python scripts/serve_local.py --package .. --version V6 --port 8765
```

打开 `http://127.0.0.1:8765/`。点击“开始浏览器探索”后才加载三维资源；全部四档从 `../runtime/` 读取，独立 GLB 位于 `../exports/`。服务器只绑定本机 127.0.0.1，按 Ctrl-C 停止。不会修改 Master、GLB 或当前媒体。

手机默认低档，桌面默认普通。网页第一人称使用导出的共享高度／阻塞数据；低档不会重新定义门洞或碰撞骨架。电脑用 WASD 和鼠标，触屏用左侧摇杆移动、右侧拖动转头。自由观景支持拖动与双指缩放／平移。影图、顶点明暗与网页大气均按实际档位标明。

## 当前与历史 ZIP 下载

当前 V6 外层 ZIP 不能递归收入它自己。需要在本地 Release 区同时提供当前 ZIP 下载时，使用已经下载的原始外层文件：

```bash
python scripts/serve_local.py --package .. --version V6 --port 8765 \
  --current-zip /path/to/SkyTree_Blender_Complete.zip
```

服务器只读计算该外部 ZIP 的真实大小、SHA-256 和文件数，在内存中提供下载信息。省略此参数仍能使用当前页面、模型、媒体、四档资源和离线演示。

V3 原始 ZIP 保存在包内 `../history/releases/v3/` 时，本地站点直接提供它。V4、V5 历史下载使用原来已经发布的绝对地址，明确需要联网；不把 332 MB V4 包再次嵌入 V6。这不影响当前 V6 的离线使用。

## 可编辑源码

- `index.html`：项目、实际预览、下载与 Release 界面。
- `viewer.html`：完整内联查看器，不依赖外部 JavaScript。
- `viewer_source/runtime_v6.js`：输入、导航、分区加载、影图、像素控制与性能记录。
- `viewer_source/geometry_v6.js`：GLB 解码、空间批次、实例与顶点颜色。
- `viewer_source/viewer_shell.html`：触屏及桌面界面。
- `viewer_source/viewer_template.html`：可嵌入离线资源的完整模板。
- `viewer_source/contract_v6.json`：导出与导航契约，示例值不代表实际模型统计。
- `scripts/create_local_viewer.py`：从实际手机档分区重建离线 demo。
- `scripts/release_metadata.py`、`sync_release_metadata.py`、`rebuild_local_metadata.py`：发布和本地数据构造。
- `scripts/build_worker.py`、`upload_release.py`、`serve_local.py`、`bundle_site_source.py`：构建、授权上传、本地服务和源码归档。
- `worker/index.template.js`、`worker/index.js`、`dist/server/index.js`：托管程序源与构建产物。
- `.openai/hosting.json`：保留原项目声明与 R2 绑定，不包含访问令牌。

文件是否实际收入以及各自哈希，以 `source_manifest.json` 为准。

## 修改后的构建

在本目录运行：

```bash
python scripts/rebuild_local_metadata.py --package .. --version V6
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

## V6 材質與畫質

手機／普通／高／超高使用四組實際幾何。葉片按短枝群的交錯排名保留最低覆蓋，主幹周圍與下垂葉層採較高保留比例。室內細節按 `v6_detail_tier` 分級，核心家具各檔都有。

GLB 內嵌本項目原創木紋、樹皮、亞麻、藤編、陶器、紙、灰泥和石材紋理；每族材質有自己的粗糙度，新增材質的原生中值以 0.05 級距保留。紋理為手機 256²、普通 512²、高／超高 1024²，瀏覽器按內容雜湊共用相同 GPU 紋理，分區卸載時釋放引用。

網頁室內光由工程標記的固定燈位近似為最多四個局部點光源（手機最多一個、普通兩個），只影響室內材質及限定房間範圍。這不是 Blender 面光源、間接光或陰影的完整重現。已保存的原生環境功能以 `.blend` 為準。

手機檔每片保留葉使用四個葉緣頂點及分開的上下中脈，共 6 個幾何頂點、8 個三角形；普通以上與原生模型保留 8 頂點、12 三角形。這項簡化保留閉合厚度、UV 與上下法線，並不額外隨機抽掉葉片。實際節省數量見導出報告。

## V6 實際資源與渲染範圍

本次實際導出：手機 300,437 三角形／17,550 葉；普通 687,231／25,734；高 1,060,556／31,870；超高 1,611,050／36,826。手機閉合 8 面葉在相同保留葉數下節省 70,200 三角形。完整 GLB 分別為 17,661,452、36,356,312、53,498,588、77,676,332 bytes；因葉群變密與內嵌材質增加，各檔均比 V5 大。這是局部幾何與載入策略的優化，不是整體負荷全面下降或裝置 FPS 保證。

最終原生工程增加 `ENV_Control.surface_noise_filter`，以 Diffuse Color / Normal 導引的 Blender 原生 Bilateral 濾波降低細碎噪點，2 次迭代、色差 0.12、空間尺度 3 px，預設混合 1。原生 3 px Kuwahara 混合 0.35 保留。這些是非神經合成處理；本次沒有聲稱成功使用 OIDN 或 OptiX，亦不把 AI 補畫當成模型渲染。Workbench 結構圖、網頁 WebGL 與 GLB 不含這套原生合成效果。

## 發布切換與歷史頁面

`release_router.json` 記錄當前 V6 與回退 V5；`release_fallback/index_v5.html`、`release_fallback/viewer_v5.html` 是先前已發布 Git HEAD 的原始頁面。Worker 在 `data.json.release_version` 切為 V6 之前繼續供應 V5 頁面，並把 `/runtime/`、`/exports/`、`/downloads/` 當前入口映射到 V5 固定物件。V6 完整資產、別名、runtime 清單與 Release 先上傳，最後寫入 data.json，新的頁面和當前入口才按 V6 解析。這不重寫固定歷史檔案。正在進行的舊頁面請求不是跨多個 HTTP 請求的交易保證，切版後重新開啟查看器即可取得一致版本。

上傳器可整批按上述順序執行，也可在隱藏標準輸入 JSON 加 `publish_stage`，依序使用 `artifacts`、`aliases`、`runtime`、`release`、`activate`；只有先前階段成功後才執行下一階段。令牌只經標準輸入，不存於包內。
