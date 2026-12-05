# 天空树 V4：网站源码与本地重建

本目录是天空树交付网站的完整可编辑源码。它随 `SkyTree_Blender_Complete.zip` 一起提供，用于在本地查看同一份模型、重新构建网站页面与版本目录，以及在有权限的托管环境中重新发布。模型工程和预览位于本目录的上一级；无需复制或重新生成 Blender 场景才能启动本地网站。

网站只展示交付清单与实际存在的文件。版本说明、修补记录和渲染信息取自包内 JSON，不把脚本中的生产计划当成已经完成的预览。

## 1. 立即在本地查看

### 单文件离线模型

直接打开 `demo.html`。它是本次交付根目录 `SkyTree_Local_Viewer.html` 的逐字节副本，内嵌当前版本的真实 `exports/SkyTree_Base.glb`。不需要服务器、CDN、网络下载或外部 JavaScript 库。`demo_model.json` 记录 HTML 与 GLB 的文件大小和 SHA-256。

查看器需要支持 WebGL 2 的浏览器。它展示静态 `Film_Base` 几何与兼容材质，提供视角、分辨率、自动绕行和实测性能信息；浏览器性能取决于设备、分辨率及模型负载。它不承诺固定 60 FPS，也不包含 Blender 原生的四季、天气、体积天空、电影点灯控制或完整人物碰撞系统。

### 完整本地网站

解压完整 ZIP，保留目录关系，在 `site_source/` 中运行：

```bash
python scripts/serve_local.py --package .. --port 8765
```

然后打开：

**http://127.0.0.1:8765/**

此命令使用 Python 3.10 或更新版本的标准库；不需要安装第三方依赖。服务只绑定本机地址。按 `Ctrl-C` 停止服务。模型、Master 和网站源码不会因启动服务而改变。

若还保留最初下载的完整 V4 ZIP，可把它作为包外文件交给本地服务：

```bash
python scripts/serve_local.py --package .. --port 8765 --current-zip /path/to/SkyTree_Blender_Complete.zip
```

把路径替换为实际外层 ZIP。当前 ZIP 不能再次收入它自己的内容；显式传入外部路径后，本地网站才能提供该完整当前归档的下载。默认不传此选项时，仍可查看当前模型、预览与说明，并下载包内保留的历史 V3 ZIP。

本地服务从上一级包读取文件，并在内存中生成当前版本元数据。若仅复制 `site_source/` 而没有带上模型、预览、README 与交付清单，网站会保留源页面，但相应下载内容不会存在。`demo.html` 本身仍可独立携带和打开。

## 2. 入口与目录

| 路径 | 用途 |
|---|---|
| `index.html` | 展示、下载、版本历史和修补记录页面。 |
| `viewer.html` | 通过本地服务或线上托管读取 GLB 的模型查看页。 |
| `demo.html` | 内嵌真实 GLB 的完整离线演示；不是模板或占位页面。 |
| `demo_model.json` | 离线 HTML 与内嵌模型的身份、大小及哈希记录。 |
| `worker/index.template.js` | 托管 Worker 的可编辑模板。 |
| `worker/index.js` | 由模板及页面构建的 Worker 产物。 |
| `scripts/build_worker.py` | 重新构建 Worker。 |
| `scripts/serve_local.py` | 提供本地页面、模型、预览、版本数据与下载入口。 |
| `scripts/rebuild_local_metadata.py` | 从解压包重新写入本地页面元数据。 |
| `scripts/release_metadata.py` | 读取实际交付库存，生成文件、媒体和版本目录。 |
| `scripts/sync_release_metadata.py` | 为发布侧同步最终版本元数据；封包后的输出应放在包外。 |
| `scripts/upload_release.py` | 有权限的发布环境使用的文件上传入口。 |
| `scripts/bundle_site_source.py` | 在生成 ZIP 前，准备完整网站源码、实际演示和源码清单。 |
| `releases/schema.json`、`releases/SCHEMA.md` | 版本及问题记录的数据约定。 |
| `releases/notes/v4.json` | V4 修改说明与明确范围的修补记录。 |
| `releases/history/v3.json` | V3 历史记录。 |
| `releases/catalog.json`、`releases/v4/release.json` | 当前包派生的本地版本索引和 V4 元数据。 |
| `data.json` | 当前包派生的本地网站数据。 |
| `source_bundle.json` | 源码包状态、入口、运行条件和元数据规则。 |
| `source_manifest.json` | 本目录文件的大小及 SHA-256；不对自己计算自指哈希。 |
| `HOSTING.md` | 当前项目的托管结构、发布命令和大文件入口说明。 |

