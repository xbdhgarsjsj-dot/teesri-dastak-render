#!/bin/bash
# installs what is missing; safe to run every time
need=""; for m in numpy scipy cv2 PIL; do python3 -c "import $m" 2>/dev/null || need="$need $(echo $m | sed 's/cv2/opencv-python-headless/;s/PIL/pillow/')"; done
[ -n "$need" ] && pip install --break-system-packages -q $need
python3 -c "import bpy" 2>/dev/null || pip install --break-system-packages -q bpy || { echo "BLENDER_MISSING: package install is blocked or no bpy build exists for $(python3 --version)"; exit 1; }
command -v ffmpeg >/dev/null || { echo "FFMPEG_MISSING"; exit 1; }
python3 -c "from PIL import features as f;import sys;sys.exit(not f.check('raqm'))" || echo "WARNING: Hindi letter shaping (raqm) missing, check captions"
python3 -c "import bpy;print('READY Blender',bpy.app.version_string)" | tail -1; nproc | sed 's/^/cpu cores: /'
