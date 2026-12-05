# 天空树 · V3 空间修补交付

**本地查看构建模型：双击 [SkyTree_Local_Viewer.html](SkyTree_Local_Viewer.html)。单文件已内嵌本次实际导出的 GLB；完整编辑与天空、天气、四季、点灯、原生动画使用 [SkyTree_Master.blend](SkyTree_Master.blend)。**

本次版本：**V3**。制作报告记录的 Blender 版本：**4.3.2**；工程保存的渲染器：**BLENDER_EEVEE_NEXT**；原生动画时间基：**60.0 fps**。这些数值来自 `native_scene_v3.json`，不代表浏览器或任意电脑的实时帧率，也不等于已经生成相同分辨率／帧率的视频。

本轮围绕结构连接、入口通道、室内布局及地面关系进行修补。当前成品、修补记录与新画面以本目录的 V3 报告为准；恢复的旧报告和旧媒体明确放在 `history/`，不计作本次展示。

## 1. 打开成品

| 文件 | 用途 |
| --- | --- |
| `SkyTree_Master.blend` | 可编辑原生主工程；完整模型与已保存环境、灯光、季节、相机、动画以此为准 |
| `exports/SkyTree_Base.glb` | 本次真实导出的基础状态模型；保留三维几何与可兼容材质 |
| `SkyTree_Local_Viewer.html` | 内嵌实际 GLB 的单文件查看器，双击即可离线打开 |
| `viewer/index.html` | 同一套优化 WebGL 查看器的轻量版本；本地打开时点击“打开 GLB” |
| `viewer/viewer_template.html` | 可编辑的离线查看器源模板；通过脚本嵌入当前 GLB |
| `previews_v3/` | 本次模型产生的新画面；实际完成清单见下表和 `delivery_inventory.json` |
| `spatial_repairs_v3.json` | 结构、室内、地面修补、改变对象及保留限制 |
| `native_scene_v3.json`、`export_stats_v3.json` | 本次原生场景和实际导出生产记录 |
| `reference_manifest.json`、`references/` | 影视参考原编号、作品、来源、时间码、分辨率和证据等级 |
| `scripts/` | 构建历史、V3 修补以及当前查看器、文档和打包脚本 |
| `file_manifest.json`、`SHA256SUMS.txt` | 包内实际文件、字节数与 SHA-256 |

在 Blender 使用 **File > Open** 打开 `.blend`；按需用 **Append** 取用集合。GLB 使用 **File > Import > glTF 2.0** 导入。将视口切换到 **Rendered** 查看原生天空与灯光；Material Preview 要使用 Scene World / Scene Lights 才显示工程环境。

查看器提供拖动环绕、滚轮缩放、Shift／右键拖动平移、主树全景／入口／庭院视角和自动环绕。顶部 1×／1.5×／2× 控制画布像素倍率，右下角显示实际测量 FPS 与每帧绘制调用数。它保留恢复的 V2 实例化与材质批次优化；GLB 全部来自本次导出，未用替代几何。浏览器需支持 WebGL 2。

GLB 与浏览器采用可兼容材质及简化展示光照，不保存 Blender 世界天空、程序化节点、体积、季节控制或全部动画。查看器不提供角色碰撞。完整功能以 `.blend` 为准。

本次内嵌 GLB：**23,409,708 字节**，SHA-256：`a7ab95fa076dde277f6c2acda2ffd40e0424dec0712e18a9f8f8b18f24c2aec1`。

## 2. V3 实际修补范围

- 树干、根部和主要枝干的 23 个原构件形成连续木体；为主要室内切出半径 3.62 m 的空腔，整理根尖与院路关系。
- 入口采用有支撑的四级台阶、相连平台和有厚度的拱门内衬；门向外打开，记录净宽 2.82 m，室内中央通道净宽 1.2 m。
- 4 个上部树屋向外重新布置，以锚固斜撑、承托木块和后侧连接支承；其内部为小型空心观景壳体，不代表完整上层户型。
- 四个地面圆窗按周圈实际树干表面定位整套外框，补上连接室内与外框的连续厚窗洞衬套；玻璃端面法线改为平面，保留原有材质和配色。
- 树冠在原有宽冠引导范围内重建为 3,864 组有厚度的片叶，使用 28 组相连细枝支撑；替换不透明内冠泡状壳体和不连枝的末端叶团，保留原生风与季节控制。
- 室内 212 个家具／附属对象按实际支撑面重新安放：沙发增设落地脚，书落在层板上，桌凳接地，纸张、茶壶、杯碟按桌面及承托面排列。
- 3 条主要道路修正表面朝向与地形接触；围栏调整为连贯布置，花盆、长椅和园艺车按地面落位，农舍增加坡地基础。
- 入口平台与道路交汇处重建为贴合原地形的连续表面，清除重复顶面及交汇内部壁产生的接缝；保留道路轮廓与原有材质，来源对象映射随道路修补报告记录。
- 道路表面的退化三角片与残留分裂法线一并整理，厚度沿世界 Z 方向直接构造，清除法线驱动厚度产生的碎片。
- 1,155 组草丛接地，并调整 23 组灌木与 53 组草的位置，腾出道路、入口和物件周边空间。

