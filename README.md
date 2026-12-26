![Animated project preview](preview.gif)

[Watch the full MP4](preview.mp4)

# Pink Roses 3D — ASCII Animation

<p align="center">
  <img src="media/hero.gif" width="360" alt="Pink Roses 3D — an ASCII bouquet with an orbiting camera, wind and flying petals">
</p>

<p align="center">
  <b>A fully procedural 3D bouquet of pink roses in a glass vase, drawn entirely in text characters. It sways in the wind, and it is knitted together from code and scattered back into code.</b>
</p>

<p align="center">
  <a href="#quick-start">Quick Start</a> ·
  <a href="#how-it-works">How It Works</a> ·
  <a href="#configuration">Configuration</a> ·
  <a href="#code-scroll-reels-edit">Code-Scroll Edit</a> ·
  <a href="#license">License</a>
</p>

---

## Highlights

- **A real 3D model with no image assets.** The roses, stems, leaves and glass vase are all generated procedurally, with no photos or pre-made models. The result is an oriented surface cloud of about 400,000 points.
- **Spiral rose geometry.** Each rose has 25 petals in 5 layers, placed on a golden-angle spiral. The inner petals form a tight bud; the outer petals open and roll back at the tip.
- **Orbiting camera and real lighting.** The camera circles the bouquet once per loop. Key light, fill light, specular highlights and rim light are recomputed every frame.
- **Wind.** Gusts travel across the bouquet like a wave and bend the stems more the higher they go, while petals and leaves flutter on their own.
- **Effects:**
  - petals tumbling downwind in 3D space
  - a see-through glass vase
  - twinkling dust
  - a sweeping band of light
  - at the end of each loop, the wind turns the bouquet into code and scatters it, then knits it back together
- **Seamless loop.** The last frame of the loop matches the first frame exactly, and an automated check confirms it.
- **Ready for 9:16 Reels.** The output is a 1080×1920 MP4 on a black background.

<p align="center">
  <img src="media/four_angles.jpg" width="100%" alt="The same model seen from four camera angles">
  <br><sub>One model, four camera angles: this is a real 3D scene, not a single 2D image.</sub>
</p>

## Quick Start

