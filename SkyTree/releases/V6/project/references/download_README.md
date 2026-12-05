# 摩尔庄园：电影与动画场景建模参考素材

整理日期：2026-11-20；版本：v2（影视来源限定版）。

本包共 **52 张图片**：电影场景剧照 **16 张**、央视电视动画播出取帧（含片尾）**25 张**、经过复核的电视动画图册剧照 **11 张**。

## 收录范围

- 只收录《摩尔庄园》电影或电视动画的场景画面。
- 不收录游戏截图、游戏地图、游戏界面、同人图、AI生成图、电影海报或纯角色大头图。
- 原图册/新闻图片按下载所得文件原样保留；本次视频截图保留原始帧尺寸、黑边和台标。未补画被遮挡区域，未做超分辨率放大。
- 所有图片都可在下方按编号追到来源页面；公开视频截图另给出播放器时间码。电影新闻/图册未提供的时间码，不猜测填写。

## 如何开始

解压后双击 `index.html` 浏览本地图库；不需要服务器或联网加载图片。所有图片位于 `images/`。

建议先建立大体块，再用不同镜头核对门窗、家具和道路关系。以下顺序是建模工作建议，不是影片提供的尺寸设定：

1. 优先查看 **FM001**：电影画面中的巨树/树屋全景及周边地形、道路关系，作为天空树的整体主参考；树名是结合影片剧情与造型的判断，原报道图注未单独指名。
2. 对照 **A15、A18**：树干、入口、台阶与围栏。两组门窗、瓦篷与围栏设计不同，不能直接合并为同一模型的昼夜图。
3. 对照 **A16、A19、A20、A21** 以及本次央视室内取帧：客厅、厨房与门框的空间关系。
4. 使用其余街道、城堡、山谷、湖面和列车镜头补充环境层次与道具体块；不同影片/季集的设计分别建参考组。

**TV001–TV003** 与 **TV005–TV006** 还提供可回溯正片的院落和入口镜头；**TV004** 是片尾中的风格化天空树轮廓，不能当作正片树屋的精确侧视图。

影视画面本身是透视参考，未公开的背面、遮挡处或真实尺寸仍需在建模中另行判断。尺寸栏是文件像素数；低分辨率镜头主要用于构图和相对位置，不用于辨认微小纹理。

## 文件内容

- `README.md`：本说明及逐张来源URL、时间码、建模用途。
- `images/01_animation_stills/`：复核后保留的电视动画图库剧照。
- `images/02_verified_tv_frames/`：本次从央视动画播出视频提取的场景帧，含1张片尾画面。
- `images/03_film_stills/`：电影场景剧照与电影报道配图。
- `index.html`：可离线浏览、筛选和查看出处的图库。
- `sources.json`：每张图片的作品、尺寸、来源、时间码、用途、限制和SHA-256。
- `source_urls.txt`：本次入选素材使用到的来源网页/原图/视频URL去重清单。
- `hosted_image_urls.txt`：每行一个本站图片直链，可统一批量下载。
- `SHA256SUMS.txt`：包内文件完整性校验表。

## 来源核验说明

**A：可定位播出帧。** 从央视《摩尔庄园》公开播放片源提取，页面给出作品/集名，文件逐张记录时间码，并区分正片/片尾。时间码从对应视频首帧归零计时，包含片头；不是剧情开始后的相对时间，不加入TS流绝对起始PTS。不同播放器首帧对齐可能有轻微差异。

**B：有影视归属的剧照。** 采用明确标注为电影画面/剧照的新闻或图册，逐图检查后纳入。此类图的影视归属已按原页面核对，未声称全部逐帧匹配了正片；缺少集数或时间码的地方明确留空。

网站可能同时报道游戏和动画；核验依据是具体图片所属的电影报道或动画剧照图册，不是网站名称。下载包中的图片没有游戏场景。

## 逐张素材与来源

### FM001 — 巨树、树屋与田野全景（天空树主参考）

- 本地图片：[images/03_film_stills/FM001.jpg](images/03_film_stills/FM001.jpg)
- 作品：摩尔庄园3：魔幻列车大冒险
- 文件：550 × 327；JPEG；31,783 字节
- 来源级别：B｜电影报道/剧照图册，已核对页面归属与画面
- 来源页面：https://ent.sina.com.cn/m/c/2015-01-06/22074269095.shtml
- 原站图片URL：http://i0.sinaimg.cn/ent/2015/0106/U7562P28DT20150106220559.jpg
- 原页面位置：正文图集第4幅，图注“宫崎骏式的绝美画面”
- 视频时间码：未核实 / 原图册未提供
- 来源依据：新浪娱乐2015-01-06的电影3定档报道配图；正文明确作品是上海淘米动画出品的《摩尔庄园3魔幻列车大冒险》，本图对应第4幅电影画面。
- 建模参考：整体树冠轮廓、树干与树屋群的体量关系、基部地形、环形道路与周边农田尺度层次。
- 画面限制：原图仅550×327；可用于构图与体块，不能据此读取精细纹理或绝对尺寸。报道没有为此图单独写出树名，“天空树主参考”是本包的用途标签。；正片时间码未核实，不提供推测定位；原始可得尺寸为550×327，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/FM001.jpg

### A15 — 天空树正面：树干树皮、蓝门、三级台阶、白栅栏、草灌；人物遮挡右侧

- 本地图片：[images/01_animation_stills/A15.png](images/01_animation_stills/A15.png)
- 作品：《摩尔庄园》电视动画（具体季集未核实）
- 文件：1600 × 1000；PNG；1,547,705 字节
- 来源级别：B｜电视动画剧照图册，具体集数未逐帧匹配
- 来源页面：https://bkso.baidu.com/item/%E6%91%A9%E4%B9%90%E4%B9%90/8093929?fromModule=lemma_inlink
- 原站图片URL：https://bkimg.cdn.bcebos.com/pic/09fa513d269759ee3d6d580dbfa154166d224e4a71f9
- 视频时间码：未核实 / 原图册未提供
- 来源依据：来源页明确将此图列在“摩乐乐剧照”图册；画面为动画镜头，无游戏界面、鼠标或玩法控件。图册页面同时涵盖游戏角色资料，故只采用其明确标注剧照的图片，不以页面角色名称推定来源。
- 建模参考：树干分叉与树根、蓝门、台阶、围栏、灌木和道路的相互位置
- 画面限制：角色遮挡右侧；树冠顶部、背面和左右完整侧面缺失；与 A18 的门窗、瓦篷和围栏设计不同；正片时间码未核实，不提供推测定位
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/A15.png

