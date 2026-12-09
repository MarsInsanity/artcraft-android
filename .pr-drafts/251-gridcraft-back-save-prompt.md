# Title
Ask GridCraft to save before the back button closes it (fixes #251) [ci: gridcraft]

# Body
Fixes #251.

GridCraft 0.20 has no `close_requested`, so the generated shell had no close guard for it. A back press finished the activity right away and unsaved workbooks were lost.

What changed (generated GridCraft shell only):
- Back now calls GridCraft's own `close_decision(ctx)`, which shows the usual "Do you want to save the changes you made to ...?" prompt. The shell only finishes once `allow_close` is set, and it flushes prefs and the SAF save mirror first. A clean close does the same flush.
- GridCraft reads Escape without consuming it, so Back used to close a dialog *and* the app. If a menu, dialog, the cell editor, File, a message, the Name Box, a picker, Format Painter, Quick Analysis or a selected object is open, Back now acts only as Escape.
- Each field is matched only on the struct that declares it, so if a field is renamed the check is dropped and the build doesn't break. The generator logs it when the close API is missing.

The other apps' output is unchanged apart from `GENERATOR_VERSION` (91, above #249's 90).

Also carries the 6-line `templates/android/touch_gestures.rs` fix from `other-testing` (import `OnceLock`, key the tap map by `id.0`). Current `main` doesn't compile without it, and it's the same file, so it merges cleanly either way.

Testing: host tests pass (`test/test_launcher_generator.py` adds coverage), and the GridCraft CI build is green on my fork.

Compare: https://github.com/MostafaXS1/artcraft-android/compare/main...MarsInsanity:artcraft-android:fix/251-gridcraft-back-save-prompt
