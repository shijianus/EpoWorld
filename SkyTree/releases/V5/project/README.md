# 天空樹 V5 · 樹蔭、小路與溫暖的家

**本地查看構建模型：直接開啟 [SkyTree_Local_Viewer.html](SkyTree_Local_Viewer.html)。** 這是內嵌真實手機檔四個分區的離線探索頁，不需伺服器或網路。主樹與地面載入後，預設進入地面第一人稱；電腦使用 WASD 與滑鼠，手機使用左側移動搖桿與拖曳轉頭。

**要切換手機／PC 普通／高／超高四檔，請開完整本地網站。** 在解壓後的包根目錄執行：

```bash
python3 site_source/scripts/serve_local.py --package . --version V5
```

接著開啟 **[http://127.0.0.1:8765/](http://127.0.0.1:8765/)**。預設埠為 `8765`；這是本機服務，按 `Ctrl-C` 停止。首頁與三維頁分開載入；也可直接前往 [http://127.0.0.1:8765/viewer.html](http://127.0.0.1:8765/viewer.html)。單一離線 HTML 只內嵌手機資產，其他檔位使用完整本地網站或公開網站。

**完整編輯、原生晝夜、四季、天氣與特殊點燈，使用 [SkyTree_Master.blend](SkyTree_Master.blend)。** 本版製作版本為 **Blender 4.3.2**，原生渲染器為 **Eevee（`BLENDER_EEVEE_NEXT`）**，預設輸出 **1920×1080**，預設視口為 **SOLID 材質色**，動畫時間基為 **60 fps**。7680×4320 是可選靜圖輸出尺寸；這些設定不代表裝置已實測達到即時 8K 60 fps。

## 1. 本版的方向與使用入口

V5 依使用者授權發展**原創溫暖漫畫外觀**：枝條有主次，冠瓣保留寬大的三維體積，木屋、入口與庭院形成清楚的生活空間。歷史《摩爾莊園》電影／電視動畫參考仍保留來源與證據等級；V5 的新枝葉、配色和遊玩方式不再聲稱是電影逐畫面還原。`Film_Base` 作為既有預設名稱保留，以相容原生動作與檔案。

| 想做什麼 | 使用入口 | 範圍 |
| --- | --- | --- |
| 快速離線走進場景 | `SkyTree_Local_Viewer.html` | 真實手機檔、第一人稱、自由觀景、40 秒預設導覽與當次效能資訊 |
| 選擇四檔實際資產 | 完整本地網站的 `viewer.html` | 手機／普通／高／超高、分區載入、空間批次及分檔光影 |
| 編輯模型與完整環境 | `SkyTree_Master.blend` | 原生物件、材質、控制、四季、天氣、點燈、相機與動畫 |
| 在其他軟體使用靜態模型 | `exports/SkyTree_*.glb` | 各檔基準狀態幾何、相容材質與頂點色 |
| 看本版實際完成影像 | `previews_v5/`、`render_production_v5.json` | 僅按已完成生產條目列入；影片 FPS 與原生時間線分開記錄 |
| 重新構建展示站 | `site_source/` | 完整頁面、`demo.html`、查看器來源、Worker 與本地／發布工具 |

網站與離線頁需支援 **WebGL 2** 的瀏覽器。正常使用已交付工程和模型，不必執行構建腳本、安裝 Blender 外掛或下載付費資產。

## 2. 開始探索與匯入模型

### 瀏覽器：第一人稱與自由觀景

主路線是 **外圍小路 → 看完整樹冠 → 庭院環路 → 樹根與入口 → 台階及平台 → 主活動空間 → 返回院落**。畫質切換使用不同的實際 GLB 資產，但共用同一份地面與障礙資料。

- **電腦第一人稱：** 點擊畫面後移動滑鼠轉頭，WASD 行走；`Esc` 釋放滑鼠。方向鍵也可控制前後與轉向，左 Shift 可加快行走。
- **手機第一人稱：** 左側搖桿移動；在畫面其餘區域拖曳轉頭。
- **預設漫遊：** 按「預設漫遊」沿原生相機路線走約 **40 秒**。資料取自 `FP_Start` 的 5001—7400 幀，包含 161 個實際相機取樣點；室內未完成載入時會等待。
- **自由觀景：** 可拖曳環繞、滾輪縮放，Shift／右鍵拖曳平移；觸控使用雙指縮放／平移。另有主樹全景、入口、庭院、環繞與回到起點。
- **本地 GLB：** 手動選擇其他 GLB 後使用自由觀景。單獨一個 GLB 沒有本專案的共用導航資料，不會自動啟用第一人稱通道。

主室內採距離載入，載入完成前不讓玩家直接走進尚未顯示的空間。這是簡單場景探索控制，不是通用遊戲物理引擎；導航的具體範圍見第 4 節。

### Blender：Open 與 Import 的差別

1. 在 Blender 使用 **File > Open** 開啟 `SkyTree_Master.blend`。預設為第 **1** 幀、`Film_Base`、主相機 `FP_Start`。
2. 預設 SOLID 材質色視口便於編輯和查看幾何。要看完整原生天空、環境受光及材質，切換至 **Rendered**；Material Preview 若使用工作室環境，需啟用 **Scene World / Scene Lights** 才會使用工程環境。
3. 跳至 **5001** 幀，將播放範圍設為 **5001—7400**，在相機視圖播放原生漫遊。
4. 從其他 Blender 工程取用內容可按需 **Append** 集合或物件。

`.glb` 則使用 **File > Import > glTF 2.0**。`exports/SkyTree_Base.glb` 是 **PC 普通檔**的基準狀態副本；其他完整檔為 `SkyTree_Mobile.glb`、`SkyTree_Standard.glb`、`SkyTree_High.glb`、`SkyTree_Ultra.glb`。它們由 V5 原生第 1 幀產生，包含主樹、樹屋、室內及對應細節檔的核心周圍環境。

**GLB 和網頁不是 Blender 完整環境系統的替代檔。** 匯出會在臨時網格中處理曲線、修改器、空間批次與簡化，保留相容材質和頂點色；不完整保存 Blender 世界天空、程序化節點、體積、合成器、原生驅動或全部材質動畫。網頁使用本專案的暖色漫畫著色、直接光與環境近似；網頁目前顯示靜態基準幾何，沒有執行原生葉片／草的風動；完整晝夜、天氣、四季、點燈、風動和編輯能力以 `.blend` 為準。

## 3. V5 已生成的模型與四檔資產

### 枝條、葉冠與木色

V5 把過密的舊冠層重做為 **18 個冠瓣：下層 11、中層 4、頂層 3**，共 **10,528 片封閉實體葉、73 條受控中枝和 752 組短葉梗**。每葉 8 個頂點、12 個三角形，有背面和體積。冠瓣有穩定的支撐、風動支點與葉片 ID；整個冠層共 **85 個物件**，其中 66 個 Mesh、18 個風動引導物及 1 個總父級。

11 處原有粗枝末端以新的短漸細分叉接續，每處附帶 28 片葉。接點嵌入既有木體，葉基部接上短梗；原主幹、樹根和主要木體幾何保留。這些刻意的接合屬本專案造型，不是全場景任意物體之間「零相交」的聲明。

最終冠層修整進一步加寬並加強葉面的立體折面，讓 **730 條冠瓣短梗**在原接點上向上下展開，連接中層與頂層輪廓。葉數仍是 **10,528**，沒有新增葉片、物件、遮空殼或球體；葉基部與短梗使用同一位移規則，穩定 ID、季節／風動控制和覆霜網路保留。最新位置以 Master 和 [canopy_fullness_v5.json](reports/v5/canopy_fullness_v5.json) 為準，初次冠瓣配方不是最終頂點位置。

配色採暖木、克制的陶瓦暖色和分層青綠葉色，減輕高頻質感。原生季節色彩仍由 `ENV_Control` 驅動；部分葉的局部季節尺寸以葉基部為中心變化，木體和房屋不隨季節重生成。來源：[art_structure_v5.json](reports/v5/art_structure_v5.json)。

### 燈具支撐與原生漫畫收尾

72 盞既有特殊燈重新錨定到實際木體，新增 **72 支有體積的吊桿**，同步實際燈光跟隨原有動畫。另有一盞 `V5_Daylight_Readability_Fill` 日間補光，其強度由時間與雲量驅動，屬實際直接光，不是烘焙 GI。燈具支撐與補光屬原生設計擴充；點燈原片未核實標籤維持不變。來源：[native_presentation_v5.json](reports/v5/native_presentation_v5.json)。

原生合成器新增 **Size=3 像素的各向異性 Kuwahara**，在原有 Glare 之前做克制的漫畫表面處理。`ENV_Control.illustration_finish` 範圍 **0—1**、預設 **1**；設為 **0** 會繞過這個濾鏡，後段原有 Glare 仍保留。這是只使用實際渲染像素的確定性影像運算，**不使用 OIDN／OptiX 神經降噪，不生成 AI 圖像資產**。原始三維幾何不受濾鏡影響，GLB／WebGL 不套用此後製；Workbench 結構生產也不啟用它。實際設定見 [install_comic_finish.py](scripts/v5/install_comic_finish.py)；節點用途見 [Blender 4.3 官方手冊](https://docs.blender.org/manual/en/4.3/compositing/types/filter/kuwahara.html) 與 [4.3 API](https://docs.blender.org/api/4.3/bpy.types.CompositorNodeKuwahara.html)。

### 原生編輯負載

| 項目 | 整合前輸入 | V5 原生整合後 |
| --- | ---: | ---: |
| 場景物件 | 8,693 | **3,691** |
| Mesh 物件 | 7,543 | **2,542** |
| 按物件累計網格多邊形 | 3,044,414 | **603,324** |
| 唯一網格多邊形 | — | **414,840** |
| 封閉實體葉 | 64,512 | **10,528** |

重複屋面、平台零件和普通草叢整理為 **79 個批次**，納入 **1,567 個來源物件**。批次保留分離的網格島、來源名稱、`v5_source_island` 屬性和相容的可編輯 Bevel；沿原漫遊路線選定的 **80 叢近景草**保留原生風動，其餘被批次化的草採用實際第 1 幀姿態，季節材質仍可變。這是降低依賴計算的明確取捨。來源：[native_scene_v5.json](native_scene_v5.json)、[native_batches_v5.json](reports/v5/native_batches_v5.json)。

### 四檔完整 GLB 的實際數量

| 檔位 | 三角形 | 完整 GLB 大小（bytes） | Primitive | Mesh 節點 | 保留實體葉 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 手機低檔 `mobile` | **164,594** | **6,625,500** | 174 | 169 | 2,319 |
| PC 普通 `standard` | **376,060** | **13,392,792** | 213 | 197 | 5,267 |
| PC 高 `high` | **677,566** | **23,470,472** | 214 | 198 | 8,007 |
| PC 超高 `ultra` | **1,176,270** | **39,945,416** | 214 | 198 | 10,528 |

每檔另有 `core`、`interior`、`courtyard`、`distant` 四個 GLB 分區。手機主樹／地面 `core.glb` 為 **89,643 個三角形、3,215,276 bytes**，其餘區域可分開載入。以上大小是完整 GLB；分區各自有容器資料，其大小加總會略有不同。來源：[runtime_asset_report.json](reports/v5/runtime_asset_report.json)、[runtime_manifest.json](runtime/runtime_manifest.json)。

**多邊形、匯出三角形、primitive、當幀 draw calls 和 FPS 是不同指標。** 歷史 V4 GLB 的內容基準為 5,082,621 個按節點累計三角形、8,232 個 mesh 節點、查看器合批前 20,646 個 primitive；這不代表舊查看器每幀一定執行同樣次數的 draw call。V5 的資料量降低也不能直接換算成每台裝置的幀率提升。

### 光影與效能預算

手機檔採頂點明暗、簡單受光與地面樹蔭近似，不建立方向光陰影圖。PC 普通檔使用 **1024²** 方向光陰影圖，高／超高使用 **2048²**；高檔仍保留視錐、距離與批次處理。這些是有限範圍直接陰影，不是動態全域照明或 Blender 物理光照的完整復刻。

手機的設計目標為 **30 fps**，其他檔為 **60 fps**；它們是目標，沒有對使用者的手機／顯卡作實測保證。前端會按視窗、DPR、像素上限與負載調整畫布；自適應縮小像素不等同自動切換幾何檔位。

右下角「⋯」可展開效能面板，查看實際畫布、當幀繪製呼叫、可見三角形、原始 primitive、整理後批次及已載入幾何緩衝。可自行按「記錄 10 秒表現」下載當次裝置記錄；這不是預先附上的手機跑分。幾何緩衝 bytes 不包含瀏覽器和 GPU 的全部用量。靜止時約 **4 fps** 是主動節能重繪，互動時恢復實時繪製；頁面隱藏時暫停。

更多數據口徑、各檔預算及方法來源見 [V5_RENDERING_AND_PERFORMANCE.md](docs/V5_RENDERING_AND_PERFORMANCE.md)。

## 4. 地面導航、空間與接合邊界

四檔共用從原生實際幾何產生的導航骨架：水平區域約 **−85 至 +85 m**，格距 **0.25 m**、**681×681** 節點，高度以 1 cm 精度儲存。眼高 **1.6 m**、身體高 **1.8 m**、半徑 **0.26 m**、步高上限 **0.30 m**、行走速度 **2.2 m/s**，都是工程設定，不是原作人物官方尺寸。

導航只把真實地形、道路、入口台階／平台／門檻及室內地板當作地面；不把桌面和屋頂當作可走樓層。障礙來自主幹、根部、低處建築、家具、圍欄和較大實物，草葉與小裝飾排除。阻擋格已含角色半徑及約 **0.1767767 m** 的格半對角線餘量，實際表面查詢距離約 **0.4367767 m**；前端不再重複膨脹，採短步移動及沿障礙滑動。

主幹與內牆採真實中空木體表面和體內判定，沒有用實心圓柱封住房間。資料實際記錄門和四扇圓窗，室內載入／卸載距離為 **18／28 m**；**門戶遮擋裁剪保守關閉**。目前使用視錐、距離和分區載入，不能把它們稱為已完成的通用遮擋系統。

本次導航從 **33 個地面來源、416 個障礙來源**生成；實際建置記錄見 [navigation_build.json](reports/v5/navigation_build.json)。0.25 m 格網、有限身體取樣高度和保守餘量會近似小細節，也可能縮窄通道。這是單層高度場與固定障礙方案，沒有跳躍、蹲伏、動態剛體或上下疊層交通；不保證任意自由移動都達到精確物理碰撞。搬動家具、門牆或地面後，需重建導航。

### 樹屋與主要室內沿用的空間

四組上部樹屋保留平台板、擱柵、主梁、斜撐與樹體支座，屋面具有殼體、椽條、檐梁、瓦片、屋脊和封檐。後部為明確封閉的服務面板；**它們是有完整殼體的觀景小室，沒有連續的上層通行系統**。木構表達是本專案設計，未作真實建築承載認證。

主室內有連續內牆、四個真圓窗洞、護牆板、踢腳、頂圈與承托天花。入口和相鄰 `Window00` 使用共享木構接點 `V4_Shared_Entry_Window00_Joinery`，保留 **2.82×3.82 m** 門淨口及 **0.64 m** 半徑窗淨口；內門框退後 60 mm，外窗框、玻璃和外木體保留。這項既有修補處理了原長門洞內襯與長窗套的實際交叉。

室內地板頂面為 Blender **z=0.625 m**，約 1.6 m 眼高對應 **z=2.225 m**。茶桌位於會客區，凳子預設收在書桌下；歷史定向空間紀錄的右側保守淨寬約 **1.259 m**、中央入口通道 **1.2 m**，以預設家具位置為前提。這些尺寸不是整個場景的零交叉保證；木接點、根部入土、枝葉遮疊與隱藏承托嵌入均有刻意保留。來源：[interior_refinement_v4.json](reports/v4/interior_refinement_v4.json) 及本版導航紀錄。

## 5. 原生第一人稱與動畫時間線

`FP_Start` 為地面起點相機，`FP_Rig.eye_height_offset` 可調整眼高，`FP_Start` 的 **Lens** 可改變視角；工程初值約為 **65° 水平視角**，預設無明顯頭部晃動。原生相機路線與瀏覽器的高度場玩家控制分開；瀏覽器導覽使用原生路線取樣。

| 原生動畫 | 幀範圍 | 內容 |
| --- | --- | --- |
| 第一人稱漫遊 | **5001—7400** | `FP_Start`，約 40 秒，含樹冠、環路、入口和室內停留 |
| 晝夜循環 | **2501—3101** | 約 10 秒狀態循環，連動太陽、天空、主光及環境亮度 |
| 四季漸變 | **3251—3851** | 約 10 秒，在同一主幹、地形和房屋上改變季節 |
| 特殊點燈 | **4001—4601** | 約 10 秒，點亮、保持及回落 |
| 降雨至雨後 | **7501—8101** | 約 10 秒，雨量與地表濕潤分別變化 |

以上均為 **60 fps 原生時間線**。交付影片的輸出 FPS、播放時長及是否時間壓縮另見媒體生產紀錄；不把時間線的 60 fps 當作已輸出的 60 fps 影片。

在 Blender 自由查看時，可於 3D 視口選 **View > Navigation > Walk Navigation / Fly Navigation**，或按 **F3** 搜尋命令。WASD 移動、滑鼠轉向；Walk 可用滾輪調整本次速度。眼高、速度與重力偏好位於 **Edit > Preferences > Navigation > Walk & Fly**。若不想更動動畫相機，先退出相機視圖再導航。

**Blender Walk／Fly 是視口導航。** 它不是本專案瀏覽器的高度場控制器，也不提供本專案任意牆體的可靠遊戲碰撞。開關 Walk 重力不能當作已完成角色物理的證明。

## 6. 十個原生可重複預設

將環境主時間線跳至對應幀即可調用。也可選中 `ENV_Control`，在 **Dope Sheet > Action Editor** 選擇 `ENV_PRESET__<名稱>`，讓環境保持該預設，再播放同一段 **5001—7400** 漫遊。完成後選回 **`ENV_Timeline_All_States`** 並跳至第 **1** 幀恢復預設主時間線。

| 預設 | 幀 | 時間／季節相位 | 狀態與依據 |
| --- | ---: | --- | --- |
| `Film_Base` | **1** | 13.4／0.25 | V5 暖漫畫基準白天；名稱沿用，相容原生動作，不是電影逐畫面還原聲明 |
| `Spring_Morning` | **101** | 7.6／0.00 | 春季清晨，設計擴充 |
| `Summer_Day` | **201** | 12.8／0.25 | 夏季白天、青綠冠層，設計擴充 |
| `Autumn_Sunset` | **301** | 17.6／0.50 | 部分暖葉色、局部葉量變化與日落，設計擴充 |
| `Winter_Snow` | **401** | 10.2／0.75 | 葉面覆霜、保留的環境雪層與獨立降雪，設計擴充 |
| `Clear_Night` | **501** | 22.3／0.25 | 晴朗夜景，設計擴充 |
| `Cloudy_Day` | **601** | 13.0／0.25 | 雲量 0.88；可提高作陰天狀態 |
| `Mist_Morning` | **701** | 7.9／0.12 | 薄霧清晨，設計擴充 |
| `Rain_After` | **801** | 14.5／0.25 | 小雨量 0.22、濕潤度 0.8；雨停後仍可保留濕潤 |
| `Film_LightsOn` | **901** | 18.25／0.25 | 點燈強度 1；黃昏是展示選擇，不是已核實的原片時段 |

既有環境參數與原生動作名稱見 [environment_controls.json](scripts/environment_controls.json)；V5 保存的預設幀、基準值及新增 `illustration_finish` 見 [native_scene_v5.json](native_scene_v5.json) 與 [install_comic_finish.py](scripts/v5/install_comic_finish.py)。早期版本的 24 fps 幀號不適用於本表。

## 7. ENV_Control：參數、動畫與天氣

選取 `ENV_Control`，於 **Object Properties > Custom Properties** 編輯。參數已接到原生節點、驅動、Shape Keys 或物件狀態，不是空的屬性欄。預設工程與已保存預設不需重新跑構建腳本，也不依賴全域啟用 Python 自動執行。

| 參數 | 範圍 | 基準值 | 實際作用 |
| --- | --- | ---: | --- |
| `time_of_day` | 0—24 | 13.4 | 太陽／月亮方向、世界天空、主光、環境亮度與星光 |
| `season_phase` | 0—1 | 0.25 | 原生葉色、部分葉的局部尺寸、地表與周圍植被季節混合 |
| `cloud_amount` | 0—1 | 0.20 | 雲體、天空陰雲混合、直射光衰減 |
| `fog_density` | 0—0.035 | 0.0007 | 環境體積散射密度 |
| `rain_amount` | 0—1 | 0 | 室外降雨可見度 |
| `snowfall_amount` | 0—1 | 0 | 室外雪花可見度，與地面／屋頂雪層分開 |
| `snow_cover` | 0—1 | 0 | 葉面朝上覆霜，及保留的屋頂、根部、地面等幾何雪層 |
| `wind_strength` | 0—2 | 0.24 | 冠瓣和局部葉尖風動、保留的近景草輕擺、雲移動及雨雪傾斜 |
| `wind_direction` | 0—360° | 35° | Blender 世界 XY 平面的風向 |
| `special_light_mix` | 0—1 | 0 | 特殊點燈開關／漸變與分組亮起 |
| `special_light_strength` | 0—5 | 1 | 燈具發光與同步實際燈光的共同強度 |
| `preview_quality` | 0—1 | 1 | 雲及降水細節層的預覽／完整檔位；不替代渲染採樣設定，也不是網頁四檔選擇器 |
| `wetness` | 0—1 | 0 | 雨後地表濕潤，可在雨量歸零後保留 |
| `illustration_finish` | 0—1 | 1 | 原生合成器 3 像素 Kuwahara 漫畫收尾；0 繞過濾鏡、1 全量混合，位於 Glare 之前 |

四季相位為 **0／1 春、0.25 夏、0.5 秋、0.75 冬**，中間值混合。主幹、主要支撐、房屋與道路身份不變，不重新隨機產生另一棵樹。V5 的葉片和植被色彩採本專案原創方案。

要做動畫，可對自訂屬性插入關鍵幀。已有環境 Action 會在切換幀時重新求值；需要保留手動值時，先選擇合適的預設 Action、插入所需關鍵幀，或暫時解除該環境 Action 的關聯。原生形態和控制仍保留可編輯結構。

降水使用依既有屋頂位置製作的固定排除區：主樹屋 `(0,0)` 半徑約 **17 m**；三個農舍 `(-48,-12)`、`(42,-48)`、`(36,36)` 各半徑約 **15 m**，包含風漂移餘量。這可保守避免既定室內持續落雨雪，**不是通用屋頂碰撞**；移動或新增建築後要同步更新排除區。

冬季葉冠使用朝上法線遮罩覆霜，是表面著色，**不是具有深度、壓實和遮擋計算的物理厚積雪**。屋頂、樹根和地面的既有幾何雪層另行保留，降雪量與覆蓋量分開控制。

## 8. 來源、證據等級與點燈標籤

原始影視資料以《摩爾莊園3：魔幻列車大冒險》為歷史主版本，並保留 52 張電影／電視動畫參考、原始 `sources.json`、原編號及來源資料。FM001 為 **550×327** 的電影報導圖，可支持寬冠、粗幹、樹屋群、環路和田野的可見關係；原圖注沒有單獨指認樹名，主樹身份及正片時間碼仍保留未核實項。FM002 的具體地點對應亦未強行確認。

A18 的入口構件、A19—A21 的家具與木質空間語彙是跨版本參考；將它們接入完整三維空間屬工程推定，不能稱為原片已給出完整戶型。不同入口、城堡、瀑布、列車、海岸及海島保留來源區分，沒有當成天空樹旁已被證明的位置。

[reference_manifest.json](reference_manifest.json) 延續三類證據：**畫面直接可見、空間推定、設計擴充**。原始欄位保留簡體類名以維持資料相容。V5 的現行對象映射及新用途見 [reference_manifest_v5_addendum.json](references/reference_manifest_v5_addendum.json)；歷史 `LeafCluster_*`、V4 葉束等舊前綴不代表那些物件仍存在於 V5。

使用者本輪授權研究其他動畫／遊戲製作方法。Godot 官方文件、藝術家本人的植物製作文章及 Blender Studio 製作文章用於理解 LOD、實例、剔除、輪廓和光色層次，**不作《摩爾莊園》原片證據**，也沒有把第三方模型、遊戲畫面或 AI 圖混成原作參考。來源用途分別保存在 [METHOD_RESEARCH_V5.md](references/METHOD_RESEARCH_V5.md)、[method_research_v5.json](references/method_research_v5.json)；既有 V4 方法研究仍保留版本身份。

特殊點燈始終標註原文：

> **依据剧情线索重建，具体灯光细节待原片核验。**

現有二手劇情線索不足以證明準確燈具、顏色、數量、次序、時段、實體開花或枝葉形變。原生工程分開處理可見發光構件、同步實際燈光與合成器 Glare 輝光；Eevee 動態狀態使用同步燈光，不把一份靜態烘焙當成能自動匹配全部動態間接光。沒有用全樹過曝白色取代模型身份。

主要回查入口：

- [電影主樹報導](https://ent.sina.com.cn/m/c/2015-01-06/22074269095.shtml)
- [電影環境報導](https://news.66wz.com/system/2015/01/19/104335073.shtml)
- [央視《菩提大伯的一天》](https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml)
- [央視《誰動了神奇筆》](https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml)
- [央視《公主的宴會》](https://tv.cctv.com/2013/04/02/VIDEWEyORR3AxwtT9G0z0hnk130402.shtml)
- [《生命中的光》二手劇情定位線索](https://moegirl.uk/生命中的光)
- [Godot LOD](https://docs.godotengine.org/en/stable/tutorials/3d/mesh_lod.html)、[遮擋剔除](https://docs.godotengine.org/en/stable/tutorials/3d/occlusion_culling.html)、[MultiMesh](https://docs.godotengine.org/en/stable/classes/class_multimesh.html)
- [Rick Hoppmann／Tiny Worlds 植物製作方法](https://tinyworlds.artstation.com/blog/VY13/my-stylized-foliage-workflow)
- [Blender Studio 光照製作方法](https://studio.blender.org/blog/Sprite-Fright-Master-Class-Lighting-Rendering/)

## 9. V5 實際預覽與生產紀錄

本版媒體位於 **`previews_v5/`**。交付表依 [render_production_v5.json](render_production_v5.json) 中實際完成的條目和對應檔案整理；`runs` 裡尚在生產的工作、腳本預設規格及歷史 V4 媒體不自動算作 V5 完成品。實際引擎、解析度、取樣、時長、原生來源幀、輸出 FPS、處理方式和耗時以每項紀錄為準。

<!--V5_MEDIA_TABLE_START-->
| 已生成檔案 | 實際輸出 | 製作方式 |
|---|---|---|
| [00_Production_Hero.png](previews_v5/00_Production_Hero.png) | 768×432 | Cycles，48 樣本，原生漫畫合成 |
| [01_FirstPerson_Approach.png](previews_v5/01_FirstPerson_Approach.png) | 1920×1080 | Cycles，48 樣本，原生漫畫合成 |
| [02_Entrance_Warm.png](previews_v5/02_Entrance_Warm.png) | 1920×1080 | Cycles，48 樣本，原生漫畫合成 |
| [03_Main_Interior.png](previews_v5/03_Main_Interior.png) | 1920×1080 | Cycles，48 樣本，原生漫畫合成 |
| [04_Environment_Overview.png](previews_v5/04_Environment_Overview.png) | 1920×1080 | Cycles，48 樣本，原生漫畫合成 |
| [preset_Film_Base.png](previews_v5/preset_Film_Base.png) | 640×360 | Cycles，16 樣本，原生漫畫合成 |
| [preset_Spring_Morning.png](previews_v5/preset_Spring_Morning.png) | 640×360 | Cycles，16 樣本，原生漫畫合成 |
| [preset_Summer_Day.png](previews_v5/preset_Summer_Day.png) | 640×360 | Cycles，16 樣本，原生漫畫合成 |
| [preset_Autumn_Sunset.png](previews_v5/preset_Autumn_Sunset.png) | 640×360 | Cycles，16 樣本，原生漫畫合成 |
| [preset_Winter_Snow.png](previews_v5/preset_Winter_Snow.png) | 640×360 | Cycles，16 樣本，原生漫畫合成 |
| [preset_Clear_Night.png](previews_v5/preset_Clear_Night.png) | 640×360 | Cycles，16 樣本，原生漫畫合成 |
| [preset_Cloudy_Day.png](previews_v5/preset_Cloudy_Day.png) | 640×360 | Cycles，16 樣本，原生漫畫合成 |
| [preset_Mist_Morning.png](previews_v5/preset_Mist_Morning.png) | 640×360 | Cycles，16 樣本，原生漫畫合成 |
| [preset_Rain_After.png](previews_v5/preset_Rain_After.png) | 640×360 | Cycles，16 樣本，原生漫畫合成 |
| [preset_Film_LightsOn.png](previews_v5/preset_Film_LightsOn.png) | 640×360 | Cycles，16 樣本，原生漫畫合成 |
| [SkyTree_V5_FirstPerson_Walk.mp4](previews_v5/SkyTree_V5_FirstPerson_Walk.mp4) | 1280×720，20 秒，12 fps，240 張獨立渲染畫面 | Workbench 材質色／結構展示，無完整世界光照 |
| [SkyTree_V5_DayNight.mp4](previews_v5/SkyTree_V5_DayNight.mp4) | 640×360，4 秒，12 fps，48 張獨立渲染畫面 | Cycles，8 樣本，原生漫畫合成 |
| [SkyTree_V5_Seasons.mp4](previews_v5/SkyTree_V5_Seasons.mp4) | 640×360，4 秒，12 fps，48 張獨立渲染畫面 | Cycles，8 樣本，原生漫畫合成 |
| [SkyTree_V5_SpecialLights.mp4](previews_v5/SkyTree_V5_SpecialLights.mp4) | 640×360，4 秒，12 fps，48 張獨立渲染畫面 | Cycles，8 樣本，原生漫畫合成 |
| [SkyTree_V5_8K_Structure.png](previews_v5/SkyTree_V5_8K_Structure.png) | 7680×4320 | Workbench 材質色／結構展示，無完整世界光照 |
| [SkyTree_V5_8K_Structure_Thumbnail.png](previews_v5/SkyTree_V5_8K_Structure_Thumbnail.png) | 1920×1080 | 由已生成原生 8K 圖縮小的展示縮圖 |
| [SkyTree_V5_8K_Beauty.png](previews_v5/SkyTree_V5_8K_Beauty.png) | 7680×4320 | Cycles，16 樣本，原生漫畫合成 |
| [SkyTree_V5_8K_Beauty_Thumbnail.png](previews_v5/SkyTree_V5_8K_Beauty_Thumbnail.png) | 1920×1080 | 由已生成原生 8K 圖縮小的展示縮圖 |
<!--V5_MEDIA_TABLE_END-->

本輪媒體生產配置為：關鍵視角使用 Cycles **48 樣本**及上述原生漫畫收尾，預設對比使用 Cycles **16 樣本**，變化短片使用 Cycles **8 樣本**；不用 OIDN／OptiX。漫遊配置為 **20 秒、1280×720、12 fps、Workbench**，以 2 倍速度展示約 40 秒原生路線；8K 項目包含 Workbench 結構靜圖，以及 Cycles 16 樣本的日間彩色圖。這些是生產配置，是否完成及實際規格仍由上方交付表和完成條目決定。

展示影像來自 V5 Blender 工程的實際渲染；網頁優先使用最高 1280px 寬的 WebP 縮圖，點擊仍可取得完整原圖。縮圖只縮放與編碼，不使用影像生成，也不增加 Blender 渲染數量；派生關係記於 `render_production_v5.json` 的 `web_image_derivatives`。Eevee／Cycles 的環境畫面與 Workbench 的材質色／結構畫面會明確分開：後者使用工作室照明，不展示原生完整天空、體積及全部材質節點。

`structure8k` 與 `beauty8k` 工作以 4×4 原生相機視錐分塊、上下文邊和整數像素裁切拼接產生 **7680×4320** 靜圖；1920×1080 網頁縮圖會標明由原生 8K 成圖縮小。日間彩色 8K 在製作進程內保留世界、材質、實際光照與 3px Kuwahara，僅繞過寬範圍 Glare 以減少分塊邊界影響；Master 與特殊點燈動畫不作這項改動。低採樣分塊仍可能保有細微噪聲差異，這項產出不等於即時 8K 60 fps。實際完成情況以上表為準。

動畫源畫面由實際狀態和相機求值後渲染，FFmpeg 用於編碼。若使用 `--output-fps 24`，生產器會明記從 12 fps 真實畫面重複成 24 fps，這不增加獨立渲染幀，也不是 AI／光流補幀。較低 FPS 或解析度的內容預覽不代表原生模型的上限，更不是裝置即時效能測試。

原生整合與資產匯出的實際計數、程序用量及耗時分別記於 `native_scene_v5.json`、`reports/v5/runtime_asset_report.json`。本輪依要求沒有另設環境盤點、重新開啟、GLB 重導入或全場景驗收流程；定向製作觀察和交付渲染不被寫成全面零穿模認證。

## 10. 檔案與工程組織

| 檔案或目錄 | 用途 |
| --- | --- |
| `SkyTree_Master.blend` | 完整可編輯原生工程，預設 SOLID 材質色視口與基準狀態 |
| `SkyTree_Local_Viewer.html` | 內嵌手機四區和導航的單檔離線探索頁 |
| `exports/` | 手機、普通、高、超高完整 GLB；Base 對應普通檔 |
| `runtime/` | 16 個實際分區 GLB、四檔 manifest、共用導航 |
| `viewer/` | 查看器 HTML 殼、WebGL 邏輯、幾何解析、模板、資料契約及內嵌紀錄 |
| `previews_v5/` | 按實際生產報告收入的 V5 圖片與影片 |
| `native_scene_v5.json` | 原生數量、預設、工程設定與建置用量 |
| `reports/v5/` | 美術、冠層厚度、燈具呈現、合批、導航、資產與媒體的製作紀錄 |
| `render_production_v5.json`、`delivery_inventory.json` | 媒體完成紀錄與實際交付庫存 |
| `release_notes_v5.json`、`CHANGELOG.md` | 本版問題、成因、實作、預防規則與範圍 |
| `docs/V5_RENDERING_AND_PERFORMANCE.md` | 渲染／效能口徑、分檔取捨與導航限制詳述 |
| `reference_manifest.json`、`references/` | 影視證據、原始素材、方法研究及 V5 映射補充 |
| `scripts/v5/` | 新冠層、原生合批、最終冠層／燈具、漫畫合成器、導航、四檔匯出與媒體生產腳本 |
| `scripts/environment_controls.json` | 完整環境參數、預設及原生 Action 名稱 |
| `checkpoints/09_V4_Before_V5.blend` | 從既有 V4 核心重建 V5 的輸入檢查點 |
| `site_source/` | 完整展示站源碼、真實 `demo.html`、構建／服務／發布工具和源碼清單 |
| `history/releases/v3/SkyTree_Blender_Complete.zip` | 原樣 V3 完整歷史包，可由本地網站下載 |
| `history/v3/README.md`、`history/v4/README.md` | 原樣保留的歷史說明，不用作本版數據 |
| `file_manifest.json`、`SHA256SUMS.txt` | 包內檔案、bytes 和 SHA-256；排除清單自指哈希 |

Blender 採公尺制、Z 軸向上；GLB 和瀏覽器採公尺制、Y 軸向上，座標轉換為 `(x,y,z) → (x,z,-y)`。主要集合為 `TREE_STRUCTURE`、`TREE_FOLIAGE`、`TREEHOUSE`、`INTERIOR`、`TERRAIN_PATHS`、`PROPS`、`PROPS_V2`、`ENV_SKY_WEATHER`、`SPECIAL_LIGHTS`、`CAMERAS`、`CONTROLS` 與 `REF`。參考圖預設不參與最終渲染。

原生可打包依賴隨 `.blend` 保存，其餘必要檔案隨 ZIP 保持相對路徑。程序化材質和本專案自製幾何不需要執行時在線取得資產；沒有用原片角色、水印或字幕當作近景牆面材質。構建用工具和歷史腳本不等同正常開檔的運行依賴。

## 11. 修改與重建

正常使用成品不必執行本節。需要重新構建時，先在工作副本中修改；以下命令會生成或覆寫相應產物。除另有說明，命令從**解壓後的包根目錄**執行。Blender 命令包含 `--python-exit-code 1`，保留腳本異常的非零退出狀態。

### A. 從保留的 V4 檢查點建立 V5

```bash
blender -b checkpoints/09_V4_Before_V5.blend -t 6 --python-exit-code 1 -P scripts/v5/integrate_v5.py
```

入口依次套用 `refine_art_and_structure.py` 與 `consolidate_native_batches.py`，保存 V5 生產報告和 `SkyTree_Master.blend`。 接著依序完成已授權的冠層／燈具修整和原生合成器收尾：

```bash
blender -b SkyTree_Master.blend -t 6 --python-exit-code 1 -P scripts/v5/finalize_native_v5.py
blender -b SkyTree_Master.blend -t 6 --python-exit-code 1 -P scripts/v5/install_comic_finish.py
```

`finalize_native_v5.py` 套用 `refine_canopy_fullness.py` 與 `refine_native_presentation.py`，更新實際原生數量；`install_comic_finish.py` 保存可切換的 3 像素合成節點。**完成這兩步後，才生成導航、匯出和媒體。**

已有 V5 整合標記的 Master 不會被重複疊加；要重做造型時，從上述輸入檢查點重建。屋體、入口與室內的既有修補已在檢查點中，無需為使用 V5 重跑所有歷史階段。

### B. 生成共用導航，再輸出四檔資產

```bash
blender -b SkyTree_Master.blend -t 6 --python-exit-code 1 -P scripts/v5/produce_navigation.py
blender -b SkyTree_Master.blend -t 6 --python-exit-code 1 -P scripts/v5/export_runtime.py
```

導航生產器讀取實際 evaluated 幾何，寫出 `runtime/navigation.json` 和報告後恢復原幀，不保存 Master。匯出器在臨時資料中建立四檔與 16 分區，生成 runtime manifest，納入先前的導航；原生 Master 不被減面或覆寫。葉片按穩定 ID 整片取捨，入口周圍的主幹採較低折疊權重。Blender 4.3.2 隨附的 Python／NumPy 用於此步。

### C. 從 V5 Master 生產媒體

```bash
blender -b SkyTree_Master.blend -t 8 --python-exit-code 1 -P scripts/v5/produce_media.py -- --job hero --engine CYCLES --samples 48 --threads 8
blender -b SkyTree_Master.blend -t 8 --python-exit-code 1 -P scripts/v5/produce_media.py -- --job key --engine CYCLES --samples 48 --threads 8
blender -b SkyTree_Master.blend -t 8 --python-exit-code 1 -P scripts/v5/produce_media.py -- --job presets --engine CYCLES --samples 16 --threads 8
blender -b SkyTree_Master.blend -t 8 --python-exit-code 1 -P scripts/v5/produce_media.py -- --job walk --engine BLENDER_WORKBENCH --walk-seconds 20 --threads 8
blender -b SkyTree_Master.blend -t 8 --python-exit-code 1 -P scripts/v5/produce_media.py -- --job states --engine CYCLES --samples 8 --threads 8
blender -b SkyTree_Master.blend -t 8 --python-exit-code 1 -P scripts/v5/produce_media.py -- --job structure8k --threads 8
blender -b SkyTree_Master.blend -t 8 --python-exit-code 1 -P scripts/v5/produce_media.py -- --job beauty8k --engine CYCLES --samples 16 --threads 8
```

`key` 可用 `--key approach|entrance|interior|overview` 選一項；`presets` 可用 `--preset` 指定預設；`states` 可用 `--state daynight|seasons|special`。`--max-new-frames` 限制一輪新產動畫幀數，同一來源和參數可續跑；只有完整幀序列編碼後才記為完成影片。可用 `--engine CYCLES` 改用腳本支援的 CPU 生產路徑，實際參數與結果寫入報告。

這些是可執行的生產入口，不是已完成媒體數量聲明。影片編碼需 FFmpeg；可選 8K 分塊拼接需主機 Python 3 與 Pillow，按原生像素裁切拼接，不以 AI 生成或放大補足。這些工具不屬於開啟 `.blend` 或 GLB 的必要條件。媒體生產設定只作用於該進程，不保存回 Master。

### D. 重新組裝離線手機頁

```bash
python3 scripts/create_local_viewer.py
```

它把 `viewer_shell.html`、`runtime_v5.js`、`geometry_v5.js` 組裝成查看器，再讀取最終 runtime manifest，把 **手機四區**的原始 GLB bytes 分別內嵌；高畫質不塞進手機 HTML。輸出 `SkyTree_Local_Viewer.html` 及 `viewer/embedded_model.json`，記錄各區與 HTML 的大小和 SHA-256。分區按需解碼，不要求第三方 CDN 或網路函式庫。

### E. 更新庫存、網站源碼與完整 ZIP

先依實際已完成的模型、媒體及說明建立當版庫存：

```bash
python3 scripts/v5/make_web_thumbnails.py
python3 scripts/v5/finalize_release_documents.py
python3 scripts/v5/write_release_docs.py
python3 scripts/package_v5_release.py
```

在獨立的可編輯站點源碼工作目錄中，將 `/absolute/path/to/package` 換成實際包根目錄後執行：

```bash
python3 scripts/bundle_site_source.py --package /absolute/path/to/package --version V5
```

此步將完整頁面、查看器來源、Worker、版本資料、工具及實際離線演示收入 `package/site_source/`，並產生源碼清單。`demo.html` 是當前 `SkyTree_Local_Viewer.html` 的逐位元組副本；不只是空模板或舊模型改標籤。手動編輯源碼時保留自己的工作副本，再生成交付源包；具體重建入口見 `site_source/README_RECONSTRUCTION.md`。

回到包根目錄，在最終說明、媒體、庫存及完整源碼都齊備後封裝：

```bash
python3 scripts/package_v5_release.py --zip ../SkyTree_Blender_Complete.zip
```

ZIP 放在包目錄之外，避免遞迴收入自身。此命令產生包內清單及完整 ZIP，並在 ZIP 外產生整包的 SHA-256／發布資料；不執行 Blender 重建或模型重新匯入。

## 12. 網站源碼、本地重建與歷史版本

`site_source/` 隨完整 ZIP 提供 `index.html`、`viewer.html`、**實際 `demo.html`**、查看器分離源碼、Worker 模板和產物、版本資料結構、可讀 Python 工具、`README_RECONSTRUCTION.md`、`HOSTING.md`、`source_manifest.json` 與 `source_bundle.json`。源包不包含登入憑證、發布令牌、Git 內部資料或依賴快取；這些也不是本地查看的必要條件。

從包根目錄重新構建 Worker 可執行：

```bash
python3 site_source/scripts/build_worker.py
```

需要讓本地網站提供你原本下載的**當前 V5 外層 ZIP**，可把其包外路徑傳給服務：

```bash
python3 site_source/scripts/serve_local.py --package . --version V5 --current-zip /absolute/path/to/SkyTree_Blender_Complete.zip
```

不傳 `--current-zip` 仍能看當前模型、四檔資產、媒體和說明。外層 ZIP 不會遞迴包含自己；網站以包內檔案和庫存重建本地資料，不需要重新生成 Blender 模型。若只複製 `site_source/` 而沒有模型／runtime／預覽，完整站點對應的下載資產不會自動出現；其單檔 `demo.html` 仍可獨立使用。

歷史版本分開保存：

- **V3 完整 ZIP** 已原樣收入 `history/releases/v3/SkyTree_Blender_Complete.zip`，可由本地版本歷史下載。
- **V4 完整 ZIP** 不再次嵌入 V5 包；使用既有固定公開地址：[下載歷史 V4](https://skytree-blender-studio-20261130.myteam-2246.chatgpt.site/releases/v4/SkyTree_Blender_Complete.zip)。其原發布記錄為 **331,997,837 bytes**，SHA-256 為 `7d6b4a456f892c07403d16c62f45a1212b47cfb06e6d9c36e7a7ab4f5e4a52d8`；離線時不會自動補齊這份歷史包。
- `history/v3/README.md`、`history/v4/README.md` 及各版紀錄保留原身份；舊圖、舊預設數據和舊多邊形計數不作 V5 當前結果。

公開發布需要目標站點的實際權限；本地重建不需要發布憑證。使用的完整網址、下載路徑、大小和 SHA-256 以實際發布站的版本紀錄為準，不由本地服務創造新的公開網址。

## 13. 打包規則與已知限制

完整包名為 **`SkyTree_Blender_Complete.zip`**。它包含實際模型、完整原生控制與動畫、四檔 GLB／分區、導航、必要依賴、參考、可讀腳本、說明、已完成媒體及完整網站源碼。文件清單記錄實際內容；`file_manifest.json` 和 `SHA256SUMS.txt` 不對自身或彼此做遞迴哈希。整包大小與 SHA-256 在 ZIP 外生成並用於公開版本下載，避免寫回後改變自身。

本版保留的邊界包括：

- 新造型與配色屬使用者授權的原創暖漫畫擴充；不聲稱官方尺度、不可見背面、官方完整戶型或電影逐鏡還原。
- 影視特殊點燈仍是 **「依据剧情线索重建，具体灯光细节待原片核验。」**；黃昏展示、燈具分組與節奏不能冒充已核實的原片設計。
- 上部四組樹屋有完整殼體和構造表達，未建立連續上層行走路線。共享地面導航不是通用物理引擎或全場景零穿模認證。
- 葉冠冬季覆霜是表面效果；環境雪層和降雪獨立，未建立通用深雪沉積、遮擋累積或屋頂碰撞。
- 80 叢選定近景草保留原生風動；其餘被合批的普通草固定於實際基準姿態。改動家具、建築或路面後，需同步更新導航與降水排除區。
- 網頁手機受光含藝術近似，PC 方向光影圖覆蓋有限；門戶遮擋關閉，沒有通用遮擋系統或動態全域照明聲明。
- `.blend` 的完整環境、風動、材質節點與動畫不完整移植到靜態 GLB／網頁；三種入口的能力不能互相混稱。原生漫畫合成濾鏡只處理成圖，不改幾何，也不在網頁執行。
- 30／60 fps 是即時檔位目標；60 fps 原生時間線、可選 8K 靜圖、交付影片輸出規格與裝置即時幀率是不同指標，沒有任意手機／PC 或即時 8K 60 fps 的保證。

Blender 4.3 官方參考：

- [Walk／Fly 導航](https://docs.blender.org/manual/en/4.3/editors/3dview/navigate/walk_fly.html)
- [資源打包](https://docs.blender.org/manual/en/4.3/files/blend/packed_data.html)
- [Kuwahara 合成器](https://docs.blender.org/manual/en/4.3/compositing/types/filter/kuwahara.html)、[Blender 4.3 節點 API](https://docs.blender.org/api/4.3/bpy.types.CompositorNodeKuwahara.html)
- [glTF／GLB 匯入與匯出](https://docs.blender.org/manual/en/4.3/addons/import_export/scene_gltf2.html)