### A18 — 天空树入口夜景：蓝色拱门、瓦顶、台阶、树干

- 本地图片：[images/01_animation_stills/A18.png](images/01_animation_stills/A18.png)
- 作品：《摩尔庄园》电视动画（具体季集未核实）
- 文件：1448 × 884；PNG；1,330,406 字节
- 来源级别：B｜电视动画剧照图册，具体集数未逐帧匹配
- 来源页面：https://bkso.baidu.com/item/%E6%91%A9%E4%B9%90%E4%B9%90/8093929?fromModule=lemma_inlink
- 原站图片URL：https://bkimg.cdn.bcebos.com/pic/8c1001e93901213fb80e2c0359bd21d12f2eb8383fe0
- 视频时间码：未核实 / 原图册未提供
- 来源依据：来源页明确将此图列在“对父母的思念剧照”图册；画面为动画镜头，无游戏界面、鼠标或玩法控件。图册页面同时涵盖游戏角色资料，故只采用其明确标注剧照的图片，不以页面角色名称推定来源。
- 建模参考：门窗、瓦篷、台阶、尖桩围栏与树干的连接
- 画面限制：人物遮挡右侧；缺少完整树冠；入口设计与 A15 不同，具体季或制作版本未逐帧匹配；正片时间码未核实，不提供推测定位
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/A18.png

### A16 — 树屋客厅俯视：沙发窗户、矮柜、木地板、厨房拱门；人物遮挡中心

- 本地图片：[images/01_animation_stills/A16.png](images/01_animation_stills/A16.png)
- 作品：《摩尔庄园》电视动画（具体季集未核实）
- 文件：1600 × 1000；PNG；2,014,887 字节
- 来源级别：B｜电视动画剧照图册，具体集数未逐帧匹配
- 来源页面：https://bkso.baidu.com/item/%E6%91%A9%E4%B9%90%E4%B9%90/8093929?fromModule=lemma_inlink
- 原站图片URL：https://bkimg.cdn.bcebos.com/pic/908fa0ec08fa513d26975218303742fbb2fb421673f9
- 视频时间码：未核实 / 原图册未提供
- 来源依据：来源页明确将此图列在“摩乐乐剧照”图册；画面为动画镜头，无游戏界面、鼠标或玩法控件。图册页面同时涵盖游戏角色资料，故只采用其明确标注剧照的图片，不以页面角色名称推定来源。
- 建模参考：沙发、窗户、矮柜、木地板与拱形开口的位置关系
- 画面限制：人物遮挡中央，画外墙面和完整平面未显示；不可据此声称官方准确户型；正片时间码未核实，不提供推测定位
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/A16.png

### A19 — 树屋客厅：蓝色拱门内侧、橙色沙发、木地板

- 本地图片：[images/01_animation_stills/A19.png](images/01_animation_stills/A19.png)
- 作品：《摩尔庄园》电视动画（具体季集未核实）
- 文件：1448 × 881；PNG；1,293,901 字节
- 来源级别：B｜电视动画剧照图册，具体集数未逐帧匹配
- 来源页面：https://bkso.baidu.com/item/%E6%91%A9%E4%B9%90%E4%B9%90/8093929?fromModule=lemma_inlink
- 原站图片URL：https://bkimg.cdn.bcebos.com/pic/a2cc7cd98d1001e9390174d0b5546cec54e737d139e0
- 视频时间码：未核实 / 原图册未提供
- 来源依据：来源页明确将此图列在“对父母的思念剧照”图册；画面为动画镜头，无游戏界面、鼠标或玩法控件。图册页面同时涵盖游戏角色资料，故只采用其明确标注剧照的图片，不以页面角色名称推定来源。
- 建模参考：门内侧、窗格、沙发、踢脚及墙面小装饰的位置关系
- 画面限制：多人遮挡室内中心，侧墙与房间整体边界不完整；正片时间码未核实，不提供推测定位
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/A19.png

### A20 — 树屋室内：窗帘、木横梁与台面

- 本地图片：[images/01_animation_stills/A20.png](images/01_animation_stills/A20.png)
- 作品：《摩尔庄园》电视动画（具体季集未核实）
- 文件：1448 × 869；PNG；1,172,301 字节
- 来源级别：B｜电视动画剧照图册，具体集数未逐帧匹配
- 来源页面：https://bkso.baidu.com/item/%E6%91%A9%E4%B9%90%E4%B9%90/8093929?fromModule=lemma_inlink
- 原站图片URL：https://bkimg.cdn.bcebos.com/pic/ac345982b2b7d0a20cf47b42c6b561094b36adaf2ce0
- 视频时间码：未核实 / 原图册未提供
- 来源依据：来源页明确将此图列在“对父母的思念剧照”图册；画面为动画镜头，无游戏界面、鼠标或玩法控件。图册页面同时涵盖游戏角色资料，故只采用其明确标注剧照的图片，不以页面角色名称推定来源。
- 建模参考：窗帘杆与窗形、木横梁、前景台面厚度
- 画面限制：人物遮挡大部分中部；吊挂物仅露出绳线，不能确认吊灯完整形状；正片时间码未核实，不提供推测定位
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/A20.png

### A21 — 餐桌与绿白格墙裙、墙上木搁板

- 本地图片：[images/01_animation_stills/A21.png](images/01_animation_stills/A21.png)
- 作品：《摩尔庄园》电视动画（具体季集未核实）
- 文件：1448 × 868；PNG；1,303,066 字节
- 来源级别：B｜电视动画剧照图册，具体集数未逐帧匹配
- 来源页面：https://bkso.baidu.com/item/%E6%91%A9%E4%B9%90%E4%B9%90/8093929?fromModule=lemma_inlink
- 原站图片URL：https://bkimg.cdn.bcebos.com/pic/2fdda3cc7cd98d1001e96dee2c65af0e7bec55e73ae0
- 视频时间码：未核实 / 原图册未提供
- 来源依据：来源页明确将此图列在“对父母的思念剧照”图册；画面为动画镜头，无游戏界面、鼠标或玩法控件。图册页面同时涵盖游戏角色资料，故只采用其明确标注剧照的图片，不以页面角色名称推定来源。
- 建模参考：餐桌边缘、墙裙方格及木搁板
- 画面限制：人物遮挡中央，桌面整体和另一侧墙面未显示；正片时间码未核实，不提供推测定位
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/A21.png