包内保留可公开的 `.openai/hosting.json` 配置。登录凭证、上传令牌、Git 内部目录和依赖缓存不属于源码交付内容，也不需要它们来运行离线演示或本地网站。

## 3. 编辑页面与重新构建

可直接编辑 `index.html`、`viewer.html` 和 `worker/index.template.js`。修改页面后，在当前目录运行：

```bash
python scripts/build_worker.py
```

该命令生成 `worker/index.js`；不会上传、发布网站，也不会改写 Blender 工程或 GLB。

模型有变化时，应先从实际 Master 重新导出 `exports/SkyTree_Base.glb`，再在完整包根目录运行：

```bash
python scripts/create_local_viewer.py
```

这会依据真实 GLB 重建 `SkyTree_Local_Viewer.html` 及 `viewer/embedded_model.json`。随后再运行本说明第 5 节的源码封装命令，将这个新离线文件原样纳入 `site_source/demo.html`。不要只替换演示中的版本文字而继续携带旧模型。

## 4. 本地版本数据与下载范围

本地服务会按实际交付包动态读取数据。需要把这份本地元数据保存到源码目录时，在 `site_source/` 运行：

```bash
python scripts/rebuild_local_metadata.py --package .. --version V4
```

版本目录用于区分当前发布和历史版本；问题记录给出修补范围、原因、措施与包内证据路径。`fixed` 表示记录所述的具体问题已由相应模块处理，并不表示整个场景所有可能接触都已通过全局碰撞认证。`limited` 保留尚未实现或受限的范围。

本次完整包保留原样的历史 V3 归档：`../history/releases/v3/SkyTree_Blender_Complete.zip`。本地网站可直接供应该文件，无需访问线上旧版本站点；历史版本的原说明仍位于 `../history/v3/README.md`。V3 文件属于版本历史，不作为 V4 媒体或当前模型。

包内库存不会补齐不存在的媒体。实际文件、大小与哈希以 `delivery_inventory.json`、源码清单及完整包文件清单为准；当前外层 V4 ZIP 使用前述 `--current-zip` 参数提供。

解压包中的元数据故意不填入“包含自身的最终 ZIP”的大小或哈希。最终 ZIP 形成后，公开下载站可以在包外生成该归档的大小与 SHA-256，再发布到线上元数据。这避免“改元数据后 ZIP 哈希又改变”的自指问题。

## 5. 重新封装网站源码

在保存完整网站源码的工作目录中运行：

```bash
python scripts/bundle_site_source.py --package /absolute/path/to/package --version V4
```

把 `/absolute/path/to/package` 换成包含 `SkyTree_Master.blend`、`exports/` 和 `delivery_inventory.json` 的包根目录。该命令在生成最终 ZIP **之前**执行，会准备 `package/site_source/`，纳入可编辑源文件、Worker 产物、实际单文件演示、版本数据和源码文件清单。

正式封装要求当前版本库存以及当前 GLB / 离线 HTML 的元数据已经生成。它通过实际文件身份建立演示和模型的对应关系。`--source-only` 仅用于尚在制作时准备源码，会在状态中标记模型演示尚未完成，不能作为完整源码交付的完成状态。

`source_manifest.json` 对本目录其他文件记录大小和 SHA-256；它不包含自身哈希，也不包含外层 ZIP 哈希。修改任何源文件、说明、版本记录或演示后，应重新生成源码清单及最终归档。源码封装脚本会替换本工具先前生成的 `site_source/`；有手动修改时先把它们保存到源码工作目录，再封装。

## 6. 重新发布

本地重建不要求上传权限。公开部署需要目标站点的实际权限和平台提供的凭证；包内不附带这些凭证。托管流程、Worker 构建入口和大文件处理见 `HOSTING.md` 及相应发布脚本的命令行说明。

发布顺序是：准备真实模型与媒体、更新库存和说明、生成离线演示、封装完整源码、生成最终文件清单和 ZIP，最后在包外为 ZIP 建立下载元数据并上传。上线地址必须使用托管平台实际返回的地址。若封包后再次修改包内文件，应重新生成归档和外部下载元数据。

本项目网站源码、展示和模型来自同一份交付库存。原作影视参考与本项目的三维实现、设计扩展分别注明；网站不会把方法参考、程序化几何或点灯推定称作原作官方设计图。特殊点灯的证据标签保持为：**“依据剧情线索重建，具体灯光细节待原片核验。”**
