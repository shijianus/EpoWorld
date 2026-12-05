# SkyTree V2 恢复资料

此包从经 SHA-256 核对的 V3 原始交付 ZIP 提取 V2 阶段资料，来源 ZIP 的 SHA-256 为 `c28d6a64b9ffb66c29ec1760ab9551875b30498cdf28d12d9ec8f203ae699aa2`。

- 在 Blender 中打开 `checkpoints/05_V2_Before_Spatial_Repair.blend`，可查看 V3 空间修补前保存的 V2 检查点。
- `exports/SkyTree_Base.glb` 是从该检查点第 1 帧重新导出的静态模型。`SkyTree_Local_Viewer.html` 使用恢复的 V2 模板内嵌这份 GLB，`viewer/index.html` 支持手动选择 GLB。
- `previews/01_V2_Checkpoint_Overview.png` 是从该检查点渲染的 1280×720 Workbench 材质色概览。
- `viewer/recovery_manifest.json` 记录模板、原单文件 HTML 和原内嵌 GLB 的 SHA-256。原 V2 发布 ZIP、原内嵌模型与原单文件 HTML 的原始字节待找回。`recovery_report.json` 记录本次导出及渲染来源。
- `file_manifest.json` 和 `SHA256SUMS.txt` 可用于校验此次归档的文件。