### A22 — 庄园雪夜街道：二层商铺、弯曲积雪屋顶

- 本地图片：[images/01_animation_stills/A22.png](images/01_animation_stills/A22.png)
- 作品：《摩尔庄园》电视动画（具体季集未核实）
- 文件：1448 × 866；PNG；1,427,192 字节
- 来源级别：B｜电视动画剧照图册，具体集数未逐帧匹配
- 来源页面：https://bkso.baidu.com/item/%E6%91%A9%E4%B9%90%E4%B9%90/8093929?fromModule=lemma_inlink
- 原站图片URL：https://bkimg.cdn.bcebos.com/pic/7dd98d1001e93901213feee176b643e736d12e2e38e0
- 视频时间码：未核实 / 原图册未提供
- 来源依据：来源页明确将此图列在“对父母的思念剧照”图册；画面为动画镜头，无游戏界面、鼠标或玩法控件。图册页面同时涵盖游戏角色资料，故只采用其明确标注剧照的图片，不以页面角色名称推定来源。
- 建模参考：二层商铺立面、阳台栏杆、屋顶曲线、檐篷及积雪层
- 画面限制：人物遮挡左侧街道；建筑背面、侧面及街道总平面缺失；正片时间码未核实，不提供推测定位
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/A22.png

### A02 — 客厅电视柜、相框、木地板

- 本地图片：[images/01_animation_stills/A02.png](images/01_animation_stills/A02.png)
- 作品：《摩尔庄园》电视动画（具体季集未核实）
- 文件：1280 × 800；PNG；1,032,511 字节
- 来源级别：B｜电视动画剧照图册，具体集数未逐帧匹配
- 来源页面：https://bkso.baidu.com/item/%E6%91%A9%E4%B9%90%E4%B9%90/8093929?fromModule=lemma_inlink
- 原站图片URL：https://bkimg.cdn.bcebos.com/pic/0e2442a7d933c895d14369a5dc4964f082025bafaae1
- 视频时间码：未核实 / 原图册未提供
- 来源依据：来源页明确将此图列在“摩乐乐剧照”图册；画面为动画镜头，无游戏界面、鼠标或玩法控件。图册页面同时涵盖游戏角色资料，故只采用其明确标注剧照的图片，不以页面角色名称推定来源。
- 建模参考：电视机与电视柜体块、相框布置、地板方向
- 画面限制：人物遮挡柜体左侧，房间侧墙与背面未显示；正片时间码未核实，不提供推测定位
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/A02.png

### A06 — 树屋室内，木纹墙壁、门框、桌板

- 本地图片：[images/01_animation_stills/A06.png](images/01_animation_stills/A06.png)
- 作品：《摩尔庄园》电视动画（具体季集未核实）
- 文件：1536 × 864；PNG；1,288,891 字节
- 来源级别：B｜电视动画剧照图册，具体集数未逐帧匹配
- 来源页面：https://bkso.baidu.com/item/%E6%91%A9%E4%B9%90%E4%B9%90/8093929?fromModule=lemma_inlink
- 原站图片URL：https://bkimg.cdn.bcebos.com/pic/9922720e0cf3d7ca7bcb11b0ff45a9096b63f72403f9
- 视频时间码：未核实 / 原图册未提供
- 来源依据：来源页明确将此图列在“摩乐乐剧照”图册；画面为动画镜头，无游戏界面、鼠标或玩法控件。图册页面同时涵盖游戏角色资料，故只采用其明确标注剧照的图片，不以页面角色名称推定来源。
- 建模参考：木纹走向、墙面弧度表现、柱梁和地板连接
- 画面限制：人物遮挡中心，不能单独推断房间宽深；正片时间码未核实，不提供推测定位
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/A06.png

### A07 — 夜间树林，摩乐乐与菩提

- 本地图片：[images/01_animation_stills/A07.png](images/01_animation_stills/A07.png)
- 作品：《摩尔庄园》电视动画（具体季集未核实）
- 文件：2048 × 1152；PNG；2,039,028 字节
- 来源级别：B｜电视动画剧照图册，具体集数未逐帧匹配
- 来源页面：https://bkso.baidu.com/item/%E6%91%A9%E4%B9%90%E4%B9%90/8093929?fromModule=lemma_inlink
- 原站图片URL：https://bkimg.cdn.bcebos.com/pic/730e0cf3d7ca7bcb0a46eee9b3537c63f6246a6002f9
- 视频时间码：未核实 / 原图册未提供
- 来源依据：来源页明确将此图列在“摩乐乐剧照”图册；画面为动画镜头，无游戏界面、鼠标或玩法控件。图册页面同时涵盖游戏角色资料，故只采用其明确标注剧照的图片，不以页面角色名称推定来源。
- 建模参考：林木体块、前后层次、树冠轮廓与夜景色彩
- 画面限制：人物遮挡前景，地面和树顶没有完整呈现；正片时间码未核实，不提供推测定位
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/A07.png

### A08 — 户外球场与球网、草坡及天空

- 本地图片：[images/01_animation_stills/A08.png](images/01_animation_stills/A08.png)
- 作品：《摩尔庄园》电视动画（具体季集未核实）
- 文件：1536 × 864；PNG；1,479,897 字节
- 来源级别：B｜电视动画剧照图册，具体集数未逐帧匹配
- 来源页面：https://bkso.baidu.com/item/%E6%91%A9%E4%B9%90%E4%B9%90/8093929?fromModule=lemma_inlink
- 原站图片URL：https://bkimg.cdn.bcebos.com/pic/91529822720e0cf3d7ca613d071ce51fbe096a637cf9
- 视频时间码：未核实 / 原图册未提供
- 来源依据：来源页明确将此图列在“摩乐乐剧照”图册；画面为动画镜头，无游戏界面、鼠标或玩法控件。图册页面同时涵盖游戏角色资料，故只采用其明确标注剧照的图片，不以页面角色名称推定来源。
- 建模参考：球网弯曲形态、场地线、围边和草坡
- 画面限制：运动类型未核实，人物与球网遮挡后景，缺少场地完整边界；正片时间码未核实，不提供推测定位
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/A08.png

