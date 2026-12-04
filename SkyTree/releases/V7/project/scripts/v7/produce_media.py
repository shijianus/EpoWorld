"""Selective actual V7 media production; no Master save or environment preflight.

First production frame:
  blender -b SkyTree_Master.blend -t 6 --python-exit-code 1 -P scripts/v7/produce_media.py -- --job hero
Other jobs: key, presets, walk, states, beauty8k, structure8k. Use --key, --preset or
--state to produce one item. --max-new-frames bounds an animation production
chunk; a movie is reported complete only after its entire sequence is encoded.

Production queue uses Cycles CPU for lit images. Native source animation remains
60fps. The release walk uses 240 genuinely rendered Workbench frames, 1280x720,
12fps playback, 20 seconds; source camera animation remains 40 seconds. States:
48 genuinely rendered frames each, 640x360, 12fps, four seconds, with the
original ten-second source phase compressed. No optical-flow/AI interpolation.
Optional --output-fps 24 duplicates the actual 12fps images and says so in the
record. Optional beauty8k keeps native environment lighting in Cycles frustum
tiles at the requested sample count (release queue: 16). Optional structure8k uses Workbench frustum tiles, explicitly labelled
as material/structure rendering rather than an environment-lighting beauty.
"""

from pathlib import Path
from datetime import datetime, timezone
import argparse
import hashlib
import json
import math
import os
import resource
import shutil
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'previews_v7'
REPORT = ROOT / 'render_production_v7.json'
KEYS = {
    'approach': ('01_FirstPerson_Approach', 'V7_Approach', '第一人稱接近天空樹'),
    'entrance': ('02_Entrance_Warm', 'V7_Entrance_Warm', '入口與分叉以下的連續葉層'),
    'interior': ('03_Main_Interior', 'V7_Interior', '主要室內活動空間'),
    'overview': ('04_Environment_Overview', 'V7_Overview', 'V5葉型回復與連續低冠'),
    'canopy': ('05_Lower_Canopy', 'V7_Lower_Canopy', '從樹下觀察連續內冠與下垂葉群'),
    'golden': ('06_Golden_Canopy', 'V7_Golden_Canopy', '全部主樹葉片的金黃色發光狀態'),
}
PRESETS = ['Film_Base', 'Spring_Morning', 'Summer_Day', 'Autumn_Sunset', 'Winter_Snow',
           'Clear_Night', 'Cloudy_Day', 'Mist_Morning', 'Rain_After', 'Film_LightsOn']
STATES = {
    'daynight': ('DayNight', 2501, 3101, '實際晝夜變化'),
    'seasons': ('Seasons', 3251, 3851, '實際四季變化'),
    'special': ('SpecialLights', 4001, 4601, '全部主樹葉片金色發光：實際材質、同步燈光與輝光'),
}
SPECIAL_NOTICE = '依使用者指定的全冠金色發光重建，具體原片幀與點亮節奏待核驗。'


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def digest(path):
    hasher = hashlib.sha256()
    with Path(path).open('rb') as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            hasher.update(chunk)
    return hasher.hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.%d.tmp' % os.getpid())
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    temporary.replace(path)


def stitch_tiles(folder):
    """Host-Python path: exact paste of already rendered pixel rectangles."""
    from PIL import Image
    folder = Path(folder)
    manifest = json.loads((folder / 'tiles_manifest.json').read_text())
    if len(manifest['items']) != 16:
        raise RuntimeError('Sixteen actual production tiles are required before assembling the 8K image.')
    canvas = Image.new('RGB', (7680, 4320))
    for item in manifest['items']:
        with Image.open(folder / item['file']) as tile:
            canvas.paste(tile.crop((32, 32, 1952, 1112)), (item['column'] * 1920, (3 - item['row']) * 1080))
    canvas.save(manifest['output'], compress_level=5)
    canvas.resize((1920, 1080), Image.Resampling.LANCZOS).save(manifest['thumbnail'], compress_level=5)


