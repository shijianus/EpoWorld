# V5：溫暖漫畫美術、渲染分級與效能說明

日期：2026-12-01。本文說明 V5 的實作取捨與數據口徑；原生工程使用方法仍以根目錄 README 為準。V5 的美術、批次整合、四檔即時資產及共用導航均已有實際生產紀錄。下文列出已生成檔案的數量與大小；裝置即時表現則需另看當次瀏覽器記錄，不能由模型計數推算。

## 1. V5 的美術方向

使用者已明確允許發展自己的溫暖漫畫外觀。V5 因此以清楚的主枝走向、大中小冠瓣、暖木色、青綠葉層和柔和明暗建立氣氛。原生預設名稱 `Film_Base` 為了相容既有時間線而保留；**這個名稱不再表示 V5 的新枝葉與配色是電影逐畫面還原。**

冠層重建為下層 11、中層 4、頂層 3，共 18 個有區別的冠瓣。每個冠瓣有支撐、受控制的中枝及短葉梗，並以少量大形狀組織輪廓。10,528 片葉均為封閉三維幾何，每葉 8 個頂點、12 個三角形；穩定的葉 ID 讓匯出器按整片葉取捨，不把留下的葉拆成缺面的碎片。11 處既有粗枝末端使用新的漸細分叉與附著葉收尾，葉基部與木接點有刻意保留的接合。這些屬本專案的植物造型設計，不是官方植物學或電影模型證明。來源：[枝葉生產紀錄](../reports/v5/art_structure_v5.json)。

本次沒有再增加一批散落的小裝飾。庭院、家具、主幹與根部、入口、門窗及室內幾何沿用已修整的空間；屋面和平台的重複零件另作批次整理。原生葉色連到 `ENV_Control.season_phase`，部分葉片以葉基部為中心改變尺寸；風動使用 18 個冠層支點及局部葉尖 Shape Keys。冬季保留朝上法線控制的表面霜色，**不把這個著色效果稱為物理厚積雪**。來源：[美術紀錄](../reports/v5/art_structure_v5.json)、[批次紀錄](../reports/v5/native_batches_v5.json)。

### 最終冠層厚度與燈具修整

實際修整維持 **10,528 片葉、126,336 個葉面三角形**；加寬並增強葉的三維折面，令 **730 條冠瓣短梗**向上下展開，補足中上層的連續體積。葉基部與短梗採同一分段位移，沒有新增葉片、物件、遮空殼或球體，穩定 ID、風動父級及季節／覆霜控制保留。初次配方的座標只屬該階段；最終位置見 [canopy_fullness_v5.json](../reports/v5/canopy_fullness_v5.json) 和當前 Master。

原生場景把 **72 盞既有特殊燈**重新錨定到實際木體，增加 **72 支吊桿**，同步實際燈光沿用既有動畫；另增 **1 盞日間直接補光**，由時間和雲量調整強度。這些是設計擴充，沒有改寫原片點燈的未核實狀態，也不表示具有動態全域照明。來源：[native_presentation_v5.json](../reports/v5/native_presentation_v5.json)。

## 2. 原片證據與方法參考分開使用

原始影視來源、圖片編號、時間碼缺項和三類證據仍保存在根目錄 [reference_manifest.json](../reference_manifest.json)。本次新增 [reference_manifest_v5_addendum.json](../references/reference_manifest_v5_addendum.json)，只補充 V5 的授權美術轉向、現行物件映射與方法用途，不改寫舊的來源觀察。

| 資料類型 | 可以支持的內容 | 本案保留的界線 |
| --- | --- | --- |
| 《摩爾莊園》電影／電視動畫圖片 | 畫面中可見的形狀、顏色、構件及位置；歷史設計的出發點 | FM001 的電影報導歸屬已確認，具體樹名及正片時間碼未確認；低清單張圖不能證明背面、官方尺寸或精確戶型 |
| 工程重建紀錄 | 真實三維厚度、門窗連接、地面與室內路線 | A18 入口及 A19—A21 的室內語彙仍是跨版本參考後的空間推定，不是已核實的電影 3 完整戶型 |
| V5 官方引擎／藝術家／工作室文章 | LOD、批次、剔除、明暗層次與風格化方法 | 不作《摩爾莊園》原片證據；沒有從這些來源複製第三方模型、貼圖或付費工程 |
| V5 原創造型、配色與即時導航 | 使用者授權的設計擴充與工程實作 | 不標為原作新增設定，也不宣稱是完整商業遊戲引擎 |

