"""Combine completed per-job production records; does not render or test files."""
import json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
items={};notes=[]
for p in sorted((ROOT/'reports/v4').glob('media_*.json')):
 data=json.loads(p.read_text())
 for item in data.get('items',[]):items[item['file']]=item
 for note in data.get('notes',[]):
  if note not in notes:notes.append(note)
report={'version':'V4','source_blend':'SkyTree_Master.blend','blender_version':'4.3.2','items':[items[k] for k in sorted(items)],'notes':notes}
(ROOT/'render_production_v4.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
conditions_path=ROOT/'production_conditions.json'
if conditions_path.is_file():
 old=json.loads(conditions_path.read_text())
 if old.get('release_version')=='V3':
  historical=ROOT/'history/v3/production_conditions.json';historical.parent.mkdir(parents=True,exist_ok=True)
  if not historical.exists():shutil.copyfile(conditions_path,historical)
conditions={'release_version':'V4','blender_version':'4.3.2','source_animation_fps':60,'saved_render_engine':'BLENDER_EEVEE_NEXT','saved_output_dimensions':[7680,4320],'native_scene_report':'native_scene_v4.json','export_report':'export_stats_v4.json','production_reports':['render_production_v4.json'],'completed_media':report['items'],'rendering_device':'Cycles CPU; Workbench offscreen rendering','production_process_threads':6,'software_rasterizer_thread_limit':4,'denoising':False,'hardware_inventory':'Not repeated, following the requested no-preflight workflow; no hardware-dependent runtime FPS is inferred.','incomplete_attempts':[{'job':'simultaneous Eevee key images and single-frame Workbench 8K','exit_code':137,'result':'Interrupted by execution environment; no deliverable from these attempts.'},{'job':'serial Eevee key images','exit_code':130,'result':'Stopped after remaining on sample 1/32; replaced with actual Cycles CPU renders.'}],'rendering_decisions':['Native 8K structural image uses sixteen overlapping camera-frustum tiles, cropped and pasted without resizing.','Media production is sequential to bound memory use.','All video frames are rendered from native animation; no image interpolation or AI-generated frames.'],'performance_scope':'Actual production counts, durations and process memory only; a saved 8K output and 60fps timeline are not a real-time 8K60 performance measurement.'}
conditions['superseded_working_stage']='Initial V4 images before the final primary-branch-tip polish are working-stage material, not current delivery previews. The source model checkpoint is checkpoints/08_V4_Before_Branch_Tip_Polish.blend. Final key views use Workbench material-color rendering; environment states and transitions use Cycles CPU.'
conditions_path.write_text(json.dumps(conditions,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'completed_items':len(items),'images':sum(i['media_type']=='image' for i in items.values()),'videos':sum(i['media_type']=='video' for i in items.values())}))