### FM002 — 蓝绿色枝叶、粗枝与树干近景

- 本地图片：[images/03_film_stills/FM002.jpg](images/03_film_stills/FM002.jpg)
- 作品：摩尔庄园3：魔幻列车大冒险
- 文件：673 × 362；JPEG；132,937 字节
- 来源级别：B｜电影报道/剧照图册，已核对页面归属与画面
- 来源页面：https://bkso.baidu.com/item/摩尔庄园大电影3：魔幻列车大冒险/13006338?fromModule=lemma_inlink
- 原站图片URL：https://bkimg.cdn.bcebos.com/pic/a08b87d6277f9e2fc14c653b1b30e924b899f38c
- 原页面位置：电影词条“魔幻列车大冒险 海报”混合图册第10幅（该幅实际为无海报版式的场景画面）
- 视频时间码：未核实 / 原图册未提供
- 来源依据：电影3专属词条图册中的场景画面，经视觉核验为影片角色处于树冠枝干之间的镜头；没有游戏界面或海报排版。图册标题将海报和场景图混收，已按单图筛选。
- 建模参考：粗枝截面、树干弯曲、叶簇密度、冷暖阴影与枝干遮挡关系。
- 画面限制：图册未给该帧时间码或具体树名；不能仅凭此图断定与FM001为同一棵树。角色遮挡中央部分枝干。；正片时间码未核实，不提供推测定位；原始可得尺寸为673×362，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/FM002.jpg

### FM003 — 金色森林与林间列车远景

- 本地图片：[images/03_film_stills/FM003.jpg](images/03_film_stills/FM003.jpg)
- 作品：摩尔庄园3：魔幻列车大冒险
- 文件：673 × 362；JPEG；104,209 字节
- 来源级别：B｜电影报道/剧照图册，已核对页面归属与画面
- 来源页面：https://bkso.baidu.com/item/摩尔庄园大电影3：魔幻列车大冒险/13006338?fromModule=lemma_inlink
- 原站图片URL：https://bkimg.cdn.bcebos.com/pic/7af40ad162d9f2d382fc5cdcadec8a136327cc10
- 原页面位置：电影词条混合图册第9幅；同构图亦见新浪2015-01-06报道第2幅，图注“绝美画面”
- 视频时间码：未核实 / 原图册未提供
- 来源依据：百度电影3词条保存673×362版本；与新浪电影3定档报道第2幅森林画面逐图视觉比对一致，电影出处得到新闻报道交叉确认。
- 建模参考：大树前中后景层次、林间空地、远景列车相对尺度、树干排布与夕照体积感。
- 画面限制：列车在画面中很小，只适合定位与粗略比例；树木被画面边缘裁切；没有精确尺寸。；正片时间码未核实，不提供推测定位；原始可得尺寸为673×362，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/FM003.jpg

### FM004 — 月夜田野、村路与远山全景

- 本地图片：[images/03_film_stills/FM004.jpg](images/03_film_stills/FM004.jpg)
- 作品：摩尔庄园3：魔幻列车大冒险
- 文件：550 × 275；JPEG；15,921 字节
- 来源级别：B｜电影报道/剧照图册，已核对页面归属与画面
- 来源页面：https://ent.sina.com.cn/m/c/2015-01-06/22074269095.shtml
- 原站图片URL：http://i3.sinaimg.cn/ent/2015/0106/U7562P28DT20150106220558.jpg
- 原页面位置：正文图集第3幅，图注“绝美画面”
- 视频时间码：未核实 / 原图册未提供
- 来源依据：新浪娱乐电影3定档报道正文图集第3幅；作品归属由文章标题与正文确认。
- 建模参考：农田分区、曲线路径、丘陵起伏、远山层次和月夜环境色。
- 画面限制：原图550×275；适合地形轮廓与灯光配色，无法提供建筑细节。；正片时间码未核实，不提供推测定位；原始可得尺寸为550×275，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/FM004.jpg

### FM005 — 蝴蝶花谷与圆丘地形

- 本地图片：[images/03_film_stills/FM005.jpg](images/03_film_stills/FM005.jpg)
- 作品：摩尔庄园3：魔幻列车大冒险
- 文件：640 × 345；JPEG；60,750 字节
- 来源级别：B｜电影报道/剧照图册，已核对页面归属与画面
- 来源页面：https://news.66wz.com/system/2015/01/19/104335073.shtml
- 原站图片URL：https://img1.gtimg.com/11/1164/116474/11647420_980x1200_281.jpg
- 原页面位置：正文8幅图集第1幅
- 视频时间码：未核实 / 原图册未提供
- 来源依据：温州网转载腾讯娱乐2015-01-19电影3主题曲MV报道；配图来自该电影宣传内容，正文明确列出蝴蝶谷等电影景观。
- 建模参考：圆丘轮廓、洞口造型、花海铺陈、谷地前中后景与夕照配色。
- 画面限制：640×345的宣传图；小型植被与蝴蝶仅作视觉密度参考，没有可还原的逐物件坐标。；正片时间码未核实，不提供推测定位；原始可得尺寸为640×345，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/FM005.jpg

### FM006 — 彩虹瀑布与高处行驶的列车

- 本地图片：[images/03_film_stills/FM006.png](images/03_film_stills/FM006.png)
- 作品：摩尔庄园3：魔幻列车大冒险
- 文件：640 × 345；PNG；330,518 字节
- 来源级别：B｜电影报道/剧照图册，已核对页面归属与画面
- 来源页面：https://news.66wz.com/system/2015/01/19/104335073.shtml
- 原站图片URL：https://img1.gtimg.com/11/1164/116474/11647421_980x1200_281.png
- 原页面位置：正文8幅图集第2幅
- 视频时间码：未核实 / 原图册未提供
- 来源依据：温州网转载腾讯娱乐电影3主题曲MV报道第2幅；正文明确描述电影中的彩虹瀑布。
- 建模参考：瀑布落差、彩虹弧形、两岸植被与巨石、列车和环境的体量关系。
- 画面限制：列车过小且部分细节受彩虹遮挡；图像表现具有动画夸张，不能据此推算真实结构力学。；正片时间码未核实，不提供推测定位；原始可得尺寸为640×345，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/FM006.png

### FM007 — 森林河流鸟瞰与金色阶梯建筑

