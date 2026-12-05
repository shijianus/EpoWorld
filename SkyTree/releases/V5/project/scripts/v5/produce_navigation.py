"""Produce shared V5 navigation directly from the loaded native model."""
import bpy
import gc
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_navigation import build

navigation = build(bpy, ROOT)
print('V5_NAVIGATION_SAVED', navigation.get('enabled'), flush=True)
del navigation
gc.collect()
