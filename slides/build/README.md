# Deck build

Generates `../Music_Playlist_Manager.pptx` with pptxgenjs.

```sh
npm install
node build.js ../Music_Playlist_Manager.pptx
```

- `build.js`: every slide, the Vercel palette theme and speaker notes. Uses the Geist and
  Geist Mono fonts, which must be installed.
- `bg-title.png`, `bg-close.png`, `bg-light.png`: the slide backgrounds.
- `bg-studio.html` + `shot.sh`: re-render the backgrounds. This is a port of silkchat's
  `LineWaves` OG artboard, captured with headless Chrome at 1920x1080. Example:
  `./shot.sh studio/dark-t14.png "mode=dark&t=14"`. Query options are listed at the top of the HTML.
- `render.ps1`: exports the deck to PDF through PowerPoint:
  `powershell -File render.ps1 -Pptx <abs path .pptx> -Pdf <abs path .pdf>`.
- `apply_theme.js`: writes the theme colours into the .pptx (Apache 2.0, see
  `LICENSE-apply_theme.txt`).