- 本地图片：[images/03_film_stills/FM007.png](images/03_film_stills/FM007.png)
- 作品：摩尔庄园3：魔幻列车大冒险
- 文件：640 × 345；PNG；381,752 字节
- 来源级别：B｜电影报道/剧照图册，已核对页面归属与画面
- 来源页面：https://news.66wz.com/system/2015/01/19/104335073.shtml
- 原站图片URL：https://img1.gtimg.com/11/1164/116474/11647422_980x1200_281.png
- 原页面位置：正文8幅图集第3幅
- 视频时间码：未核实 / 原图册未提供
- 来源依据：温州网转载腾讯娱乐电影3主题曲MV报道第3幅，来自明确以该动画电影为主题的连续宣传图集。
- 建模参考：河网弯曲走势、密林覆盖、林中建筑的相对高度、区域性场景布局。
- 画面限制：建筑距离远，外轮廓可参考，内部空间与细部不可确定；未见原文给出场景专名。；正片时间码未核实，不提供推测定位；原始可得尺寸为640×345，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/FM007.png

### FM008 — 月光湖面与丘陵远景

- 本地图片：[images/03_film_stills/FM008.jpg](images/03_film_stills/FM008.jpg)
- 作品：摩尔庄园3：魔幻列车大冒险
- 文件：640 × 360；JPEG；41,345 字节
- 来源级别：B｜电影报道/剧照图册，已核对页面归属与画面
- 来源页面：https://news.66wz.com/system/2015/01/19/104335073.shtml
- 原站图片URL：https://img1.gtimg.com/11/1164/116474/11647423_980x1200_281.jpg
- 原页面位置：正文8幅图集第4幅
- 视频时间码：未核实 / 原图册未提供
- 来源依据：温州网转载腾讯娱乐电影3主题曲MV报道第4幅；正文明确描述电影里的幽静湖面。
- 建模参考：湖岸线、半岛与远山叠层、月光反射方向、夜景色彩与水面质感。
- 画面限制：单一远景视角，没有岸线背面或真实尺寸；图中水面细节不宜直接当无缝贴图。；正片时间码未核实，不提供推测定位；原始可得尺寸为640×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/FM008.jpg

### FM009 — 风暴天空下的农田、房屋与树木

- 本地图片：[images/03_film_stills/FM009.jpg](images/03_film_stills/FM009.jpg)
- 作品：摩尔庄园3：魔幻列车大冒险
- 文件：640 × 360；JPEG；41,884 字节
- 来源级别：B｜电影报道/剧照图册，已核对页面归属与画面
- 来源页面：https://news.66wz.com/system/2015/01/19/104335073.shtml
- 原站图片URL：https://img1.gtimg.com/11/1164/116474/11647426_980x1200_281.jpg
- 原页面位置：正文8幅图集第7幅
- 视频时间码：未核实 / 原图册未提供
- 来源依据：温州网转载腾讯娱乐电影3主题曲MV报道第7幅，经视觉检查含电影中的房屋、田野、巨树与旋涡云天。
- 建模参考：农舍体块、树木与田野分布、地平线层次；可与晴天图比较场景在极端天气下的氛围。
- 画面限制：天空是叙事特效，不能代表常态天气；部分环境被暗部和飞散物遮挡；没有单图场景名称。；正片时间码未核实，不提供推测定位；原始可得尺寸为640×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/FM009.jpg

### FM010 — 暖色木质房间、床铺与墙面陈设

- 本地图片：[images/03_film_stills/FM010.jpg](images/03_film_stills/FM010.jpg)
- 作品：摩尔庄园3：魔幻列车大冒险
- 文件：673 × 362；JPEG；84,496 字节
- 来源级别：B｜电影报道/剧照图册，已核对页面归属与画面
- 来源页面：https://bkso.baidu.com/item/摩尔庄园大电影3：魔幻列车大冒险/13006338?fromModule=lemma_inlink
- 原站图片URL：https://bkimg.cdn.bcebos.com/pic/4e4a20a4462309f77beed521760e0cf3d7cad604
- 原页面位置：电影词条“魔幻列车大冒险 海报”混合图册第11幅（该幅实际为场景画面）
- 视频时间码：未核实 / 原图册未提供
- 来源依据：电影3专属词条图册中的连续场景图，经视觉核验为室内镜头，无游戏界面或海报版式。图册混收海报与剧中画面，已逐图筛选。
- 建模参考：床铺和墙面的空间关系、木质墙面色彩、相框与烛台陈设、近景照明。
- 画面限制：人物遮挡画面中心和部分床面；缺少房间全景、另一侧墙体与可测尺寸；图册没有时间码。；正片时间码未核实，不提供推测定位；原始可得尺寸为673×362，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/FM010.jpg

### FM011 — 夜间庆典广场鸟瞰

- 本地图片：[images/03_film_stills/FM011.jpg](images/03_film_stills/FM011.jpg)
- 作品：摩尔庄园：冰世纪
- 文件：600 × 450；JPEG；403,923 字节
- 来源级别：B｜电影报道/剧照图册，已核对页面归属与画面
- 来源页面：https://bkso.baidu.com/item/摩尔庄园：冰世纪/19395848?fromModule=lemma_inlink
- 原站图片URL：https://bkimg.cdn.bcebos.com/pic/9825bc315c6034a86c1ae7c8cb134954082376fa
- 原页面位置：电影词条“影片剧照”图册第3幅（共6幅）
- 视频时间码：未核实 / 原图册未提供
- 来源依据：《摩尔庄园：冰世纪》电影专属词条的“影片剧照”图册第3幅；视觉为连续环境全景，非游戏画面。
- 建模参考：环形广场布局、周围房屋排布、舞台位置、上层桥梁与夜间灯光层次。
- 画面限制：600×450，广场内细部拥挤；原图带影片标识和发布方水印，均原样保留；无法建立统一实测比例。；正片时间码未核实，不提供推测定位；原始可得尺寸为600×450，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/FM011.jpg

### FM012 — 冰封街道与沿街店铺

