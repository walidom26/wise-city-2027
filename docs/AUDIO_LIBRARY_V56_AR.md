# WISE CITY RP — Audio library batch V56

This batch imports a broad set of freely usable sound effects into `assets/audio/library`.

## Included sources
- Kenney: UI Audio (50), Interface Sounds (100), Impact Sounds (130), Sci-fi Sounds (70), Digital Audio (60). These packs are identified as CC0 on their source pages.
- SFXMint: 15 selected racing events (countdown, race start, ignition, revving, acceleration, turbo, tire skid, pass-by, braking, crash, horn, police siren, crowd applause and podium fanfare). The source states CC0-1.0 and describes these selected sounds as AI-generated/procedurally synthesized.

## Import behavior
The GitHub Actions workflow downloads the packs, extracts only audio files, preserves source folder names, writes per-source license notes, computes SHA-256 hashes, and creates `audio_manifest_v56.json`. It refuses to report success if fewer than 100 audio files are imported.

## Important quality note
This is an acquisition batch, not a claim that every sound is already wired into gameplay or that every sound is a realistic field recording. SFXMint race cues are synthetic/AI-generated. Keep them as event cues and layer them with the existing recorded engine, tire, brake and city ambience loops. Realistic city ambience, vehicle classes, faction radio, weapon handling, interiors, sea/port, airport, weather and crowd layers still need listening review and event integration.

## Source pages
- https://kenney.nl/assets/ui-audio
- https://kenney.nl/assets/interface-sounds
- https://kenney.nl/assets/impact-sounds
- https://kenney.nl/assets/sci-fi-sounds
- https://kenney.nl/assets/digital-audio
- https://sfxmint.com/sets/racing-game
