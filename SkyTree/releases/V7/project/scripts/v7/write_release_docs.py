"""Assemble V7 Chinese release documents from actual completed production.

Run only after the owning production process says the final media is ready:
    python3 scripts/v7/write_release_docs.py

This writer never launches Blender, changes SkyTree_Master.blend, changes
native_scene_v7.json, exports models or renders images. It reads production
records, binds listed media to both final source hashes, preserves historical
documents, and writes the current release explanation/source mapping.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil


ROOT=Path(__file__).resolve().parents[2]
SITE='https://skytree-blender-studio-20261130.myteam-2246.chatgpt.site'
VERSION='V7'
TITLE='天空樹 V7 · 繁冠金葉・原作室內'
SPECIAL_NOTICE='依使用者指定的全冠金色發光重建，具體原片幀與點亮節奏待核驗。'
LABELS={'mobile':'手機','standard':'PC 普通','high':'PC 高','ultra':'PC 超高'}
KEY_FILES=('01_FirstPerson_Approach.png','02_Entrance_Warm.png','03_Main_Interior.png',
           '04_Environment_Overview.png','05_Lower_Canopy.png','06_Golden_Canopy.png')


def load(relative,required=True):
    path=ROOT/relative
    if path.exists():return json.loads(path.read_text(encoding='utf-8'))
    if required:raise FileNotFoundError('Actual release input not produced: '+str(path))
    return {}


def write(relative,data):
    path=ROOT/relative;path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def fmt(value):
    if value is None:return '未記錄'
    if isinstance(value,int):return f'{value:,}'
    if isinstance(value,float):return f'{value:.6g}'
    return str(value)


def bullets(values):return '\n'.join('- '+str(value) for value in values)


def table(headers,rows):
    def line(items):return '| '+' | '.join(str(i).replace('|','／').replace('\n',' ') for i in items)+' |'
    return '\n'.join([line(headers),line(['---']*len(headers))]+[line(row) for row in rows])


def copy_research():
    source=ROOT.parent/'research'
    for name in ('REFERENCE_RESEARCH_V7.md','reference_mapping_v7.json','original_reference_subset_v7.json'):
        target=ROOT/'references'/name;target.parent.mkdir(parents=True,exist_ok=True)
        if (source/name).is_file():shutil.copy2(source/name,target)
        elif not target.is_file():raise FileNotFoundError('Missing V7 reference record: '+name)


def preserve_history():
    target=ROOT/'history/v6';target.mkdir(parents=True,exist_ok=True)
    for name in ('README.md','CHANGELOG.md','release_notes_v6.json','native_scene_v6.json'):
        current=ROOT/name;saved=target/name
        if saved.exists() or not current.is_file():continue
        if name in ('README.md','CHANGELOG.md'):
            head=current.read_text(encoding='utf-8')[:250]
            if 'V7' in head:continue
        shutil.copy2(current,saved)


def completed_media(production,master_hash,native_hash):
    rows=[];excluded=[]
    for item in production.get('items',[]):
        valid=(item.get('release_version')=='V7' and item.get('status')=='reported_complete'
               and item.get('actual_blender_render') is True
               and item.get('source_sha256')==master_hash
               and item.get('native_scene_sha256')==native_hash
               and (ROOT/item.get('file','')).is_file())
        if valid:rows.append(item)
        else:excluded.append({'file':item.get('file'),'reason':'Not a completed existing V7 media item with both current Master and native-report hashes.'})
    return rows,excluded


def media_rows(items):
    engines={'CYCLES':'Cycles','BLENDER_EEVEE_NEXT':'Eevee','BLENDER_WORKBENCH':'Workbench'}
    result=[]
    for item in items:
        file=item['file'];spec=f"{item.get('width')}×{item.get('height')}"
        if item.get('media_type')=='video':
            spec+=f"；{fmt(item.get('duration_seconds'))} 秒；{fmt(item.get('fps'))} fps；{fmt(item.get('rendered_frames'))} 張實際渲染畫面"
        if item.get('downscaled_thumbnail'):method='由本版完成原圖縮小的展示縮圖'
        elif item.get('neutral_geometry_preview'):method='Workbench 單一中性灰／正交幾何；臨時展示相機，不改保存的模型'
        elif item.get('engine')=='BLENDER_WORKBENCH':method='Workbench 材質色／結構呈現，沒有完整材質、世界光照或金光特效'
        else:
            method=engines.get(item.get('engine'),item.get('engine','原生 Blender'))+'；'+fmt(item.get('render_samples',item.get('samples')))+' 樣本'
            if item.get('denoising'):method+='；'+str(item.get('denoiser','渲染降噪'))
            if item.get('native_pixel_tiles'):method+='；16 個原生視錐分塊原尺寸拼接'
        result.append([f'[{Path(file).name}]({file})',spec,method])
    return result


def canopy_extents(canopy):
    rows=[row for row in canopy.get('patches',[]) if row.get('status')=='created' and row.get('actual_leaf_bounds_world_m')]
    def aggregate(values):
        if not values:return None
        return [[min(v['actual_leaf_bounds_world_m'][0][i] for v in values) for i in range(3)],
                [max(v['actual_leaf_bounds_world_m'][1][i] for v in values) for i in range(3)]]
    return {'added_foliage_world_bounds_m':aggregate(rows),
            'layers':{layer:{'patches':sum(r['layer']==layer for r in rows),
                             'leaves':sum(r.get('leaf_count',0) for r in rows if r['layer']==layer),
                             'bounds_m':aggregate([r for r in rows if r['layer']==layer])}
                      for layer in sorted({r['layer'] for r in rows})}}


def issue_records(canopy,runtime,completed):
    return [
      {'id':'LEAF-07','title':'回復指定 V5 葉型並把覆蓋下延','status':'implemented',
       'problem':'上一版葉型偏離使用者指定外觀，主分叉附近仍顯得露空。',
       'cause':'變更葉片造型、只以數量或枝端密度衡量完成度；部分補葉位於可見大木枝後方，沒有覆到它的外表面。',
       'fix':f"從真正 V5 工程開始，保留 {canopy['preserved_original_leaf_count']:,} 片原葉；複用原葉和短枝增加 {canopy['added_leaf_count']:,} 片，分為 {canopy.get('added_full_branch_patch_count',canopy['added_patch_count'])} 個完整枝群及 {canopy.get('added_single_shoot_patch_count',0)} 個貼近實際主枝外表面的完整短梢，合計 {canopy['total_main_tree_leaf_count']:,} 片。",
       'prevention':'指定回復版本時使用其實際資產；可見枝槽從主枝軸線定位後投射到當前木面，保留附著短梢與來源記錄，避免在木枝背後盲目加葉。低畫質逐短枝保持最低覆蓋。',
       'evidence':[{'label':'V7 冠層構建','path':'reports/v7/canopy_v7.json'}]},
      {'id':'ROOM-07','title':'主活動室依同集原片三視角重建','status':'implemented',
       'problem':'室內陳列偏離原作，額外裝飾沒有同一組畫面依據。',
       'cause':'把不同版本和外部場景的裝飾語言混成一間屋子，掩蓋了原片家具關係。',
       'fix':'以《誰動了神奇筆》TV007–TV009 的棕褐沙發、展示櫃、厚木桌、綠椅、牆板、低邊櫃與石板地面建立主活動室；保持來源版本區分。',
       'prevention':'新增可見家具先列出原圖編號與用途；看不見的背面、尺寸及與 V5 圓形樹腔的接合標為工程推定。',
       'evidence':[{'label':'室內構建','path':'reports/v7/interior_v7.json'},{'label':'原片映射','path':'references/reference_mapping_v7.json'}]},
      {'id':'GOLD-07','title':'全部主樹葉片參與金色發光','status':'implemented',
       'problem':'以分散的小燈點表示特殊狀態，未符合全冠金色發光的明確要求。',
       'cause':'把不完整的二手情節線索當成視覺限制，沒有把使用者要求接到全部葉片。',
       'fix':'全部原冠與新增低冠連接金黃材質與 Emission；同步原生 Area Light 照亮周邊，合成器 Glare 另行控制。',
       'prevention':'區分使用者指定效果與電影畫面證據；逐項列明葉色、自發光、實際照明和輝光的實作，不以少數燈具替代全冠。',
       'evidence':[{'label':'全冠材質與照明','path':'reports/v7/canopy_v7.json'},{'label':'完成媒體','path':'reports/v7/completed_delivery_media.json'}]},
      {'id':'QUALITY-07','title':'四檔保留同一葉型與完整室內','status':'implemented',
       'problem':'補密需要照顧手機負荷，同時維持指定葉形和下層輪廓。',
       'cause':'直接套用最高檔、任意刪除葉片三角面或整群隨機抽空都會損害使用體驗。',
       'fix':'每檔輸出實際幾何，按穩定短枝分組保留整片閉合 V5 葉；低冠提高保留比例，家具細節和非葉材質紋理分檔。',
       'prevention':'發布實際三角面和檔案大小；裝置 FPS 與像素目標分開，不宣稱普遍達到即時 8K60。',
       'evidence':[{'label':'四檔實際輸出','path':'reports/v7/runtime_asset_report.json'},{'label':'查看器實作','path':'reports/v7/viewer_implementation.json'}]},
      {'id':'RELEASE-07','title':'原生工程、媒體與網站完整同版交付','status':'implemented',
       'problem':'使用者需要可下載的成品和整站源碼，並能追溯每版修改。',
       'cause':'模型、預覽及下載目錄分開生產，版本身份需要清楚綁定。',
       'fix':f"本版媒體只列入同時匹配最終 Master 與 native_scene_v7.json 哈希的完成項目；目前為 {completed['completed_media_count']} 個紀錄。ZIP 收入完整工程、四檔匯出、離線 HTML 與完整網站源碼。",
       'prevention':'保存固定版本 Release 路徑及來源映射；壓縮包哈希由封包完成後記於包外，不覆寫歷史下載。',
       'evidence':[{'label':'完成媒體身份','path':'reports/v7/completed_delivery_media.json'},{'label':'整站源碼清單','path':'site_source/source_manifest.json'}]},
    ]


LIMITATIONS=[
    'V7 使用本專案 V5 葉型及使用者指定的低冠／金光效果；不宣稱 V5 每片葉就是官方電影設計。',
    'TV007–TV009 直接支持室內可見物件與相對關係；V5 圓形樹腔、門窗接口、背面、米制尺寸和行走空間仍是工程適配，並非官方電影完整戶型。',
    '手機 30 fps、電腦 60 fps 是查看器目標；沒有使用者手機或顯卡的實測，不承諾任意裝置即時 8K60。',
    'GLB 保存基準狀態；Web 另外提供全冠金色材質與暖光近似。完整晝夜、四季、天氣、風動、體積與合成器以 .blend 為準。',
    '四幅程序肖像另有對應圖樣的內嵌貼圖；其他程序字畫、布料或色塊圖樣沒有逐項完整烘焙，GLB 以相容基色、粗糙度和本專案通用表面紋理呈現，完整原生圖樣以 .blend 為準。',
    '第一人稱網頁導航使用單層高度場與固定障礙；沒有跳躍、蹲伏、動態剛體或上下疊層交通，也不是全場景任意移動零穿模保證。',
    '四組上部樹屋保持完整殼體，但沒有連續可走的上層路線。',
    '葉冠覆霜是表面效果；部分屋頂、根部和地面另有雪層。降水使用既有建築排除區，改建後須同步更新，不是通用降水碰撞。',
    '查看器使用視錐／距離裁剪及分區載入，沒有宣稱完整的門戶或 GPU 遮擋系統。',
    SPECIAL_NOTICE,
    '獨立 HTML 只內嵌手機四區和相同金冠控制；普通、高、超高畫質使用完整本地網站或公開網站。',
]


def write_current_controls(controls,native,route,canopy):
    """Write V7 meanings/route without altering the historic native config."""
    current=json.loads(json.dumps(controls))
    current['release_version']='V7'
    current['timeline_authority']='native_scene_v7.json'
    current['parameter_schema_provenance']='Inherited native parameter ranges/preset values; V7 meanings, saved defaults and route below use actual V7 construction records.'
    current['parameters']['special_light_mix']['description']='全部主樹原冠與新增低冠的金色材質／發光漸變，並同步實體燈光與 Glare 閾值。'
    current['parameters']['special_light_strength']['description']='金色葉面 Emission 及同步實體燈光的共同強度；0 可以保留金色但不發光。'
    current['special_notice']=SPECIAL_NOTICE
    current['actual_native_values']=dict(native.get('environment_parameters',{}))
    current['actual_native_values']['v7_special_notice']=SPECIAL_NOTICE
    for key in ('illustration_finish','surface_noise_filter'):
        if key in current['actual_native_values']:
            current['parameters'][key]={'min':0.,'max':1.,'default':current['actual_native_values'][key],
                'description':'Actual native compositor blend; 0 bypasses this layer, with no geometry or GLB change.'}
    for preset in current['presets']:
        preset['frame']=native['presets'].get(preset['name'],preset['frame'])
        preset['parameter_source']='Retained native preset parameters; frame position from native_scene_v7.json.'
        if preset['name']=='Film_LightsOn':preset['evidence']=SPECIAL_NOTICE+' 展示黃昏時段為工程選擇。'
    current['native_timeline']={'release_version':'V7','fps':native['fps'],'source_report':'native_scene_v7.json',
        'preset_frames':native['presets'],'day_night':[2501,3101],'seasons':[3251,3851],
        'special_lights':[4001,4601],'rain_to_after':[7501,8101],'first_person_walk':route}
    if route:
        current['camera_rig']=route
        current.setdefault('demos',{})['first_person_walk']=route
    current['stable_partial_leaf_density']='Actual V5 native per-leaf shape keys retained; added complete V5 leaf/shoot copies inherit the same season/wind expressions. No rerandomization or main-tree regeneration.'
    current['v7_all_leaf_gold']=canopy['golden_state']
    relative='scripts/v7/environment_controls_v7.json'
    write(relative,current)
    return relative


def write_reference_mapping(research,canopy,interior,master_hash,native_hash,extents):
    mappings=[]
    for source in research['mappings']:
        row=dict(source);row['implemented_mapping_scope']='current_v7'
        row['build_report']='reports/v7/canopy_v7.json' if row['id'].startswith(('V7_TREE','V7_LIGHT')) else 'reports/v7/interior_v7.json'
        if row['id']=='V7_TREE_01':row['actual_preserved_v5_leaves']=canopy['preserved_original_leaf_count']
        if row['id']=='V7_TREE_02':row['actual_added_foliage']=extents
        if row['id']=='V7_LIGHT_01':row['implemented_effect']=canopy['golden_state'];row['notice']=SPECIAL_NOTICE
        mappings.append(row)
    mappings.extend([
      {'id':'V7_ENGINEERING','part':'V5 圓形樹腔、門窗、三維背面與室內接合','evidence_level':'空间推定',
       'implemented_mapping_scope':'current_v7','sources':[],'build_report':'reports/v7/interior_v7.json',
       'reconstruction_note':'保留 V5 可行走樹腔與現有外部門窗；用同集室內主體適配圓形空間，並非官方電影精確戶型。'},
      {'id':'V7_ENVIRONMENT','part':'共用晝夜、四季、天氣和演示時段','evidence_level':'设计扩展',
       'implemented_mapping_scope':'current_v7','sources':[],'build_report':'native_scene_v7.json',
       'reconstruction_note':'沿用原生控制與預設；狀態名稱 Film_Base / Film_LightsOn 為相容名稱，不證明原片時段或天氣。'}])
    addendum={'version':'V7','source_blend_sha256':master_hash,'native_scene_sha256':native_hash,
      'purpose':'指定 V5 葉型回復、同集原作室內收斂與使用者指定全冠金光的本版實作映射。',
      'evidence_levels':['画面直接可见','空间推定','设计扩展'],
      'original_reference_images':52,'new_film_frames_added':0,
      'original_sources_preserved':True,'original_game_evidence_images':0,
      'reference_research':'references/REFERENCE_RESEARCH_V7.md','original_reference_subset':'references/original_reference_subset_v7.json',
      'selected_interior':research['selected_interior'],'version_separation':research['version_separation'],
      'special_state_evidence':research['special_state_evidence'],'mappings':mappings,
      'known_boundaries':LIMITATIONS}
    relative='references/reference_manifest_v7_addendum.json';write(relative,addendum)
    manifest=load('reference_manifest.json');manifest['release_version']='V7'
    manifest['current_visual_direction']='V7：回復本專案 V5 實際葉型及常態材質，延伸低冠；室內以 TV007–TV009 同集可見主體適配 V5 圓形樹腔；全部主樹葉片金色發光為使用者指定重建。'
    manifest['selected_interior_v7']=research['selected_interior'];manifest['special_light_research_v7']=research['special_state_evidence']
    manifest['v7_implementation_addendum']=addendum
    additions=manifest.setdefault('version_addenda',[])
    if relative not in additions:additions.append(relative)
    components=manifest.setdefault('components',[])
    # Idempotent V7 append; original evidence and historical components remain.
    manifest['components']=[c for c in components if not str(c.get('id','')).startswith('V7_')]+mappings
    write('reference_manifest.json',manifest)
    return addendum


def write_release_meta(date,native,canopy,interior,runtime,completed,master_hash,native_hash,paths):
    """Record the current local release while keeping inherited entries clear."""
    old_info=load('release_info.json',False)
    old_version=old_info.get('release_version')
    if old_version and old_version!='V7':
        archive=ROOT/'history'/old_version.lower()/'release_info.json'
        archive.parent.mkdir(parents=True,exist_ok=True)
        if not archive.exists():shutil.copy2(ROOT/'release_info.json',archive)
    progress=ROOT/'PROGRESS.md'
    if progress.is_file():
        old_progress=progress.read_text(encoding='utf-8');match=re.search(r'V([0-9]+)',old_progress[:250])
        progress_version=('V'+match.group(1)) if match else (old_version or 'inherited')
        if progress_version!='V7':
            archive=ROOT/'history'/progress_version.lower()/'PROGRESS.md'
            archive.parent.mkdir(parents=True,exist_ok=True)
            if not archive.exists():archive.write_text(old_progress,encoding='utf-8')
    historical_infos=[]
    for path in sorted((ROOT/'history').glob('*/release_info.json')):
        entry=json.loads(path.read_text(encoding='utf-8'))
        historical_infos.append({'version':entry.get('release_version',path.parent.name.upper()),
            'record':str(path.relative_to(ROOT)),'scope':'Historical original metadata; not current V7 counts or rendering claims.'})
    reports=[paths[k] for k in ('native','canopy','interior','runtime','media','navigation')]
    reports+=['reports/v7/camera_route_v7.json','reports/v7/completed_delivery_media.json','reports/v7/viewer_implementation.json',
              'proportions_v7.json','spatial_repairs_v7.json','export_stats_v7.json']
    info={'release_version':'V7','release_date':date,'timezone':'America/Los_Angeles','title':TITLE,
        'status':'Local native/export/media artifacts built; final archive/publication metadata is recorded separately after packaging.',
        'native':'SkyTree_Master.blend','base_glb':'exports/SkyTree_Base.glb','base_glb_quality':'standard',
        'local_viewer':'SkyTree_Local_Viewer.html','complete_site_source':'site_source/',
        'public_origin':SITE,'archive_filename':'SkyTree_Blender_Complete.zip',
        'source_master_sha256':master_hash,'native_scene_sha256':native_hash,
        'blender_version':native['blender_version'],'native_fps':native['fps'],
        'main_tree_leaves':canopy['total_main_tree_leaf_count'],'preserved_v5_leaves':canopy['preserved_original_leaf_count'],
        'quality_triangles':{q:row['whole_model']['triangles'] for q,row in runtime['qualities'].items()},
        'completed_media_counts':{'main_1080p_keys':len(completed['main_1080p_keys']),
            'preset_comparisons':len(completed['preset_comparisons']),'videos':len(completed['videos']),
            'native_8k_stills':len(completed['native_8k_stills'])},
        'current_reports':[p for p in reports if (ROOT/p).is_file()],
        'current_controls':'scripts/v7/environment_controls_v7.json','special_state_notice':SPECIAL_NOTICE,
        'historical_release_metadata':historical_infos,
        'archive_hash_policy':'Complete ZIP hash, size and actual publication tool result are supplied outside the package after packaging; the archive cannot hash or contain itself.'}
    write('release_info.json',info)
    bounds=canopy_extents(canopy)['added_foliage_world_bounds_m']
    progress_lines=[
        '# V7 製作紀錄',f'日期：{date}（America/Los_Angeles）。','## 本版實際構建與成品記錄',
        f"- A／資料：保留原始 52 張電影與電視動畫來源；室內使用 TV007–TV009 同集畫面，新增可核對電影金光幀為 0。",
        f"- B／葉冠：從真正 V5 開始，原有 {canopy['preserved_original_leaf_count']:,} 葉不改型；增加 {canopy['added_leaf_count']:,} 葉，全主樹 {canopy['total_main_tree_leaf_count']:,} 葉。新增葉片標高 {bounds[0][2]:.3f}–{bounds[1][2]:.3f}m，詳列分層與實際建築避讓。",
        f"- C／室內：以同集可見家具關係重建 {interior.get('created_mesh_objects','未記錄')} 個新網格物件；保留 V5 圓形樹腔和門窗接口，背面／尺度／適配關係記為空間推定。",
        '- D／變化：原生晝夜、四季與天氣保留；全部主樹葉片接到金色與發光，另有同步實燈和 Glare，不再用零散燈點代替整冠。',
        '- E／資產：四檔使用相同 V5 閉合葉型、穩定分組最低覆蓋和實際建築排除；完整家具與四幅程序肖像按實際導出紀錄保留。',
        f"- E／媒體：本版同源完成項目為 {len(completed['main_1080p_keys'])} 張 1080p 主視角、{len(completed['preset_comparisons'])} 張預設對比、{len(completed['videos'])} 段影片、{len(completed['native_8k_stills'])} 張原生 8K 靜圖；每項規格見 render_production_v7.json。",
        '- F／交付：現成 .blend、四檔 .glb、離線 HTML、完整網站源碼與本版說明共同封包；完整 ZIP 的最終大小、SHA-256 與真實發布結果由封包／發布程序記於包外。',
        f'最終 Master SHA-256：`{master_hash}`。',f'原生場景報告 SHA-256：`{native_hash}`。',
        '本文引用實際構建、導出與製作記錄；沒有裝置 FPS 跑分、原片逐幀金光還原或全場景任意移動零穿模宣稱。',
        '## 歷史原始製作記錄','以下段落只描述其標示版本，不能作為 V7 的數字或完成狀態。']
    for path in sorted((ROOT/'history').glob('*/PROGRESS.md')):
        if path.parent.name.lower()=='v7':continue
        progress_lines.extend(['### 歷史 '+path.parent.name.upper(),path.read_text(encoding='utf-8')])
    progress.write_text('\n\n'.join(progress_lines)+'\n',encoding='utf-8')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    # Match the client's stated release date and package inventory. Production
    # records retain their own actual UTC timestamps; host timezone conversion
    # must not silently change this user-facing release identity.
    parser.add_argument('--released-date',default='2026-12-01')
    args=parser.parse_args()
    paths={'native':'native_scene_v7.json','canopy':'reports/v7/canopy_v7.json','interior':'reports/v7/interior_v7.json',
           'runtime':'reports/v7/runtime_asset_report.json','media':'render_production_v7.json','navigation':'reports/v7/navigation_build.json'}
    native=load(paths['native']);canopy=load(paths['canopy']);interior=load(paths['interior']);runtime=load(paths['runtime']);production=load(paths['media'])
    manifest=load('runtime/runtime_manifest.json');controls=load('scripts/environment_controls.json')
    navigation=load('runtime/navigation.json',False);nav_report=load(paths['navigation'],False)
    viewer=load('reports/v7/viewer_implementation.json',False);route=load('reports/v7/camera_route_v7.json',False)
    proportions=load('proportions_v7.json')
    copy_research();research=load('references/reference_mapping_v7.json');preserve_history()
    master_hash=digest(ROOT/'SkyTree_Master.blend');native_hash=digest(ROOT/paths['native'])
    if runtime.get('source_master_sha256')!=master_hash:
        raise RuntimeError('The V7 export report is not from the current Master; wait for the final export before documenting these counts.')
    media,excluded=completed_media(production,master_hash,native_hash)
    q=runtime['qualities'];extents=canopy_extents(canopy)
    main_keys=[m for m in media if m.get('main_delivery_key') and m.get('width')==1920 and m.get('height')==1080]
    presets=[m for m in media if m.get('kind')=='preset']
    videos=[m for m in media if m.get('media_type')=='video']
    eightk=[m for m in media if m.get('width')==7680 and m.get('height')==4320]
    walk=next((m for m in videos if 'FirstPerson_Walk' in m['file']),None)
    state_videos=[m for m in videos if any(x in m['file'] for x in ('DayNight','Seasons','SpecialLights'))]
    completed={'release_version':'V7','date':args.released_date,'timezone':'America/Los_Angeles',
      'source_report':paths['media'],'source_blend_sha256':master_hash,'native_scene_sha256':native_hash,
      'completed_media_count':len(media),'main_1080p_keys':[m['file'] for m in main_keys],
      'preset_comparisons':[m['file'] for m in presets],
      'videos':[{k:m[k] for k in ('file','engine','width','height','duration_seconds','fps','rendered_frames','sourceframe_range','playback_source_phase_speed') if k in m} for m in videos],
      'native_8k_stills':[m['file'] for m in eightk],
      'highest_recorded_process_rss_mib':max((m.get('peak_process_rss_mib',0) for m in media),default=0),
      'excluded_media_records':excluded,
      'production_scope':'Only completed existing V7 files matching both final Master and native report hashes; production records, not acceptance or device FPS tests.'}
    write('reports/v7/completed_delivery_media.json',completed)
    issues=issue_records(canopy,runtime,completed)
    changes=[issue['fix'] for issue in issues]
    changes.append(f"完成媒體：{len(main_keys)} 張 1920×1080 主視角、{len(presets)} 張預設對比、{len(videos)} 段影片、{len(eightk)} 張原生 8K 靜圖；下表只列本版實際完成項目。")
    notes={'schema_version':'1.0','version':'V7','title':TITLE,'released_date':args.released_date,'release_timezone':'America/Los_Angeles',
      'status':'implemented','summary':'回復指定的 V5 葉片形狀與常態材質，補足主分叉以下的連續低冠；室內依《誰動了神奇筆》同集三張原圖重建，全部主樹葉片可切換金色發光。',
      'changes':changes,'issues':issues,'known_limitations':LIMITATIONS,
      'completed_delivery_media':'reports/v7/completed_delivery_media.json','method_research':'references/REFERENCE_RESEARCH_V7.md',
      'source_blend_sha256':master_hash,'native_scene_sha256':native_hash,
      'evidence_policy':'Actual construction/export/media records; no new film golden-state frames, universal FPS, whole-scene zero-intersection or official floor-plan claim.'}
    write('release_notes_v7.json',notes)
    write_reference_mapping(research,canopy,interior,master_hash,native_hash,extents)
    current_controls_path=write_current_controls(controls,native,route,canopy)

    # Every numeric table below is drawn from completed artifacts/records.
    quality_rows=[];budget_rows=[];detail_rows=[];portrait_rows=[]
    for quality,label in LABELS.items():
        whole=q[quality]['whole_model'];spec=manifest['qualities'][quality];selection=q[quality].get('source_selection',{})
        leaf_count=selection.get('retained_leaves',q[quality].get('leaf_instances',spec.get('leaf_instances')))
        quality_rows.append([label,fmt(whole['triangles']),fmt(leaf_count),fmt(whole['bytes']),fmt(whole.get('mesh_nodes')),fmt(whole.get('draw_primitives'))])
        budget_rows.append([label,fmt(spec.get('pixel_cap')),str(spec.get('target_fps','未記錄'))+' fps 目標',str(whole.get('texture_resolution','未記錄'))+' px'])
        coverage=q[quality].get('leaf_coverage',{})
        detail_level=q[quality].get('detail_tier')
        detail_desc={0:'完整家具體積、石地、肖像、主要沙發圖樣、盆栽葉',
                     1:'加上扶手內面、門墊內面與植物莖',
                     2:'加上細小書頁筆畫、櫃把手、桌椅內嵌面與沙發布點',
                     3:'保留最高幾何細節；不新增沒有原圖依據的家具內容'}.get(detail_level,'詳見實際報告')
        detail_rows.append([label,detail_desc,fmt(selection.get('minimum_leaves_per_group')),fmt(selection.get('house_clearance_limited_leaf_growth',0))])
        portrait_rows.append([label,fmt(whole.get('embedded_portrait_textures')),str(whole.get('portrait_texture_resolution','未記錄'))+' px'])
    layer_rows=[]
    layer_names={'fork_cover':'沿主叉下延的覆蓋層','trunk_collar':'主幹周圍的低冠',
                 'inner_fork_bridge':'內部叉枝之間的橋接層','trunk_fork_transition':'低冠接往主叉的錯落過渡',
                 'primary_surface_lower':'主枝下段外表面完整短梢','primary_surface_upper':'主枝上段外表面完整短梢'}
    for layer,data in extents['layers'].items():
        box=data['bounds_m'];layer_rows.append([layer_names.get(layer,layer),data['patches'],fmt(data['leaves']),f"{box[0][2]:.3f}–{box[1][2]:.3f} m"])
    params=native.get('environment_parameters',{})
    descriptions={
      'time_of_day':'太陽／月亮方向、天空、主光、環境亮度與星光',
      'season_phase':'0／1 春、0.25 夏、0.5 秋、0.75 冬；相鄰季節連續混合',
      'cloud_amount':'雲體、全天空陰雲混合與直射光衰減',
      'fog_density':'環境體積散射密度',
      'rain_amount':'室外降雨可見度；保留建築排除區',
      'snowfall_amount':'降雪量；與表面覆雪獨立',
      'snow_cover':'葉面上向覆霜與保留的屋頂／根部／地面雪層',
      'wind_strength':'枝群、葉尖和草的分層微風，並關聯雲與降水',
      'wind_direction':'Blender 世界 XY 平面方向，單位度',
      'special_light_mix':'全部主樹原冠與低冠的金色轉換；同步實燈與 Glare 閾值',
      'special_light_strength':'金色葉面 Emission 與同步實燈強度；0 可保留金色而不發光',
      'preview_quality':'原生雲／降水預覽細節，與網頁四檔和渲染採樣分開',
      'wetness':'雨後地面濕潤，可獨立於降雨量保留',
    }
    param_rows=[[f'`{name}`',f"{fmt(info['min'])}—{fmt(info['max'])}",fmt(params.get(name,info['default'])),descriptions.get(name,info['description'])] for name,info in controls['parameters'].items()]
    for name,description in [('illustration_finish','原生 3px Kuwahara 混合，0 繞過；不改幾何或 GLB'),('surface_noise_filter','Diffuse Color／Normal 引導的原生雙邊濾波混合，0 繞過')]:
        if name in params:param_rows.append([f'`{name}`','0—1',fmt(params[name]),description])
    preset_rows=[]
    for item in controls['presets']:
        p=item['parameters'];name=item['name'];note='設計擴展'
        if name=='Film_Base':note='本版基準；名稱沿用，不代表逐鏡復刻'
        if name=='Film_LightsOn':note='全部主樹葉片金色發光；原片細節待核驗'
        preset_rows.append([f'`{name}`',native['presets'].get(name,item['frame']),fmt(p['time_of_day']),fmt(p['season_phase']),note])
    native_rows=[[label,fmt(native.get(key))] for label,key in [('Blender','blender_version'),('物件數','objects'),('網格物件數','mesh_objects'),('按物件累計網格多邊形','mesh_instance_polygons'),('唯一網格多邊形','unique_mesh_polygons'),('主樹葉片','leaf_count')]]
    dimension_rows=[]
    for label,key in (('全樹：木質結構＋葉冠','whole_tree_geometry'),('僅葉冠','foliage_only')):
        bounds=proportions['runtime_geometry_by_quality']['ultra'][key]
        dimension_rows.append([label,fmt(bounds['width_x_m']),fmt(bounds['depth_z_m']),fmt(bounds['vertical_extent_y_m']),
            f"{bounds['lowest_elevation_y_m']:.3f}–{bounds['highest_elevation_y_m']:.3f}"])
    dimension_status={'original_design_parameter':'原始工程設定','inherited_V5_record':'沿用 V5 接口記錄',
                      'V7_authored_surface':'本版構建標高','current_navigation_setting':'本版導航設定'}
    engineering_rows=[[row['part'],fmt(row['value_m']),fmt(row['relative_to_eye_height'])+'×',
        dimension_status.get(row['status'],row['status'])] for row in proportions['engineering_parameters']]
    control_gold=canopy['golden_state'];glare=control_gold.get('native_glare') or {}
    golden_materials=control_gold.get('materials',[])
    gold_emission=golden_materials[0].get('emission_strength_at_special_strength1') if golden_materials else None
    native_walk=native.get('walk_frames',[5001,7400]);native_fps=native.get('fps',60)
    walk_text=(f"已完成漫遊影片為 **{walk['duration_seconds']} 秒、{walk['width']}×{walk['height']}、{walk['fps']} fps**，包含 **{walk['rendered_frames']} 張實際渲染畫面**。"
               if walk else '目前媒體紀錄尚無與最終工程身份一致的完成漫遊影片；不將製作目標列作成品。')
    if walk and walk.get('engine')=='BLENDER_WORKBENCH':walk_text+=' 它使用 Workbench 材質色與實際幾何展示路線，不展示完整原生光照。'
    production_text=(f"最高已記錄製作程序 RSS 為 **{completed['highest_recorded_process_rss_mib']:.2f} MiB**；這是製作程序記錄，不能換算成手機記憶體或即時 FPS。" if completed['highest_recorded_process_rss_mib'] else '本次沒有可引用的製作程序記憶體記錄。')
    batching=q['standard'].get('foliage_batching',{})
    batch_selection=q['standard'].get('source_selection',{})
    shoot_sources=batching.get('single_shoot_sources_batched',batch_selection.get('single_shoot_sources_batched'))
    shoot_batches=batching.get('single_shoot_leaf_batches',batch_selection.get('single_shoot_leaf_batches'))
    batching_text=(f"新增的 **{shoot_sources} 個單短梢來源**在實際 PC 普通輸出中合為 **{shoot_batches} 組葉片批次**，依所屬主枝與上／下段分組；葉數、整葉法線及分檔保留規則不因批次合併改變。" if shoot_sources is not None and shoot_batches is not None else '新增單短梢按所屬主枝與上／下段合併導出，實際批次數以四檔報告為準。')
    sources_path='references/sources.json' if (ROOT/'references/sources.json').is_file() else 'references/'
    readme=f'''# {TITLE}

**本地查看構建模型：開啟 [SkyTree_Local_Viewer.html](SkyTree_Local_Viewer.html)。** 單檔 HTML 內嵌本版手機四分區、導航與全冠金色切換，不依賴 CDN 或在線資產。桌面以 WASD／滑鼠移動，手機使用搖桿與拖曳轉頭。

完整四檔本地網站在解壓後包根目錄執行：

```bash
python3 site_source/scripts/serve_local.py --package . --version V7 --port 8765
```

開啟 [http://127.0.0.1:8765/](http://127.0.0.1:8765/)；直接模型頁是 [viewer.html](http://127.0.0.1:8765/viewer.html)。單檔 HTML 只內嵌手機檔；PC 普通、高、超高使用完整本地網站或[公開網站]({SITE})。`Ctrl-C` 可停止本地服務。

完整可編輯工程是 **[SkyTree_Master.blend](SkyTree_Master.blend)**。製作版本 **Blender {native['blender_version']}**，保存渲染器 **{native['render_engine']}**，預設輸出 **{native['default_output'][0]}×{native['default_output'][1]}**，原生時間線 **{native_fps} fps**。這些是工程設定，不是即時 8K60 裝置實測。

## 1. 本版的三項修正

{notes['summary']}

### 保留 V5 葉型，讓同種葉層往下接到主幹

本版從實際 V5 工程開始。原有 **{canopy['preserved_original_leaf_count']:,} 片葉片**的幾何、折疊形狀、閉合厚度、原平滑法線及常態材質輸出保留；新下層直接複用相同 V5 葉片與短枝原型，沒有另換成不同的葉型。原 V5 葉片是本專案資產，不等於已由電影證明的官方微觀葉型。

新增 **{canopy['added_leaf_count']:,} 片葉**，分為 **{canopy.get('added_full_branch_patch_count',canopy['added_patch_count'])} 個完整枝群**與 **{canopy.get('added_single_shoot_patch_count',0)} 個完整短梢**，全主樹共 **{canopy['total_main_tree_leaf_count']:,} 片葉**。新增覆蓋包含主幹低冠、下延過渡及原輪廓內的叉枝橋接；整枝高度和輕微傾角錯開。可見大木枝的外側／下側另有短梢，位置從原主枝軸線投射到現有木質幾何的實際表面，再連回真實支撐，避免只把葉加在木枝背後。下表是實際構建時各新增層的葉片標高，Blender Z 向上，單位米：

{table(['新增層','區域數','葉片數','葉片標高範圍'],layer_rows)}

這些數字描述低冠的實際幾何範圍，不把樹高寫成冠幅，也不代表輪廓內每個像素都不透空。新枝組保留與主幹的支撐連接；樹屋、窗面、屋頂及入口避讓使用當前建築的實際評估幾何與變換。它是建置規則，不是全場景任意移動的零穿模認證。詳見 [冠層報告]({paths['canopy']})。

### 室內回到同一集的原作家具關係

主活動室依 **CCTV《誰動了神奇筆》TV007、TV008、TV009**，時間碼分別為 **01:24.00、01:34.00、01:39.00**。這三張同集畫面支持棕褐圓扶手沙發、左側展示櫃、中央厚木桌、桌後綠椅、深青框暗色板面、右側低邊櫃及暖灰褐石板地面。桌面與櫃面只保留該組畫面支持的少量主要物件；材質和背面厚度由本專案製作。

既有 **V5 圓形樹腔、外部門窗與入口接口保留**；把這組電視動畫室內接入電影外部語言的巨樹，是明示的工程適配。家具背面、精確尺寸、圓牆上的布置和可行走空間屬空間推定，不能稱為官方電影完整戶型。A16、A19–A21、TV010–TV012 和 FM010 各自保留版本來源，不拼成同一個已證實房間。詳見 [室內報告]({paths['interior']})、[本版參考研究](references/REFERENCE_RESEARCH_V7.md)與[逐部件映射](references/reference_mapping_v7.json)。

室內的四幅小肖像是本專案依畫面位置製作的可編輯示意圖樣，不是把原片人像截圖貼上牆，也不主張已確認畫中人物身份。原作三張圖沒有提供完整可見吊燈設計，本版移除先前新增的吊燈外形；兩盞 Area Light 用於工程照明，網頁僅把這兩個位置近似為局部點光，沒有把它們宣稱成有原片依據的裝飾燈具。

### 全部主樹葉片的金色發光

`ENV_Control.special_light_mix` 從 0 到 1 連續切換**整個原樹冠與新增低冠**：0 使用原 V5 常態材質，1 使用有深淺層次的金黃色葉面與發光。主幹、家具和房屋保持自身材質身份。`special_light_strength` 控制葉面發光與同步燈光；強度 0 時可以只保留金色。

原生實作在強度 1 時葉片 Emission 為 **{fmt(gold_emission)}**，另有 **{len(control_gold.get('new_synchronized_area_lights',[]))} 盞同步 Area Light** 讓主幹及附近地面產生相應直接受光。舊小燈是次要裝飾。鏡頭輝光使用 Blender 4.3 的 Glare，閾值由常態 **{fmt(glare.get('threshold_at_mix0'))}** 過渡至金光狀態 **{fmt(glare.get('threshold_at_mix1'))}**，以保留葉片輪廓；沒有使用已移除的 Eevee Bloom 屬性，也沒有把提高 Emission 當成 Eevee 完整間接光照。

> {SPECIAL_NOTICE}

本次新增特殊狀態原片幀為 **0 張**。全冠金光是使用者明確指定的重建；二手情節條目只用於定位，不證明金色細節、原片時段或亮起節奏。沒有加入未獲原片支持的實體花瓣、花苞或粒子來冒充證據。

## 2. 檔案和功能入口

| 需求 | 檔案／入口 | 實際範圍 |
| --- | --- | --- |
| 單檔離線探索 | `SkyTree_Local_Viewer.html` | 手機資產、四區載入、簡化導航、漫遊與全冠金色切換 |
| 四檔即時查看 | 本地／公開 `viewer.html` | 手機、PC 普通、高、超高的實際資產與相同金冠控制 |
| 完整編輯與原生變化 | `SkyTree_Master.blend` | 可編輯幾何、材質、晝夜、四季、天氣、金光、相機與動畫 |
| 匯入其他軟體 | `exports/SkyTree_*.glb` | 對應畫質的基準幾何、相容材質與內嵌資源 |
| 重建網站 | `site_source/` | 完整頁面、實際 `demo.html`、查看器源碼、Worker 及構建／上傳／本地服務工具 |

網站需要支援 WebGL 2 的瀏覽器。正常打開已交付成品不必跑構建腳本、購買外掛或下載外部資產。

### Blender 開啟與 GLB 匯入

1. `.blend` 使用 **File > Open**；需要個別集合時可用 **Append**。
2. `.glb` 使用 **File > Import > glTF 2.0**。`SkyTree_Base.glb` 是 **PC 普通**的 `Film_Base`、第 1 幀基準匯出。
3. 預設相機是 **`{native.get('default_camera','FP_Start')}`**，預設幀 **{native.get('default_frame',1)}**。保存的視口使用 SOLID 材質色以降低編輯負擔；完整光照看 Rendered，Material Preview 使用工程燈光時需開啟 Scene World／Scene Lights。
4. 預設場景、已保存預設和原生簡單表達式驅動不依賴全局啟用 Python 自動執行。構建腳本是復現工具，不代替現成模型。

GLB 沒有完整保存 Blender 世界天空、程序化節點、體積、風動、四季控制或全部材質動畫。Web 的金冠切換由包內查看器程式實現，使用整冠材質變化和有界暖光近似；它不是原生 Area Light、GI、體積輝光或完整天氣系統。完整功能以 `.blend` 為準。

GLB 依實際材質基色和粗糙度類型，加上本專案製作的溫和通用表面紋理輸出。四幅肖像另用與原生節點相同的橢圓形狀、順序與顏色製作對應 PNG 並內嵌；其他程序字畫、布料及色塊圖樣沒有逐項完整烘焙，部分細節在網頁以相容基色呈現。完整原生材質仍在 `.blend`。

## 3. 四檔資產與細節取捨

{table(['畫質','實際三角面','保留主樹葉片','完整 GLB 位元組','網格節點','材質 primitive'],quality_rows)}

`primitive` 是導出檔中的材質繪製單元數，不是實測 GPU draw call 或 FPS。所有檔位保留完整場景輪廓、門窗、主要家具和 V5 閉合葉形；葉片按穩定短枝群選取完整葉片，不任意刪去單葉三角面。新增低冠採更高最低保留比例；低檔小幅放大保留葉片時，仍受本版實測建築避讓體積限制。

{table(['畫質','畫布像素上限','更新目標','非葉材質紋理邊長'],budget_rows)}

{table(['畫質','實際內嵌肖像貼圖數','肖像貼圖邊長'],portrait_rows)}

主樹葉片不套用新葉脈貼圖或另一種法線造型；材質表面細節以本版原生值和導出規則為準。手機保留基本家具、厚度和支撐，較高檔補充可見接合、曲面細分與細小物件；非葉材質紋理解析度分檔。`v7_detail_tier` 的實際選擇、幾何減量與整葉生長限制記錄於 [四檔報告]({paths['runtime']})。

{table(['畫質','室內細節分檔','短梢群最低保留葉數','因建築避讓而限制擴葉的葉數'],detail_rows)}

這裡的最低葉數是完成導出中的實際最小值；原生已為建築避讓刪除部分葉片的小短梢，其原始葉數也可能少於 14。它不是把每組都削到同樣片數，完整來源、保留比例和每檔放大規則另列於導出報告。

{batching_text} 原生可編輯的短梢物件數和最終 Web 繪製批次數分開記錄。

網頁使用四區 `core / interior / courtyard / distant`、空間批次、視錐與距離裁剪、按距離載入／釋放，以及像素預算調整。首頁由使用者點擊載入 3D；頁面隱藏時暫停更新。這些機制降低無用負荷，但不等於在每一支手機上實測流暢。超高檔畫布像素預算約為 4K 級，並不是網頁 8K。

## 4. 第一人稱與原生漫遊

主線是外圍小路接近巨樹、停留看冠、繞入口、進入主活動室、從中央桌右側通道觀察並回到院落。原生 `FP_Start` 漫遊範圍 **{native_walk[0]}–{native_walk[1]}**，時間線 **{native_fps} fps**、約 **{fmt(native.get('walk_seconds',40))} 秒**；沒有明顯頭部晃動。路線與停留點見 [相機路線記錄](reports/v7/camera_route_v7.json)。

{walk_text} 原生約 40 秒路線可被壓縮至 20 秒製作影片；影片的 12 fps、原生 60 fps 時間線和即時更新目標是不同指標，沒有以重複幀或 AI 補幀宣稱實際渲染 60 fps。

在 Blender 中可用 **View > Navigation > Walk Navigation / Fly Navigation**，或搜尋 `Walk Navigation`。WASD 移動，滑鼠轉頭；Walk 偏好設定可調眼高、重力與移動速度。工程眼高初值為 **{fmt(navigation.get('eye_height',1.6))} 米**，只是工程設定。Walk／Fly 是視口導航，不是遊戲角色碰撞控制器。

網頁另有單層高度場與固定障礙導航；移動、觸控、觀景和漫遊共用該資料。四組上部樹屋目前是可查看的完整殼體，沒有承諾可步行上樓的連續路線。導航資料與本版構建條件見 [navigation.json](runtime/navigation.json)及[導航記錄]({paths['navigation']})。

## 5. 原生環境控制與十個預設

選取 `ENV_Control`，在 Object Properties 的 Custom Properties 編輯。動畫屬性可右鍵插入關鍵幀；製作自己的動畫時先複製目前 Action，避免直接改寫保存的演示。`ENV_PRESET__*` 和 `ENV_Timeline_All_States` 為已保存原生動作。切到下列幀即可回到對應狀態：

{table(['預設','幀','時刻／小時','季節相位','依據'],preset_rows)}

Film_LightsOn 的展示時段是工程選擇，不宣稱電影一定在該時刻點亮。十個預設的完整參數和本版路線記於 [environment_controls_v7.json]({current_controls_path})，V7 金光參數的最新作用如下表及本版冠層報告所述。根目錄 `scripts/environment_controls.json` 保留歷史配置，不能用其舊路線或舊燈點說明替代本版記錄。

{table(['參數','範圍','保存預設值','實際作用'],param_rows)}

連續演示：晝夜 **2501–3101**、四季 **3251–3851**、全冠金光 **4001–4601**、雨至雨後 **7501–8101**。春夏秋冬共用同一樹幹、道路、房屋和穩定葉群。原生 `preview_quality` 管理雲／降水細節，與 Web 四檔資產及渲染樣本數分開。

保存工程中的表面濾波與 Kuwahara 只處理實際渲染像素，沒有改變模型幾何，也不套用到 GLB／Web。它們可能柔化微小表面細節；可把 `surface_noise_filter` 與 `illustration_finish` 設為 0 繞過。實際媒體採用的引擎、採樣、濾波和降噪方式均由製作紀錄列出。

## 6. 實際完成的預覽

以下條目均由最終本版 `.blend` 實際渲染或由其完成原圖生成縮圖，並且同時匹配最終 Master 與原生場景記錄的 SHA-256；不將舊版、未完成動畫或計畫項目混入。

目前列入 **{len(main_keys)} 張 1920×1080 關鍵視角、{len(presets)} 張同機位預設對比、{len(videos)} 段影片、{len(eightk)} 張原生 8K 靜圖**。六個主視角的設計內容是接近樹、入口、主室內、全景、低冠、全冠金色；實際完成項目以表格為準。

{table(['完成檔案','實際規格','渲染方式'],media_rows(media)) if media else '尚無符合最終來源身份的完成媒體條目。'}

三種變化影片分別顯示晝夜、四季和全冠金光的真實動畫，實際數量為 **{len(state_videos)}**。8K 是 **7680×4320 靜圖**；如採分塊產出，像素來自 16 個實際相機視錐渲染，再原尺寸裁切拼接，沒有升頻或 AI 生成。Workbench 結構圖與 Cycles／Eevee 光照圖用途不同；分塊白天圖可能只在該製作過程暫停寬範圍 Glare，以降低拼縫差異，Master 不被改寫。具體限制見各媒體條目的 `glare_tile_margin_note`。

{production_text} 既有硬體／製作條件記錄若包含於包內，只代表當時主機；本輪沒有重新硬體盤點或使用者裝置跑分。詳細時間與來源身份見 [render_production_v7.json]({paths['media']})。

## 7. 原生工程與工程尺度

{table(['項目','實際構建記錄'],native_rows)}

所有尺寸使用米。Blender Z 向上；glTF／GLB Y 向上，轉換為 `(x, y, z) → (x, z, −y)`。下表讀取本版 **Ultra GLB 的實際 POSITION 幾何極值**；冠幅是兩個水平尺寸，垂直跨度另外列出：

{table(['實際幾何範圍','水平 X 寬／m','水平 Z 深／m','垂直 Y 跨度／m','標高下緣–上緣／m'],dimension_rows)}

主幹名義直徑、門高、道路寬和角色眼高是工程設定，不是原作官方尺寸。相對眼高比例由同一組米制設定計算：

{table(['工程項目','米','相對眼高','記錄性質'],engineering_rows)}

具體來源及各畫質邊界見 [proportions_v7.json](proportions_v7.json)。不同留葉檔位的葉冠極值可能略有差異，建築和道路位置共用同一工程。歷史 `proportions_v5.json` 僅代表 V5 的測量範圍，不冒充 V7 全樹重新量測；幾何極值也不是任意移動的碰撞驗收結果。

集合保留 `REF`、`TREE_STRUCTURE`、`TREE_FOLIAGE`、`TREEHOUSE`、`INTERIOR`、`TERRAIN_PATHS`、`PROPS`、`ENV_SKY_WEATHER`、`SPECIAL_LIGHTS`、`CAMERAS`、`CONTROLS` 等功能分工。參考圖不進入最終渲染。重複物件與導出批次保留實際來源，GLB 減量不覆寫原生工程。

## 8. 參考資料與證據等級

原始素材包的 **52 張電影／電視動畫圖片與原始 sources.json 完整保留**，原有影視證據中的遊戲圖片為 0。本次 V7 追加的是研究／映射說明，**沒有新增經核對的電影特殊狀態幀**。圖片編號、作品、集名、來源、時間碼、原解析度及雜湊保持可回查。

| 類別 | 本版用途 | 界限 |
| --- | --- | --- |
| 畫面直接可見 | FM001 的巨冠／環境語言；TV007–TV009 的家具外形、顏色和相對位置 | 不能證明看不見的背面、官方米制尺寸或精確完整戶型 |
| 空間推定 | V5 圓形樹腔、門窗接合、三維背面、通行尺寸 | 清楚記為工程適配 |
| 設計擴展 | 下延葉層、晝夜／天氣／四季演示、使用者指定全冠金光 | 不冒充電影逐幀設計 |

- [完整原始來源索引]({sources_path})
- [本版來源研究](references/REFERENCE_RESEARCH_V7.md)
- [本版逐部件映射](references/reference_mapping_v7.json)
- [原始索引相關條目原樣節錄](references/original_reference_subset_v7.json)
- [完整主映射](reference_manifest.json)與[V7 實作補充](references/reference_manifest_v7_addendum.json)
- [電影主樹報導](https://ent.sina.com.cn/m/c/2015-01-06/22074269095.shtml)
- [CCTV《誰動了神奇筆》](https://tv.cctv.com/2013/11/14/VIDE57V0FMQWjKlDK5G0WKrD131114.shtml)

低清原圖只用於比例、配置和色彩判讀，沒有把角色、字幕、台標、水印或透視變形烘進家具、樹皮或牆面。V7 使用的三維幾何、程序材質與導出表面資料均標記為本專案製作。包內舊研究文件代表其歷史版本，不是 V7 室內新增裝飾的依據。

## 9. 復現、依賴與完整網站

已有成品可直接打開。需要重建時，從實際 V5 檢查點開始，順序為原葉低冠與金光、同集室內及路線、導航、四檔導出、媒體、文檔和封包：

```bash
blender -b checkpoints/00_V5_Original.blend -t 8 --python-exit-code 1 -P scripts/v7/integrate_v7.py -- --stage all
blender -b SkyTree_Master.blend -t 8 --python-exit-code 1 -P scripts/v7/produce_navigation.py
blender -b SkyTree_Master.blend -t 8 --python-exit-code 1 -P scripts/v7/export_runtime.py
python3 scripts/create_local_viewer.py
python3 scripts/v7/write_geometry_records.py
python3 scripts/v7/run_media_queue.py --job all
blender -b SkyTree_Master.blend -t 8 --python-exit-code 1 -P scripts/v7/produce_structure_views.py -- --threads 8
python3 scripts/v7/make_web_thumbnails.py
python3 scripts/v7/write_release_docs.py
```

完整製作使用 Blender 4.3.2、Python 與影片編碼用 FFmpeg；部分派生縮圖／拼接工具使用 Pillow。這些是復現工具依賴，不是打開 `.blend`、`.glb` 或已內嵌 HTML 的必備安裝。可打包資源已保留於工程／匯出內，其他依賴使用包內相對位置，不需要付費外掛或運行時在線資產。

`site_source/` 收入重建整個下載站所需的頁面、查看器程式、實際離線 `demo.html`、Worker、來源清單、發布 metadata 工具及本地服務腳本；沒有登入密鑰或私人憑證。服務外層完整 ZIP 可選：

```bash
python3 site_source/scripts/serve_local.py --package . --version V7 --port 8765 --current-zip /absolute/path/SkyTree_Blender_Complete.zip
```

ZIP 不遞迴包含自己。`SHA256SUMS.txt` 與 `file_manifest.json` 排除自指雜湊，整個 `SkyTree_Blender_Complete.zip` 的大小與 SHA-256 在最終封包後記於包外和公開下載頁。

本版 Master SHA-256：`{master_hash}`。原生場景記錄 SHA-256：`{native_hash}`。文檔生成不會修改這兩個來源檔案。

## 10. Release 歷史與已知邊界

完整變更原因與預防規則見 [CHANGELOG.md](CHANGELOG.md)和[release_notes_v7.json](release_notes_v7.json)。歷史固定版本下載保留：[V3]({SITE}/releases/v3/SkyTree_Blender_Complete.zip)、[V4]({SITE}/releases/v4/SkyTree_Blender_Complete.zip)、[V5]({SITE}/releases/v5/SkyTree_Blender_Complete.zip)、[V6]({SITE}/releases/v6/SkyTree_Blender_Complete.zip)。舊說明與舊預覽只代表各自版本；是否內嵌歷史 ZIP 以本包檔案清單為準，未內嵌版本需要公開下載。

{bullets(LIMITATIONS)}

Blender 官方用法：[Walk／Fly](https://docs.blender.org/manual/en/4.3/editors/3dview/navigate/walk_fly.html)、[資源打包](https://docs.blender.org/manual/en/4.3/files/blend/packed_data.html)、[glTF／GLB](https://docs.blender.org/manual/en/4.3/addons/import_export/scene_gltf2.html)。具體功能、完成媒體及數值以本版實際工程與構建紀錄為準。
'''
    (ROOT/'README.md').write_text(readme,encoding='utf-8')
    historic_path=ROOT/'history/v6/CHANGELOG.md'
    historic=historic_path.read_text(encoding='utf-8') if historic_path.is_file() else ''
    changelog='# 天空樹 · Release 紀錄\n\n## V7 · '+args.released_date+'（America/Los_Angeles）\n\n'+notes['summary']+'\n\n'+bullets(changes)+'\n\n'
    for issue in issues:
        changelog+='### '+issue['id']+' · '+issue['title']+'\n\n**問題與原因：** '+issue['problem']+' '+issue['cause']+'\n\n**本版實作：** '+issue['fix']+'\n\n**後續規則：** '+issue['prevention']+'\n\n'
    changelog+='### 已知邊界\n\n'+bullets(LIMITATIONS)+'\n\n---\n\n## 歷史原始紀錄\n\n'+historic
    (ROOT/'CHANGELOG.md').write_text(changelog,encoding='utf-8')
    write_release_meta(args.released_date,native,canopy,interior,runtime,completed,master_hash,native_hash,paths)
    print(json.dumps({'version':'V7','documentation_written':True,'master_sha256':master_hash,'native_scene_sha256':native_hash,
        'completed_media':len(media),'main_keys':len(main_keys),'presets':len(presets),'videos':len(videos),'native_8k':len(eightk),
        'original_v5_leaves':canopy['preserved_original_leaf_count'],'new_leaf_count':canopy['added_leaf_count'],
        'quality_triangles':{key:q[key]['whole_model']['triangles'] for key in LABELS}},ensure_ascii=False))


if __name__=='__main__':main()
