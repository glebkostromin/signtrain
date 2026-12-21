"""Builds the offline desktop copy of index.html into desktop/app/.

1. npm install @mediapipe/tasks-vision@0.10.14 @fontsource/anton @fontsource/archivo-narrow @fontsource/ibm-plex-mono
2. python desktop/build.py
3. Run it with `npx electron desktop/app`, or put desktop/app into an Electron
   runtime as resources/app and rename electron.exe to signtrain.exe
   (node desktop/seticon.mjs path/to/signtrain.exe sets the icon and version info).
"""
import pathlib, re, shutil

root = pathlib.Path(__file__).resolve().parent.parent
nm = root / "node_modules"
app = root / "desktop" / "app"
if app.exists():
    shutil.rmtree(app)
(app / "vendor" / "mediapipe").mkdir(parents=True)
(app / "vendor" / "fonts" / "files").mkdir(parents=True)
for f in ["main.js", "package.json", "icon.png"]:
    shutil.copy(root / "desktop" / f, app / f)

mp = nm / "@mediapipe" / "tasks-vision"
shutil.copy(mp / "vision_bundle.mjs", app / "vendor" / "mediapipe")
shutil.copytree(mp / "wasm", app / "vendor" / "mediapipe" / "wasm")

css = ""
for fam, w in [("anton", 400), ("archivo-narrow", 500), ("archivo-narrow", 600), ("archivo-narrow", 700), ("ibm-plex-mono", 400), ("ibm-plex-mono", 500)]:
    css += (nm / "@fontsource" / fam / (f"{w}.css" if (nm / "@fontsource" / fam / f"{w}.css").exists() else "index.css")).read_text()
    for f in (nm / "@fontsource" / fam / "files").glob(f"*-{w}-normal.woff*"):
        shutil.copy(f, app / "vendor" / "fonts" / "files")
for fam, name in [("anton", "Anton"), ("archivo-narrow", "ArchivoNarrow"), ("ibm-plex-mono", "IBMPlexMono")]:
    shutil.copy(nm / "@fontsource" / fam / "LICENSE", app / "vendor" / "fonts" / f"LICENSE-{name}.txt")
(app / "vendor" / "fonts" / "fonts.css").write_text(css.replace("url(./files/", "url(files/"))

html = (root / "index.html").read_text(encoding="utf-8")
html = html.replace("https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/vision_bundle.mjs",
                    "./vendor/mediapipe/vision_bundle.mjs")
html = html.replace('"https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/wasm"',
                    '"app://local/vendor/mediapipe/wasm"')
html = html.replace('"https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"',
                    '"app://local/model/hand_landmarker.task"')
html = re.sub(r'<link rel="preconnect" href="https://fonts.googleapis.com">\s*<link href="https://fonts.googleapis.com/css2[^"]*" rel="stylesheet">',
              '<link rel="stylesheet" href="./vendor/fonts/fonts.css">', html)
html = html.replace('"The file was opened directly. Run a local server: <code>python -m http.server 8000</code> and open localhost:8000"',
                    '"Restart signtrain."')
html = html.replace('"Some previews block the camera and the model download. Download the file and run it locally."',
                    '"On the first launch signtrain downloads the hand model (~8 MB), so it needs the internet once. Check your connection and restart the app."')
(app / "index.html").write_text(html, encoding="utf-8")
print("built", app)