- 本地图片：[images/03_film_stills/FM012.gif](images/03_film_stills/FM012.gif)
- 作品：摩尔庄园：冰世纪
- 文件：550 × 308；GIF；128,922 字节
- 来源级别：B｜电影报道/剧照图册，已核对页面归属与画面
- 来源页面：https://bkso.baidu.com/item/摩尔庄园：冰世纪/19395848?fromModule=lemma_inlink
- 原站图片URL：https://bkimg.cdn.bcebos.com/pic/bd315c6034a85edfbe74a16a49540923dc5475fa
- 原页面位置：电影词条“影片剧照”图册第4幅（共6幅）
- 视频时间码：未核实 / 原图册未提供
- 来源依据：《摩尔庄园：冰世纪》电影专属词条的“影片剧照”图册第4幅；环境透视、角色和影片图册归属均已核验。
- 建模参考：街道宽高比、木石墙面、店铺招牌、屋檐冰柱、门窗尺度与消失点。
- 画面限制：原始文件为单帧GIF，550×308；保持原格式和原像素。只有一个街道方向，没有建筑背立面或侧立面。；正片时间码未核实，不提供推测定位；原始可得尺寸为550×308，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/FM012.gif

### FM013 — 双圆塔建筑、前庭与纪念雕像

- 本地图片：[images/03_film_stills/FM013.jpg](images/03_film_stills/FM013.jpg)
- 作品：摩尔庄园：冰世纪
- 文件：600 × 324；JPEG；243,361 字节
- 来源级别：B｜电影报道/剧照图册，已核对页面归属与画面
- 来源页面：https://bkso.baidu.com/item/摩尔庄园：冰世纪/19395848?fromModule=lemma_inlink
- 原站图片URL：https://bkimg.cdn.bcebos.com/pic/5d6034a85edf8db1ffd6232d0923dd54574e74fa
- 原页面位置：电影词条“影片剧照”图册第5幅（共6幅）
- 视频时间码：未核实 / 原图册未提供
- 来源依据：《摩尔庄园：冰世纪》电影专属词条的“影片剧照”图册第5幅；配图含影片标识，环境明确属于电影。
- 建模参考：双圆塔、红瓦屋顶、立面窗洞节奏、前庭铺地、雕像基座与植被位置。
- 画面限制：部分底部空间被角色和前景构件遮挡；原图含水印；视角不足以确定建筑进深。；正片时间码未核实，不提供推测定位；原始可得尺寸为600×324，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/FM013.jpg

### FM014 — 夕照中的城镇屋顶与塔楼

- 本地图片：[images/03_film_stills/FM014.jpg](images/03_film_stills/FM014.jpg)
- 作品：摩尔庄园：冰世纪
- 文件：500 × 302；JPEG；24,975 字节
- 来源级别：B｜电影报道/剧照图册，已核对页面归属与画面
- 来源页面：https://bkso.baidu.com/item/摩尔庄园：冰世纪/19395848?fromModule=lemma_inlink
- 原站图片URL：https://bkimg.cdn.bcebos.com/pic/6a600c338744ebf8fb993b76d9f9d72a6159a78b
- 原页面位置：电影词条“影片剧照”图册第6幅（共6幅）
- 视频时间码：未核实 / 原图册未提供
- 来源依据：《摩尔庄园：冰世纪》电影专属词条的“影片剧照”图册第6幅，显示城镇建筑连续环境。
- 建模参考：尖顶和曲面屋顶造型、塔楼层次、街区建筑高差、夕照色调。
- 画面限制：500×302，原图含黑边和淘米水印；不裁切、不去水印。画面缺少地面，不能据此还原完整街道布局。；正片时间码未核实，不提供推测定位；原始可得尺寸为500×302，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/FM014.jpg

### FM015 — 海岸断崖与落日海面

- 本地图片：[images/03_film_stills/FM015.jpg](images/03_film_stills/FM015.jpg)
- 作品：摩尔庄园Ⅱ：海妖宝藏
- 文件：1000 × 425；JPEG；53,972 字节
- 来源级别：B｜电影报道/剧照图册，已核对页面归属与画面
- 来源页面：https://bkso.baidu.com/item/摩尔庄园Ⅱ：海妖宝藏/19395088?fromModule=lemma_inlink
- 原站图片URL：https://bkimg.cdn.bcebos.com/pic/11385343fbf2b211d86fa22bcd8065380cd78e15
- 原页面位置：电影词条“剧照”图册第2幅（共12幅）
- 视频时间码：未核实 / 原图册未提供
- 来源依据：《摩尔庄园Ⅱ：海妖宝藏》电影专属词条的“剧照”图册第2幅；原图左下保留对应电影标识。
- 建模参考：海岸悬崖剖面、孤立岩峰、海平线与近远景尺度、落日云层。
- 画面限制：宽画幅1000×425；断崖底部被画面裁切；小角色提供相对尺度但不构成真实测量。；正片时间码未核实，不提供推测定位
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/FM015.jpg

### FM016 — 碧海、尖峰岩岛与远景地貌

- 本地图片：[images/03_film_stills/FM016.jpg](images/03_film_stills/FM016.jpg)
- 作品：摩尔庄园Ⅱ：海妖宝藏
- 文件：1000 × 425；JPEG；72,776 字节
- 来源级别：B｜电影报道/剧照图册，已核对页面归属与画面
- 来源页面：https://bkso.baidu.com/item/摩尔庄园Ⅱ：海妖宝藏/19395088?fromModule=lemma_inlink
- 原站图片URL：https://bkimg.cdn.bcebos.com/pic/242dd42a2834349b387349e0ceea15ce36d3be59
- 原页面位置：电影词条“剧照”图册第5幅（共12幅）
- 视频时间码：未核实 / 原图册未提供
- 来源依据：《摩尔庄园Ⅱ：海妖宝藏》电影专属词条的“剧照”图册第5幅；左下电影标识与词条作品一致。
- 建模参考：尖峰岩岛形状、海面明暗分区、雾化远景和地貌比例；可作海洋场景补充。
- 画面限制：前景飞行生物和角色遮挡较多，仅将未遮挡的岩岛、水面用于环境参考；不能推断岛屿背面。；正片时间码未核实，不提供推测定位
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/FM016.jpg

### TV001 — 树屋与院落远景

- 本地图片：[images/02_verified_tv_frames/TV001.png](images/02_verified_tv_frames/TV001.png)
- 作品：摩尔庄园（电视动画）；菩提大伯的一天
- 文件：480 × 360；PNG；234,934 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：00:06.00
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：树冠、树干、门前台阶、曲线路径与院落的空间关系
- 画面限制：正片建立镜头；树体细节较小，右侧另有巨大树干进入画面。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV001.png