**Requirements:** Python 3.10+ and [ffmpeg](https://ffmpeg.org/) for MP4 output.

```bash
git clone https://github.com/zbird0/ascii-pink-roses-3d.git
cd ascii-pink-roses-3d

# macOS / Linux
./scripts/setup.sh

# Windows (PowerShell)
.\scripts\setup.ps1
```

The setup script installs the three Python dependencies (NumPy, Pillow, OpenCV) and checks that ffmpeg is available. There is nothing else to download; the renderer ships with the project.

```bash
python3 src/roses.py --stage 1     # ① finished scene: PNG
python3 src/roses.py --stage 2     # ② intro (code knitting): MP4 + frame strip
python3 src/roses.py --stage 3     # ③ motion loop: MP4 + frame strip
python3 src/roses.py --final       # intro + loop, final video: MP4 + cover image
python3 src/roses.py --check       # loop continuity check (① = ② end = ③ start = ③ end)
```

Output goes to `src/out/` (`final.mp4` plus `final_cover.png` for `--final`). With the default settings the final video is **12 seconds** long: a 3.5 s intro followed by an 8.5 s loop.

To try any setting without editing the file, use `--set`:

```bash
python3 src/roses.py --final --set LOOP_SECONDS=12 --set FINAL_LOOPS=2 --set WIND=0.1
```

## How It Works

```
rosegeo.py                        roses.py  (every frame)                    glyphcanvas.py
┌─────────────────────────┐   ┌──────────────────────────────────────┐   ┌──────────────────────┐
│ petal profiles (spiral) │   │ wind → scatter → projection → z-buf  │   │ glyph atlas          │
│ stems (Bézier tubes)    │──▶│ → lighting → glyph ramp → outlines   │──▶│ → glow → trail       │
│ leaves · vase · water   │   │ → glass & water → petals → dust      │   │ → PNG / MP4 (ffmpeg) │
└─────────────────────────┘   └──────────────────────────────────────┘   └──────────────────────┘
       point cloud                     character grid                     1080×1920 frame
```

1. **Modelling (`src/rosegeo.py`).** Each petal is a surface patch. A curved centre-line profile, obtained by integrating `φ(s) = φ₀ + curl·s²`, is swept across the petal's angular width. Normals at randomly sampled points come from finite differences. Stems are Bézier tubes that pass through the vase neck. Leaves are elliptical blades folded along the midrib. The vase is a translucent surface of revolution.
2. **Projection and visibility.** The points are projected through a perspective camera onto a 135×137 character grid. Each cell keeps only the point closest to the camera, which makes the z-buffer fully vectorised.
3. **Lighting.** The shading uses Lambert diffuse with two-sided normals, Blinn-Phong specular and a Fresnel rim. Brightness picks a glyph from the ` .:-=+*#%@` ramp, and the shaded colour becomes the glyph colour.
4. **Outlines.** Cells where depth jumps sharply get a `/ \ | -` glyph that follows the slope, so individual petal layers stay readable.
5. **Glass.** The vase is drawn only where it is seen at a grazing angle (Fresnel) or where it catches a highlight, so the stems inside stay visible.
6. **Rendering (`src/glyphcanvas.py`).** The character grid is drawn with a cached glyph atlas, fully vectorised. A soft glow is blurred at quarter resolution and added back, and frames are piped straight into ffmpeg.
7. **Time.** Every motion uses frequencies that are integer multiples of the loop phase, so the loop closes without a seam.

## Animation Timeline

| Time (default) | Stage | What happens |
|---|---|---|
| 0 – 3.5 s | `knit` | The camera swings in while code climbs from the bottom of the vase and knits the bouquet. |
| loop 0 – 8 % | `orbit` | The camera starts its full turn, rising and falling slightly and dollying in and out. |
| loop 8 – 30 % | `sweep` | A band of light sweeps across the roses. |
| loop 30 – 70 % | `wind` · `petals` | Gusts bend the stems, and torn petals tumble downwind. |
| loop 70 – 85 % | `scatter` | The wind turns every point into a code glyph and blows it away. |
| loop 85 – 100 % | `reform` | The code flies back and re-knits the bouquet, starting from the vase, and the loop returns to its first frame. |

## Configuration

Every value sits in the settings block at the top of `src/roses.py`, each with a comment. The most useful ones:

| Setting | Default | Description |
|---|---|---|
| `LOOP_SECONDS` | `8.5` | Length of one loop (one camera orbit), in seconds |
| `FINAL_LOOPS` | `1` | How many times the loop repeats in the final video |
| `CAM_DIST` / `CAM_ELEV` | `5.1` / `0.32` | Camera distance and elevation angle |
| `WIND` / `GUSTS` | `0.075` / `3` | Wind strength and number of gusts per loop |
| `PETALS` / `DUST` | `70` / `120` | Number of flying petals and dust motes |
| `SCATTER_AT` | `(0.7, 0.85)` | Where the scatter happens within the loop |
| `RAMP` | `" .:-=+*#%@"` | Glyphs ordered by brightness |
| `KEY_DIR` / `SPECULAR` / `RIM` | — | Key light direction, highlight and rim light |

The model settings live in the `DEFAULT` dictionary in `src/rosegeo.py`: rose count, petal layers, colours, and leaf and vase dimensions. To turn the roses deep fuchsia, for example, change the `"outer"` and `"inner"` colours.

## Code-Scroll Reels Edit

<p align="center">
  <img src="media/frame.jpg" width="300" alt="A frame from the animation">
</p>

`tools/code_reel.py` builds a 9:16 edit with the animation on top and, below it:

- a header bar
- a `roses.py` tab
- the code of the stage that is currently playing, which scrolls in sync with the animation
- a highlighted active line with a blinking cursor

```bash
python3 src/roses.py --final
python3 tools/code_reel.py src/out/final.mp4 -o out/reel
# if you changed the loop length or count:
python3 tools/code_reel.py src/out/final.mp4 --intro 3.5 --loop 12 --loops 2
```

Sample output: [`media/code_reel_720.mp4`](media/code_reel_720.mp4)

## Project Structure

```
ascii-pink-roses-3d/
├── src/
│   ├── roses.py        # scene, lighting, wind, effects and stages (scene · intro · motion)
│   ├── rosegeo.py      # procedural 3D model: roses, stems, leaves, vase
│   └── glyphcanvas.py  # character grid, camera, glyph atlas, glow, PNG / MP4 output, CLI
├── tools/
│   └── code_reel.py    # code-scroll Reels edit
├── scripts/
│   ├── setup.sh        # macOS / Linux setup
│   └── setup.ps1       # Windows setup
├── media/              # README images and a sample video
├── requirements.txt
└── LICENSE
```

## Performance

Every frame is computed with vectorised NumPy, and no GPU is needed. On a 2-core CPU, the 12-second final video (360 frames) renders in about a minute.

## License

© 2026 [zbird0](https://github.com/zbird0). Released under the [MIT License](LICENSE).
