# Android export size repair

- Exclude editor-only interchange sources (FBX, OBJ, Blender and DAE) from the Android package.
- Keep imported Godot runtime resources and GLB assets available to the game.
- Add a regression test that checks the export filter and prevents runtime references to excluded source files.
- This targets the APK signing failure where apksigner reports an invalid ZIP central-directory offset; the next Android CI run must confirm the APK size and signing result.
