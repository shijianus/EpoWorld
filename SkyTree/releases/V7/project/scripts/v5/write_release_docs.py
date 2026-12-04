"""Generate V5 release notes from actual native/runtime production records."""
import json
import struct
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
def read(p):return json.loads((ROOT/p).read_text())
def write(p,d):
 path=ROOT/p;path.parent.mkdir(parents=True,exist_ok=True)
 path.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
n=read('native_scene_v5.json');r=read('reports/v5/runtime_asset_report.json')
q=r['qualities']
issues=[
 {'id':'CROWN-05','title':'枝條有主次，葉冠有呼吸','status':'implemented',
  'problem':'上一版枝葉過密，分枝和小碎形爭搶輪廓，增加了視覺雜亂及幾何負擔。',
  'cause':'大量重複葉束與向既有葉區回接的枝端，使細節密度高於主形體需要。',
  'fix':'重做為18個有方向的冠瓣：11個下層、4個中層、3個上層；10,528片封閉葉、752個葉組與73條受控中枝。依實際製作畫面再擴寬並折疊既有葉片，730個短梢與葉基同步豎向展開，補足冠層厚度；沒有新增葉片或填充球。11處既有主枝端以短而向前的漸細末梢銜接。保留完整主木體、樹屋與室內接口。',
  'prevention':'冠瓣配方、穩定葉ID和枝梢來源一起保存；輪廓葉優先保留。降低畫質以整片葉選擇和空間批次處理，不隨機刪除葉面三角形。',
  'evidence':[{'label':'實際冠層生成記錄','path':'reports/v5/art_structure_v5.json'},{'label':'冠層厚度與附著修正','path':'reports/v5/canopy_fullness_v5.json'},{'label':'V5原生場景數量','path':'native_scene_v5.json'}]},
 {'id':'WEB-01','title':'手機與電腦使用不同的實際資源','status':'implemented',
  'problem':'同一份重型完整模型供所有裝置全量使用，手機端負擔過高。',
  'cause':'V4 GLB按節點展開為5,082,621個三角形、8,232個網格節點；畫布、載入與空間提交缺少分檔控制。',
  'fix':f"輸出四個完整GLB和16個分區GLB。手機完整場景{q['mobile']['whole_model']['triangles']:,}個三角形，普通{q['standard']['whole_model']['triangles']:,}，高{q['high']['whole_model']['triangles']:,}，超高{q['ultra']['whole_model']['triangles']:,}。獨立幾何預算、可視範圍裁剪、室內按距離載入、GPU資源卸載和自適應畫布已接入查看器。",
  'prevention':'品質配置與實際每檔數量隨包保存；高畫質不嵌入手機單檔HTML。主幹減面對全部頂點分配權重，門窗附近給更低的折疊權重，防止錯誤地只減入口而保留整棵高密度主幹。',
  'evidence':[{'label':'四檔實際匯出數據','path':'reports/v5/runtime_asset_report.json'},{'label':'V4幾何基線','path':'reports/v5/baseline_runtime_v4.json'}]},
 {'id':'NAV-01','title':'共同地面與入口障礙，加入觸控行走','status':'implemented',
  'problem':'自由環繞無法代替第一人稱探索；視覺LOD若兼作移動地面，切檔容易改變接觸邊界。',
  'cause':'上一版網頁未提供按實際地面與障礙導出的共同行走資料。',
  'fix':'由33個地面物件和416個障礙物件生成0.25m格網，681×681節點；各檔共用1.6m眼高、0.26m角色半徑及0.30m跨階上限。加入桌面WASD、觸屏移動／轉頭、分段移動和沿障礙滑動；室內資源就緒後才允許進入。',
  'prevention':'障礙遮罩已含角色半徑與半格覆蓋餘量，查看器不再次膨脹。門、窗與中空室內保留實際開口；修改家具、入口或地面時重建同一份導航資料。',
  'evidence':[{'label':'地面與障礙生成記錄','path':'reports/v5/navigation_build.json'},{'label':'查看器資料契約','path':'viewer/contract_v5.json'}]},
 {'id':'LIGHT-01','title':'溫暖漫畫層次與分檔照明','status':'implemented',
  'problem':'細碎高頻質感與平均密度削弱了樹屋的整體層次；手機和桌面不適合使用同一照明成本。',
  'cause':'僅增加表面細節難以建立主次，而高成本即時陰影會增加移動端負荷。',
  'fix':'原生工程採用蜂蜜木色、克制的陶瓦暖色、玉青綠主葉與較暖的嫩綠頂層；減輕噪聲凹凸。72個既有點燈燈體重新掛到實際木枝並補吊接，保留同步真實燈光。原生合成器加入可關閉的3px邊緣保留漫畫平滑。GLB保存柔和頂點明暗；網頁手機檔使用輕量受光近似，普通檔1024²方向光影圖，高／超高2048²影圖，搭配距離霧和柔和輪廓照明。',
  'prevention':'明確區分藝術性頂點明暗、實際方向光影圖和Blender完整環境；不把近似陰影稱為烘焙GI，不把目標FPS或時間線設定稱為裝置實測。',
  'evidence':[{'label':'製作方法來源','path':'references/METHOD_RESEARCH_V5.md'},{'label':'燈體實際掛接記錄','path':'reports/v5/native_presentation_v5.json'},{'label':'原生合成器與場景記錄','path':'native_scene_v5.json'}]},
 {'id':'SITE-01','title':'完整Release、離線手機版與全檔網站源碼','status':'implemented',
  'problem':'重型首頁和不完整的版本／源碼交付不利於實際使用與後續重建。',
  'cause':'展示頁與三維資源的啟動生命週期需要分開，且當前包與歷史發布需保留獨立身份。',
  'fix':'首頁點擊後才載入3D；頁面隱藏時暫停繪製，靜止時降低重繪頻率。網頁先載入最高1280px寬的WebP派生縮圖，完整原圖保留並可點擊下載。單HTML只含手機四分區，完整本地網站讀取四個真實畫質。Release保留問題、成因、修正、預防、資料證據及固定歷史下載。ZIP收入全部網站源碼和實際demo.html。',
  'prevention':'每版固定路徑和SHA-256，不覆寫歷史文件；源碼清單記錄實際包含項。最終ZIP哈希只在包外發布，避免自引用。',
  'evidence':[{'label':'網站源碼清單','path':'site_source/source_manifest.json'},{'label':'網站重建說明','path':'site_source/README_RECONSTRUCTION.md'}]},
]
notes={'schema_version':'1.0','version':'V5','title':'天空樹 V5：樹蔭、小路與溫暖的家','released_date':'2026-11-30','release_timezone':'America/Los_Angeles',
 'status':'implemented','summary':'以原創溫暖漫畫方向重整冠層與木色，加入真正分檔的手機／電腦資源、按區載入與第一人稱行走；完整Blender環境系統繼續保留。',
 'changes':['18個有方向的冠瓣與10,528片封閉葉，主次分枝更清楚；葉基附著和冠層厚度同步修整。',f"原生物件8,693→{n['objects']:,}；四個畫質使用獨立實際幾何。",'手機、普通、高、超高各4個分區，視野／距離裁剪與室內按需載入。','共同地面和障礙資料，桌面與觸屏第一人稱控制，沿用40秒原生導覽路線。','暖色漫畫材質、72個實際枝條吊燈掛接、可調原生漫畫平滑、分檔照明與空閒節能。','完整Release紀錄、手機離線HTML及可重建整站源碼隨ZIP交付。'],
 'issues':issues,'known_limitations':[
 '30／60fps是畫質目標；未在使用者手機或顯卡實測，不承諾任何裝置即時8K60。',
 '簡化導航為單層高度格網與固定障礙；不是通用物理引擎，不含跳躍、上下疊層交通或動態剛體。',
 '門戶遮擋裁剪保守關閉；實際採用視錐、距離裁剪和室內距離載入，不聲稱完整遮擋系統。',
 '手機陰影為頂點明暗與地面近似；桌面方向光影圖是有限範圍，不是動態全域照明。',
 '網頁／GLB呈現基準靜態場景，完整晝夜、四季、天氣與特殊點燈以.blend為準。',
 '上部四組樹屋為完整觀景小室，沒有連續上層通行路線。',
 '特殊點燈：依据剧情线索重建，具体灯光细节待原片核验。',
 'V5造型與配色包含使用者授權的原創設計，不再聲稱電影逐鏡還原。',
 '獨立HTML只內嵌手機檔；電腦全部畫質使用完整本地網站或公開網站。V4歷史包需從既有公開地址下載。']}
