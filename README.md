# Last Stop | Kriko Movement Test

A small sprite animation sandbox for testing Kriko's supplied 64x64 sprites.

## Controls
- **WASD** or **Arrow keys**: move
- **ESC**: quit

Four directional idle sprites and two walking frames per direction. Nearest-neighbor scaling preserves the pixel art.

## Run locally
```bash
python -m pip install -r requirements.txt
python main.py
```

Every push to `main` builds a Windows executable with GitHub Actions. Download `Kriko-Movement-Test.exe` from the workflow run's Artifacts section.
