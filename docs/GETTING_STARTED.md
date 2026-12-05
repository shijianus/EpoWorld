# 获取与运行天空树

## 只下载工程

从 [V7 Release](https://github.com/shijianus/EpoWorld/releases/tag/skytree-v7)下载 `SkyTree_Blender_Complete.zip` 与同名 `.sha256`，核对摘要后解压。原生编辑打开 `SkyTree_Master.blend`；离线浏览打开 `SkyTree_Local_Viewer.html`。完整 ZIP 为 542,505,887 字节，约 517.4 MiB。

在 Blender 中第 1 帧为基准状态、第 901 帧为金冠预设。电脑漫游使用 WASD 和鼠标，手机使用屏幕摇杆和拖动；浏览器需要 WebGL 2。`.blend` 才包含完整程序材质、环境与原生动画。

## 从 Git 恢复任意版本

```sh
git clone https://github.com/shijianus/EpoWorld.git
cd EpoWorld
python tools/release.py list
python tools/release.py restore V7
```

需要 Python 3.11+，不需要安装第三方 Python 依赖。工具优先匹配本地归档，否则从对应的 GitHub Release 下载；校验整包及每个文件后，默认恢复到 `.local/skytree/V7/project/`。将版本改为 `V1`–`V6` 可恢复旧版。V2 是检查点恢复包，详见[版本页](releases/v2.md)。

已有 ZIP 时可显式指定，路径带空格时加引号：

```sh
python tools/release.py verify V7 --archive "SkyTree_Blender_Complete.zip"
python tools/release.py restore V7 --archive "SkyTree_Blender_Complete.zip" --output .local/review-v7
```

目标目录必须不存在；工具不会覆盖已有工程。仅 Git 检出文件不含完整二进制资产，因此不要直接在源码快照目录打开缺少 GLB 的网站。

## 本地运行四档查看器

从仓库根目录启动恢复后的 V7：

```sh
python .local/skytree/V7/project/site_source/scripts/serve_local.py --package .local/skytree/V7/project --version V7 --port 8765
```

打开 `http://127.0.0.1:8765/viewer.html`，比较手机、PC 普通、高、超高档。按 Ctrl+C 停止。服务仅绑定本机。V5/V6 使用对应完整包及版本参数；V1–V4 使用各自离线入口，不照搬四档命令。

## 常见问题

| 现象 | 处理方法 |
| --- | --- |
| `python` 不存在 | 安装 Python 3.11+；Windows 可尝试用 `py -3` 替代命令中的 `python` |
| 摘要不匹配 | 先核对版本、文件名与下载完整性。不要改目录中的摘要来绕过错误 |
| 目标目录已存在 | 使用新的 `--output` 路径；保留需要的本地编辑 |
| 网页空白或 WebGL 2 不可用 | 确认浏览器启用硬件加速及 WebGL 2；四档页面需配合本地服务与完整资产 |
| 离线页面无法切换高档 | V5–V7 单文件只内嵌手机档；用上面的本地网站加载其他档位 |
| 查看器与渲染图不同 | 网页采用简化材质、近似补光与静态导出；完整效果请使用原生工程 |
| 历史 README 链接打开不了 | 原始手册的媒体路径针对完整 ZIP；仓库预览与规格请用 [docs 索引](README.md) |

未对所有设备承诺固定 FPS，也未在本次文档补充中完成 Blender 各版本的重开测试。问题报告请附版本、运行方式、系统、软件版本与复现步骤。