特殊點燈的證據標籤維持原文：**「依据剧情线索重建，具体灯光细节待原片核验。」** 本次美術授權並沒有補上缺少的原片點燈前、過程及點亮後參考幀。原有研究和未核實事項見 [reference_manifest.json](../reference_manifest.json) 的 `special_light_research`。

## 3. 已完成的原生模型數據

以下是已寫入生產報告的計數，不是 FPS 或裝置跑分。最終原生數量取 [native_scene_v5.json](../native_scene_v5.json)，冠層結構取 [art_structure_v5.json](../reports/v5/art_structure_v5.json)。

| 項目 | 恢復的 V4 輸入／調整前 | V5 原生整合後 | 計數口徑 |
| --- | ---: | ---: | --- |
| 場景物件 | 8,693 | 3,691 | 包含相機、控制與其他非網格物件 |
| Mesh 物件 | 7,543 | 2,542 | Blender 網格物件數；不是 draw calls |
| 按物件累計網格多邊形 | 3,044,414 | 603,324 | 共用網格的多份物件各自計入；不是匯出後或當幀提交的三角形數 |
| 唯一網格多邊形 | — | 414,840 | 共用網格資料只計一次 |
| 封閉實體葉 | 64,512 | 10,528 | 葉片數，不是材質或物件數 |
| 新冠層物件（含引導物） | — | 85 | 66 個 Mesh、18 個風動引導物及 1 個總父級 |
| 冠瓣 | — | 18 | 下層 11、中層 4、頂層 3 |
| 中枝／短葉梗 | — | 73／752 | 生產腳本建立的有組織分枝 |

重複屋面、平台零件和普通草叢共整理成 79 個批次，整合了 1,567 個來源物件。批次內保留原本分離的網格島、來源名稱和 `v5_source_island` 屬性；相容的 Bevel 修改器仍可編輯。沿既有漫遊路線選定的 80 叢近景草保留原生風動，其餘被批次化的草使用實際第 1 幀姿態，季節色彩仍可變。批次階段為 3,612 物件；初次整合加入相機後為 3,618。冠層厚度修整不增加物件，最終燈具呈現再增加 72 支吊桿與 1 盞日間補光，現為 3,691 物件；最終數量以 `native_scene_v5.json` 為準。來源：[native_batches_v5.json](../reports/v5/native_batches_v5.json)。

原生整合報告另記錄初次整合耗時 **22.283 秒**、程序峰值 RSS **696.5 MiB**；後續冠層／燈具修整的獨立程序為 **2.635 秒、592.5 MiB 峰值 RSS**。它們只描述該次建置程序，不是 Blender 開啟後的固定用量、手機記憶體、GPU 顯存或每幀時間；報告沒有裝置實測 FPS，本文也不據此外推。

歷史 V4 的完整 GLB 記錄為 26,197,484 bytes、按節點累計 5,082,621 個三角形、8,232 個 mesh 節點、查看器合批前 20,646 個 primitive。這是檔案內容基準，**不是當時每幀真的執行 20,646 次 draw call 的量測**。來源：[baseline_runtime_v4.json](../reports/v5/baseline_runtime_v4.json)。

## 4. Blender 與瀏覽器負責不同層次

| 層次 | 用途 | 保留的能力與界線 |
| --- | --- | --- |
| `SkyTree_Master.blend` | 可編輯原生工程；在 Blender 用 **Open**，或按需 Append | 原生材質、`ENV_Control`、四季／天氣／點燈、Shape Keys、相機及時間線；原生驅動不需開啟全域腳本自動執行 |
| 分級 GLB | 即時探索使用的基準狀態幾何；在 Blender 用 **Import > glTF 2.0** | 標準 glTF 2.0 二進位資產、相容材質與頂點色；不等同 Blender 的完整世界、體積、合成器或驅動系統 |
| 自製 WebGL 2 前端 | 畫質切換、空間批次、分區載入、簡單導航及當次運行統計 | 使用本專案的直接光、環境填色、陰影與霧近似；使用靜態基準幾何，不執行原生風動或全部環境動畫 |

