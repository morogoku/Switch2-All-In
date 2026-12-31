# Switch2-All-In development guide

These instructions apply throughout the repository.

## Working conventions

- Use Spanish for conversations, explanations, progress updates and reports to the user.
- Write code, comments, public documentation and commit messages in English. Keep translated strings in their target languages.
- Preserve the current project structure whenever possible. Limit changes to the requested task and avoid unrelated refactoring or formatting.
- Prioritize stability, compatibility and user data protection. Preserve original developer attribution, the MIT license and third-party license notices.
- Explain why any new dependency is needed and obtain authorization before installing it.

## Target environment

- Batocera v44 on x86_64 is the primary development and test target. It has been partially tested. Full functional coverage is still pending. Retain v43 compatibility where reasonably possible.
- Development takes place on Windows. The installer and emulators run on Linux. Keep Linux scripts in LF format, including generated launchers. Check line endings when editing on Windows because Git may check out CRLF files.
- Windows syntax checks cannot establish runtime compatibility. Verify relevant Linux behavior on Batocera, including executable permissions, symbolic links, library loading and device access.

## Architecture and compatibility commitments

### Installation and updates

- Edit the sources under `src/`. `build.sh` embeds scripts, translations, XML and assets into a self-contained installer. `src/installer.template.sh` generates `launch.sh`, `app.sh`, the EmulationStation system definition and F1 desktop entries.
- Keep one EmulationStation system named `switch2` with five supported emulator IDs. They are Eglantine (`eglantine`, default), Lichii (`lichii`), Fritchii (`fritchii`), Hortensia (`hortensia`) and Eglantine SmileyTatsu (`smileytatsu`). Do not restore Orchid without authorization.
- Preserve automatic build selection. Examine compatible releases newest first. Within each release, prefer a PGO AppImage and fall back to a normal one. Install one build per emulator under the same ID. The installer selects upstream binaries. It does not train PGO profiles.
- Check the current `EMUS` list, `src/options.py` and the features XML together when reviewing emulator support. Older documentation may still mention retired IDs or separate PGO entries.

### Persistent data

- Under `/userdata/system/switch2/`, keep binaries in `emus/<id>/` and each emulator's settings, shader cache and controller profiles in `data/<id>/`. Preserve these boundaries when updating binaries.
- Treat saves, NAND, mods, SD card data, dumps, firmware and keys as user-owned data. Portable user directories link to `shared/` and `/userdata/bios/switch2/`. Check link targets before copying, moving or deleting anything.
- When changing migration or update logic, verify copies and handle conflicts before removing originals or marking migration complete. Preserve a recovery path if replacement fails. The existing `backup/` holds emulator binaries, not a backup of shared saves.

### Controllers and launching

- Keep the private `assets/libSDL3.so.0` used by `src/autopad.py` until an alternative has demonstrated correct behavior on the target system. `tools/build-sdl3.sh` builds it with HIDAPI and replaces the tracked library and license.
- Do not change `autopad.py` behavior or Lichii's special handling unless the task specifically requests it. Lichii normally initializes once using `.controller-set`. Other emulators maintain per-device profiles in `controller-profiles.json` keyed by SDL GUID and port. Preserve custom mappings and multiplayer support for up to eight players.
- Distinguish SDL detection from `evdev` input handling. `src/hotkey.py` handles emulator exit. `src/dialogpad.py` uses X11 and UInput for focused dialogs. The Ports installer uses `xterm` and its own confirmation helper.

### Advanced settings and languages

- Preserve game-specific precedence over system settings in `batocera.conf`. Keep advanced overrides temporary. `src/options.py` journals affected `qt-config.ini` values in `.es-options.json`, restores them on exit and recovers pending changes on the next preparation.
- Before changing option IDs or stored values, assess compatibility with existing configurations. Check the XML choices, Python mappings and actual Qt keys for each affected emulator. A shared menu does not guarantee identical emulator behavior.
- Keep `src/es_features_switch2.cfg` as the English source and fallback. Preserve English, Spanish, German, French, Italian and Portuguese. Keep `src/locales/*.json` aligned when English text changes.
- `src/menu_language.py` translates visible labels only. Preserve internal identifiers and values. Keep the optional `/boot/postshare.sh` integration opt-in and protect existing user hooks.

## Workflow for each task

1. Check Git status and inspect the relevant sources, generated behavior and existing user changes.
2. Identify the cause of a reported problem before editing. Distinguish confirmed findings from hypotheses requiring target hardware.
3. Make the smallest changes that satisfy the request.
4. Review `git diff`, `git diff --check` and `git status --short`. Inspect new untracked files separately because a normal diff omits them.
5. Run relevant available syntax checks and tests within the authorized scope. Use `bash -n` for shell scripts, in-memory Python syntax checks, XML parsing and JSON catalog comparisons as applicable. Avoid generating cache files during read-only checks.
6. Report changed files, results and any checks skipped or blocked.
7. List remaining Batocera tests with expected outcomes. Depending on the change, cover fresh installation and upgrades, launch and exit, setting restoration, controller changes, multiplayer or menu language after reboot. Use disposable test data for migration and failure scenarios.

**Build side effects.** `build.sh` deletes and recreates all of `dist/`. Use an isolated copy for build checks when existing artifacts must be preserved. The HIDAPI workflow checks the build and archive integrity. Physical controller behavior still requires device tests.

## Git and GitHub

- Use the repository-local identity `morogoku <6677516+morogoku@users.noreply.github.com>`. Verify it before any authorized commit. Leave global Git settings unchanged.
- Obtain explicit authorization for commits and separately for pushes. Permission to commit does not imply permission to push.
- Do not change `VERSION`, create tags or publish releases without authorization. A push changing `VERSION` on `main` can trigger `.github/workflows/release.yml`. Manual dispatch can also publish a release.
- Never rewrite Git history. Do not perform destructive Git operations without authorization. Preserve unrelated user changes.
