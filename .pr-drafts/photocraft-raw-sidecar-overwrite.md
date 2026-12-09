# Title
Never write a sibling file into an opened SAF document (PhotoCraft RAW overwrite) [ci: photocraft gridcraft wordcraft vectorcraft]

# Body
PhotoCraft's RAW Develop writes `photo.xmp` beside an opened `photo.CR2`. That write went to an unmapped staged path, and `uriForSibling` fell back to any mapped document with the same stem. So the XMP text was committed to the raw's URI and **overwrote the user's original raw file**. The shared SafActivity and every adapter Activity had the same fallback.

What changed:
- A mapping made by the Save picker is marked as a Save target. Opening a document clears that mark. `uriForSibling` only resolves to Save targets in the same folder: first one whose whole name the write extends (`Book` -> `Book.xlsx`, the documented GridCraft case), otherwise, outside PhotoCraft, the single Save target sharing the stem.
- An opened document with the same name in that folder blocks the match. Several same-stem Save targets leave it unresolved. A refused write is logged with `Log.w`.
- PhotoCraft never rewrites a picked save path's extension, so its different-extension fallback is dropped.
- The same rule is applied to `templates/android/SafActivity.java`, `__CLASS__.java` and every adapter `*Activity.java` that carried the old fallback.
- `GENERATOR_VERSION` is 91 (above #249's 90), so existing launchers pick up the new SafActivity.

Testing: host tests pass. `test/test_android_fixes.py` checks the template and every adapter Activity that uses `uriForSibling`. The fork's CI fails only on the existing `OnceLock` import in `touch_gestures.rs` from current `main` (already fixed on `other-testing`), which this change doesn't touch.

Compare: https://github.com/MostafaXS1/artcraft-android/compare/main...MarsInsanity:artcraft-android:fix/photocraft-raw-sidecar-overwrite
