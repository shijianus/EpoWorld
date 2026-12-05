# 版本发布数据

本目录使用 `schema.json` 描述版本目录，界面与命令行生成器复用同一份数据结构。schema 是随源码保存的格式说明；运行页面不下载该文件引用的外部规范，也不依赖 schema 库。

## 文件与职责

| 文件 | 用途 |
| --- | --- |
| `notes/v4.json` | V4 待完善记录；几何项初始为 pending，缺少的成因／修补／预防措施保持 null |
| `history/v3.json` | 已保留 V3 ZIP 的原始大小、哈希和历史范围；不改 V3 包的字节 |
| `catalog.json` | 界面读取的当前版本＋历史版本目录，由脚本生成 |
| `v4/release.json` | V4 的单版本记录；公开版本在最终成品生成后一次写入 |
| `schema.json` | 可复用 JSON 数据结构 |

包根目录的 `release_notes_v4.json` 优先于站点 `notes/v4.json`。issues 按 id 合并，当前编号包括 CROWN-01—03、HOUSE-01—03、INTERIOR-01—03 和 SITE-01。Root 依据实际修补报告填写；元数据脚本不会因 ZIP 生成成功就自动将几何问题关闭。

## 问题字段

每项 issue 包含：

```json
{
  "id": "CROWN-01",
  "title": "具体问题的标题",
  "status": "pending",
  "problem": "观察到的问题与范围",
  "cause": null,
  "fix": null,
  "prevention": null,
  "evidence": []
}
```

`pending` 表示待完成；`limited`／`partial` 表示有范围限制；`fixed`／`implemented`／`resolved` 只表示对应文字记录的修补范围；`documented` 表示范围说明。任何状态都不自动代表全场景零碰撞、通用角色控制或性能保证。

证据可写包内相对路径，例如 `{ "label": "冠层修补记录", "path": "reports/v4/canopy_refinement_v4.json" }`。生成器只为实际存在的文件产生 `/releases/v4/evidence/...` 链接和上传条目。官方外部来源 URL 可直接保留；缺少文件的证据不生成可点击链接。旧版图片不能作为当前版的效果证据。

## 路径与历史保持

当前版本成品使用 `/releases/v4/`，历史 V3 使用 `/releases/v3/`。完整 ZIP 名称保持 `SkyTree_Blender_Complete.zip`；`downloads/` 和 `exports/` 为最新版本的兼容入口。版本目录内的对象由 Worker 拒绝覆盖；相同字节的重复上传通过 SHA-256 识别后复用。

版本目录的 `/releases/v4/release.json` 必须和最终文件一同发布；不要先把带占位值的版本记录上传到不可覆盖路径。可变 `/releases/catalog.json` 与 `/data.json` 在对应资产上传完成后更新，data.json 最后上传。

## 当前 ZIP 自身哈希

完整 ZIP 内的网站源码不能包含这个 ZIP 最终的 SHA-256，否则改变该字段又会改变 ZIP 本身。源码包因此保存可重建的程序、实际说明与本地元数据，当前 ZIP 的大小／哈希留空。最终 ZIP 产生后，`sync_release_metadata.py` 在源码包外生成 live data/catalog/release.json。不得将这些最终 JSON 再复制回原 package；若修改包内容，须重新打包并生成新哈希。

历史 V3 的哈希是另一份既有文件的哈希，可安全保存在 V4 源码中。发布日期使用 `America/Los_Angeles` 的 2026-11-30；程序更新时间戳另以 UTC 记录。
