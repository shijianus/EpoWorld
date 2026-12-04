# V3 交付准备入口

此文件说明已准备的源码与正式生成顺序。编写它时，V3 修补正在进行；**尚未运行 `prepare_v3_delivery.py`，尚未把旧导出重新嵌入单文件，也没有发布或上传。**

## 1. 已恢复的优化查看器

`viewer/viewer_template.html` 从恢复的 V2 `SkyTree_Local_Viewer.html` 提取，仅将旧模型的 base64 和大小／SHA-256 改为构建占位符。实例化、按材质合批、FPS、每帧 draw calls、1×／1.5×／2× 分辨率、主树／入口／庭院视点、本地文件选择及图形上下文恢复代码全部保留。

`viewer/index.html` 来自同一份优化源码；通过 HTTP 使用时默认加载 `../exports/SkyTree_Base.glb`，本地 `file://` 使用时保留“打开 GLB”按钮。它不依赖外部 JS 或 CDN。源码恢复来源见 `viewer/recovery_manifest.json`；其中旧内嵌模型是 V2 来源记录，不能作为 V3 模型哈希。

新 GLB 导出后，运行：

```bash
python scripts/create_local_viewer.py
```

该脚本读取 **当前实际** `exports/SkyTree_Base.glb`，输出 `SkyTree_Local_Viewer.html` 与 `viewer/embedded_model.json`。它不打开 Master，不运行 Blender，不生成替代模型。完整离线 HTML 双击即读取内嵌模型，无须 file:// fetch。手动选择另一个 GLB 的按钮仍可用。

如果以后有更好的完整离线查看器，可再次用 `scripts/recover_optimized_viewer_source.py --source 路径` 恢复源码；不要用旧 V1 `viewer/index.html` 覆盖模板。

## 2. 当前生产输入

默认从包根目录读取以下文件：

| 文件 | 来源与字段 |
| --- | --- |
| `spatial_repairs_v3.json` | Root 汇总，含 `version`、`structural`、`interior`、`ground`、`changes`、`limitations`、`materials_changed` |
| `native_scene_v3.json` | 从实际修补后 Master 记录 `blender_version`、`render_engine`、`fps`、`preset_frames`、`timeline`；可包含实际 controls、presets 和 actions |
| `export_stats_v3.json` | 本次 GLB 导出报告；原生几何、材质及导出方法的数据以此为准 |
| `geometry_preview_production_v3.json` | 本次实际图像报告；顶层 `source_blend`、`engine`，`items` 中每项含 `file`、`camera`、`width`、`height`、`seconds`、`actual_blender_render: true` |

推荐原生时间线结构：

```json
{
  "blender_version": "实际版本",
  "render_engine": "实际保存引擎",
  "fps": 60,
  "preset_frames": {"Film_Base": 1},
  "timeline": {
    "first_person_walk": {"frames": [5001, 7400], "duration_seconds": 40.0, "fps": 60},
    "day_night": [2501, 3101],
    "seasons": [3251, 3851],
    "special_lights": [4001, 4601],
    "rain_to_after": [7501, 8101]
  }
}
```

上述数值是约定结构示例，**生成器只使用报告内实际值**；缺字段时显示未记录，不从 V1 的 24 fps 时间线推算。`preset_frames` 应记录实际所有预设；`presets` 中若另带参数，会优先使用实际参数。未提供参数时会明确标为保留的原环境定义。

## 3. 先生成说明，再封装完整交付

```bash
python scripts/prepare_v3_delivery.py --no-zip
```

说明阶段执行顺序：归档恢复的历史元数据／旧媒体 → 将新 GLB 嵌入优化查看器 → 更新当前预设与时间线说明 → 汇总新渲染库存 → 写中文 README → 计算实际文件大小与 SHA-256。只在当前七张新图全部生产完成后运行本阶段，以便 Master 随后嵌入完整说明。

由 Root 运行 `scripts/v3/finalize_delivery_docs.py` 将说明写入 Master 后，再执行：

```bash
python scripts/prepare_v3_delivery.py --zip-only
```

封装阶段刷新保存后 Master 的真实哈希，更新外部交付库存／文件清单，生成完整 ZIP，不重写 README 或改动 Master。含自身哈希的 `delivery_inventory.json`、`file_manifest.json`、`SHA256SUMS.txt` 不嵌入 Master，避免循环。若 GLB 在说明阶段后改变，则须重新运行说明阶段重嵌模型。

输出：

- 包内：`README.md`、`delivery_inventory.json`、`previews_v3/inventory.json`、`production_conditions.json`、`presets.json`、`timeline_manifest.json`、`preset_actions_manifest.json`、`file_manifest.json`、`SHA256SUMS.txt`、内嵌新模型的 `SkyTree_Local_Viewer.html`。
- 包外：`../SkyTree_Blender_Complete.zip`、同名 `.sha256`、`../release_metadata.json`。

实际媒体只接纳 `previews_v3/` 下有成品文件、具有真实尺寸、报告明确 `actual_blender_render=true` 的完成项。更多 V3 报告通过重复参数加入：

```bash
python scripts/prepare_v3_delivery.py --no-zip \
  --media-report previews_v3/additional_completed_production.json
```

默认新静帧进入 `geometry_views`；可由 `category` 指定 `key_images`、`detail_images` 或 `preset_images`。视频进入 `videos`，应提供真实 `fps`、`rendered_frames` 和 `duration_seconds`。8K 设置、60 fps 原生时间基或尚未完成的帧缓存不被算作对应媒体成果。旧媒体不会混入 V3 库存。

不传模式参数也可一次生成说明和 ZIP，但本次采用以上两阶段流程以便中间嵌入 Master。生成器不做环境盘点、浏览器操作、重开工程、渲染或发布；不改 `SkyTree_Master.blend`。它会对文件读取字节以嵌入模型和写交付哈希。

所有核心文件与必要依赖保留；只排除 Python 缓存、Blender 自动备份、临时文件和 `frame_sequences` 渲染临时序列。旧参考图保留原编号与来源，历史元数据保留在 `history/recovered_v1/`。公开站点由 Root 的独立发布步骤处理。
