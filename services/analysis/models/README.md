# Pose models

The `.task` files are not committed. Download them with:

```bash
make models
```

| File | Source | Notes |
|---|---|---|
| `pose_landmarker_heavy.task` | `https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_heavy/float16/latest/pose_landmarker_heavy.task` | Default (`BATIQ_POSE_VARIANT=heavy`); most accurate, ~30 MB |
| `pose_landmarker_full.task` | `…/pose_landmarker_full/float16/latest/pose_landmarker_full.task` | Faster fallback (`BATIQ_POSE_VARIANT=full`) |
| `pose_landmarker_lite.task` | `…/pose_landmarker_lite/float16/latest/pose_landmarker_lite.task` | Optional; not downloaded by default |

MediaPipe Pose Landmarker models are published by Google under the Apache 2.0 licence. To use a
model stored elsewhere, export `BATIQ_POSE_MODEL_PATH=/abs/path/model.task` before starting the API.