`spatial_repairs_v3.json` 分别保存 structural、foliage、interior、ground、windows 与 camera_route 的具体记录。修补是对可探索三维空间的工程重建；不可见背面、内部连接和尺寸不能据低清影视单目图宣称为官方设计。本次材质／配色是否改动，以报告 `materials_changed` 为准（记录：**False**）。

### 报告记录的限制

- 上部树屋是有结构支撑的空心观景壳体；没有把它们描述成官方室内平面或新增一套连续的上层行走系统。
- Walk／Fly 仍是视口导航，没有宣称实现游戏角色碰撞控制器。
- 保留正常叶片相互遮叠、根部入土、木构接合和必要支撑接触；本次针对性修补不意味着所有表面对之间都不存在相交。
- 依据剧情线索重建，具体灯光细节待原片核验。

## 3. 影视依据与特殊点灯

主版本为《摩尔庄园3：魔幻列车大冒险》。FM001 支持蓝青宽冠、粗干、树屋群、开阔草丘与环形道路的整体语言；其 550×327 的电影报道图片并非官方设计图，原图注没有独立写树名，正片时间码仍保留缺证。FM002 用于同电影叶片和粗枝语言，其与 FM001 的具体空间对应没有强行确认。

入口、家具与室内的 A18、A19—A21 等电视动画图像作为兼容构件语言；移入电影主形态后的门洞连接、室内布局和尺寸属于**空间推定**。A15 的另一入口、不同电视集数的课堂与院落保留来源区分。瀑布、列车、城堡、海岸与海岛不因同属作品就被摆到树旁。

`reference_manifest.json` 保留三类证据：**画面直接可见**、**空间推定**、**设计扩展**。四季、天气组合和展示动画属于扩展；自制几何与程序化材质是本项目制作。原包 52 张电影／电视资料及其原始 `sources.json` 保留在 `references/`；游戏素材不作依据。

特殊点灯继续标注：**“依据剧情线索重建，具体灯光细节待原片核验。”** 现有二手剧情线索不能证明灯具数量、颜色、点亮顺序、实体开花或枝叶形变。工程中灯具发光、同步照明与合成器辉光分别控制；本次几何修补没有新增“逐帧还原”声明。

## 4. 第一人称与原生动画

主相机为 `FP_Start`；入口、树下、室内与整体环境有独立观景机位。工程采用米制、Z 轴向上；约 1.6 m 眼高、约 65° 水平视角为工程初值，不能当作原作官方尺寸。`FP_Rig.eye_height_offset` 调整整体眼高；相机 Lens 调整视角。

**本次漫游：5001—7400 帧，60 fps，40.0 秒。** 路线沿清出的院落环路前往入口，经台阶、平台进入主要室内，再返回院落；原生报告记录的水平路径长为 69.5241 m、移动期间平均速度为 1.81131 m/s。路线动画保存在工程中；它不代表本次另有一段已渲染的同规格视频。

| 动画 | 本次原生场景记录 |
| --- | --- |
| `first_person_walk` | 5001—7400；40 秒 |
| `day_night` | 2501—3101 |
| `seasons` | 3251—3851 |
| `special_lights` | 4001—4601 |
| `rain_to_after` | 7501—8101 |

完整动画时间基为报告所列 **60.0 fps**；播放范围以本次 `timeline_manifest.json` 为准。已保存 `ENV_PRESET__<名称>` 动作可在 `ENV_Control` 的 Action Editor 中选用；选择 `ENV_Timeline_All_States` 返回环境变化时间线。相机动画与环境动作分开保存。动作精确端点见原生报告，不沿用历史 V1 帧号。

在 3D 视口使用 **View > Navigation > Walk Navigation / Fly Navigation**，或 F3 搜索命令；WASD 移动，鼠标转向，滚轮调速。重力和视点高度在 **Edit > Preferences > Navigation > Walk & Fly** 相关设置中调整。Walk／Fly 是视口导航，工程未实现通用游戏角色控制器；任意自由路线不能据此承诺墙体防穿透。

