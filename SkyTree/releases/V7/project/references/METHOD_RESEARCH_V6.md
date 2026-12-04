# V6 方法研究：連續濃密葉層與田園室內

研究日期：2026-12-01。此文件只記錄外部製作方法與藝術方向；不把《摩爾莊園》以外的作品當作天空樹原作證據。V6 的新增葉層、田園家具與材質細節屬本專案製作的設計擴展。

## 這次要解決的問題

使用者指出：葉子像零散點綴，枝幹與主幹間缺少連續葉層；室內家具與燈具像同一種塑膠材質；不同畫質需要有實際細節差異，同時維持手機可用性。這些是本次設計的直接依據，不推定為所有真實樹種共有的生物學特徵。

## 查閱的主要來源

### M6-01 — SpeedTree 官方：樹葉 LOD

- 作者／機構：Unity / SpeedTree，Runtime SDK 10。
- 來源：[Level of detail](https://docs.unity.com/en-us/speedtree-runtime-sdk/10/level-of-detail)。
- 文件明確說明，降低葉片 LOD 時可減少葉實例並放大保留的實例，讓外觀在減少幾何量時保持連貫；微小枝條也可隨其畫面貢獻降低細節。
- 本專案的工程推導：不只按隨機百分比刪葉；外輪廓、內層遮擋、低垂葉層各自保留覆蓋，較低畫質用較寬葉形維持視覺密度。這是方法借鑑，不表示採用了 SpeedTree 軟體或 SDK。

### M6-02 — SpeedTree 官方：葉片形狀與葉群光照

- 作者／機構：Unity / SpeedTree，Modeler 10。
- 來源：[Leaf mesh generator properties](https://docs.unity.com/en-us/speedtree-modeler/10/leaf-mesh-generator-properties)。
- 文件把葉片位置、摺疊／捲曲、大小、網格 LOD 和法線光照分開控制；Lighting 一節指出，葉群在即時模型中的法線調整可改善整群的受光，風動權重則應在附著點歸零。
- 本專案的工程推導：群集的外向受光可以柔和，但不以全樹單一球面法線抹掉葉形。用有限的摺疊方向讓葉片前後分層，葉基附著保持穩定；避免每片葉完全隨機旋轉造成碎噪感。

### M6-03 — Rick Hoppmann 本人的風格化植被流程

- 作者：Rick Hoppmann，Stylized Material Artist & 3D Artist。
- 來源：[My Stylized Foliage Workflow](https://tinyworlds.artstation.com/blog/VY13/my-stylized-foliage-workflow)，2021-05-14。
- 作者記述了以 Blender 與 Substance Designer 製作葉片的過程，並指出調整高模葉緣、形狀與粗糙度，可在保留原配色下改善模糊或不舒服的外觀。
- 本專案的藝術推導：先建立可讀的完整葉形與成組輪廓，再加入低對比葉脈；不把細碎噪點或過強凹凸當作「真實」。近景要能分辨葉緣厚度與背面，遠景則讀成連續的樹冠體積。

### M6-04 — Álvaro Ferrándiz 本人的 Rustic Kitchen 製作記

- 作者：Álvaro Ferrándiz。
- 製作記：[Interior Environment Creation in Unreal Engine 5](https://www.therookies.co/blog/breakdowns/interior-environment-creation-in-unreal-engine-5)，2024-06-03。
- 作者作品頁：[Rustic Kitchen | Unreal Engine 5](https://www.therookies.co/projects/62848)，2024-04-03。
- 製作記分別處理基色、材質變化與粗糙度，使用窗邊補光，並用少量可重用生活物件表達有人居住的場景。這是作者第一人稱說明，並非第三方推測其製作方式。
- 本專案的藝術推導：用可使用的陳列關係表現田園感，例如杯壺置於托盤、書冊有書擋、坐墊落在座面、器物放在層板上；每組物件有目的，通行路線不被雜物填滿。
- 讀取限制：製作記的搜尋工具返回了正文，直接 open 請求返回 403；作者作品頁可直接讀取。未下載該專案模型或貼圖。

### M6-05 — Hobbiton 官方實景室內與幕後入口

- 機構：Hobbiton Movie Set Tours。
- 來源：[Bagshot Row](https://www.hobbitontours.com/discover/bagshot/)。頁面含實景相簿及「Bagshot Row - Making of the Magic」幕後影片區段。
- 官方描述手繪與雕刻裝飾、手縫織物、家傳小物與儲物空間；室內照明為柔和的居家氛圍。
- 本專案的藝術推導：自然木色不是所有家具同色同反光；增加織物、陶土、金屬小五金和生活陳列的差別，讓圓形樹屋呈現被居住與使用的感覺。僅借鑑材質與陳列語言，不複製 Hobbiton 的建築、標誌或戶型。
- 讀取限制：已讀官方頁面與相簿入口；未逐格觀看幕後影片，沒有為該影片虛構時間碼或鏡頭觀察。本包不重發其受保護影片、照片或資產。

### M6-06 — Adobe 官方：材質應由光線行為區分

- 機構：Adobe Substance 3D。
- 來源：[OpenPBR artist guide](https://experienceleague.adobe.com/en/docs/substance-3d/general-knowledge/openpbr/openpbr-overview)。
- 指南區分金屬、非金屬與透光材質；粗糙度決定反射的集中或散開，並建議先依可見材質特徵處理問題，再增加複雜效果。不同軟體的材質結果也不能自動假定完全一致。
- 本專案的工程推導：乾木、編織物與無釉陶土保持寬而柔的高光；玻璃、釉面、金屬保留合理反射差異。木材的紋理方向應跟隨構件，磨損只出現在會接觸的位置。不能把所有 specular 設為零，也不能只給整間屋子加棕色噪點。

## V6 實施建議與畫質分工

以下是研究後的專案設計建議，不是以上來源給出的參數配方；實際完成數量與功能以本包的模型、導出報告及 release 說明為準。

| 對象 | 所有畫質都要保留 | 較高畫質可補充 |
| --- | --- | --- |
| 樹冠 | 外輪廓、內層覆蓋、向主幹延伸的低垂葉層 | 更小的疊葉、不同摺疊角、近景細葉與細枝 |
| 葉片 | 完整葉形、正反面、穩定附著、清楚而低對比的色差 | 葉脈、較柔的局部法線、細緻厚度與表面變化 |
| 樹皮 | 主幹的大形與縱向生長方向 | 局部樹節、細紋與接縫；不以高頻噪點代替形體 |
| 家具 | 座面、支腿、板材厚度、合理放置與路線淨空 | 榫接／木釘、抽屜框、把手、邊角磨損與小五金 |
| 軟裝／器皿 | 木、布、陶、金屬的材質區分 | 布邊與縫線、編織結構、器皿內壁與局部釉面 |
| 燈與窗 | 有支架的燈具、遮光罩、可理解的窗框厚度 | 燈罩邊緣、玻璃與金屬分件、周邊受光層次 |

## 證據界線

- M6 系列是技術或藝術方法來源；原 52 張《摩爾莊園》電影／電視動畫參考仍由原始編號管理。
- 新增物件是本專案製作的可編輯幾何與材質，不能標成從別的遊戲或電影抽取的資產。
- 「更濃密」是本次授權的美術方向；不能聲稱所有正常樹木都會從地面主幹到樹冠完全長滿葉片。
- LOD、分區載入與像素預算是優化手段；未測試的手機與電腦不能據此宣稱達到特定 FPS。
- 這份文件不是模型驗收報告，不把研究建議寫成已完成或已實測的結果。


## 本輪實際觀看的官方實景照片

已觀看 Hobbiton 官方 Bagshot Row 相簿中的兩張室內照片，用於觀察木梁與板材的色差、家具承托關係、織物拼布、陶器、收納與實際燈罩。這些是方法與材質參照，不是摩爾莊園原作證據；照片本身不隨本專案公開 ZIP 分發。未聲稱觀看完整幕後影片或取得逐格時間碼。

- https://www.hobbitontours.com/media/cdao2kgu/bagshot_row_hero-2023-sjp-16.jpg
- https://www.hobbitontours.com/media/mthfcvfq/bagshot_row_hero-2023-sjp-7.jpg

本專案的拼布、窗簾、籃筐、茶器與燈架由程序幾何自行製作；沒有下載其家具模型、照片貼圖或照搬完整房間。