原生預設仍位於 1、101、201、301、401、501、601、701、801、901 幀；原生漫遊為 5001—7400 幀、40 秒。此處的 **60 fps 是動畫時間基準**。目前原生預設輸出為 1920×1080，可選 7680×4320，渲染器為 Blender 4.3.2 的 `BLENDER_EEVEE_NEXT`。設定可輸出 8K 或使用 60 fps 時間線，均不代表已量測任意電腦能即時跑 8K 60 fps。來源：[native_scene_v5.json](../native_scene_v5.json)。

V4 歷史預覽與報告保留版本身份；只有 V5 的實際模型／畫面產物可以標示為 V5 完成效果。本文件不把預定輸出或歷史圖片當作新的渲染結果。

### 原生漫畫合成器的實際範圍

`V5_Comic_Edge_Finish` 使用 Blender 4.3 原生各向異性 Kuwahara，接在 Glare 之前。此類節點是保留影像邊緣的平滑方法；官方用途見 [4.3 手冊](https://docs.blender.org/manual/en/4.3/compositing/types/filter/kuwahara.html) 和 [4.3 API](https://docs.blender.org/api/4.3/bpy.types.CompositorNodeKuwahara.html)。以下具體設定來自本案 [install_comic_finish.py](../scripts/v5/install_comic_finish.py)，並非官方推薦的場景預設。

| 實際設定 | 值／作用 |
| --- | --- |
| 類型與尺寸 | `ANISOTROPIC`；`Size=3` 像素 |
| 方向／邊緣設定 | `uniformity=2`、`sharpness=0.72`、`eccentricity=0.65`、`use_high_precision=true` |
| 使用者控制 | `ENV_Control.illustration_finish`，0—1、預設 1；與原渲染混合 |
| 關閉方式 | 設 0 繞過本濾鏡，保留後段原有 Glare |
| 影響範圍 | 使用合成器的原生成圖；不改原始幾何，不在 GLB／WebGL 執行；Workbench 結構生產停用合成器 |

這是作用於真實渲染像素的確定性後製，不是 OIDN／OptiX 神經降噪，也不產生 AI 圖像資產。小半徑有助保留細節，但不能宣稱完全無損或等同增加物理採樣；其成本仍隨畫幅而變。完整幾何與未套濾鏡的 GLB／WebGL 可另外查看。

本輪生產配置為 Cycles 關鍵圖 48 樣本、預設圖 16 樣本、變化短片 8 樣本並使用原生漫畫收尾；不啟用 OIDN／OptiX。漫遊配置採 20 秒、1280×720、12 fps Workbench，以 2 倍速度走完原生 40 秒路線；8K 配置包含 Workbench 結構靜圖及 Cycles 16 樣本日間彩圖。後者僅在製作記憶體中繞過寬範圍 Glare，保留 3px Kuwahara、世界與實際照明；不保存回 Master。這些是生產選擇，完成數量與成片規格須以 `render_production_v5.json` 的完成條目為準，不由配置推定。

## 5. 手機與 PC 四檔如何分工

四檔使用各自的實際匯出資產，並共享同一套導航地面與障礙資料。核心、室內、庭院、遠景分區為 `core`、`interior`、`courtyard`、`distant`；畫質降低不應換一個門洞、刪掉可玩地面或改變角色的通道規則。實作來源：[export_runtime.py](../scripts/v5/export_runtime.py)、[runtime_v5.js](../viewer/runtime_v5.js)。

下表是目前程式的渲染預算與用途；像素上限只是畫布上限，實際解析度還受視窗尺寸、DPR 及自適應縮放影響。`target_fps` 是預算目標，**不是已測量的完成值或最低保證**。

| 檔位 | 資產取捨 | 畫布像素上限 | 陰影策略 | 設計目標 |
| --- | --- | ---: | --- | ---: |
| 手機低檔 `mobile` | 最積極的整片葉篩選、網格減面、草叢與遠景密度限制；入口與主要輪廓仍保留 | 900,000 | 不建立方向光陰影圖；用頂點明暗與樹冠地面近似 | 30 fps |
| PC 普通 `standard` | 中等密度，保留近景建築與室內表達 | 2,073,600 | 1024² 方向光陰影圖 | 60 fps |
| PC 高 `high` | 增加輪廓葉、近景幾何與較遠可見範圍 | 3,686,400 | 2048² 方向光陰影圖 | 60 fps |
| PC 超高 `ultra` | 最完整的本次即時匯出；仍執行批次和可見性處理 | 8,294,400 | 2048² 方向光陰影圖、較大覆蓋範圍 | 60 fps |

地面、道路、入口、家具和葉片採不同簡化規則。留下的葉保持完整封閉幾何，並以葉基部為中心調整尺寸；主幹入口附近使用較低的折疊權重優先保護門窗區域。以下是本次實際生成的完整 GLB 數據，來源為 [runtime_asset_report.json](../reports/v5/runtime_asset_report.json) 和 [runtime_manifest.json](../runtime/runtime_manifest.json)。

| 完整 GLB 檔位 | 三角形 | 檔案 bytes | Primitive | Mesh 節點 | 保留實體葉 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 手機低檔 | 164,594 | 6,625,500 | 174 | 169 | 2,319 |
| PC 普通 | 376,060 | 13,392,792 | 213 | 197 | 5,267 |
| PC 高 | 677,566 | 23,470,472 | 214 | 198 | 8,007 |
| PC 超高 | 1,176,270 | 39,945,416 | 214 | 198 | 10,528 |

手機的 `core.glb` 是 **89,643 個三角形、3,215,276 bytes**；另外三區分別為室內 25,567、庭院 44,638、遠景 4,746 個三角形。前端可以按分區載入，不必以完整手機 GLB 作為唯一的解析單位。四檔完整檔名依次是 `exports/SkyTree_Mobile.glb`、`SkyTree_Standard.glb`、`SkyTree_High.glb`、`SkyTree_Ultra.glb`；`SkyTree_Base.glb` 使用普通檔。

表中的 bytes 是單一完整 GLB 的大小；四個分區各自有容器資料，因此其 bytes 加總會略有不同。Primitive 是檔案內的繪製單元，前端仍會合批、剔除和更新陰影，不能把這一欄直接當作即時 draw calls。報告記錄四檔匯出生產總耗時 48.720 秒，且沒有修改原生 Master；這同樣不是裝置載入時間或 FPS。

前端有自適應像素縮放，會在負載偏高時減少畫布像素；這不等同自動把幾何切換成另一檔。最低檔仍可能受裝置、瀏覽器、螢幕尺寸、溫度、記憶體和視角影響。離線單一 HTML 的契約只內嵌手機資產；完整本地站點或網站才提供其餘已匯出的檔位。單獨手動開啟其他 GLB 時，查看器使用自由觀景模式，不憑該 GLB 自動生成專案導航資料。

## 6. 「看不到的部分」如何降低成本

目前實作以分區資產、空間合批、相同網格實例、包圍球視錐剔除及距離剔除降低工作量。這些機制有不同作用，不能合稱為所有不可見表面都已移除。來源：[geometry_v5.js](../viewer/geometry_v5.js)、[runtime_v5.js](../viewer/runtime_v5.js)；方法依據為下列 V5M02—V5M06。

| 機制 | 目前作用 | 邊界 |
| --- | --- | --- |
| 四套離散資產 | 從檔案本身降低手機的幾何與解析負擔 | 不宣稱是連續螢幕誤差 LOD；沒有幾何誤差界限就不承諾嚴格像素誤差 |
| 空間合批／GPU instancing | 同材質或同幾何在局部區塊減少提交次數 | 可見頂點和像素仍須處理；一批太大會降低獨立剔除能力 |
| 視錐剔除 | 畫面外的整批不提交 | 不判斷視野內是否被樹幹或牆擋住，也不是逐片葉裁切 |
| 距離剔除與分區載入 | 限制遠處庭院細節，按需要載入室內等區域 | 隱藏、未載入及卸載是不同狀態；遠景可能保持載入以支撐地平線 |
| 門戶遮擋 | 導航資料記錄門及四扇圓窗位置 | `occlusion_enabled=false` 時停用；目前不能聲稱已完成通用遮擋剔除 |
| 像素與陰影預算 | 最低檔省去方向光陰影圖，限制高解析度填充負擔 | 畫面明暗含藝術近似，並非原生 Eevee／Cycles 的完整光照結果 |

原本轉身、繞行或進入屋內會看到的幾何不能因暫時不可見而永久削掉。批次和簡化只改即時表示，不把有洞的樹冠當作封閉遮擋球。這是 Godot 官方剔除／批次文件啟發的工程取捨；本案沒有使用 Godot 執行器，故不宣稱自製前端自動獲得該引擎的全部功能。

## 7. 共用導航：可行走高度場，不是完整物理引擎

導航生產模組 [build_navigation.py](../scripts/v5/build_navigation.py) 已從載入場景的 evaluated 幾何建立一份獨立於四檔可見模型的共用資料。實際產物為 [navigation.json](../runtime/navigation.json) 與 [navigation_build.json](../reports/v5/navigation_build.json)：採樣 33 個地面來源、416 個障礙來源，取得 463,761 個有效高度節點、7,109 個阻擋節點及 456,652 個連通可行走節點；輸出 1,874,785 bytes，生產耗時 10.457 秒。這些是高度場建置結果，不是全場景通行或碰撞驗收結論。

| 參數 | 設定 |
| --- | --- |
| 軸向與單位 | 公尺；Blender `(x,y,z)` 轉為 glTF `(x,z,-y)`，Y 向上 |
| 水平區域 | X、Z 各為 −85 至 +85 m |
| 格距／節點 | 0.25 m；681×681，包含 X/Z=0 節點 |
| 高度儲存 | little-endian int16；1 cm 精度；無效值 −32768 |
| 身體／眼高 | 1.8 m／1.6 m；工程設定 |
| 身體半徑 | 0.26 m |
| 最近格覆蓋餘量 | 格半對角線約 0.1767767 m；表面查詢距離約 0.4367767 m |
| 台階／速度 | 最大步高 0.30 m；行走 2.2 m/s |
| 室內載入／卸載距離 | 18 m／28 m，另有前端生命週期與遲滯處理 |

地面只選實際地形、連續路面、四級入口台階、連接平台、門檻及室內地板；桌面和屋頂不作可行走地面。近室內地板接縫以小範圍實際支撐採樣處理。障礙使用主幹、根部、低處建築、家具、圍欄與較大實物；葉、草和小裝飾不當作牆。合批後的 `v5_batch_kind='grass'`、葉冠的 `v5_leaf_count` 及相應語義也排除於障礙。

阻擋格已包含角色半徑與上述格覆蓋餘量，前端不再重複膨脹。物件表面距離與水平射線奇偶判定共同處理實體；**不使用一個實心圓柱把主室內封死**。這仍是離散近似：0.25 m 格網、有限身體取樣高度、表面簡化和保守餘量可能縮窄小通道；開放或非流形裝飾也可能使體內判斷不精確。導航不提供堆疊樓層、跳躍、蹲伏、剛體推動或完整物理互動，不能據此保證全場景零穿模。

起點取 `FP_Start` 第 1 幀的實際眼點。導覽路徑取同一相機 5001—7400 幀的實際世界變換，每 15 幀採樣並包含終點，共 161 點，映射為 40 秒；每點含秒數、眼點和相機前方 12 m 的目標點。門與四扇圓窗均已實際定位，門戶遮擋仍明確停用。這條已存相機路線與玩家的高度場行走是兩種不同模式。搬動家具、門、牆或地面後需重建導航；切換畫質則不應換掉它。

## 8. 如何理解畫面上的效能數字

目前前端程式顯示實際提交繪製的 FPS、draw calls、三角形、剔除批次、畫布解析度、已載入分區和幾何緩衝估計。另提供使用者自行觸發的 10 秒 JSON 記錄，包含檔位、視窗與畫布尺寸、有效可見時間、幀時間分位數、載入區域和緩衝 bytes。這些能力的程式來源是 [runtime_v5.js](../viewer/runtime_v5.js)，**不是本文已在手機或 PC 上跑出的成績**。

解讀時需要保留以下口徑：

- 匯出報告的 primitive 數是資產內容；前端合批、剔除和陰影更新後的當幀 draw calls 是另一個數字。
- 幾何 buffer bytes 不是全部瀏覽器記憶體或顯存；貼圖、解析暫存、JavaScript 堆、幀緩衝和驅動配置另有用量。
- 幀時間分位數來自當次可見頁面的實際繪製間隔，會包含當次載入停頓；它不是 GPU 計時器讀數，也不能直接代表別的裝置。
- 空閒時約每 250 ms 重繪一次以節能，離開頁面停止繪製；介面將空閒另行標示，不把這個節流值當作活動探索 FPS。
- 自適應解析度會改變當次負載，應同時保留畫布尺寸；只說「60 fps」卻不寫解析度、檔位和視角，沒有足夠比較意義。

本文沒有執行額外環境檢查、裝置跑分、重新開啟或全場景驗收。原生建置計數可回查，目標裝置表現需使用實際記錄；任何檔位都不承諾所有手機／PC 達成 60 fps，更不宣稱已達成即時 8K 60 fps。

## 9. 一手方法來源

完整摘錄分工及存取限制見 [METHOD_RESEARCH_V5.md](../references/METHOD_RESEARCH_V5.md) 和 [method_research_v5.json](../references/method_research_v5.json)。下列資料只支持技術／美術方法。

| 編號 | 原始來源 | 本案用途 |
| --- | --- | --- |
| V5M01 | [Godot：Mesh level of detail](https://docs.godotengine.org/en/stable/tutorials/3d/mesh_lod.html) | 分清螢幕尺度、離散選級和真正的誤差界限 |
| V5M02 | [Godot：Visibility ranges / HLOD](https://docs.godotengine.org/en/stable/tutorials/3d/visibility_ranges.html) | 遠處表示替換、批次與遲滯的取捨 |
| V5M03 | [Godot：Optimizing 3D performance](https://docs.godotengine.org/en/stable/tutorials/performance/optimizing_3d_performance.html) | 分清視錐、遮擋及提交成本 |
| V5M04 | [Godot：Occlusion culling](https://docs.godotengine.org/en/stable/tutorials/3d/occlusion_culling.html) | 保守遮擋體；不封住真門窗或葉冠縫隙 |
| V5M05 | [Godot：MultiMesh](https://docs.godotengine.org/en/stable/classes/class_multimesh.html) | 局部實例批次與可見性範圍 |
| V5M06 | [Godot：GPU optimization](https://docs.godotengine.org/en/stable/tutorials/performance/gpu_optimization.html) | 同時考慮頂點、像素、材質、陰影及透明重疊 |
| V5M07 | [Rick Hoppmann／Tiny Worlds：My Stylized Foliage Workflow](https://tinyworlds.artstation.com/blog/VY13/my-stylized-foliage-workflow) | 以輪廓、寬明暗和粗糙度建立可讀葉團 |
| V5M08 | [Blender Studio：Sprite Fright Master Class — Lighting & Rendering](https://studio.blender.org/blog/Sprite-Fright-Master-Class-Lighting-Rendering/) | 暖主光、偏冷填色與前後層次的原創轉譯 |

V5M08 的直接文章頁在研究時回傳 HTTP 402；研究紀錄使用官方搜尋索引提供的文章本文，未取得會員資產。這項存取界線保留在來源紀錄中。

後補的原生合成器資料使用 Blender 4.3 [Kuwahara 手冊](https://docs.blender.org/manual/en/4.3/compositing/types/filter/kuwahara.html) 和 [CompositorNodeKuwahara API](https://docs.blender.org/api/4.3/bpy.types.CompositorNodeKuwahara.html)。它們只說明節點方法與介面，不作原片證據或裝置效能來源。
