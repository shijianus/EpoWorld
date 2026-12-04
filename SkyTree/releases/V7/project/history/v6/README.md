# 天空樹 V6 · 森蔭與木香

**本地查看構建模型：開啟 [SkyTree_Local_Viewer.html](SkyTree_Local_Viewer.html)。** 這份單檔 HTML 內嵌本版手機四分區及導航，無須網路或伺服器。主樹與地面就緒後進入地面第一人稱；桌面以 WASD／滑鼠移動，手機以搖桿／拖曳轉頭。

**四檔完整本地網站：** 在解壓後的包根目錄執行：

```bash
python3 site_source/scripts/serve_local.py --package . --version V6 --port 8765
```

開啟 [http://127.0.0.1:8765/](http://127.0.0.1:8765/)，或直接開啟 [viewer.html](http://127.0.0.1:8765/viewer.html)。按 `Ctrl-C` 停止服務。單檔離線頁只內嵌手機檔；普通、高、超高使用完整本地網站或[公開網站](https://skytree-blender-studio-20261130.myteam-2246.chatgpt.site)。

**完整可編輯工程是 [SkyTree_Master.blend](SkyTree_Master.blend)。** 製作版本 **Blender 4.3.2**；保存的原生渲染器為 **BLENDER_EEVEE_NEXT**，預設輸出 **1920×1080**，時間線 **60 fps**。這些是工程設定，不代表任何裝置實測達到即時 8K60。

## 1. 本版完成的方向

補足外冠到主幹周圍的連續濃密葉層，以不同材料和生活陳列重做田園室內；手機與電腦分別保留完整外觀及不同細節。

這次以連續葉層和近景材料為核心。V6 的葉片身份與群集屬本版重構，穩定性指同一 V6 的季節、狀態與檔位之間，不表示與 V5 每一片葉的位置／編號相同。樹幹、道路、入口與房屋仍構成同一個場景基礎。

V6 延續使用者授權的**原創溫暖漫畫／田園風格**。歷史電影與電視動畫參考保留，新增濃密葉層、家具和材質是本專案設計擴展；`Film_Base` 名稱保留以相容原生動作，不能據此聲稱逐鏡還原。

### 連續樹蔭

- 以 32 個有方向的葉群補足外冠、內層、頂層及向主幹延伸的低垂葉層；實際生成 36,826 片封閉薄葉，保留原木體和房屋開口。
- 由 V5 的 10,528 片重做為本版葉群；分層為外冠 11、中層 7、頂層 3、主幹附近的低垂層 11。葉群延伸至主幹分叉周圍，並未覆蓋整個地面門洞或樹根。
- 以植物葉組內交錯的穩定 rank 選擇 LOD，讓基部、中段和末端都保留葉子；主幹附近與下垂層另有最低保留比例，較低畫質放大保留葉片補足覆蓋。
- 使用較薄的橢圓葉形、較柔的材質反射與有限的摺葉方向，保留原生葉尖風動、群集輕擺、季節調色和朝上覆霜。
- 依第一張實際製作畫面，再增加既有葉片的有效面積，補足葉群之間的透空；葉數、葉片 ID、附著點與厚度維持，房屋附近按淨空限制調整。具體倍率與例外以 coverage_finish 紀錄為準。

### 田園室內

- 地板、桌面、書架與木框重新分配有方向的木作材質；座墊、地毯、窗簾與披毯使用亞麻／織物，茶器區分釉面陶與陶土，金屬五金保持自己的受光。
- 移除 156 個重複書冊／金邊零件，重做 26 本具有封面、書脊與內頁分工的書冊；增加儲物編籃、罐碗、桌巾、茶匙、窗簾和有骨架的吊燈細節。
- 室內模組新增 308 個幾何零件，分配到四個細節等級。主要家具佔地、地板及開口延續既有布局；新物件使用層板、桌面、扶手和側面／上方掛點，不以填滿中央通道營造豐富。
- 窗玻璃在原生材質採 transmission 0.98、roughness 0.13；吊燈具有實際照明位置。披毯採本專案三色拼布並沿扶手支撐，地毯補 32 個菱形織紋邊飾，窗邊保留亞麻布簾。網頁玻璃是透明近似，並非原生光線追蹤折射。

這裡的「真實感」來自形體、支撐、擺放用途和受光差異。木、布與陶土有不同表面，玻璃和金屬仍保留其反射特徵；並非把整間屋子的高光一起關掉。新增家具與裝飾的實際位置以當前 Master 為準，不沿用舊版通道寬度數字作本版保證。

### 不同畫質的細節分工

| 對象 | 每檔保留 | 較高檔補充 |
| --- | --- | --- |
| 樹冠 | 外冠、內側與低垂層的完整覆蓋 | 更小的疊葉、細葉邊與更豐富的葉群層次 |
| 家具 | 可辨識的完整物件、支撐、板厚和主要材質 | 局部接合、小五金、布邊和器皿細節 |
| 表面 | 木、布、陶、玻璃、金屬的不同受光 | 近景紋理細節、局部材質變化 |

- 四個畫質分別輸出完整 GLB 和四個分區；新家具使用 v6_detail_tier 0—3 分配細節，主要物件和葉群覆蓋在低檔保留。
- GLB 嵌入木材、樹皮、亞麻、編織、陶器、紙、灰泥與石材八類本專案自製程序貼圖；手機 256²、普通 512²、高／超高 1024²，材質家族分別使用粗糙度與查看器受光。
- 高／超高另加入葉中脈與側脈貼圖；手機／普通省去這張微細節貼圖，但保留完整封閉葉形和厚度。粗糙度從原生材料讀取再按小步長分組，無釉陶與釉面茶器不使用同一反光值。
- 手機保留的每片葉使用封閉 8 三角形／6 個幾何頂點；桌面及原生保留 12 三角形／8 個幾何頂點，葉片的上下法線與 UV 仍分開保存。
- 保留分區載入、視野／距離裁剪與像素預算；這些貼圖是相容實現，並非將全部原生程序材質完整烘焙。

實作來源：[原生場景](native_scene_v6.json)、[冠層構建](reports/v6/foliage_v6.json)、[室內／材質構建](reports/v6/interior_v6.json)、[導航生成](reports/v6/navigation_build.json)、[四檔匯出](reports/v6/runtime_asset_report.json)、[媒體生成](render_production_v6.json)。這些是實際生成與交付紀錄，並非全場景驗收或使用者裝置跑分。

## 2. 使用入口與檔案能力

| 需求 | 檔案／入口 | 能力 |
| --- | --- | --- |
| 直接離線探索 | `SkyTree_Local_Viewer.html` | 手機四區、簡化第一人稱、預設漫遊與自由觀景 |
| 四檔即時查看 | 本地／公開網站 `viewer.html` | 四個實際資產檔位、分區載入和查看器著色 |
| 完整編輯與環境變化 | `SkyTree_Master.blend` | 幾何、材質、原生天空、四季、天氣、點燈、相機與動畫 |
| 匯入其他工具 | `exports/SkyTree_*.glb` | 基準狀態的對應幾何、相容材質與導出資料 |
| 重建完整網站 | `site_source/` | 完整頁面、實際 `demo.html`、查看器來源、Worker 與工具 |

網站需要支援 **WebGL 2** 的瀏覽器。正常開啟成品不用跑構建腳本、安裝付費 Blender 外掛或在線下載資產。

### Blender 開啟與 GLB 匯入

1. `.blend` 使用 **File > Open**；需要取用個別集合時可按需 **Append**。
2. `.glb` 使用 **File > Import > glTF 2.0**。`SkyTree_Base.glb` 對應 **PC 普通**基準狀態；四個完整檔另外保存。
3. 原生預設幀是 **1**，主相機 **`FP_Start`**。編輯時可使用 SOLID 材質色；完整光照請切換 Rendered。Material Preview 使用工程光照時需啟用 Scene World / Scene Lights。

**原生系統與靜態導出有明確邊界。** GLB 不完整保存 Blender 世界天空、程序化節點、體積、原生驅動、合成器或全部材質動畫；網頁查看器也沒有執行 Blender 的完整季節、降水與風動系統。相容材質的實際保留內容和分檔差異以本版匯出報告為準；不可將網頁著色稱為 Blender 完整物理光照。本版 GLB 嵌入八類自製程序貼圖並區分材質家族；網頁使用這些材質資料和節制的葉背透亮近似。它們不是原生程序節點的逐像素完整烘焙，也沒有新增網頁天氣動畫或完整動態 GI。

原生工程保留可調合成收尾，當前 `illustration_finish`=0.35。這只處理實際渲染像素，不改三維幾何；GLB／WebGL 不套用。具體節點、混合值和媒體使用情況以原生及媒體紀錄為準。

本版另外使用 Blender 原生引導雙邊濾波：2 次迭代、空間範圍 3 px、色差參數 0.12，由 Diffuse Color 和 Normal 通道引導，再接既有 3 px Kuwahara（混合 0.35）。`surface_noise_filter` 預設 1；將它與 `illustration_finish` 都設為 0，可繞過這兩項表面收尾。這是原生成圖運算，不是 AI 圖像生成或新增幾何；本次最終生產沒有使用 OIDN／OptiX。濾波可能柔化微小細節，參數與原始材質均可編輯。

## 3. 本版實際模型與品質資料

### 原生工程

| 項目 | V6 實際記錄 |
| --- | --- |
| Blender 版本 | 4.3.2 |
| 物件數 | 3,962 |
| Mesh 物件 | 2,665 |
| 按物件累計網格多邊形 | 976,402 |
| 唯一網格多邊形 | 787,612 |
| 原生葉片 | 36,826 |

多邊形為原生網格數據，匯出三角形則計入實際求值後的幾何；二者不能直接互換。計數來源：[原生紀錄](native_scene_v6.json)。


### 工程比例

本版尺寸來源為 [proportions_v6.json](proportions_v6.json)。樹體包圍範圍來自最終實際幾何，為本專案工程尺度；它不是官方尺寸，也不是碰撞外形。GLB 採 Y 軸向上，表中室內地板一項另明列 Blender Z 軸。


### 四檔完整 GLB

| 檔位 | 三角形 | GLB bytes | Primitive | Mesh 節點 | 保留葉片 |
| --- | --- | --- | --- | --- | --- |
| 手機 | 300,437 | 17,661,452 | 284 | 182 | 17,550 |
| PC 普通 | 687,231 | 36,356,312 | 313 | 210 | 25,734 |
| PC 高 | 1,060,556 | 53,498,588 | 314 | 211 | 31,870 |
| PC 超高 | 1,611,050 | 77,676,332 | 314 | 211 | 36,826 |

每檔另有 `core`、`interior`、`courtyard`、`distant` 四個分區。`core` 包含主樹與核心地面，室內等區域可按需載入。分區各自含容器資料，大小相加可能與完整 GLB 不同。**Primitive 是檔案結構數量，不等於當幀 draw calls，更不是 FPS。** 來源：[實際匯出報告](reports/v6/runtime_asset_report.json)、[runtime manifest](runtime/runtime_manifest.json)。

手機葉片的「6 個幾何頂點／8 個三角形」指封閉葉片的原始拓撲；原生及桌面為「8 個幾何頂點／12 個三角形」。導出時上下法線和 UV 邊界可分裂頂點，因此實際 GLB／GPU 頂點數可能較多，不能拿拓撲頂點數代替檔案中的頂點總數。

### 畫布與效能

| 檔位 | 畫布像素上限 | 目標 | 細節範圍 |
| --- | --- | --- | --- |
| 手機 | 900,000 | 30 fps 目標 | 256² 材質貼圖；優先保留覆蓋與主要家具，使用較寬的保留葉形 |
| PC 普通 | 2,000,000 | 60 fps 目標 | 512² 材質貼圖；補充中等葉量與第 1 級家具細節 |
| PC 高 | 3,700,000 | 60 fps 目標 | 1024² 表面與額外葉脈貼圖；增加細葉和第 2 級家具細節 |
| PC 超高 | 8,300,000 | 60 fps 目標 | 1024² 表面與額外葉脈貼圖；完整本版葉量及第 3 級家具細節 |

FPS 是設計目標。查看器依視窗、DPR、畫布上限和負荷調整像素，像素自適應不等同自動切換幾何檔位；超高檔的畫布上限也不代表 7680×4320 即時輸出。分檔資產、視錐／距離裁剪、分區載入和資源卸載共同控制負荷。

手機採輕量受光，PC 使用有限範圍的方向光陰影；具體著色功能以本版查看器來源及 runtime 紀錄為準。沒有通用遮擋或動態全域照明的完成聲明。

網頁室內補光使用由工程匯出的燈具位置，手機／普通／高／超高最多選用 **1／2／4／4** 個已有位置，實際可用數量以 manifest 為準。這是限定室內表面的無陰影點光近似，不等於 Blender 面光源、完整 GI 或任意動態燈光系統。來源：[查看器實作紀錄](reports/v6/viewer_implementation.json)、`runtime/runtime_manifest.json` 的 `runtime_lighting`。

「⋯」效能面板可查看當次畫布、可見三角形、繪製呼叫與幾何緩衝；使用者可自行錄製 10 秒記錄。幾何緩衝不是瀏覽器／GPU 總記憶體。靜止時降低重繪、背景頁面暫停是節能策略，不當成互動幀率結果。

## 4. 第一人稱、空間與導航

路線為 **外圍小路 → 完整樹冠 → 庭院環路 → 根部與入口 → 台階 → 主要室內 → 返回院落**。原生 `FP_Start` 漫遊為 **5001—7400 幀，約 40 秒**；瀏覽器導覽沿其取樣資料播放。

- 桌面第一人稱：點擊畫面後以滑鼠轉頭、WASD 移動；`Esc` 釋放滑鼠。
- 手機：左側搖桿移動，其餘區域拖曳轉頭。
- 自由觀景：拖曳環繞、滾輪縮放，Shift／右鍵拖曳平移；觸控雙指縮放／平移。
- 單獨載入外部 GLB 時使用自由觀景；GLB 本身沒有本專案導航，不自動獲得第一人稱碰撞。

導航格距 **0.25 m**，格網 **681×681**；只把地形、道路、入口台階／平台及室內地板當作地面，不把桌面或屋頂當作可走樓層。 導航使用同一份地面及固定障礙，不隨視覺畫質切檔而改變。室內未載入完成時會等待，避免走進尚未顯示的區域。

眼高約 **1.6 m**、角色半徑 **0.26 m**、跨階上限 **0.30 m** 是工程設定。格網含保守邊界餘量，會近似細節並可能縮窄通道。門窗和中空樹幹採其實際開口，並非以實心圓柱封住房間；仍不等同完整物理引擎或任意移動零穿模保證。移動家具、門牆或地面後要重建導航。上方四組樹屋未提供連續上層通行路線。

### Blender Walk／Fly

在 3D 視口選 **View > Navigation > Walk Navigation / Fly Navigation**，或按 F3 搜尋。WASD 移動、滑鼠轉頭，Walk 可用滾輪調整速度。眼高、速度與重力偏好在 **Edit > Preferences > Navigation > Walk & Fly**。不想改動動畫相機時，先退出相機視圖。

`FP_Rig.eye_height_offset` 可調原生眼高；`FP_Start` 的 Lens 可調視角，工程初值約 **65° 水平視角**，無明顯頭部晃動。Blender Walk／Fly 是視口導航，不能據此聲稱可靠的牆體遊戲碰撞。

## 5. 原生預設與時間線

選中 `ENV_Control`，跳至下表幀可使用原生主時間線的預設。要在同一條漫遊路線保持某個預設，於 Dope Sheet > Action Editor 選 **`ENV_PRESET__<名稱>`**；恢復時選 **`ENV_Timeline_All_States`** 並回到第 1 幀。

| 預設 | 幀 | 時間（h） | 季節相位 | 依據／用途 |
| --- | --- | --- | --- | --- |
| `Film_Base` | 1 | 13.4 | 0.25 | 原創 V6 基準；保留舊名稱，不是逐鏡還原 |
| `Spring_Morning` | 101 | 7.6 | 0 | 設計擴展 |
| `Summer_Day` | 201 | 12.8 | 0.25 | 設計擴展 |
| `Autumn_Sunset` | 301 | 17.6 | 0.5 | 設計擴展 |
| `Winter_Snow` | 401 | 10.2 | 0.75 | 設計擴展 |
| `Clear_Night` | 501 | 22.3 | 0.25 | 設計擴展 |
| `Cloudy_Day` | 601 | 13 | 0.25 | 設計擴展 |
| `Mist_Morning` | 701 | 7.9 | 0.12 | 設計擴展 |
| `Rain_After` | 801 | 14.5 | 0.25 | 設計擴展 |
| `Film_LightsOn` | 901 | 18.25 | 0.25 | 依据剧情线索重建，具体灯光细节待原片核验。 |

| 動畫 | 原生幀範圍 | 用途 |
| --- | --- | --- |
| 第一人稱 | 5001—7400 | 約 40 秒地面／室內漫遊 |
| 晝夜 | 2501—3101 | 共享天空、太陽／月亮與環境受光 |
| 四季 | 3251—3851 | 同一場景的季節漸變 |
| 特殊點燈 | 4001—4601 | 點亮、保持、回落 |
| 降雨至雨後 | 7501—8101 | 雨量和地表濕潤分開變化 |

時間線為 **60 fps**。交付影片另有實際 FPS、播放速度與解析度，不能以原生時間線取代影片規格。完整預設參數見 [environment_controls.json](scripts/environment_controls.json)；本版保存的數值見[原生場景紀錄](native_scene_v6.json)。

## 6. ENV_Control

參數位於 Object Properties > Custom Properties，已連到原生節點、驅動、Shape Keys 或狀態；正常使用成品不依賴全域啟用腳本自動執行。

| 參數 | 範圍 | 本版基準值 | 作用 |
| --- | --- | --- | --- |
| `time_of_day` | 0—24 | 13.4 | 太陽／月亮方向、世界天空、主光、環境亮度和星光 |
| `season_phase` | 0—1 | 0.25 | 春夏秋冬的葉色、局部葉量及地表／周邊植被變化 |
| `cloud_amount` | 0—1 | 0.2 | 雲體、天空陰雲混合與直射光衰減 |
| `fog_density` | 0—0.035 | 0.0007 | 環境體積散射密度 |
| `rain_amount` | 0—1 | 0 | 室外降雨可見度，使用既有屋頂固定排除區 |
| `snowfall_amount` | 0—1 | 0 | 室外降雪可見度，與覆雪量分開 |
| `snow_cover` | 0—1 | 0 | 朝上葉面覆霜及保留的屋頂、根部和地面雪層 |
| `wind_strength` | 0—2 | 0.24 | 原生葉群、葉尖與選定草的分層風動，以及雲移動和雨雪傾斜 |
| `wind_direction` | 0—360 | 35 | Blender 世界 XY 平面的風向，單位度 |
| `special_light_mix` | 0—1 | 0 | 點燈開關與分組漸變 |
| `special_light_strength` | 0—5 | 1 | 發光構件與同步實際燈光的強度 |
| `preview_quality` | 0—1 | 1 | 原生雲／降水預覽細節；不同於網頁四檔，也不替代採樣設定 |
| `wetness` | 0—1 | 0 | 雨後地表濕潤，可在降雨歸零後保留 |
| `illustration_finish` | 0—1 | 0.35 | 原生合成器混合；0 繞過漫畫平滑，GLB／WebGL 不執行此後製 |
| `surface_noise_filter` | 0—1 | 1 | Diffuse Color／Normal 引導的原生雙邊濾波混合；0 繞過，1 全量；不影響 GLB／網頁 |

四季相位為 **0／1 春、0.25 夏、0.5 秋、0.75 冬**，中間值混合。季節不重新隨機生成另一棵樹，主幹、道路與房屋保持身份。可對參數插入關鍵幀；已有環境 Action 會在換幀時重新求值，手動調整需保存到所需 Action 或暫時解除關聯。

葉面覆霜是朝上表面著色，部分屋頂、根部和地面另有幾何雪層，降雪與覆蓋獨立；沒有宣稱物理積雪、壓實或通用遮擋沉積。降水使用既定主樹屋與三個農舍的固定排除範圍，保留風漂移餘量；新增或移動屋頂後需更新，不是通用屋頂碰撞。

## 7. 來源、原創擴展與特殊點燈

原始 **52 張電影／電視動畫參考**保留原編號、作品、來源、時間碼及分辨率資料；原始 `sources.json` 和素材沒有以其他遊戲畫面或 AI 圖替換。FM001 的低清電影報導圖可支持可見輪廓與空間語彙，不能證明官方絕對尺寸、背面或完整戶型。不同動畫版本的入口與室內仍保持來源區分。

[reference_manifest.json](reference_manifest.json) 保留三類證據：**畫面直接可見、空間推定、設計擴展**；原始簡體類名為資料相容而保留。[V6 映射補充](references/reference_manifest_v6_addendum.json) 記錄這次的新葉層、表皮及家具，並區分原片參考與技術方法。

本輪查閱以下作者本人、官方製作單位與官方技術文件，用來借鑑葉層覆蓋、LOD、材料反射和生活陳列。它們不是《摩爾莊園》原作證據，也沒有把外部模型或受保護材質收入本包：

- [Unity / SpeedTree — Level of detail — SpeedTree Runtime SDK 10](https://docs.unity.com/en-us/speedtree-runtime-sdk/10/level-of-detail)
- [Unity / SpeedTree — Leaf mesh generator properties — SpeedTree Modeler 10](https://docs.unity.com/en-us/speedtree-modeler/10/leaf-mesh-generator-properties)
- [Rick Hoppmann — My Stylized Foliage Workflow](https://tinyworlds.artstation.com/blog/VY13/my-stylized-foliage-workflow)
- [Álvaro Ferrándiz — Interior Environment Creation in Unreal Engine 5 / Rustic Kitchen](https://www.therookies.co/blog/breakdowns/interior-environment-creation-in-unreal-engine-5)
- [Hobbiton Movie Set Tours — Bagshot Row — official interior gallery and Making of the Magic section](https://www.hobbitontours.com/discover/bagshot/)
- [Adobe Substance 3D — OpenPBR artist guide](https://experienceleague.adobe.com/en/docs/substance-3d/general-knowledge/openpbr/openpbr-overview)

Hobbiton 官方頁面提供實景內裝相簿與幕後影片入口；本研究沒有逐格觀看或虛構時間碼。Rustic Kitchen 文章正文由搜尋工具取得，直接開頁返回 403，作者作品頁可讀。完整用途與讀取限制記於 [METHOD_RESEARCH_V6.md](references/METHOD_RESEARCH_V6.md)。

特殊點燈保留明確標籤：

> **依据剧情线索重建，具体灯光细节待原片核验。**

現有線索未證明精確燈具、顏色、數量、次序或時段。原生工程分別處理可見發光構件、同步真實燈光與 Glare；不把單份靜態烘焙當成全部動態間接光，不以整樹過曝代替模型，也不聲稱原片發生實體開花或形變。

## 8. 最終工程實際影像

以下只列 [render_production_v6.json](render_production_v6.json) 中已完成、來自當前 Master SHA-256 的媒體。舊版影像、計畫規格及未完成工作不算 V6 成果。

<!--V6_MEDIA_TABLE_START-->
| 已完成檔案 | 實際輸出 | 製作方式 |
| --- | --- | --- |
| [00_Production_Hero.png](previews_v6/00_Production_Hero.png) | 768×432 | Cycles；48 樣本；原生引導雙邊濾波；原生合成收尾 |
| [01_FirstPerson_Approach.png](previews_v6/01_FirstPerson_Approach.png) | 1920×1080 | Cycles；64 樣本；原生引導雙邊濾波；原生合成收尾 |
| [02_Entrance_Warm.png](previews_v6/02_Entrance_Warm.png) | 1920×1080 | Cycles；64 樣本；原生引導雙邊濾波；原生合成收尾 |
| [03_Main_Interior.png](previews_v6/03_Main_Interior.png) | 1920×1080 | Cycles；64 樣本；原生引導雙邊濾波；原生合成收尾 |
| [04_Environment_Overview.png](previews_v6/04_Environment_Overview.png) | 1920×1080 | Cycles；64 樣本；原生引導雙邊濾波；原生合成收尾 |
| [05_Lower_Canopy.png](previews_v6/05_Lower_Canopy.png) | 1920×1080 | Cycles；64 樣本；原生引導雙邊濾波；原生合成收尾 |
| [06_Pastoral_Craft.png](previews_v6/06_Pastoral_Craft.png) | 1920×1080 | Cycles；64 樣本；原生引導雙邊濾波；原生合成收尾 |
| [preset_Film_Base.png](previews_v6/preset_Film_Base.png) | 640×360 | Cycles；16 樣本；原生引導雙邊濾波；原生合成收尾 |
| [preset_Spring_Morning.png](previews_v6/preset_Spring_Morning.png) | 640×360 | Cycles；16 樣本；原生引導雙邊濾波；原生合成收尾 |
| [preset_Summer_Day.png](previews_v6/preset_Summer_Day.png) | 640×360 | Cycles；16 樣本；原生引導雙邊濾波；原生合成收尾 |
| [preset_Autumn_Sunset.png](previews_v6/preset_Autumn_Sunset.png) | 640×360 | Cycles；16 樣本；原生引導雙邊濾波；原生合成收尾 |
| [preset_Winter_Snow.png](previews_v6/preset_Winter_Snow.png) | 640×360 | Cycles；16 樣本；原生引導雙邊濾波；原生合成收尾 |
| [preset_Clear_Night.png](previews_v6/preset_Clear_Night.png) | 640×360 | Cycles；16 樣本；原生引導雙邊濾波；原生合成收尾 |
| [preset_Cloudy_Day.png](previews_v6/preset_Cloudy_Day.png) | 640×360 | Cycles；16 樣本；原生引導雙邊濾波；原生合成收尾 |
| [preset_Mist_Morning.png](previews_v6/preset_Mist_Morning.png) | 640×360 | Cycles；16 樣本；原生引導雙邊濾波；原生合成收尾 |
| [preset_Rain_After.png](previews_v6/preset_Rain_After.png) | 640×360 | Cycles；16 樣本；原生引導雙邊濾波；原生合成收尾 |
| [preset_Film_LightsOn.png](previews_v6/preset_Film_LightsOn.png) | 640×360 | Cycles；16 樣本；原生引導雙邊濾波；原生合成收尾 |
| [SkyTree_V6_FirstPerson_Walk.mp4](previews_v6/SkyTree_V6_FirstPerson_Walk.mp4) | 1280×720；20 秒；12 fps；240 張獨立渲染畫面 | Workbench 材質色／結構展示；不包含完整原生材質與世界光照 |
| [SkyTree_V6_DayNight.mp4](previews_v6/SkyTree_V6_DayNight.mp4) | 640×360；4 秒；12 fps；48 張獨立渲染畫面 | Cycles；8 樣本；原生引導雙邊濾波；原生合成收尾 |
| [SkyTree_V6_Seasons.mp4](previews_v6/SkyTree_V6_Seasons.mp4) | 640×360；4 秒；12 fps；48 張獨立渲染畫面 | Cycles；8 樣本；原生引導雙邊濾波；原生合成收尾 |
| [SkyTree_V6_SpecialLights.mp4](previews_v6/SkyTree_V6_SpecialLights.mp4) | 640×360；4 秒；12 fps；48 張獨立渲染畫面 | Cycles；8 樣本；原生引導雙邊濾波；原生合成收尾 |
| [SkyTree_V6_8K_Structure.png](previews_v6/SkyTree_V6_8K_Structure.png) | 7680×4320 | Workbench 材質色／結構展示；不包含完整原生材質與世界光照 |
| [SkyTree_V6_8K_Structure_Thumbnail.png](previews_v6/SkyTree_V6_8K_Structure_Thumbnail.png) | 1920×1080 | 由已完成原圖縮小的派生縮圖 |
| [SkyTree_V6_8K_Beauty.png](previews_v6/SkyTree_V6_8K_Beauty.png) | 7680×4320 | Cycles；16 樣本；原生引導雙邊濾波；原生合成收尾 |
| [SkyTree_V6_8K_Beauty_Thumbnail.png](previews_v6/SkyTree_V6_8K_Beauty_Thumbnail.png) | 1920×1080 | 由已完成原圖縮小的派生縮圖 |
<!--V6_MEDIA_TABLE_END-->

完整影像位於 `previews_v6/`。WebP 展示縮圖只是原圖縮小／編碼，不增加渲染數，也不是 AI 重畫。Workbench 影片是材質色和結構展示，不能冒充完整世界光照；Cycles／Eevee 內容依每項真實設定列出。影片由實際渲染幀編碼，不把補幀或重複幀寫成新的渲染畫面。

本輪 20 秒漫遊預覽以約 2 倍速度展示原生約 40 秒的完整路線，每播放秒有 12 張實際渲染畫面；Blender 內的原生路線時間不變。短狀態影片也壓縮了原生狀態過渡時間，各自倍率記於 `playback_source_phase_speed`，影片 FPS 不能用來推算互動時的裝置 FPS。

8K 若以原生相機分塊製作，使用原生像素裁切與拼接，具體方法和 Glare 處理以該條紀錄為準；8K 靜圖不代表即時 8K60。原生時間線、影片輸出 FPS、畫布目標與裝置效能是四種不同數據。

本版記錄的最高媒體程序 RSS 為 **1606.16 MiB**，只是生產進程用量，不是手機記憶體或瀏覽器總用量。各項耗時、採樣、來源幀和執行條件在生產紀錄內。本輪沒有另設環境盤點、重開、GLB 重導入或全場景驗收流程。

## 9. 完整檔案與工程組織

| 檔案／目錄 | 用途 |
| --- | --- |
| `SkyTree_Master.blend` | 完整可編輯本版原生工程 |
| `SkyTree_Local_Viewer.html` | 真實手機四區與導航的離線單檔 |
| `exports/` | Base／手機／普通／高／超高完整 GLB |
| `runtime/` | 16 個分區、品質 manifest 與共用導航 |
| `textures/`、`assets/` | 有使用時保存本專案必要資源，相對路徑 |
| `previews_v6/` | 本版已完成真實預覽與派生縮圖 |
| `native_scene_v6.json`、`reports/v6/` | 模型、冠層、室內、導航、匯出及媒體紀錄 |
| `proportions_v6.json` | 最終幾何的工程比例與尺度來源 |
| `render_production_v6.json` | 媒體來源、完成狀態與實際規格 |
| `release_notes_v6.json`、`CHANGELOG.md` | 問題、原因、修改、預防規則與歷史 |
| `references/`、`reference_manifest.json` | 原 52 張影視資料、原始來源、V6 方法和證據映射 |
| `scripts/v6/` | 本次實際模型、狀態、導出、媒體與文件生成腳本 |
| `scripts/environment_controls.json` | 完整原生環境參數和預設 |
| `viewer/` | 可讀查看器來源、模板、資料契約與內嵌紀錄 |
| `site_source/` | 重建整站所需的頁面、實際 `demo.html`、Worker、工具與清單 |
| `history/` | 舊版原始說明及已包含的歷史產物 |
| `file_manifest.json`、`SHA256SUMS.txt` | 檔案大小與哈希；清單不遞迴雜湊自身／彼此 |

Blender 採公尺制、Z 軸向上；GLB／網頁採 Y 軸向上，轉換為 `(x,y,z) → (x,z,-y)`。主要集合按樹體、葉群、樹屋、室內、地形道路、裝飾、天空天氣、特殊燈、相機、控制與參考分工；參考圖預設不進最終渲染。

可打包的必要資源寫入 `.blend`；其餘隨 ZIP 使用相對路徑。正常使用無須付費外掛或執行時下載資產。程序化／自製材質不把影視字幕、角色、水印或單目透視直接貼到近景表面。

## 10. 修改與重建

正常查看交付檔不必執行本節。需要修改時先保留工作副本；以下構建命令可能覆寫相應產物，從解壓後的包根目錄執行：

```bash
blender -b checkpoints/10_V5_Before_V6.blend -t 6 --python-exit-code 1 -P scripts/v6/integrate_v6.py
blender -b SkyTree_Master.blend -t 6 --python-exit-code 1 -P scripts/v6/finalize_leaf_shading.py
blender -b SkyTree_Master.blend -t 6 --python-exit-code 1 -P scripts/v6/produce_navigation.py
blender -b SkyTree_Master.blend -t 6 --python-exit-code 1 -P scripts/v6/export_runtime.py
```

具體順序遵循包內腳本說明：從保留的 V5 輸入建立 V6；完成葉群與室內後生成共用導航，再輸出四檔資產，最後由已保存 Master 生產媒體。匯出簡化作用於臨時副本，不把原生 Master 改成手機低模。重做造型時從輸入檢查點開始，避免在完成 Master 上重複疊加物件。

`finalize_leaf_shading.py` 是保存收尾入口，會套用葉面覆蓋與上下分離法線，並調用 `finish_glazing_and_fixture.py` 的玻璃／燈具／織物收尾，以及 `install_surface_filter.py` 的原生引導濾波。這些支援模組保留可讀原碼；不需要再把它們逐一當成獨立建置階段重複套用。

```bash
python3 scripts/create_local_viewer.py
python3 scripts/v6/write_release_docs.py
```

第一條按最終模型資料組裝離線查看器；第二條讀取本版實際記錄生成 README、Release、媒體表和參考補充，不執行 Blender 或裝置測試。媒體腳本的實際支援參數見 `scripts/v6/`；影片編碼需 FFmpeg，可選分塊拼接需 Python／Pillow，這些不是開啟成品的必要條件。

網站源包使用 `site_source/scripts/bundle_site_source.py`、`build_worker.py`、`serve_local.py` 等可讀工具；準確命令及資源掛接見 [README_RECONSTRUCTION.md](site_source/README_RECONSTRUCTION.md)。實際 `demo.html` 與當版離線頁同源，並非只有模板。完整源包不含發布令牌、登入憑證、Git 內部資料或依賴快取。

## 11. 版本發布與整包下載

完整 ZIP 名稱固定為 **`SkyTree_Blender_Complete.zip`**。主要交付是一個包含原生模型、四檔靜態模型、環境系統、相機動畫、必要依賴、實際預覽、參考、腳本及整站源碼的完整包。

本地站如需提供你原本下載的外層 ZIP，可使用：

```bash
python3 site_source/scripts/serve_local.py --package . --version V6 --current-zip /absolute/path/to/SkyTree_Blender_Complete.zip
```

未傳入外層 ZIP 仍可使用本版模型、四檔資產與媒體。ZIP 不遞迴包含自己，包內清單排除自指哈希；整包大小與 SHA-256 在封包後記於包外並發布。發布工具返回的站點地址和固定版本路徑才是公開下載入口。

既有 V3／V4／V5 歷史固定下載保留：

- [V3 完整歷史包](https://skytree-blender-studio-20261130.myteam-2246.chatgpt.site/releases/v3/SkyTree_Blender_Complete.zip)
- [V4 完整歷史包](https://skytree-blender-studio-20261130.myteam-2246.chatgpt.site/releases/v4/SkyTree_Blender_Complete.zip)
- [V5 完整歷史包](https://skytree-blender-studio-20261130.myteam-2246.chatgpt.site/releases/v5/SkyTree_Blender_Complete.zip)

包內 `history/` 保存的舊說明仍代表各自版本，舊影像和舊數據不算 V6 新結果。完整歷史 ZIP 是否內嵌以檔案清單為準；未內嵌的歷史版本需要公開下載，離線不會自動補齊。

## 12. 已知邊界

- V6 為使用者授權的原創暖漫畫／田園設計；新增葉層、家具、材質與展示安排不聲稱是電影逐鏡還原。
- 30／60 fps 是分檔目標，未在使用者的手機或顯卡實測；8K 靜圖、60 fps 時間線和即時 8K60 是不同指標。
- GLB／WebGL 提供基準靜態模型與查看器著色；Blender 的完整天空、天氣、季節、風動、體積、合成器與全部材質動畫以 .blend 為準。
- 導航是單層高度場與固定障礙，沒有跳躍、蹲伏、動態剛體或上下疊層交通；不是通用遊戲物理或全場景零穿模認證。
- 門戶遮擋裁剪保守關閉；使用視錐、距離裁剪和按距離載入，沒有宣稱通用遮擋系統。
- 四組上部樹屋有完整殼體，沒有連續的上層通行路線。
- 葉冠覆霜是表面著色；部分屋頂、根部和地面另有幾何雪層，沒有物理厚雪沉積模擬。
- 降水避屋頂使用固定排除區，改動或新增建築後需同步更新，並非通用降水碰撞。
- 特殊點燈：依据剧情线索重建，具体灯光细节待原片核验。
- 獨立 HTML 只內嵌手機四區；電腦其他畫質使用完整本地網站或公開網站。

Blender 官方使用入口：[Walk／Fly](https://docs.blender.org/manual/en/4.3/editors/3dview/navigate/walk_fly.html)、[資源打包](https://docs.blender.org/manual/en/4.3/files/blend/packed_data.html)、[glTF／GLB](https://docs.blender.org/manual/en/4.3/addons/import_export/scene_gltf2.html)。本版具體能力和數值以交付工程、腳本與實際紀錄為準。