media_summary=ROOT/'reports/v5/completed_delivery_media.json'
if media_summary.is_file():
 completed=read('reports/v5/completed_delivery_media.json')
 notes['completed_delivery_media']='reports/v5/completed_delivery_media.json'
 notes['changes'].append(f"實際生成{len(completed['main_1080p_keys'])}張1080p主視角、{len(completed['preset_comparisons'])}張預設對比、{len(completed['videos'])}段影片及{len(completed['native_8k_stills'])}張原生8K靜圖；各項引擎、採樣與FPS分別記錄。")
write('release_notes_v5.json',notes)
repair={'version':'V5','art':'reports/v5/art_structure_v5.json','native_batches':'reports/v5/native_batches_v5.json','navigation':'reports/v5/navigation_build.json','runtime':'reports/v5/runtime_asset_report.json','issues':issues,'previous_geometry_repairs':'spatial_repairs_v4.json','scope':'V5改造枝葉、配色、原生批次和運行時；保留V4門窗共享接點、家具動線及木構承托。'}
write('spatial_repairs_v5.json',repair)
standard=q['standard']['whole_model']
with (ROOT/'exports/SkyTree_Base.glb').open('rb') as stream:
 stream.read(12);chunk_size,chunk_type=struct.unpack('<I4s',stream.read(8));glb_doc=json.loads(stream.read(chunk_size))
write('export_stats_v5.json',{'version':'V5','state':'Film_Base frame1, V5 original art direction','base_glb_quality':'standard','file_size_bytes':standard['bytes'],'exported_objects':standard['mesh_nodes'],'unique_export_meshes':standard['mesh_nodes'],'unique_export_materials':len(glb_doc['materials']),'triangles':standard['triangles'],'quality_report':'reports/v5/runtime_asset_report.json','note':'Actual standard-GLB content counts; no device frame-rate inference.'})
old=(ROOT/'history/v4/CHANGELOG.md').read_text()
(ROOT/'CHANGELOG.md').write_text('# 天空樹 · Release紀錄\n\n## V5 · 2026-11-30（America/Los_Angeles）\n\n'+notes['summary']+'\n\n'+''.join('- '+s+'\n' for s in notes['changes'])+'\n### 問題、原因與預防\n\n'+''.join('#### '+i['id']+' · '+i['title']+'\n\n**問題／成因：** '+i['problem']+' '+i['cause']+'\n\n**已實作：** '+i['fix']+'\n\n**後續規則：** '+i['prevention']+'\n\n' for i in issues)+'## 已知限制\n\n'+''.join('- '+s+'\n' for s in notes['known_limitations'])+'\n---\n\n## 歷史原始紀錄\n\n'+old)
print('V5_RELEASE_DOCS_WRITTEN')