## 5. 十个预设与控制

| 预设 | 本次原生帧 | 依据 |
| --- | ---: | --- |
| `Film_Base` | 1 | 电影主参考启发的基准；绝对尺度、背面及空间连接为工程推定 |
| `Spring_Morning` | 101 | 设计扩展 |
| `Summer_Day` | 201 | 设计扩展，保留电影主参考蓝绿色冠层身份 |
| `Autumn_Sunset` | 301 | 设计扩展；仅部分暖色变化，不替换为红枫 |
| `Winter_Snow` | 401 | 设计扩展；保留常绿主冠，独立上向积雪层 |
| `Clear_Night` | 501 | 设计扩展 |
| `Cloudy_Day` | 601 | 设计扩展；云量可继续调至1成为阴天 |
| `Mist_Morning` | 701 | 设计扩展 |
| `Rain_After` | 801 | 设计扩展；小雨与雨后湿润可独立控制 |
| `Film_LightsOn` | 901 | 依据剧情线索重建，具体灯光细节待原片核验。 黄昏是本项目展示选择，未认定为原片时段。 |

若帧位置显示“未记录”，请从动作名切换并参考原生报告；脚本不会把旧 24 fps 帧号写成当前位置。选择 `ENV_Control`，在 Object Properties > Custom Properties 编辑参数；已有动画时应插入关键帧，或先解除当前环境动作关联再手调。默认场景与已保存原生预设不依赖重新运行构建脚本。

| 参数 | 范围 | 原基准默认值 | 作用 |
| --- | --- | --- | --- |
| `time_of_day` | 0.0—24.0 | 13.4 | 小时；太阳/月亮、世界天空、主光、环境光、星光 |
| `season_phase` | 0.0—1.0 | 0.25 | 四季循环：0/1春；0.25夏；0.5秋；0.75冬，区间线性混合 |
| `cloud_amount` | 0.0—1.0 | 0.2 | 云体、全天空阴云混合与直射光衰减 |
| `fog_density` | 0.0—0.035 | 0.0007 | 体积散射密度，单位约为米的倒数 |
| `rain_amount` | 0.0—1.0 | 0.0 | 室外降雨可见度；主树屋和三个农舍采用固定屋顶排除区。 |
| `snowfall_amount` | 0.0—1.0 | 0.0 | 室外雪花可见度；独立于积雪厚度，采用四处固定屋顶排除区。 |
| `snow_cover` | 0.0—1.0 | 0.0 | 独立 Snow_* 上向雪层厚度与可见性 |
| `wind_strength` | 0.0—2.0 | 0.24 | 叶簇/草轻摆，云移动及雨雪倾斜 |
| `wind_direction` | 0.0—360.0 | 35.0 | 度，世界XY平面内风的移动方向 |
| `special_light_mix` | 0.0—1.0 | 0.0 | 电影点灯重建开关/渐变，分组错开亮起 |
| `special_light_strength` | 0.0—5.0 | 1.0 | 灯具自发光与同步实际灯光的共同强度 |
| `preview_quality` | 0.0—1.0 | 1.0 | 0预览/1完整；增加云体、雨雪细节层；渲染采样另由渲染配置控制 |
| `wetness` | 0.0—1.0 | 0.0 | 雨后地表湿润度，可独立于降雨量保留 |

四季相位 0／1 春、0.25 夏、0.5 秋、0.75 冬，共用主树干、树屋、道路和地形。降雪量与积雪量独立；雨后湿润与降雨独立。雪层和屋顶降水排除是为当前场景制作的展示方案，不是对任意新增建筑自动生效的通用模拟。控制实际值以 `native_scene_v3.json` 与工程为准，原定义保留在 `scripts/environment_controls.json`。

## 6. 本次实际渲染与范围