class Production:
    def __init__(self, bpy, args):
        self.bpy, self.args, self.scene = bpy, args, bpy.context.scene
        if not self.scene.get('V7_Integrated'):
            raise RuntimeError('This producer requires the integrated V7 source; it never relabels a V4 render.')
        OUT.mkdir(parents=True, exist_ok=True)
        (ROOT / 'reports/v7').mkdir(parents=True, exist_ok=True)
        self.native = json.loads((ROOT / 'native_scene_v7.json').read_text())
        self.source_path = Path(bpy.data.filepath).resolve()
        try:
            self.source_name = str(self.source_path.relative_to(ROOT))
        except ValueError:
            self.source_name = str(self.source_path)
        self.source_hash = digest(self.source_path)
        self.native_hash = digest(ROOT / 'native_scene_v7.json')
        self.hardware_context = {'new_hardware_probe_performed': False}
        historical = ROOT / 'production_conditions.json'
        if historical.exists():
            previous = json.loads(historical.read_text())
            self.hardware_context.update({
                'existing_record': 'production_conditions.json',
                'recorded_release': previous.get('release_version'),
                'inventory_note': previous.get('hardware_inventory', 'No device inventory recorded.'),
                'previous_software_rasterizer_thread_limit': previous.get('software_rasterizer_thread_limit'),
            })
        self.started = time.monotonic()
        self.run_id = args.job + '_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S') + '_' + str(os.getpid())
        self.run = {'id': self.run_id, 'job': args.job, 'status': 'running', 'started_utc': utc_now(),
                    'arguments': vars(args), 'source_blend': self.source_name, 'source_sha256': self.source_hash}
        self.update_report(run=self.run)
        self.render_target_samples = 8
        self.saved = {'frame': self.scene.frame_current, 'subframe': self.scene.frame_subframe,
                      'camera': self.scene.camera, 'start': self.scene.frame_start,
                      'end': self.scene.frame_end, 'step': self.scene.frame_step}
        # This guard only sets rendering quality after native frame evaluation.
        # It is local to this production process and is removed in close().
        self.quality_handler = self._quality_guard
        bpy.app.handlers.frame_change_post.append(self.quality_handler)

    def update_report(self, item=None, run=None):
        # Independent selective jobs may finish in separate processes. The
        # short file lock preserves all completed items without running jobs in
        # parallel or probing the workstation.
        import fcntl
        lock_path = ROOT / 'reports/v7/media_record.lock'
        with lock_path.open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            data = json.loads(REPORT.read_text()) if REPORT.exists() else {'items': [], 'runs': []}
            data.update({
                'release_version': 'V7', 'version': 'V7', 'updated_utc': utc_now(),
                'blender_version': self.bpy.app.version_string,
                'source_animation_fps': self.native.get('fps', 60),
                'native_scene_report': 'native_scene_v7.json',
                'hardware_context': self.hardware_context,
                'performance_scope': 'Actual production dimensions, frame counts, process memory and elapsed times; no realtime or 8K60 guarantee.',
                'media_origin': 'Every item is rendered from the integrated V7 Blender scene. V4 files are never used as V7 images or frames.',
            })
            if item is not None:
                data['items'] = [old for old in data.get('items', []) if old.get('file') != item['file']] + [item]
            if run is not None:
                data['runs'] = [old for old in data.get('runs', []) if old.get('id') != run['id']] + [run]
            write_json(REPORT, data)
            fcntl.flock(lock, fcntl.LOCK_UN)

    def _quality_guard(self, scene, *unused):
        if scene != self.scene:
            return
        if scene.render.engine == 'BLENDER_EEVEE_NEXT' and hasattr(scene, 'eevee'):
            scene.eevee.taa_render_samples = self.render_target_samples
        elif scene.render.engine == 'CYCLES':
            scene.cycles.samples = self.render_target_samples

    def setup(self, width, height, samples, engine=None):
        s = self.scene
        engine = engine or self.args.engine
        self.render_target_samples = int(samples)
        s.render.engine = engine
        s.render.resolution_x, s.render.resolution_y = int(width), int(height)
        s.render.resolution_percentage = 100
        s.render.pixel_aspect_x = s.render.pixel_aspect_y = 1
        s.render.image_settings.file_format = 'PNG'
        s.render.image_settings.color_mode = 'RGB'
        s.render.image_settings.color_depth = '8'
        s.render.image_settings.compression = 20
        s.render.film_transparent = False
        s.render.use_file_extension = True
        s.render.use_persistent_data = True
        s.render.threads_mode = 'FIXED'
        s.render.threads = self.args.threads
        if hasattr(s.render, 'use_motion_blur'):
            s.render.use_motion_blur = False
        if engine == 'BLENDER_EEVEE_NEXT':
            if hasattr(s, 'eevee'):
                if hasattr(s.eevee, 'use_raytracing'):
                    s.eevee.use_raytracing = False
                for key, value in (('volumetric_samples', 16), ('volumetric_tile_size', '16'),
                                   ('shadow_ray_count', 1), ('shadow_step_count', 4)):
                    if hasattr(s.eevee, key):
                        setattr(s.eevee, key, value)
        elif engine == 'CYCLES':
            s.cycles.device = 'CPU'
            s.cycles.use_denoising = self.args.denoise
            if self.args.denoise:
                s.cycles.denoiser = 'OPENIMAGEDENOISE'
                s.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
                s.cycles.denoising_prefilter = 'ACCURATE'
                if hasattr(s.cycles, 'denoising_use_gpu'):
                    s.cycles.denoising_use_gpu = False
            s.cycles.use_adaptive_sampling = False
            s.cycles.max_bounces = 4
            s.cycles.diffuse_bounces = s.cycles.glossy_bounces = 2
            s.cycles.transmission_bounces = 2
            s.cycles.transparent_max_bounces = 4
            s.cycles.volume_bounces = 1
        elif engine == 'BLENDER_WORKBENCH':
            s.use_nodes = False
            s.display.render_aa = '8'
            shading = s.display.shading
            shading.light = 'STUDIO'
            shading.color_type = 'MATERIAL'
            shading.show_shadows = False
            shading.show_cavity = True
            shading.cavity_type = 'BOTH'
            shading.show_specular_highlight = False
            shading.background_type = 'VIEWPORT'
            shading.background_color = (.115, .155, .18)
            s.view_settings.view_transform = 'Standard'
            s.view_settings.exposure = 0
            for name in ('ENV_SKY_WEATHER', 'SPECIAL_LIGHTS', 'REF'):
                collection = self.bpy.data.collections.get(name)
                if collection:
                    collection.hide_render = True
        self._quality_guard(s)

    def signature(self, settings):
        value = {'source_sha256': self.source_hash, 'native_scene_sha256': self.native_hash, 'cycles_oidn_requested': self.args.denoise, **settings}
        return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()

    def completed(self, path, signature):
        if self.args.force or not REPORT.exists() or not path.exists():
            return False
        relative = str(path.relative_to(ROOT))
        data = json.loads(REPORT.read_text())
        return any(item.get('file') == relative and item.get('settings_signature') == signature
                   and item.get('actual_blender_render') and item.get('status') == 'reported_complete'
                   for item in data.get('items', [])) and path.stat().st_size > 0

    def record(self, path, item):
        item.update({
            'file': str(path.relative_to(ROOT)), 'path': str(path.relative_to(ROOT)),
            'release_version': 'V7', 'status': 'reported_complete',
            'actual_blender_render': True, 'source_blend': self.source_name,
            'source_sha256': self.source_hash, 'native_scene_sha256': self.native_hash,
            'blender_version': self.bpy.app.version_string,
            'native_source_fps': self.native.get('fps', 60),
            'file_bytes': path.stat().st_size, 'completed_utc': utc_now(),
            'threads_requested': self.args.threads,
            'peak_process_rss_mib': round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 2),
            'denoising': bool(self.args.denoise and self.scene.render.engine=='CYCLES'),
            'native_compositor_finish': self.native.get('compositor_finish') if self.scene.render.engine!='BLENDER_WORKBENCH' else {'applied':False,'reason':'Workbench material/structure rendering bypasses the native compositor.'},
            'native_surface_filter': self.native.get('native_surface_filter') if self.scene.render.engine!='BLENDER_WORKBENCH' else None,
            'denoising_note': 'Blender Cycles OpenImageDenoise CPU, color/albedo/normal passes, accurate prefilter. This cleans actual rendered pixels; it does not create scene geometry or AI concept art.' if self.args.denoise and self.scene.render.engine=='CYCLES' else 'No OIDN/OptiX denoiser. The native edge-preserving compositor is recorded separately.',
        })
        self.update_report(item=item)
        print('V7_MEDIA_COMPLETE ' + json.dumps(item, ensure_ascii=False), flush=True)

    def still(self, name, camera, frame, width, height, samples, label, kind='key', **extra):
        path = OUT / (name + '.png')
        settings = dict(camera=camera, frame=frame, width=width, height=height, samples=samples, engine=self.args.engine)
        signature = self.signature(settings)
        if self.completed(path, signature):
            print('V7_REUSE_COMPLETED_MEDIA', path.name, flush=True)
            return
        self.scene.frame_set(frame)
        self.scene.camera = self.bpy.data.objects[camera]
        self.setup(width, height, samples)
        self.scene.render.filepath = str(path)
        started = time.monotonic()
        print('V7_RENDER_STILL', name, width, height, self.scene.render.engine, samples, flush=True)
        result = self.bpy.ops.render.render(write_still=True)
        if 'FINISHED' not in result:
            raise RuntimeError('Still production did not finish: ' + name)
        elapsed = round(time.monotonic() - started, 3)
        self.record(path, {
            **settings, **extra, 'label': label, 'kind': kind, 'media_type': 'image',
            'sourceframe': frame, 'native_60fps_frame': frame,
            'render_samples': samples, 'elapsed_seconds': elapsed, 'production_seconds': elapsed,
            'settings_signature': signature, 'pipeline': 'workbench-material-structure' if self.args.engine == 'BLENDER_WORKBENCH' else 'eevee-native-environment' if self.args.engine == 'BLENDER_EEVEE_NEXT' else 'cycles-cpu-native-environment',
            'native_resolution': True, 'upscaled': False,
        })

    @staticmethod
    def runs(indices, frames):
        """Group equally spaced native frames for one persistent render call."""
        i = 0
        while i < len(indices):
            j = i
            step = frames[indices[i + 1]] - frames[indices[i]] if i + 1 < len(indices) and indices[i + 1] == indices[i] + 1 else 1
            while j + 1 < len(indices) and indices[j + 1] == indices[j] + 1 and frames[indices[j + 1]] - frames[indices[j]] == step:
                j += 1
            yield indices[i:j + 1], max(1, step)
            i = j + 1

    def movie(self, name, camera, first, last, seconds, width, height, label):
        fps = 12
        count = round(seconds * fps)
        frames = [round(first + (last - first) * i / max(1, count - 1)) for i in range(count)]
        samples = self.args.samples or 8
        output_fps = self.args.output_fps or fps
        settings = dict(camera=camera, sourceframes=frames, width=width, height=height,
                        samples=samples, engine=self.args.engine, true_rendered_fps=fps, duration_seconds=seconds)
        render_signature = self.signature(settings)
        final_signature = self.signature({**settings, 'output_fps': output_fps})
        path = OUT / (name + '.mp4')
        if self.completed(path, final_signature):
            print('V7_REUSE_COMPLETED_MEDIA', path.name, flush=True)
            return True
        folder = OUT / '_frames' / (name + '_' + render_signature[:12])
        folder.mkdir(parents=True, exist_ok=True)
        ledger_path = folder / 'sequence.json'
        if self.args.force and ledger_path.exists():
            for previous in folder.glob('native_*.png'):
                previous.unlink()
        ledger = json.loads(ledger_path.read_text()) if ledger_path.exists() and not self.args.force else {
            'release_version': 'V7', 'settings': settings, 'settings_signature': render_signature,
            'source_sha256': self.source_hash, 'frames': {}, 'created_utc': utc_now(),
        }
        def frame_path(frame):
            return folder / ('native_%04d.png' % frame)
        missing = [i for i, frame in enumerate(frames) if str(frame) not in ledger['frames'] or not frame_path(frame).exists()]
        resumed = count - len(missing)
        if self.args.max_new_frames:
            missing = missing[:self.args.max_new_frames]
        self.setup(width, height, samples)
        s = self.scene
        s.camera = self.bpy.data.objects[camera]
        s.render.filepath = str(folder / 'native_')
        s.render.use_overwrite = True
        started = time.monotonic()
        tick = [started]
        rendered_this_run = []
        expected = set(frames)
        def written(scene, *unused):
            frame = scene.frame_current
            if scene != s or frame not in expected:
                return
            actual = Path(scene.render.frame_path(frame=frame))
            elapsed = time.monotonic() - tick[0]
            tick[0] = time.monotonic()
            ledger['frames'][str(frame)] = {'file': actual.name, 'native_frame': frame,
                'elapsed_seconds': round(elapsed, 4), 'bytes': actual.stat().st_size, 'rendered_utc': utc_now()}
            rendered_this_run.append(frame)
            ledger['updated_utc'] = utc_now()
            write_json(ledger_path, ledger)
            print('V7_SEQUENCE_FRAME', name, len(ledger['frames']), count, frame, round(elapsed, 3), flush=True)
        self.bpy.app.handlers.render_write.append(written)
        try:
            for indices, step in self.runs(missing, frames):
                s.frame_start, s.frame_end, s.frame_step = frames[indices[0]], frames[indices[-1]], step
                s.frame_set(s.frame_start)
                self._quality_guard(s)
                tick[0] = time.monotonic()
                result = self.bpy.ops.render.render(animation=True)
                if 'FINISHED' not in result:
                    raise RuntimeError('Animation production did not finish its scheduled range.')
        finally:
            self.bpy.app.handlers.render_write.remove(written)
        pending = [frame for frame in frames if str(frame) not in ledger['frames'] or not frame_path(frame).exists()]
        if pending:
            self.run.update({'status': 'frames_in_progress', 'sequence': name, 'actual_completed_frames': count - len(pending),
                             'required_frames': count, 'frame_cache': str(folder.relative_to(ROOT)), 'elapsed_seconds': round(time.monotonic() - self.started, 3)})
            self.update_report(run=self.run)
            print('V7_SEQUENCE_PARTIAL', name, count - len(pending), count, flush=True)
            return False
        command = ['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-framerate', str(fps),
                   '-pattern_type', 'glob', '-i', str(folder / 'native_*.png'), '-an']
        if output_fps != fps:
            command += ['-vf', 'fps=%d' % output_fps]
        command += ['-t', str(seconds), '-frames:v', str(round(seconds * output_fps)),
                    '-c:v', 'libx264', '-threads', str(self.args.threads), '-pix_fmt', 'yuv420p',
                    '-crf', '20', '-movflags', '+faststart', str(path)]
        subprocess.run(command, check=True)
        total_render_seconds = sum(item['elapsed_seconds'] for item in ledger['frames'].values())
        elapsed = round(time.monotonic() - started, 3)
        self.record(path, {
            **settings, 'label': label, 'kind': 'animation', 'media_type': 'video',
            'sourceframe_range': [first, last], 'frame_range': [first, last],
            'sourceframe_sampling': 'Rounded native frame positions evenly spanning both source endpoints; each output source image is truly rendered.',
            'fps': output_fps, 'source_render_fps': fps, 'rendered_frames': count, 'frames': count,
            'encoded_frames': round(seconds * output_fps), 'new_frames_this_run': len(rendered_this_run),
            'resumed_actual_frames': resumed, 'render_samples': samples,
            'elapsed_seconds': elapsed, 'production_seconds': round(total_render_seconds, 3),
            'playback_source_phase_speed': round(((last - first) / self.native.get('fps', 60)) / seconds, 6),
            'source_camera_duration_seconds': round((last - first) / self.native.get('fps', 60), 6) if name.endswith('FirstPerson_Walk') else None,
            'frame_duplication': output_fps != fps, 'image_interpolation': False,
            'frame_generation_note': 'Each source image repeated for 24fps encoding; temporal detail remains 12 truly rendered frames/second.' if output_fps != fps else '12 genuinely rendered images per playback second; no generated intermediate images.',
            'settings_signature': final_signature,
            'pipeline': 'workbench-material-structure-animation' if self.args.engine == 'BLENDER_WORKBENCH' else 'eevee-native-animation' if self.args.engine == 'BLENDER_EEVEE_NEXT' else 'cycles-cpu-native-animation',
            'physical_environment_lighting': self.args.engine != 'BLENDER_WORKBENCH',
            'special_state_evidence': SPECIAL_NOTICE if 'SpecialLights' in name else None,
        })
        if not self.args.keep_frames:
            shutil.rmtree(folder)
        return True

    def structure8k(self):
        settings = dict(camera='V7_Overview', frame=1, width=7680, height=4320, engine='BLENDER_WORKBENCH', samples='8', tiles=16)
        signature = self.signature(settings)
        output = OUT / 'SkyTree_V7_8K_Structure.png'
        thumbnail = OUT / 'SkyTree_V7_8K_Structure_Thumbnail.png'
        if self.completed(output, signature):
            return True
        folder = OUT / '_tiles8k' / signature[:12]
        folder.mkdir(parents=True, exist_ok=True)
        manifest_path = folder / 'tiles_manifest.json'
        manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() and not self.args.force else {
            'items': [], 'output': str(output), 'thumbnail': str(thumbnail), 'source_sha256': self.source_hash,
            'settings_signature': signature, 'full_dimensions': [7680, 4320], 'tile_dimensions': [1984, 1144],
        }
        self.scene.frame_set(1)
        self.setup(1984, 1144, 8, 'BLENDER_WORKBENCH')
        camera = self.bpy.data.objects['V7_Overview']
        camera_data = camera.data.copy()
        camera.data = camera_data  # Local process only; the Master is never saved.
        self.scene.camera = camera
        lens = camera_data.lens
        camera_data.sensor_fit = 'HORIZONTAL'
        camera_data.lens = lens * (7680 / 1984)
        done = {(item['column'], item['row']) for item in manifest['items'] if (folder / item['file']).exists()}
        produced = 0
        for row in range(4):
            for column in range(4):
                if (column, row) in done:
                    continue
                if self.args.max_new_frames and produced >= self.args.max_new_frames:
                    return False
                camera_data.shift_x = (column + .5 - 2) * (1920 / 1984)
                camera_data.shift_y = (row + .5 - 2) * (1080 / 1984)
                tile = folder / ('tile_%d_%d.png' % (column, row))
                self.scene.render.filepath = str(tile)
                started = time.monotonic()
                self.bpy.ops.render.render(write_still=True)
                manifest['items'] = [item for item in manifest['items'] if (item['column'], item['row']) != (column, row)]
                manifest['items'].append({'file': tile.name, 'column': column, 'row': row,
                                          'elapsed_seconds': round(time.monotonic() - started, 3)})
                write_json(manifest_path, manifest)
                produced += 1
                print('V7_8K_TILE_COMPLETE', column, row, len(manifest['items']), flush=True)
        subprocess.run(['python3', str(Path(__file__).resolve()), '--stitch-only', str(folder)], check=True)
        elapsed = round(sum(item['elapsed_seconds'] for item in manifest['items']), 3)
        self.record(output, {**settings, 'label': '原生8K材質與結構圖：16個真實渲染視錐拼接',
            'kind': '8k_structure', 'media_type': 'image', 'sourceframe': 1,
            'samples': '8', 'render_samples': '8', 'elapsed_seconds': elapsed, 'production_seconds': elapsed,
            'native_resolution': True, 'upscaled': False, 'settings_signature': signature,
            'pipeline': 'workbench-material-structure', 'physical_environment_lighting': False,
            'notes': 'Exact pixel crops/paste, no resizing; studio material colours, not the Eevee sky/weather lighting.'})
        self.record(thumbnail, {'label': '8K結構圖的1920×1080展示縮圖', 'kind': 'preview_thumbnail',
            'media_type': 'image', 'camera': 'V7_Overview', 'width': 1920, 'height': 1080,
            'engine': 'BLENDER_WORKBENCH', 'samples': '8', 'render_samples': '8', 'sourceframe': 1,
            'source_image': str(output.relative_to(ROOT)), 'downscaled_thumbnail': True, 'upscaled': False,
            'is_thumbnail': True,
            'settings_signature': signature, 'pipeline': 'downscaled-native-structure-render'})
        if not self.args.keep_frames:
            shutil.rmtree(folder)
        return True

    def beauty8k(self):
        """Native 8K environment beauty with the saved world and real lighting.

        The 32px overlap is cropped away after real off-axis frustum rendering.
        This daylight-only job bypasses the wide optical Glare in memory while
        retaining the 3px Kuwahara finish. It never modifies the saved Master.
        """
        samples = self.args.samples or 32
        engine = self.args.engine
        if engine not in ('CYCLES', 'BLENDER_EEVEE_NEXT'):
            raise ValueError('beauty8k requires Cycles or Eevee environment lighting.')
        settings = dict(camera='V7_Overview', frame=1, width=7680, height=4320,
                        engine=engine, samples=samples, tiles=16,
                        tile_dimensions=[1984, 1144], crop_padding_px=32,
                        glare_bypassed_for_tiled_daylight=True)
        signature = self.signature(settings)
        output = OUT / 'SkyTree_V7_8K_Beauty.png'
        thumbnail = OUT / 'SkyTree_V7_8K_Beauty_Thumbnail.png'
        if self.completed(output, signature):
            print('V7_REUSE_COMPLETED_MEDIA', output.name, flush=True)
            return True
        folder = OUT / '_tiles8k' / ('beauty_' + signature[:12])
        folder.mkdir(parents=True, exist_ok=True)
        manifest_path = folder / 'tiles_manifest.json'
        manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() and not self.args.force else {
            'items': [], 'output': str(output), 'thumbnail': str(thumbnail),
            'source_sha256': self.source_hash, 'settings_signature': signature,
            'full_dimensions': [7680, 4320], 'tile_dimensions': [1984, 1144],
            'crop_padding_px': 32, 'engine': engine, 'samples': samples,
            'saved_world_and_materials_retained': True,
        }
        self.scene.frame_set(1)
        # Production-only settings; keep the physical environment and geometry.
        self.setup(1984, 1144, samples, engine)
        if self.scene.use_nodes and self.scene.node_tree:
            for node in self.scene.node_tree.nodes:
                if node.bl_idname == 'CompositorNodeGlare':
                    node.mute = True
        manifest['compositor_overrides'] = {'glare_bypassed_for_tiled_daylight': True,
                                             'kuwahara_size_pixels': 3}
        camera = self.bpy.data.objects['V7_Overview']
        camera_data = camera.data.copy()
        camera.data = camera_data  # This process never saves the Master.
        self.scene.camera = camera
        lens = camera_data.lens
        shift_x, shift_y = camera_data.shift_x, camera_data.shift_y
        camera_data.sensor_fit = 'HORIZONTAL'
        scale = 7680 / 1984
        camera_data.lens = lens * scale
        manifest['base_lens_mm'] = lens
        manifest['tile_lens_mm'] = camera_data.lens
        manifest['source_shifts'] = [shift_x, shift_y]
        done = {(item['column'], item['row']) for item in manifest['items'] if (folder / item['file']).exists()}
        produced = 0
        for row in range(4):
            for column in range(4):
                if (column, row) in done:
                    continue
                if self.args.max_new_frames and produced >= self.args.max_new_frames:
                    return False
                camera_data.shift_x = shift_x * scale + (column + .5 - 2) * (1920 / 1984)
                camera_data.shift_y = shift_y * scale + (row + .5 - 2) * (1080 / 1984)
                tile = folder / ('tile_%d_%d.png' % (column, row))
                self.scene.render.filepath = str(tile)
                started = time.monotonic()
                result = self.bpy.ops.render.render(write_still=True)
                if 'FINISHED' not in result:
                    raise RuntimeError('8K beauty tile production did not finish.')
                manifest['items'] = [item for item in manifest['items'] if (item['column'], item['row']) != (column, row)]
                manifest['items'].append({
                    'file': tile.name, 'column': column, 'row': row,
                    'width': 1984, 'height': 1144, 'crop_padding_px': 32,
                    'shift_x': camera_data.shift_x, 'shift_y': camera_data.shift_y,
                    'elapsed_seconds': round(time.monotonic() - started, 3),
                    'bytes': tile.stat().st_size,
                })
                write_json(manifest_path, manifest)
                produced += 1
                print('V7_8K_BEAUTY_TILE_COMPLETE', column, row, len(manifest['items']), flush=True)
        subprocess.run(['python3', str(Path(__file__).resolve()), '--stitch-only', str(folder)], check=True)
        elapsed = round(sum(item['elapsed_seconds'] for item in manifest['items']), 3)
        environment = self.bpy.data.objects.get('ENV_Control')
        special_mix = float(environment.get('special_light_mix', 0)) if environment else None
        glare_note = 'Wide optical Glare is bypassed only for this tiled daylight production; native 3px Kuwahara, saved world, materials and actual light sources remain. Master is unchanged. Independent low-sample tile noise is not a certified seam-free claim.'
        engine_label = 'Cycles' if engine == 'CYCLES' else 'Eevee'
        self.record(output, {
            **settings, 'label': '原生8K暖色場景圖：'+engine_label+'世界、材質與燈光，16視錐原尺寸拼接',
            'kind': '8k_beauty', 'media_type': 'image', 'sourceframe': 1,
            'render_samples': samples, 'elapsed_seconds': elapsed, 'production_seconds': elapsed,
            'native_resolution': True, 'native_pixel_tiles': True, 'tile_count': 16,
            'upscaled': False, 'ai_generated': False, 'image_interpolation': False,
            'settings_signature': signature, 'pipeline': ('cycles-cpu' if engine == 'CYCLES' else 'eevee')+'-native-environment-tiled-8k',
            'physical_environment_lighting': True, 'saved_world_and_materials_retained': True,
            'special_light_mix': special_mix, 'glare_tile_margin_note': glare_note,
            'compositor_overrides': manifest['compositor_overrides'],
            'thumbnail_path': str(thumbnail.relative_to(ROOT)),
            'notes': 'All 7680×4320 pixels originate in actual V7 off-axis camera renders; exact crop/paste without resizing, generated imagery or V4 source images.',
        })
        self.record(thumbnail, {
            'label': '8K暖色場景圖的1920×1080展示縮圖', 'kind': 'preview_thumbnail',
            'media_type': 'image', 'camera': 'V7_Overview', 'width': 1920, 'height': 1080,
            'engine': engine, 'samples': samples, 'render_samples': samples, 'sourceframe': 1,
            'source_image': str(output.relative_to(ROOT)), 'downscaled_thumbnail': True,
            'is_thumbnail': True, 'upscaled': False, 'ai_generated': False,
            'settings_signature': signature, 'pipeline': 'downscaled-native-beauty-render',
        })
        if not self.args.keep_frames:
            shutil.rmtree(folder)
        return True

    def close(self, status='complete', error=None):
        if self.quality_handler in self.bpy.app.handlers.frame_change_post:
            self.bpy.app.handlers.frame_change_post.remove(self.quality_handler)
        self.run.update({'status': status, 'ended_utc': utc_now(), 'elapsed_seconds': round(time.monotonic() - self.started, 3)})
        if error:
            self.run['error'] = str(error)
        self.update_report(run=self.run)
        s = self.scene
        s.frame_start, s.frame_end, s.frame_step = self.saved['start'], self.saved['end'], self.saved['step']
        s.camera = self.saved['camera']
        s.frame_set(self.saved['frame'], subframe=self.saved['subframe'])


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stitch-only', type=Path)
    p.add_argument('--job', choices=['hero', 'key', 'keys', 'presets', 'walk', 'states', 'beauty8k', 'structure8k'])
    p.add_argument('--key', choices=['all', *KEYS], default='all')
    p.add_argument('--preset', choices=['all', *PRESETS], default='all')
    p.add_argument('--state', choices=['all', *STATES], default='all')
    p.add_argument('--engine', choices=['BLENDER_EEVEE_NEXT', 'CYCLES', 'BLENDER_WORKBENCH'], default='BLENDER_EEVEE_NEXT')
    p.add_argument('--walk-seconds', type=int, choices=[20,40], default=40)
    p.add_argument('--samples', type=int)
    p.add_argument('--denoise', action='store_true', help='Use Blender CPU OpenImageDenoise on actual Cycles pixels when supported by the installed build.')
    p.add_argument('--threads', type=int, default=6)
    p.add_argument('--width', type=int)
    p.add_argument('--height', type=int)
    p.add_argument('--max-new-frames', type=int, default=0)
    p.add_argument('--output-fps', type=int, choices=[12, 24])
    p.add_argument('--keep-frames', action='store_true')
    p.add_argument('--force', action='store_true')
    return p


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    args = parser().parse_args(argv)
    if args.stitch_only:
        stitch_tiles(args.stitch_only)
        return
    if not args.job:
        raise ValueError('Choose one production job explicitly with --job.')
    import bpy
    production = Production(bpy, args)
    complete = True
    try:
        if args.job == 'hero':
            production.still('00_Production_Hero', 'V7_Overview', 1, args.width or 768, args.height or 432,
                             args.samples or 16, 'V7 製作全景：實際 Eevee／Cycles 渲染', main_delivery_key=False, production_hero=True)
        elif args.job in ('key', 'keys'):
            for key in KEYS if args.key == 'all' else [args.key]:
                name, camera, label = KEYS[key]
                samples = args.samples or 32
                # Extra genuine samples for the indirect-lit room and the
                # emissive canopy; source pixels are never AI generated.
                if args.engine == 'CYCLES':
                    samples = max(samples, 128 if key == 'golden' else 96 if key == 'interior' else 64)
                production.still(name, camera, 901 if key == 'golden' else 1, args.width or 1920, args.height or 1080,
                                 samples, label, main_delivery_key=True)
        elif args.job == 'presets':
            for name in PRESETS if args.preset == 'all' else [args.preset]:
                frame = int(production.native['presets'][name])
                production.still('preset_' + name, 'V7_Overview', frame, args.width or 640, args.height or 360,
                                 args.samples or 12, name, kind='preset', preset=name,
                                 special_state_evidence=SPECIAL_NOTICE if name == 'Film_LightsOn' else None)
        elif args.job == 'walk':
            label=str(args.walk_seconds)+'秒第一人稱漫遊：'+('Workbench材質色與實際幾何' if args.engine=='BLENDER_WORKBENCH' else '實際場景光照與原生動畫')
            complete = production.movie('SkyTree_V7_FirstPerson_Walk', 'FP_Start', 5001, 7400, args.walk_seconds,
                                        args.width or 1280, args.height or 720, label)
        elif args.job == 'states':
            for state in STATES if args.state == 'all' else [args.state]:
                name, first, last, label = STATES[state]
                done = production.movie('SkyTree_V7_' + name, 'V7_Overview', first, last, 4,
                                        args.width or 640, args.height or 360, label)
                complete = complete and done
                if not done:
                    break
        elif args.job == 'structure8k':
            complete = production.structure8k()
        elif args.job == 'beauty8k':
            complete = production.beauty8k()
        production.close('complete' if complete else 'frames_in_progress')
    except BaseException as error:
        production.close('failed', error)
        raise


if __name__ == '__main__':
    main()
