# 天空樹 V7 · 繁冠金葉・原作室內

**本地查看構建模型：開啟 [SkyTree_Local_Viewer.html](SkyTree_Local_Viewer.html)。** 單檔 HTML 內嵌本版手機四分區、導航與全冠金色切換，不依賴 CDN 或在線資產。桌面以 WASD／滑鼠移動，手機使用搖桿與拖曳轉頭。

完整四檔本地網站在解壓後包根目錄執行：

```bash
python3 site_source/scripts/serve_local.py --package . --version V7 --port 8765
```

開啟 [http://127.0.0.1:8765/](http://127.0.0.1:8765/)；直接模型頁是 [viewer.html](http://127.0.0.1:8765/viewer.html)。單檔 HTML 只內嵌手機檔；PC 普通、高、超高使用完整本地網站或[公開網站](https://skytree-blender-studio-20261130.myteam-2246.chatgpt.site)。`Ctrl-C` 可停止本地服務。

完整可編輯工程是 **[SkyTree_Master.blend](SkyTree_Master.blend)**。製作版本 **Blender 4.3.2**，保存渲染器 **BLENDER_EEVEE_NEXT**，預設輸出 **1920×1080**，原生時間線 **60 fps**。這些是工程設定，不是即時 8K60 裝置實測。

## 1. 本版的三項修正

回復指定的 V5 葉片形狀與常態材質，補足主分叉以下的連續低冠；室內依《誰動了神奇筆》同集三張原圖重建，全部主樹葉片可切換金色發光。

### 保留 V5 葉型，讓同種葉層往下接到主幹

本版從實際 V5 工程開始。原有 **10,528 片葉片**的幾何、折疊形狀、閉合厚度、原平滑法線及常態材質輸出保留；新下層直接複用相同 V5 葉片與短枝原型，沒有另換成不同的葉型。原 V5 葉片是本專案資產，不等於已由電影證明的官方微觀葉型。

新增 **23,261 片葉**，分為 **35 個完整枝群**與 **132 個完整短梢**，全主樹共 **33,789 片葉**。新增覆蓋包含主幹低冠、下延過渡及原輪廓內的叉枝橋接；整枝高度和輕微傾角錯開。可見大木枝的外側／下側另有短梢，位置從原主枝軸線投射到現有木質幾何的實際表面，再連回真實支撐，避免只把葉加在木枝背後。下表是實際構建時各新增層的葉片標高，Blender Z 向上，單位米：

| 新增層 | 區域數 | 葉片數 | 葉片標高範圍 |
| --- | --- | --- | --- |
| 沿主叉下延的覆蓋層 | 11 | 6,720 | 12.599–22.217 m |
| 內部叉枝之間的橋接層 | 9 | 6,160 | 18.987–25.665 m |
| 主枝下段外表面完整短梢 | 66 | 904 | 11.432–18.922 m |
| 主枝上段外表面完整短梢 | 66 | 924 | 15.362–23.370 m |
| 主幹周圍的低冠 | 8 | 3,781 | 8.342–15.198 m |
| 低冠接往主叉的錯落過渡 | 7 | 4,772 | 12.205–18.534 m |

這些數字描述低冠的實際幾何範圍，不把樹高寫成冠幅，也不代表輪廓內每個像素都不透空。新枝組保留與主幹的支撐連接；樹屋、窗面、屋頂及入口避讓使用當前建築的實際評估幾何與變換。它是建置規則，不是全場景任意移動的零穿模認證。詳見 [冠層報告](reports/v7/canopy_v7.json)。

### 室內回到同一集的原作家具關係

主活動室依 **CCTV《誰動了神奇筆》TV007、TV008、TV009**，時間碼分別為 **01:24.00、01:34.00、01:39.00**。這三張同集畫面支持棕褐圓扶手沙發、左側展示櫃、中央厚木桌、桌後綠椅、深青框暗色板面、右側低邊櫃及暖灰褐石板地面。桌面與櫃面只保留該組畫面支持的少量主要物件；材質和背面厚度由本專案製作。

既有 **V5 圓形樹腔、外部門窗與入口接口保留**；把這組電視動畫室內接入電影外部語言的巨樹，是明示的工程適配。家具背面、精確尺寸、圓牆上的布置和可行走空間屬空間推定，不能稱為官方電影完整戶型。A16、A19–A21、TV010–TV012 和 FM010 各自保留版本來源，不拼成同一個已證實房間。詳見 [室內報告](reports/v7/interior_v7.json)、[本版參考研究](references/REFERENCE_RESEARCH_V7.md)與[逐部件映射](references/reference_mapping_v7.json)。

室內的四幅小肖像是本專案依畫面位置製作的可編輯示意圖樣，不是把原片人像截圖貼上牆，也不主張已確認畫中人物身份。原作三張圖沒有提供完整可見吊燈設計，本版移除先前新增的吊燈外形；兩盞 Area Light 用於工程照明，網頁僅把這兩個位置近似為局部點光，沒有把它們宣稱成有原片依據的裝飾燈具。

### 全部主樹葉片的金色發光

`ENV_Control.special_light_mix` 從 0 到 1 連續切換**整個原樹冠與新增低冠**：0 使用原 V5 常態材質，1 使用有深淺層次的金黃色葉面與發光。主幹、家具和房屋保持自身材質身份。`special_light_strength` 控制葉面發光與同步燈光；強度 0 時可以只保留金色。

原生實作在強度 1 時葉片 Emission 為 **0.75**，另有 **16 盞同步 Area Light** 讓主幹及附近地面產生相應直接受光。舊小燈是次要裝飾。鏡頭輝光使用 Blender 4.3 的 Glare，閾值由常態 **1.4** 過渡至金光狀態 **0.7**，以保留葉片輪廓；沒有使用已移除的 Eevee Bloom 屬性，也沒有把提高 Emission 當成 Eevee 完整間接光照。

> 依使用者指定的全冠金色發光重建，具體原片幀與點亮節奏待核驗。

本次新增特殊狀態原片幀為 **0 張**。全冠金光是使用者明確指定的重建；二手情節條目只用於定位，不證明金色細節、原片時段或亮起節奏。沒有加入未獲原片支持的實體花瓣、花苞或粒子來冒充證據。

## 2. 檔案和功能入口

| 需求 | 檔案／入口 | 實際範圍 |
| --- | --- | --- |
| 單檔離線探索 | `SkyTree_Local_Viewer.html` | 手機資產、四區載入、簡化導航、漫遊與全冠金色切換 |
| 四檔即時查看 | 本地／公開 `viewer.html` | 手機、PC 普通、高、超高的實際資產與相同金冠控制 |
| 完整編輯與原生變化 | `SkyTree_Master.blend` | 可編輯幾何、材質、晝夜、四季、天氣、金光、相機與動畫 |
| 匯入其他軟體 | `exports/SkyTree_*.glb` | 對應畫質的基準幾何、相容材質與內嵌資源 |
| 重建網站 | `site_source/` | 完整頁面、實際 `demo.html`、查看器源碼、Worker 及構建／上傳／本地服務工具 |

網站需要支援 WebGL 2 的瀏覽器。正常打開已交付成品不必跑構建腳本、購買外掛或下載外部資產。

### Blender 開啟與 GLB 匯入

1. `.blend` 使用 **File > Open**；需要個別集合時可用 **Append**。
2. `.glb` 使用 **File > Import > glTF 2.0**。`SkyTree_Base.glb` 是 **PC 普通**的 `Film_Base`、第 1 幀基準匯出。
3. 預設相機是 **`FP_Start`**，預設幀 **1**。保存的視口使用 SOLID 材質色以降低編輯負擔；完整光照看 Rendered，Material Preview 使用工程燈光時需開啟 Scene World／Scene Lights。
4. 預設場景、已保存預設和原生簡單表達式驅動不依賴全局啟用 Python 自動執行。構建腳本是復現工具，不代替現成模型。

GLB 沒有完整保存 Blender 世界天空、程序化節點、體積、風動、四季控制或全部材質動畫。Web 的金冠切換由包內查看器程式實現，使用整冠材質變化和有界暖光近似；它不是原生 Area Light、GI、體積輝光或完整天氣系統。完整功能以 `.blend` 為準。

GLB 依實際材質基色和粗糙度類型，加上本專案製作的溫和通用表面紋理輸出。四幅肖像另用與原生節點相同的橢圓形狀、順序與顏色製作對應 PNG 並內嵌；其他程序字畫、布料及色塊圖樣沒有逐項完整烘焙，部分細節在網頁以相容基色呈現。完整原生材質仍在 `.blend`。

## 3. 四檔資產與細節取捨

| 畫質 | 實際三角面 | 保留主樹葉片 | 完整 GLB 位元組 | 網格節點 | 材質 primitive |
| --- | --- | --- | --- | --- | --- |
| 手機 | 423,203 | 22,883 | 19,024,544 | 228 | 359 |
| PC 普通 | 693,151 | 28,239 | 31,719,208 | 256 | 388 |
| PC 高 | 1,038,001 | 33,037 | 47,130,288 | 257 | 390 |
| PC 超高 | 1,528,792 | 33,789 | 68,620,588 | 257 | 390 |

`primitive` 是導出檔中的材質繪製單元數，不是實測 GPU draw call 或 FPS。所有檔位保留完整場景輪廓、門窗、主要家具和 V5 閉合葉形；葉片按穩定短枝群選取完整葉片，不任意刪去單葉三角面。新增低冠採更高最低保留比例；低檔小幅放大保留葉片時，仍受本版實測建築避讓體積限制。

| 畫質 | 畫布像素上限 | 更新目標 | 非葉材質紋理邊長 |
| --- | --- | --- | --- |
| 手機 | 900,000 | 30 fps 目標 | 256 px |
| PC 普通 | 2,000,000 | 60 fps 目標 | 512 px |
| PC 高 | 3,700,000 | 60 fps 目標 | 1024 px |
| PC 超高 | 8,300,000 | 60 fps 目標 | 1024 px |

| 畫質 | 實際內嵌肖像貼圖數 | 肖像貼圖邊長 |
| --- | --- | --- |
| 手機 | 4 | 256 px |
| PC 普通 | 4 | 512 px |
| PC 高 | 4 | 512 px |
| PC 超高 | 4 | 512 px |

主樹葉片不套用新葉脈貼圖或另一種法線造型；材質表面細節以本版原生值和導出規則為準。手機保留基本家具、厚度和支撐，較高檔補充可見接合、曲面細分與細小物件；非葉材質紋理解析度分檔。`v7_detail_tier` 的實際選擇、幾何減量與整葉生長限制記錄於 [四檔報告](reports/v7/runtime_asset_report.json)。

| 畫質 | 室內細節分檔 | 短梢群最低保留葉數 | 因建築避讓而限制擴葉的葉數 |
| --- | --- | --- | --- |
| 手機 | 完整家具體積、石地、肖像、主要沙發圖樣、盆栽葉 | 3 | 105 |
| PC 普通 | 加上扶手內面、門墊內面與植物莖 | 4 | 50 |
| PC 高 | 加上細小書頁筆畫、櫃把手、桌椅內嵌面與沙發布點 | 4 | 16 |
| PC 超高 | 保留最高幾何細節；不新增沒有原圖依據的家具內容 | 4 | 0 |

這裡的最低葉數是完成導出中的實際最小值；原生已為建築避讓刪除部分葉片的小短梢，其原始葉數也可能少於 14。它不是把每組都削到同樣片數，完整來源、保留比例和每檔放大規則另列於導出報告。

新增的 **132 個單短梢來源**在實際 PC 普通輸出中合為 **22 組葉片批次**，依所屬主枝與上／下段分組；葉數、整葉法線及分檔保留規則不因批次合併改變。 原生可編輯的短梢物件數和最終 Web 繪製批次數分開記錄。

網頁使用四區 `core / interior / courtyard / distant`、空間批次、視錐與距離裁剪、按距離載入／釋放，以及像素預算調整。首頁由使用者點擊載入 3D；頁面隱藏時暫停更新。這些機制降低無用負荷，但不等於在每一支手機上實測流暢。超高檔畫布像素預算約為 4K 級，並不是網頁 8K。

## 4. 第一人稱與原生漫遊

主線是外圍小路接近巨樹、停留看冠、繞入口、進入主活動室、從中央桌右側通道觀察並回到院落。原生 `FP_Start` 漫遊範圍 **5001–7400**，時間線 **60 fps**、約 **40 秒**；沒有明顯頭部晃動。路線與停留點見 [相機路線記錄](reports/v7/camera_route_v7.json)。

已完成漫遊影片為 **20 秒、1280×720、12 fps**，包含 **240 張實際渲染畫面**。 它使用 Workbench 材質色與實際幾何展示路線，不展示完整原生光照。 原生約 40 秒路線可被壓縮至 20 秒製作影片；影片的 12 fps、原生 60 fps 時間線和即時更新目標是不同指標，沒有以重複幀或 AI 補幀宣稱實際渲染 60 fps。

在 Blender 中可用 **View > Navigation > Walk Navigation / Fly Navigation**，或搜尋 `Walk Navigation`。WASD 移動，滑鼠轉頭；Walk 偏好設定可調眼高、重力與移動速度。工程眼高初值為 **1.6 米**，只是工程設定。Walk／Fly 是視口導航，不是遊戲角色碰撞控制器。

網頁另有單層高度場與固定障礙導航；移動、觸控、觀景和漫遊共用該資料。四組上部樹屋目前是可查看的完整殼體，沒有承諾可步行上樓的連續路線。導航資料與本版構建條件見 [navigation.json](runtime/navigation.json)及[導航記錄](reports/v7/navigation_build.json)。

## 5. 原生環境控制與十個預設

選取 `ENV_Control`，在 Object Properties 的 Custom Properties 編輯。動畫屬性可右鍵插入關鍵幀；製作自己的動畫時先複製目前 Action，避免直接改寫保存的演示。`ENV_PRESET__*` 和 `ENV_Timeline_All_States` 為已保存原生動作。切到下列幀即可回到對應狀態：

| 預設 | 幀 | 時刻／小時 | 季節相位 | 依據 |
| --- | --- | --- | --- | --- |
| `Film_Base` | 1 | 13.4 | 0.25 | 本版基準；名稱沿用，不代表逐鏡復刻 |
| `Spring_Morning` | 101 | 7.6 | 0 | 設計擴展 |
| `Summer_Day` | 201 | 12.8 | 0.25 | 設計擴展 |
| `Autumn_Sunset` | 301 | 17.6 | 0.5 | 設計擴展 |
| `Winter_Snow` | 401 | 10.2 | 0.75 | 設計擴展 |
| `Clear_Night` | 501 | 22.3 | 0.25 | 設計擴展 |
| `Cloudy_Day` | 601 | 13 | 0.25 | 設計擴展 |
| `Mist_Morning` | 701 | 7.9 | 0.12 | 設計擴展 |
| `Rain_After` | 801 | 14.5 | 0.25 | 設計擴展 |
| `Film_LightsOn` | 901 | 18.25 | 0.25 | 全部主樹葉片金色發光；原片細節待核驗 |

Film_LightsOn 的展示時段是工程選擇，不宣稱電影一定在該時刻點亮。十個預設的完整參數和本版路線記於 [environment_controls_v7.json](scripts/v7/environment_controls_v7.json)，V7 金光參數的最新作用如下表及本版冠層報告所述。根目錄 `scripts/environment_controls.json` 保留歷史配置，不能用其舊路線或舊燈點說明替代本版記錄。

| 參數 | 範圍 | 保存預設值 | 實際作用 |
| --- | --- | --- | --- |
| `time_of_day` | 0—24 | 13.4 | 太陽／月亮方向、天空、主光、環境亮度與星光 |
| `season_phase` | 0—1 | 0.25 | 0／1 春、0.25 夏、0.5 秋、0.75 冬；相鄰季節連續混合 |
| `cloud_amount` | 0—1 | 0.2 | 雲體、全天空陰雲混合與直射光衰減 |
| `fog_density` | 0—0.035 | 0.0007 | 環境體積散射密度 |
| `rain_amount` | 0—1 | 0 | 室外降雨可見度；保留建築排除區 |
| `snowfall_amount` | 0—1 | 0 | 降雪量；與表面覆雪獨立 |
| `snow_cover` | 0—1 | 0 | 葉面上向覆霜與保留的屋頂／根部／地面雪層 |
| `wind_strength` | 0—2 | 0.24 | 枝群、葉尖和草的分層微風，並關聯雲與降水 |
| `wind_direction` | 0—360 | 35 | Blender 世界 XY 平面方向，單位度 |
| `special_light_mix` | 0—1 | 0 | 全部主樹原冠與低冠的金色轉換；同步實燈與 Glare 閾值 |
| `special_light_strength` | 0—5 | 1 | 金色葉面 Emission 與同步實燈強度；0 可保留金色而不發光 |
| `preview_quality` | 0—1 | 1 | 原生雲／降水預覽細節，與網頁四檔和渲染採樣分開 |
| `wetness` | 0—1 | 0 | 雨後地面濕潤，可獨立於降雨量保留 |
| `illustration_finish` | 0—1 | 0.35 | 原生 3px Kuwahara 混合，0 繞過；不改幾何或 GLB |
| `surface_noise_filter` | 0—1 | 1 | Diffuse Color／Normal 引導的原生雙邊濾波混合，0 繞過 |

連續演示：晝夜 **2501–3101**、四季 **3251–3851**、全冠金光 **4001–4601**、雨至雨後 **7501–8101**。春夏秋冬共用同一樹幹、道路、房屋和穩定葉群。原生 `preview_quality` 管理雲／降水細節，與 Web 四檔資產及渲染樣本數分開。

保存工程中的表面濾波與 Kuwahara 只處理實際渲染像素，沒有改變模型幾何，也不套用到 GLB／Web。它們可能柔化微小表面細節；可把 `surface_noise_filter` 與 `illustration_finish` 設為 0 繞過。實際媒體採用的引擎、採樣、濾波和降噪方式均由製作紀錄列出。

## 6. 實際完成的預覽

以下條目均由最終本版 `.blend` 實際渲染或由其完成原圖生成縮圖，並且同時匹配最終 Master 與原生場景記錄的 SHA-256；不將舊版、未完成動畫或計畫項目混入。

目前列入 **6 張 1920×1080 關鍵視角、10 張同機位預設對比、4 段影片、2 張原生 8K 靜圖**。六個主視角的設計內容是接近樹、入口、主室內、全景、低冠、全冠金色；實際完成項目以表格為準。

| 完成檔案 | 實際規格 | 渲染方式 |
| --- | --- | --- |
| [01_FirstPerson_Approach.png](previews_v7/01_FirstPerson_Approach.png) | 1920×1080 | Cycles；64 樣本 |
| [02_Entrance_Warm.png](previews_v7/02_Entrance_Warm.png) | 1920×1080 | Cycles；64 樣本 |
| [03_Main_Interior.png](previews_v7/03_Main_Interior.png) | 1920×1080 | Cycles；96 樣本 |
| [04_Environment_Overview.png](previews_v7/04_Environment_Overview.png) | 1920×1080 | Cycles；64 樣本 |
| [05_Lower_Canopy.png](previews_v7/05_Lower_Canopy.png) | 1920×1080 | Cycles；64 樣本 |
| [06_Golden_Canopy.png](previews_v7/06_Golden_Canopy.png) | 1920×1080 | Cycles；128 樣本 |
| [preset_Film_Base.png](previews_v7/preset_Film_Base.png) | 640×360 | Cycles；16 樣本 |
| [preset_Spring_Morning.png](previews_v7/preset_Spring_Morning.png) | 640×360 | Cycles；16 樣本 |
| [preset_Summer_Day.png](previews_v7/preset_Summer_Day.png) | 640×360 | Cycles；16 樣本 |
| [preset_Autumn_Sunset.png](previews_v7/preset_Autumn_Sunset.png) | 640×360 | Cycles；16 樣本 |
| [preset_Winter_Snow.png](previews_v7/preset_Winter_Snow.png) | 640×360 | Cycles；16 樣本 |
| [preset_Clear_Night.png](previews_v7/preset_Clear_Night.png) | 640×360 | Cycles；16 樣本 |
| [preset_Cloudy_Day.png](previews_v7/preset_Cloudy_Day.png) | 640×360 | Cycles；16 樣本 |
| [preset_Mist_Morning.png](previews_v7/preset_Mist_Morning.png) | 640×360 | Cycles；16 樣本 |
| [preset_Rain_After.png](previews_v7/preset_Rain_After.png) | 640×360 | Cycles；16 樣本 |
| [preset_Film_LightsOn.png](previews_v7/preset_Film_LightsOn.png) | 640×360 | Cycles；16 樣本 |
| [SkyTree_V7_FirstPerson_Walk.mp4](previews_v7/SkyTree_V7_FirstPerson_Walk.mp4) | 1280×720；20 秒；12 fps；240 張實際渲染畫面 | Workbench 材質色／結構呈現，沒有完整材質、世界光照或金光特效 |
| [SkyTree_V7_DayNight.mp4](previews_v7/SkyTree_V7_DayNight.mp4) | 640×360；4 秒；12 fps；48 張實際渲染畫面 | Cycles；8 樣本 |
| [SkyTree_V7_Seasons.mp4](previews_v7/SkyTree_V7_Seasons.mp4) | 640×360；4 秒；12 fps；48 張實際渲染畫面 | Cycles；8 樣本 |
| [SkyTree_V7_SpecialLights.mp4](previews_v7/SkyTree_V7_SpecialLights.mp4) | 640×360；4 秒；12 fps；48 張實際渲染畫面 | Cycles；8 樣本 |
| [SkyTree_V7_8K_Structure.png](previews_v7/SkyTree_V7_8K_Structure.png) | 7680×4320 | Workbench 材質色／結構呈現，沒有完整材質、世界光照或金光特效 |
| [SkyTree_V7_8K_Structure_Thumbnail.png](previews_v7/SkyTree_V7_8K_Structure_Thumbnail.png) | 1920×1080 | 由本版完成原圖縮小的展示縮圖 |
| [SkyTree_V7_8K_Beauty.png](previews_v7/SkyTree_V7_8K_Beauty.png) | 7680×4320 | Cycles；16 樣本；16 個原生視錐分塊原尺寸拼接 |
| [SkyTree_V7_8K_Beauty_Thumbnail.png](previews_v7/SkyTree_V7_8K_Beauty_Thumbnail.png) | 1920×1080 | 由本版完成原圖縮小的展示縮圖 |
| [structure_Front.png](previews_v7/structure_Front.png) | 1280×960 | Workbench 單一中性灰／正交幾何；臨時展示相機，不改保存的模型 |
| [structure_Back.png](previews_v7/structure_Back.png) | 1280×960 | Workbench 單一中性灰／正交幾何；臨時展示相機，不改保存的模型 |
| [structure_Side.png](previews_v7/structure_Side.png) | 1280×960 | Workbench 單一中性灰／正交幾何；臨時展示相機，不改保存的模型 |
| [structure_Top.png](previews_v7/structure_Top.png) | 1280×960 | Workbench 單一中性灰／正交幾何；臨時展示相機，不改保存的模型 |

三種變化影片分別顯示晝夜、四季和全冠金光的真實動畫，實際數量為 **3**。8K 是 **7680×4320 靜圖**；如採分塊產出，像素來自 16 個實際相機視錐渲染，再原尺寸裁切拼接，沒有升頻或 AI 生成。Workbench 結構圖與 Cycles／Eevee 光照圖用途不同；分塊白天圖可能只在該製作過程暫停寬範圍 Glare，以降低拼縫差異，Master 不被改寫。具體限制見各媒體條目的 `glare_tile_margin_note`。

最高已記錄製作程序 RSS 為 **1560.55 MiB**；這是製作程序記錄，不能換算成手機記憶體或即時 FPS。 既有硬體／製作條件記錄若包含於包內，只代表當時主機；本輪沒有重新硬體盤點或使用者裝置跑分。詳細時間與來源身份見 [render_production_v7.json](render_production_v7.json)。

## 7. 原生工程與工程尺度

| 項目 | 實際構建記錄 |
| --- | --- |
| Blender | 4.3.2 |
| 物件數 | 4,321 |
| 網格物件數 | 2,961 |
| 按物件累計網格多邊形 | 931,467 |
| 唯一網格多邊形 | 742,983 |
| 主樹葉片 | 33,789 |

所有尺寸使用米。Blender Z 向上；glTF／GLB Y 向上，轉換為 `(x, y, z) → (x, z, −y)`。下表讀取本版 **Ultra GLB 的實際 POSITION 幾何極值**；冠幅是兩個水平尺寸，垂直跨度另外列出：

| 實際幾何範圍 | 水平 X 寬／m | 水平 Z 深／m | 垂直 Y 跨度／m | 標高下緣–上緣／m |
| --- | --- | --- | --- | --- |
| 全樹：木質結構＋葉冠 | 33.7897 | 34.7099 | 34.7782 | -0.191–34.587 |
| 僅葉冠 | 33.7897 | 34.7099 | 26.2435 | 8.344–34.587 |

主幹名義直徑、門高、道路寬和角色眼高是工程設定，不是原作官方尺寸。相對眼高比例由同一組米制設定計算：

| 工程項目 | 米 | 相對眼高 | 記錄性質 |
| --- | --- | --- | --- |
| 基部主幹名義直徑 | 11.4 | 7.125× | 原始工程設定 |
| 入口淨寬 | 2.82 | 1.7625× | 沿用 V5 接口記錄 |
| 入口淨高 | 3.82 | 2.3875× | 沿用 V5 接口記錄 |
| 主要室內地板標高 | 0.625 | 0.39062× | 本版構建標高 |
| 主要室內名義半徑 | 3.62 | 2.2625× | 原始工程設定 |
| 外圍環路寬 | 4.3 | 2.6875× | 原始工程設定 |
| 接近小路寬 | 4.5 | 2.8125× | 原始工程設定 |
| 院落環路寬 | 2.8 | 1.75× | 原始工程設定 |
| 第一人稱眼高 | 1.6 | 1× | 本版導航設定 |
| 簡化角色半徑 | 0.26 | 0.1625× | 本版導航設定 |
| 簡化角色身高 | 1.8 | 1.125× | 本版導航設定 |
| 可跨台階高度 | 0.3 | 0.1875× | 本版導航設定 |

具體來源及各畫質邊界見 [proportions_v7.json](proportions_v7.json)。不同留葉檔位的葉冠極值可能略有差異，建築和道路位置共用同一工程。歷史 `proportions_v5.json` 僅代表 V5 的測量範圍，不冒充 V7 全樹重新量測；幾何極值也不是任意移動的碰撞驗收結果。

集合保留 `REF`、`TREE_STRUCTURE`、`TREE_FOLIAGE`、`TREEHOUSE`、`INTERIOR`、`TERRAIN_PATHS`、`PROPS`、`ENV_SKY_WEATHER`、`SPECIAL_LIGHTS`、`CAMERAS`、`CONTROLS` 等功能分工。參考圖不進入最終渲染。重複物件與導出批次保留實際來源，GLB 減量不覆寫原生工程。

## 8. 參考資料與證據等級

原始素材包的 **52 張電影／電視動畫圖片與原始 sources.json 完整保留**，原有影視證據中的遊戲圖片為 0。本次 V7 追加的是研究／映射說明，**沒有新增經核對的電影特殊狀態幀**。圖片編號、作品、集名、來源、時間碼、原解析度及雜湊保持可回查。

| 類別 | 本版用途 | 界限 |
| --- | --- | --- |
| 畫面直接可見 | FM001 的巨冠／環境語言；TV007–TV009 的家具外形、顏色和相對位置 | 不能證明看不見的背面、官方米制尺寸或精確完整戶型 |
| 空間推定 | V5 圓形樹腔、門窗接合、三維背面、通行尺寸 | 清楚記為工程適配 |
| 設計擴展 | 下延葉層、晝夜／天氣／四季演示、使用者指定全冠金光 | 不冒充電影逐幀設計 |

- [完整原始來源索引](references/)
- [本版來源研究](references/REFERENCE_RESEARCH_V7.md)
- [本版逐部件映射](references/reference_mapping_v7.json)
- [原始索引相關條目原樣節錄](references/original_reference_subset_v7.json)
- [完整主映射](reference_manifest.json)與[V7 實作補充](references/reference_manifest_v7_addendum.json)
- [電影主樹報導](https://ent.sina.com.cn/m/c/2015-01-06/22074269095.shtml)
- [CCTV《誰動了神奇筆》](https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml)

低清原圖只用於比例、配置和色彩判讀，沒有把角色、字幕、台標、水印或透視變形烘進家具、樹皮或牆面。V7 使用的三維幾何、程序材質與導出表面資料均標記為本專案製作。包內舊研究文件代表其歷史版本，不是 V7 室內新增裝飾的依據。

## 9. 復現、依賴與完整網站

已有成品可直接打開。需要重建時，從實際 V5 檢查點開始，順序為原葉低冠與金光、同集室內及路線、導航、四檔導出、媒體、文檔和封包：

```bash
blender -b checkpoints/00_V5_Original.blend -t 8 --python-exit-code 1 -P scripts/v7/integrate_v7.py -- --stage all
blender -b SkyTree_Master.blend -t 8 --python-exit-code 1 -P scripts/v7/produce_navigation.py
blender -b SkyTree_Master.blend -t 8 --python-exit-code 1 -P scripts/v7/export_runtime.py
python3 scripts/create_local_viewer.py
python3 scripts/v7/write_geometry_records.py
python3 scripts/v7/run_media_queue.py --job all
blender -b SkyTree_Master.blend -t 8 --python-exit-code 1 -P scripts/v7/produce_structure_views.py -- --threads 8
python3 scripts/v7/make_web_thumbnails.py
python3 scripts/v7/write_release_docs.py
```

完整製作使用 Blender 4.3.2、Python 與影片編碼用 FFmpeg；部分派生縮圖／拼接工具使用 Pillow。這些是復現工具依賴，不是打開 `.blend`、`.glb` 或已內嵌 HTML 的必備安裝。可打包資源已保留於工程／匯出內，其他依賴使用包內相對位置，不需要付費外掛或運行時在線資產。

`site_source/` 收入重建整個下載站所需的頁面、查看器程式、實際離線 `demo.html`、Worker、來源清單、發布 metadata 工具及本地服務腳本；沒有登入密鑰或私人憑證。服務外層完整 ZIP 可選：

```bash
python3 site_source/scripts/serve_local.py --package . --version V7 --port 8765 --current-zip /absolute/path/SkyTree_Blender_Complete.zip
```

ZIP 不遞迴包含自己。`SHA256SUMS.txt` 與 `file_manifest.json` 排除自指雜湊，整個 `SkyTree_Blender_Complete.zip` 的大小與 SHA-256 在最終封包後記於包外和公開下載頁。

本版 Master SHA-256：`51012ceac975e0b68e5d86ea7f2b72097ada7c9ee8d301c5cf8a1d6970bea2cf`。原生場景記錄 SHA-256：`911a13a16a78a90995c17650b5d5f90cc3a7397e97b34bad6baedbb39f558936`。文檔生成不會修改這兩個來源檔案。

## 10. Release 歷史與已知邊界

完整變更原因與預防規則見 [CHANGELOG.md](CHANGELOG.md)和[release_notes_v7.json](release_notes_v7.json)。歷史固定版本下載保留：[V3](https://skytree-blender-studio-20261130.myteam-2246.chatgpt.site/releases/v3/SkyTree_Blender_Complete.zip)、[V4](https://skytree-blender-studio-20261130.myteam-2246.chatgpt.site/releases/v4/SkyTree_Blender_Complete.zip)、[V5](https://skytree-blender-studio-20261130.myteam-2246.chatgpt.site/releases/v5/SkyTree_Blender_Complete.zip)、[V6](https://skytree-blender-studio-20261130.myteam-2246.chatgpt.site/releases/v6/SkyTree_Blender_Complete.zip)。舊說明與舊預覽只代表各自版本；是否內嵌歷史 ZIP 以本包檔案清單為準，未內嵌版本需要公開下載。

- V7 使用本專案 V5 葉型及使用者指定的低冠／金光效果；不宣稱 V5 每片葉就是官方電影設計。
- TV007–TV009 直接支持室內可見物件與相對關係；V5 圓形樹腔、門窗接口、背面、米制尺寸和行走空間仍是工程適配，並非官方電影完整戶型。
- 手機 30 fps、電腦 60 fps 是查看器目標；沒有使用者手機或顯卡的實測，不承諾任意裝置即時 8K60。
- GLB 保存基準狀態；Web 另外提供全冠金色材質與暖光近似。完整晝夜、四季、天氣、風動、體積與合成器以 .blend 為準。
- 四幅程序肖像另有對應圖樣的內嵌貼圖；其他程序字畫、布料或色塊圖樣沒有逐項完整烘焙，GLB 以相容基色、粗糙度和本專案通用表面紋理呈現，完整原生圖樣以 .blend 為準。
- 第一人稱網頁導航使用單層高度場與固定障礙；沒有跳躍、蹲伏、動態剛體或上下疊層交通，也不是全場景任意移動零穿模保證。
- 四組上部樹屋保持完整殼體，但沒有連續可走的上層路線。
- 葉冠覆霜是表面效果；部分屋頂、根部和地面另有雪層。降水使用既有建築排除區，改建後須同步更新，不是通用降水碰撞。
- 查看器使用視錐／距離裁剪及分區載入，沒有宣稱完整的門戶或 GPU 遮擋系統。
- 依使用者指定的全冠金色發光重建，具體原片幀與點亮節奏待核驗。
- 獨立 HTML 只內嵌手機四區和相同金冠控制；普通、高、超高畫質使用完整本地網站或公開網站。

Blender 官方用法：[Walk／Fly](https://docs.blender.org/manual/en/4.3/editors/3dview/navigate/walk_fly.html)、[資源打包](https://docs.blender.org/manual/en/4.3/files/blend/packed_data.html)、[glTF／GLB](https://docs.blender.org/manual/en/4.3/addons/import_export/scene_gltf2.html)。具體功能、完成媒體及數值以本版實際工程與構建紀錄為準。