| 实际文件 | 相机 | 像素尺寸 | 时间信息 | 引擎 |
| --- | --- | --- | --- | --- |
| [04_Entry_Connection.png](previews_v3/04_Entry_Connection.png) | V3_Entry_Connection | 1280 × 720 | 静帧 | BLENDER_WORKBENCH |
| [05_Interior_Clear_Path.png](previews_v3/05_Interior_Clear_Path.png) | V3_Interior_Clear_Path | 1280 × 720 | 静帧 | BLENDER_WORKBENCH |
| [01_Structure_Front.png](previews_v3/01_Structure_Front.png) | V3_Structure_Front | 1280 × 720 | 静帧 | BLENDER_WORKBENCH |
| [02_Structure_Rear.png](previews_v3/02_Structure_Rear.png) | V3_Structure_Rear | 1280 × 720 | 静帧 | BLENDER_WORKBENCH |
| [03_Bay_Connections.png](previews_v3/03_Bay_Connections.png) | V3_Bay_Connections | 1280 × 720 | 静帧 | BLENDER_WORKBENCH |
| [06_Courtyard_Circulation.png](previews_v3/06_Courtyard_Circulation.png) | V3_Courtyard_Circulation | 1280 × 720 | 静帧 | BLENDER_WORKBENCH |
| [07_Crown_Underside.png](previews_v3/07_Crown_Underside.png) | V3_Crown_Underside | 1280 × 720 | 静帧 | BLENDER_WORKBENCH |

此表只接纳 V3 生产报告明确记录为 `actual_blender_render=true`、且在 `previews_v3/` 有实际文件的完成项。尺寸、相机、引擎、动画帧数与时长按报告记录，不把 8K 设置或 60 fps 时间基当作对应媒体已交付。V1／V2 图片与视频若保留，只作为有标签的历史资料。

本次 `neutral_geometry_preview=true` 的图片使用临时中性表面与 Workbench 工作室照明，展示修补后的体积、连接和净空；它们没有替换 Master 的原有材质，也不表示完整天空、灯光、雾与季节效果。

| 本次原生工程／导出统计 | 实际记录 |
| --- | ---: |
| 原生工程对象总数 | 8189 |
| 原生网格对象数 | 7093 |
| 原生按实例计的网格多边形数 | 2371850 |
| GLB 导出对象数 | 7641 |
| GLB 共用网格／兼容材质数 | 2392 ／ 65 |
| GLB 实际字节数 | 23409708 |

工程和导出统计见 `native_scene_v3.json`、`export_stats_v3.json`。媒体的实际渲染耗时保留在生产 JSON；没有重新做硬件盘点，也没有给任意电脑许诺实时帧率。当前新预览数量：**7**。

## 7. 复现交付与文件完整性

本次修补以恢复的 V2 原生工程为输入，具体修改脚本在 `scripts/v3/`，完整修补报告记录其结果。继承的早期构建脚本保留其历史用途，不能直接把一次 V1 重建称为已经重现全部 V3 修补。

打开已保存的 .blend、导入 .glb 或使用离线查看器，不需要安装本项目的构建依赖。

道路交汇修补使用系统 Python 的 Shapely 进行构建期平面分区；已保存网格是原生几何，运行时没有 Shapely 依赖。实际构建报告记录：`{"system_python": "3.12.14", "shapely": "2.1.2", "geos": "3.13.1"}`。

仅需重跑这一步几何构建时，脚本头列出的依赖安装命令为：

```bash
python3 -m pip install shapely==2.1.2 numpy==2.5.5
```

从包目录复现最终道路修补及导出的命令：

```bash
blender -b SkyTree_Master.blend -t 6 -P scripts/v3/apply_final_road_patch.py
```

该命令会修改并保存工程；正常打开成品无需执行。安装下载缓存不收入 ZIP。


导出完成后，可单独重嵌查看器：

```bash
python scripts/create_local_viewer.py
```

在 V3 修补、场景、导出和新预览报告完成后，先生成当前说明与内嵌查看器：

```bash
python scripts/prepare_v3_delivery.py --no-zip
```

由主流程把说明写入 Master 并保存后，再封装完整 ZIP；此步骤只刷新二进制文件哈希和包内清单，不重写上述说明：

```bash
python scripts/prepare_v3_delivery.py --zip-only
```

打包脚本读取实际生产报告，不调用 Blender，不改变 Master，不生成替代效果图，不上传。Master 只嵌入说明、参考和生产报告；包含 Master 自身哈希的交付库存、文件清单与 SHA256SUMS 保留为外部文件，避免循环依赖。需要追加已完成媒体时在 `--no-zip` 阶段使用 `--media-report previews_v3/报告.json`；它们必须明确来自当前 V3。

完整 ZIP 命名为 `SkyTree_Blender_Complete.zip`。两份包内清单不对自身或彼此递归哈希；ZIP 自身大小和 SHA-256 写入压缩包外的 `release_metadata.json` 与同名 `.sha256`。保留全部核心模型、参考和必要依赖；渲染临时帧序列与 Python 缓存不作为依赖交付。公开站点上传由独立发布步骤完成，本生成器不会宣称文件已发布。
