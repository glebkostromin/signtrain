# signtrain

**An in-browser trainer and fingerspelling translator for American Sign Language (ASL).**
Point your webcam at your hand: signtrain tracks 21 hand landmarks, recognizes the ASL letter you are showing, and tells you which finger to fix.

> 🔗 Live demo: `https://<your-github-username>.github.io/signtrain/` *(after you enable GitHub Pages, see below)*

## Features

| Mode | What it does |
| --- | --- |
| **Trainer** | Shows a letter, a drawing of the handshape and a guide outline on the camera. A neural network checks your sign and gives hints like "bend your ring finger". Tracks which letters you have mastered. |
| **Words** | Spell a word letter by letter (HELLO, FRIEND, SCHOOL…). Each letter is checked; finished words are spoken aloud and timed. |
| **Translator** | Fingerspell to the camera and the text appears. Lower your hand for a space; press "Speak" to hear it. |
| **Text → Sign** | Type a word or a name and see the handshape for every letter. Press Play to step through them; the camera shows the outline of the current letter so you can copy it. |
| **Dataset** | Record your own examples. The model adapts to your hand immediately (personal k-nearest-neighbours on top of the base network), and you can measure accuracy on your own data. |

Everything runs **locally in the browser**. The video never leaves your computer.

## Baton

The companion is a cartoon of a real ginger cat called Baton ("loaf" in Russian). He lies stretched along the header, cheers when a letter is accepted, tilts his head when the sign looks wrong and dozes off when no hand is in view. In the translator he is the tired note-taker in glasses; while the hand model loads he lies on his back batting the red tracking dot. He is drawn in SVG and animated with CSS, so there are no image files.

## How it works

1. **Hand tracking.** [MediaPipe Hand Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker) finds 21 points on the hand in every video frame.
2. **Canonical hand shape.** The points are moved so the wrist is at the origin, rotated so the middle finger points up, scaled by palm length, and a left hand is mirrored into a right hand. The classifier therefore does not care where the hand is, how big it is, how it is tilted or which hand you use.
3. **Classifier.** A small neural network (42 → 160 → 96 → 23, ReLU) trained with scikit-learn and run in plain JavaScript. Letters that differ only by hand orientation (K/P, G/Q, U/H) share a class and are separated by the direction the fingers point.
4. **Personalisation.** Your recorded examples are matched with k-nearest-neighbours and blended with the network, weighted by how close the match is.
5. **Stability.** Predictions are averaged over recent frames. A rule-based check (which fingers are extended or bent) gives human-readable hints and acts as a fallback.

Holdout accuracy is about **94%**, and **~92%** on a test set distorted to simulate new hands and camera angles (different finger proportions, hand turned up to 50°). The network also has a "not a letter" class trained on synthetic open hands: an open palm is rejected about 98% of the time, while real letters are wrongly rejected about 0.1% of the time. A letter counts only when the network and the finger-rule checks agree. The model is trained with the same kind of distortions. These are still estimates; accuracy on a new person improves once they record a few examples of their own.

## Run it locally

The camera only works on `https://` or `localhost`, so serve the folder:

```bash
python -m http.server 8000
# open http://localhost:8000
```

## Desktop app (Windows)

`signtrain.exe` is the same app in an [Electron](https://www.electronjs.org/) window. MediaPipe and the fonts are bundled; the hand model is downloaded once on first launch, and after that it works offline. Only camera access is allowed, and links open in your normal browser. To build it yourself, see `desktop/build.py`.

## Publish with GitHub Pages (free)

1. Create a repository named `signtrain` and upload these files.
2. **Settings → Pages → Build and deployment → Deploy from a branch**, pick `main` and `/ (root)`, then **Save**.
3. After a minute the site is live at `https://<username>.github.io/signtrain/`. It works on phones too.

## Retrain the model

```bash
pip install -r training/requirements.txt
git clone --depth 1 https://github.com/Muhib-Mehdi/ASL-Recognition-System data/upstream
python training/train.py            # writes training/model.json, prints accuracy per letter
python training/embed_model.py      # puts the new model into index.html
```

## Limitations

- J and Z involve motion; only the final hand pose is checked for now.
- Fist-like letters (A, E, M, N, S, T) are the hardest to tell apart from 2D landmarks.
- Fingerspelling is a small part of ASL. Real signing also uses movement, facial expression and grammar, so this is a learning aid, not a full interpreter.

## Roadmap

- Recognize motion (J, Z, common words) with a sequence model.
- Test with Deaf and hard-of-hearing users and ASL learners, and improve from their feedback.
- More sign languages.

## Credits

- Hand tracking: Google MediaPipe (Apache 2.0), loaded from jsDelivr.
- Training data: `keypoint.csv` from [Muhib-Mehdi/ASL-Recognition-System](https://github.com/Muhib-Mehdi/ASL-Recognition-System) (MIT). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- Fonts: Anton, Archivo Narrow and IBM Plex Mono (SIL Open Font License), from Google Fonts.

## License

MIT, see [LICENSE](LICENSE).