### TV002 — 树屋门口正面

- 本地图片：[images/02_verified_tv_frames/TV002.png](images/02_verified_tv_frames/TV002.png)
- 作品：摩尔庄园（电视动画）；菩提大伯的一天
- 文件：480 × 360；PNG；266,669 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：00:08.00
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：木门轮廓、门上饰物、台阶、围栏和植被
- 画面限制：角色遮挡门右侧一小部分；应与同集TV001配对使用。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV002.png

### TV003 — 树屋前院俯视

- 本地图片：[images/02_verified_tv_frames/TV003.png](images/02_verified_tv_frames/TV003.png)
- 作品：摩尔庄园（电视动画）；菩提大伯的一天
- 文件：480 × 360；PNG；172,841 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：00:41.00
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：围栏弧线、院落边界、踏步和地面尺度关系
- 画面限制：高角度镜头；树冠不在此图中。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV003.png

### TV004 — 片尾天空树完整轮廓

- 本地图片：[images/02_verified_tv_frames/TV004.png](images/02_verified_tv_frames/TV004.png)
- 作品：摩尔庄园（电视动画）；菩提大伯的一天
- 文件：480 × 360；PNG；264,361 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 片内位置：片尾
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：10:06.50
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：蓝色树冠、主干、枝桠与整体剪影
- 画面限制：片尾的装饰性画风，底部有演职员字幕；与正片造型分开建参考组。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV004.png

### TV005 — 树屋巨型树干与入口远景

- 本地图片：[images/02_verified_tv_frames/TV005.png](images/02_verified_tv_frames/TV005.png)
- 作品：摩尔庄园（电视动画）；谁动了神奇笔
- 文件：480 × 360；PNG；193,070 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：01:13.00
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：树干表面大块树皮、顶部草沿、入口与围栏
- 画面限制：此集外观与菩提大伯的一天不同，不应自动拼成同一建模正侧视图。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV005.png

### TV006 — 树屋木门及半圆窗近景

- 本地图片：[images/02_verified_tv_frames/TV006.png](images/02_verified_tv_frames/TV006.png)
- 作品：摩尔庄园（电视动画）；谁动了神奇笔
- 文件：480 × 360；PNG；169,080 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：01:18.00
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：弧形门框、木板门、窗格与边缘构造
- 画面限制：近景有透视倾斜；不提供真实尺寸。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV006.png

### TV007 — 树屋客厅沙发与置物架正面

- 本地图片：[images/02_verified_tv_frames/TV007.png](images/02_verified_tv_frames/TV007.png)
- 作品：摩尔庄园（电视动画）；谁动了神奇笔
- 文件：480 × 360；PNG；160,476 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：01:24.00
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：沙发体块、书架、边桌、墙板、地板接缝
- 画面限制：正片空景信息较完整；底部和顶部黑边保留。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV007.png

### TV008 — 树屋客厅俯视全景

- 本地图片：[images/02_verified_tv_frames/TV008.png](images/02_verified_tv_frames/TV008.png)
- 作品：摩尔庄园（电视动画）；谁动了神奇笔
- 文件：480 × 360；PNG；205,214 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：01:34.00
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：沙发、中央桌、椅子、入口和地面的相对布局
- 画面限制：人物出现在画面中央；该图可与TV007交叉观察家具位置。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV008.png

### TV009 — 树屋客厅书桌与墙面正面

- 本地图片：[images/02_verified_tv_frames/TV009.png](images/02_verified_tv_frames/TV009.png)
- 作品：摩尔庄园（电视动画）；谁动了神奇笔
- 文件：480 × 360；PNG；180,048 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：01:39.00
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：木桌、墙上相框、吊饰、黑板/墙面区域
- 画面限制：部分道具进入前景，保留原画面。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV009.png

### TV010 — 树屋室内广角与黑板墙

- 本地图片：[images/02_verified_tv_frames/TV010.png](images/02_verified_tv_frames/TV010.png)
- 作品：摩尔庄园（电视动画）；菩提大伯的一天
- 文件：480 × 360；PNG；291,619 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：00:49.00
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：天花木构、吊饰、桌椅、黑板和沙发的空间关系
- 画面限制：带字幕和节目角标；不与不同制作画风的电影室内硬拼。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV010.png

### TV011 — 树屋置物柜与沙发侧向关系

- 本地图片：[images/02_verified_tv_frames/TV011.png](images/02_verified_tv_frames/TV011.png)
- 作品：摩尔庄园（电视动画）；菩提大伯的一天
- 文件：480 × 360；PNG；204,756 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：02:55.00
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：柜体纵深、沙发侧面、地面砖缝与墙面转角
- 画面限制：角色占前景右侧；中央与左侧场景可读。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV011.png

### TV012 — 室内炉灶与茶壶局部

- 本地图片：[images/02_verified_tv_frames/TV012.png](images/02_verified_tv_frames/TV012.png)
- 作品：摩尔庄园（电视动画）；菩提大伯的一天
- 文件：480 × 360；PNG；191,684 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：01:35.00
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：茶壶、炉火、台面局部造型
- 画面限制：仅为道具与炉灶局部，不构成完整厨房平面参考。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV012.png

### TV013 — 街道建筑拱门与窗户

- 本地图片：[images/02_verified_tv_frames/TV013.png](images/02_verified_tv_frames/TV013.png)
- 作品：摩尔庄园（电视动画）；谁动了神奇笔
- 文件：480 × 360；PNG；187,914 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：02:55.00
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：门扇、拱门厚度、窗格及石墙立面
- 画面限制：角色遮挡画面右侧；主要参考左侧入口。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV013.png

### TV014 — 街角钟楼建筑与店铺

- 本地图片：[images/02_verified_tv_frames/TV014.png](images/02_verified_tv_frames/TV014.png)
- 作品：摩尔庄园（电视动画）；谁动了神奇笔
- 文件：480 × 360；PNG；223,897 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：04:05.00
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：屋顶体块、钟面立面、街道转角和路缘
- 画面限制：角色尺寸小，建筑信息为主体。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV014.png

### TV015 — 街道商铺连续屋顶透视

- 本地图片：[images/02_verified_tv_frames/TV015.png](images/02_verified_tv_frames/TV015.png)
- 作品：摩尔庄园（电视动画）；谁动了神奇笔
- 文件：480 × 360；PNG；205,071 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：04:25.00
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：连续店铺、斜屋顶、檐口、立面色彩
- 画面限制：人物在前景左侧，适合观察背景屋顶串联，不作为无障碍正视图。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV015.png

