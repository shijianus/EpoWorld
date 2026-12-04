# 天空樹 V7：網站與完整資產發布

目前專案沿用已發布 Sites 專案及 R2 `BUCKET` 綁定。Native Sites 負責程式版本發布；完整 ZIP、Blender、GLB、預覽和 metadata 使用既有授權的 R2 上傳入口。源包不含憑據。網站公開地址必須取自實際部署回傳。

## 本專案實際的大檔案方案與限制

目前部署宣告使用既有 R2 綁定 `BUCKET`（`.openai/hosting.json` 的 `r2` 欄位），完整 ZIP 是 R2 中的一個固定物件，經 Sites Worker 公開下載。本專案沒有把完整 Blender ZIP 塞進靜態網站資產，也不採用會話暫存連結。

Cloudflare 官方 R2 限制表標示每物件約 **5 TiB**，註腳給出的實際上限是 **5 TiB 減 5 GiB，約 4.995 TiB**；多段上傳最多 **10,000 個 part**。此處記錄的是 R2 物件儲存上限，不是 Sites 靜態檔案上限。來源：[R2 Limits](https://developers.cloudflare.com/r2/platform/limits/)（本輪讀取 2026-12-01）。

本專案實際上傳器 `scripts/upload_release.py` 將大檔分為 **16 MiB** 段，最多三段同時傳輸；Worker 以 `createMultipartUpload`／`resumeMultipartUpload`／`uploadPart`／`complete` 合成為單一完整物件。官方要求每段至少 5 MiB，最後一段可更小，因此 16 MiB 策略符合此項要求。固定 16 MiB 與 10,000 段的腳本策略自身上界為 156.25 GiB，與平台約 4.995 TiB 的上限分開看待；本輪實際 ZIP 大小以發布 metadata 為準。來源：[Upload objects — Multipart upload](https://developers.cloudflare.com/r2/objects/upload-objects/)。

下載時仍取得一個完整的 `SkyTree_Blender_Complete.zip`。發布完成後固定路徑為 `/releases/v7/SkyTree_Blender_Complete.zip`，目前版本入口 `/downloads/SkyTree_Blender_Complete.zip` 由 Worker 映射到它；不要求使用者自行拼接分段。

## 解壓後查看完整本地模型

在解壓後含 `SkyTree_Master.blend` 的資料夾執行：

```bash
python site_source/scripts/serve_local.py --package . --version V7 --port 8765
```

啟動後，直接模型網址為 **http://127.0.0.1:8765/viewer.html**，完整首頁與版本／下載頁為 **http://127.0.0.1:8765/**。這是本機服務網址；它只有在上述程式執行期間可用。

本地 runner 直接提供本包 `site_source/index.html` 與 `viewer.html`，以 V7 metadata 對映同包相鄰的 `runtime/`、`exports/`、`previews_v7/` 和 `SkyTree_Master.blend`。`demo.html` 由本次真實 `SkyTree_Local_Viewer.html` 原樣複製，內嵌手機四分區；完整本地站點使用全部四檔。V6 fallback HTML 僅保留給公開 Worker 切版期間使用，本地 runner 不會把它當作當前 V7 頁面，也不向 V6 公開站借用當前模型。

## 頁面及版本路由

`index.html` 是專案、實際預覽、下載和 Release 頁；`viewer.html` 是無 CDN 的 WebGL 2 查看器。模型只有按下「開始瀏覽器探索」後才載入。查看器讀取 `/runtime/runtime_manifest.json`，需要 `version: V7`、米制 Y-up、手機／普通／高／超高四檔，每檔四個真實分區。

- `/releases/v7/…` 是本次固定資產，寫入後不可覆蓋。
- `/releases/v3/…`、`/releases/v4/…`、`/releases/v5/…`、`/releases/v6/…` 保持既有發布內容。
- `/downloads/…`、`/exports/…`、`/runtime/…` 由 Worker 根據生效版本映射到固定資產。
- `/previews/v7/…` 映射到 `/releases/v7/previews/…`；完整渲染與縮圖是不同檔案。

`release_router.json` 記錄 current V7、fallback V6，以及實際 V6 已發布頁面的兩份 fallback HTML。這兩份 HTML 一同收入 `site_source/`，重建 Worker 不需要再向網路取舊頁面。V5/V6 原始包與固定發布檔案不會被本次模型覆寫。

## 先固定資產，最後切換

Worker 的 `activeRelease` 以 R2 `data.json.release_version` 決定頁面和當前入口。在它選到 V7 以前，新部署程式仍供應 V6 fallback 頁面並讀 V6 固定資產。正確順序是：

1. 完成 V7 Master、四檔 GLB、導航、離線 HTML、實際預覽與文件。
2. 在 ZIP 前將完整網站源碼及實際 `demo.html` 寫入模型包。
3. 產生檔案清單、哈希及完整 ZIP，凍結該模型包。
4. 在網站 checkout 和外部 upload list 產生最終發布 metadata；不寫回凍結包。
5. 構建 Worker，透過官方 Sites workflow 打包、保存並部署源碼。
6. 上傳所有固定資產，再上傳 runtime 清單、Release／catalog；最後才寫入 `data.json`。

任何上傳失敗都會中止，不會執行最後切換。正在進行的舊查看器 HTTP 請求不是跨請求交易；切版後重新開啟查看器可取得同一版本。公開固定資產有不可變快取；runtime 當前入口不快取；HTML 以 no-store 回傳。

### ZIP 前打包網站源碼

從網站 checkout 執行：

```bash
python scripts/bundle_site_source.py --package /absolute/skytree_v7/package --version V7
```

完成模式需要真實 V7 inventory、最終 runtime 清單及實際離線 HTML；`demo.html` 是最後離線查看器的逐位元組副本。`--source-only` 只供製作中準備，不是最終交付。包內 metadata 不遞迴寫入外層 ZIP 自身哈希。V4、V5、V6 歷史包使用已發布的絕對網址，不重複收入當前 ZIP。

### ZIP 凍結後同步及構建

```bash
python scripts/sync_release_metadata.py \
  --package /absolute/skytree_v7/package \
  --version V7 \
  --zip-metadata /absolute/skytree_v7/zip_release_v7.json \
  --upload-list /absolute/skytree_v7/site_uploads_v7.json \
  --virtual-current-aliases
python scripts/build_worker.py
```

`--virtual-current-aliases` 可避免把 ZIP 和每個 GLB 重傳到當前別名。同步器依照 Worker 的同一映射計算 backing key，而且只省略「固定目標也在同一上傳清單，且其本地來源是同一實際檔案」的物理副本。省略的別名、backing key 和節省位元組記錄在外部 upload list。固定 runtime manifest、catalog 和 `data.json` 不會省略。若不帶此旗標，會保留相容的物理別名上傳，發布順序不變。

源碼由官方 Sites helper 用完整 prior opening result 與憑據處理 commit、push、archive，然後由專案擁有者呼叫 native Sites 保存及部署。不要自行替代官方發布結果或編造 URL。

### 上傳器的隱藏標準輸入

執行 `python scripts/upload_release.py`，在它顯示準備提示後，透過隱藏標準輸入送入一行 JSON：

```json
{"origin":"ACTUAL_DEPLOYED_ORIGIN","token":"SESSION_ONLY_UPLOAD_TOKEN","files_manifest":"/absolute/skytree_v7/site_uploads_v7.json"}
```

這是參數格式示例，不是真實憑據。令牌只保留於會話記憶體，不放進檔案、shell 參數或公開輸出。一次執行會依清單排序完成整批，不需手工 split。可選 `publish_stage` 只重跑特定階段；前序階段必須已成功。固定資產若遠端 SHA-256 相同會 reuse，不會覆蓋不同 bytes。普通物件直接上傳，大檔以 16 MiB 分段、最多三個同時傳輸後原子完成物件；主要交付仍是一個完整 ZIP。

## V7 runtime 與原生工程的邊界

V7 保留 V5 真實葉型、配色、原始評估法線。新增下層葉群複製同一原型；沒有套用 V6 薄葉造型、葉脈 bitmap 或手機專用裁葉輪廓。所有保留葉都是原型的閉合 12 三角形；低檔按短枝群選取完整葉並優先照顧低冠覆蓋。少量 LOD 放大只使用 V7 實測 architecture_exclusions 限制，缺少此報告時取消放大。

室內使用 `v7_material_family` 和 `v7_detail_tier`，以同集 TV007–TV009 的重建結果為來源。材質粗糙度讀取實際原生值，以 0.05 級距合併；部分材質附本專案製作的溫和紋理。它不是完整烘焙每個 Blender 節點。紋理尺寸為手機 256²、普通 512²、高／超高 1024²，相同圖像在 GPU 按內容雜湊共用。

查看器新增「金黃樹冠」開關，預設關閉，約三秒由原色漸變。只作用於 `material.extras.main_tree_leaf` 標記的整個主冠及新增低冠，灌木不變金黃；對附近外部表面加有限的解析暖光近似。這是創作狀態，不是已核驗電影逐幀還原，也不是完整原生日夜、天氣、體積輝光或間接照明。瀏覽器設定減少動態效果時直接切換。GLB 單獨導入是原色基準，完整金黃原生控制仍保存在 `.blend`。

最多四個工程標記燈位可近似為室內局部點光（手機最多一個、普通兩個）。視錐／距離篩選、分區按需載入、GPU 資源卸載、空閒降頻和像素預算均保留。實際數量取自本輪導出報告；不宣稱零碰撞、任意手機 60 FPS、8K 即時運行或未量測的全場景提速。Blender 合成效果按實際本輪渲染報告標示，不把 V6 濾波狀態沿用為 V7 證據。

## 四幅原創程序肖像的保留

V7 的四幅畫布採用原生 `_portrait_material` 完全相同的線性色彩與依序橢圓配方，確定性產生內嵌 sRGB 圖像。手機使用 256²，其餘三檔 512²；這些是專案自製的抽象色塊肖像，不是原片截圖。UV 由各畫布原始局部 mesh 邊界的 Generated X/Z 轉換，使用 clamp-to-edge；不套用世界座標重複紋理。白色頂點色與 BaseColorFactor 避免重複染色，paper 材質使用原生粗糙度。四幅畫布在所有檔位保留完整幾何與圖像，不再退回空白基色。其他未逐項烘焙的程序材質仍以完整 `.blend` 為準。
