# 天空树 V6 站点与大文件发布

本站继续使用原 Sites 项目及 `.openai/hosting.json` 中的 R2 `BUCKET` 声明。项目 ID 保持不变。源代码不包含账号凭据、上传令牌或 Git 数据。公开发布由具备现有权限的发布流程执行。

## 网站与运行资源

`index.html` 是项目与 Release 页面，三维内容由用户点击后才启动。`viewer.html` 为原生 WebGL 2 查看器，不引用 CDN。运行清单读取 `/runtime/runtime_manifest.json`，需要 `version: V6`、米制 Y-up、四档各四分区和共享导航骨架。

默认手机使用 `mobile`，桌面使用 `standard`；`high`、`ultra` 由用户主动选择。档位改变实际 GLB 资源、像素预算和距离范围，不只修改按钮或时间设置。手机关闭影图，普通使用 1024 方向光影图，高／超高使用 2048；顶点颜色在实例与静态合并时都保留。

实际导出的 `runtime/<quality>/<zone>.glb` 与完整 `exports/SkyTree_{Mobile,Standard,High,Ultra}.glb` 保存在包内。`SkyTree_Base.glb` 对应普通档。导航 `height_grid` 的 blocked mask 已在导出端膨胀，网页不再二次膨胀；门户遮挡只有 `occlusion_enabled: true` 时开启。

## 固定发布路径与 R2

Worker 通过 R2 流式供应完整 ZIP、模型和媒体，避免把大文件放进轻量静态部署产物；既有单文件 25 MiB 的静态限制不通过删模型来处理。

- `/releases/v6/…`：当前版本固定资产，写入后不可覆盖。
- `/releases/v3/…`、`/releases/v4/…`、`/releases/v5/…`：保留已有歷史資產。
- `/downloads/…`、`/exports/…`、`/runtime/…`、`/previews/v6/…`：当前入口。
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
python scripts/bundle_site_source.py --package /absolute/package --version V6
```

它生成 `package/site_source/`，包括页面、真实手机档 `demo.html`、Worker 模板和产物、发布／本地启动／离线演示构建工具、可读查看器源码、导航契约、托管声明和 Release 历史。`source_manifest.json` 对实际源码文件列出大小与 SHA-256，不对自身递归哈希。`--source-only` 只准备代码，会明确标记尚未加入演示模型。

V3 原样 ZIP 可随当前包离线保存。V4、V5 保留已发布绝对地址，历史包需联网，不再把 332 MB 历史包重复嵌入 V6。当前 V6 模型、媒体、页面和导航均来自包内文件。

## 完整 ZIP 封装之后

```bash
python scripts/sync_release_metadata.py \
  --package /absolute/package \
  --version V6 \
  --zip-metadata /absolute/release_metadata.json \
  --upload-list /absolute/site_uploads_v6.json
python scripts/build_worker.py
```

同步器只写网站 checkout 与外部上传清单，不回写最终包。它按固定資產、當前別名、runtime 清單、Release／catalog、最後 data.json 的順序列出。完整 ZIP 與所有對應分區都在 runtime 清單之前；任一上傳失敗即停止，不執行最後切版。V4、V5 歷史資產不重新上傳或改寫。

Worker 构建把实际页面嵌入轻量源代码，不把 GLB 或大型 demo.html 写进 Worker 程序。原站凭据、原生 Sites 发布及大文件上传由发布负责人处理。

## 实际性能记录

查看器提供用户主动触发的“记录10秒表现”，生成 JSON 下载链接，包含实际档位、绘制帧间隔 p50/p95、绘制 FPS、画布尺寸、已加载 GLB 和几何缓冲字节数。隐藏页面时间不计入，切换画质或图形上下文中断会取消当前记录。此功能不自动运行，不作为交付门槛，也不保证其他设备达到同样帧率。

## 本次採用的公開平台限制

截至2026-11-30，Cloudflare Workers官方文件列出的單個靜態資產上限為25 MiB。本站完整ZIP使用已配置的R2綁定，透過Worker串流下載；上傳器以16 MiB分塊處理大型檔案，避免單次要求承載整包。R2多段上傳支援遠大於本專案的物件；實際檔案大小由發布清單記錄。

- Workers限制：https://developers.cloudflare.com/workers/platform/limits/
- R2限制：https://developers.cloudflare.com/r2/platform/limits/
- R2分段上傳：https://developers.cloudflare.com/r2/objects/upload-objects/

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