### TV016 — 阳光牧场石砌入口

- 本地图片：[images/02_verified_tv_frames/TV016.png](images/02_verified_tv_frames/TV016.png)
- 作品：摩尔庄园（电视动画）；谁动了神奇笔
- 文件：480 × 360；PNG；190,196 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：05:35.02
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：拱门厚度、砖石分块、弧形道路与两侧绿化
- 画面限制：画面有原播出台标和上下黑边。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV016.png

### TV017 — 林间弯曲小路俯视

- 本地图片：[images/02_verified_tv_frames/TV017.png](images/02_verified_tv_frames/TV017.png)
- 作品：摩尔庄园（电视动画）；谁动了神奇笔
- 文件：480 × 360；PNG；150,249 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：10:15.35
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：路径走向、灌木层级、路边小石与草地
- 画面限制：角色在小路上；树冠背面形态无法由此图确定。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV017.png

### TV018 — 庄园主街纵深全景

- 本地图片：[images/02_verified_tv_frames/TV018.png](images/02_verified_tv_frames/TV018.png)
- 作品：摩尔庄园（电视动画）；菩提大伯的一天
- 文件：480 × 360；PNG；299,043 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：04:15.00
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：两侧建筑排列、路面透视、檐口与屋顶高度
- 画面限制：人物位于街道中部；保留字幕。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV018.png

### TV019 — 庄园弯曲街道与高屋顶

- 本地图片：[images/02_verified_tv_frames/TV019.png](images/02_verified_tv_frames/TV019.png)
- 作品：摩尔庄园（电视动画）；菩提大伯的一天
- 文件：480 × 360；PNG；320,600 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：09:35.26
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：建筑高低、转角围合、屋顶层次与道路纵深
- 画面限制：前景人物局部遮挡；不提供官方尺度。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV019.png

### TV020 — 庄园大道与尖顶塔楼远景

- 本地图片：[images/02_verified_tv_frames/TV020.png](images/02_verified_tv_frames/TV020.png)
- 作品：摩尔庄园（电视动画）；菩提大伯的一天
- 文件：480 × 360；PNG；249,430 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：10:03.50
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：大道轴线、两侧房屋、尖顶塔楼、远处山形
- 画面限制：右下角节目角标保留，天空和山体完整可见。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV020.png

### TV021 — 石塔顶部俯视

- 本地图片：[images/02_verified_tv_frames/TV021.png](images/02_verified_tv_frames/TV021.png)
- 作品：摩尔庄园（电视动画）；菩提大伯的一天
- 文件：480 × 360；PNG；181,874 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：05:05.26
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：圆塔截面、垛口节奏、墙体厚度和窗洞
- 画面限制：顶视透视，画面不是正交建筑图。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV021.png

### TV022 — 石塔内部走廊

- 本地图片：[images/02_verified_tv_frames/TV022.png](images/02_verified_tv_frames/TV022.png)
- 作品：摩尔庄园（电视动画）；菩提大伯的一天
- 文件：480 × 360；PNG；164,271 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/03/29/VIDE838VEpXgB4m3lqUC1lWw130329.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：05:14.26
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：墙面石块、顶棚砖缝、地面与走廊纵深
- 画面限制：人物位于末端，仍可辨认主要墙面/顶棚结构。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV022.png

### TV023 — 夜间城堡正面全景

- 本地图片：[images/02_verified_tv_frames/TV023.png](images/02_verified_tv_frames/TV023.png)
- 作品：摩尔庄园（电视动画）；公主的宴会
- 文件：480 × 360；PNG；233,482 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/04/02/VIDEWEyORR3AxwtT9G0z0hnk130402.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/04/02/VIDEWEyORR3AxwtT9G0z0hnk130402.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：00:06.00
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：多塔屋顶、中央入口、台阶、前场与灯光
- 画面限制：庆典装饰覆盖部分立面；夜景色彩不代表白天材质。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV023.png

### TV024 — 城堡前庆典台阶纵深

- 本地图片：[images/02_verified_tv_frames/TV024.png](images/02_verified_tv_frames/TV024.png)
- 作品：摩尔庄园（电视动画）；公主的宴会
- 文件：480 × 360；PNG；266,230 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/04/02/VIDEWEyORR3AxwtT9G0z0hnk130402.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/04/02/VIDEWEyORR3AxwtT9G0z0hnk130402.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：03:05.00
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：台阶、栏杆、圆形场地入口与观众边界
- 画面限制：夜间庆典布置；不能当作日常无装饰城堡平面。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV024.png

### TV025 — 城堡前圆形广场俯视

- 本地图片：[images/02_verified_tv_frames/TV025.png](images/02_verified_tv_frames/TV025.png)
- 作品：摩尔庄园（电视动画）；公主的宴会
- 文件：480 × 360；PNG；304,170 字节
- 来源级别：A｜央视动画播出取帧，可回到来源页与时间码
- 来源页面：https://tv.cctv.com/2013/04/02/VIDEWEyORR3AxwtT9G0z0hnk130402.shtml
- 视频页面/视频URL：https://tv.cctv.com/2013/04/02/VIDEWEyORR3AxwtT9G0z0hnk130402.shtml
- 片内位置：正片
- 片源像素宽高比（SAR）：12:11；本包保留原始像素，测量比例时请结合原播放器显示核对。
- 视频时间码：03:25.00
- 来源依据：从央视网该集公开、未加密的播出视频逐帧提取；标题卡与来源页集名相符，画面保留CCTV/CNTV台标及节目画面。
- 建模参考：圆形广场边界、台阶连接、周围地面铺装
- 画面限制：人物密集但广场整体轮廓可见；保留字幕和台标。 央视现存文件为480×360标清源；没有AI放大、去水印、重绘或裁剪。；原始可得尺寸为480×360，仅作构图/形体参考，未放大
- 本站图片直链：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/assets/animation_only/TV025.png

## 统一下载与版本

公开主页：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/
完整ZIP：https://lele-sky-tree-report-20261120.ezekie7poop.chatgpt.site/downloads/mole_film_animation_scenes.zip

本包取代上一版含游戏参考图的混合素材包。旧版 G01–G15 和环境信息不足的角色近景已从此包中排除。
