// signtrain desktop: an Electron window around the same web app.
// MediaPipe and the fonts ship inside the app; the hand model (~8 MB) is
// downloaded once on first launch and then works offline.
const { app, BrowserWindow, protocol, session, shell, Menu, net } = require("electron");
const path = require("path");
const fs = require("fs");

const MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task";
const MIME = { ".html": "text/html", ".mjs": "text/javascript", ".js": "text/javascript", ".wasm": "application/wasm",
               ".css": "text/css", ".woff2": "font/woff2", ".woff": "font/woff", ".png": "image/png", ".json": "application/json",
               ".task": "application/octet-stream" };

// app:// behaves like a secure https origin, so the camera and WebAssembly work
protocol.registerSchemesAsPrivileged([{ scheme: "app",
  privileges: { standard: true, secure: true, supportFetchAPI: true, corsEnabled: true, stream: true } }]);

async function modelFile() {
  const file = path.join(app.getPath("userData"), "hand_landmarker.task");
  if (fs.existsSync(file) && fs.statSync(file).size > 1e6) return file;
  const res = await net.fetch(MODEL_URL);
  if (!res.ok) throw new Error("model download failed: HTTP " + res.status);
  fs.writeFileSync(file + ".part", Buffer.from(await res.arrayBuffer()));
  fs.renameSync(file + ".part", file);
  return file;
}

function serveFile(file) {
  return new Response(fs.readFileSync(file), { headers: { "content-type": MIME[path.extname(file)] || "application/octet-stream" } });
}

function createWindow() {
  const win = new BrowserWindow({
    width: 1320, height: 900, minWidth: 420, minHeight: 600,
    title: "signtrain", backgroundColor: "#0a0c11", autoHideMenuBar: true,
    icon: path.join(__dirname, "icon.png"),
    webPreferences: { contextIsolation: true, sandbox: true }
  });
  // links (photo of a sign, GitHub) open in the normal browser
  win.webContents.setWindowOpenHandler(({ url }) => {
    if (/^https:\/\//.test(url)) shell.openExternal(url);
    return { action: "deny" };
  });
  win.webContents.on("will-navigate", (e, url) => { if (!url.startsWith("app://")) { e.preventDefault(); if (/^https:\/\//.test(url)) shell.openExternal(url); } });
  win.loadURL("app://local/index.html");
}

app.whenReady().then(() => {
  Menu.setApplicationMenu(null);
  const root = __dirname;
  protocol.handle("app", async (req) => {
    const p = decodeURIComponent(new URL(req.url).pathname);
    try {
      if (p === "/model/hand_landmarker.task") return serveFile(await modelFile());
      const file = path.normalize(path.join(root, p));
      if (!file.startsWith(root + path.sep) || !fs.existsSync(file)) return new Response("not found", { status: 404 });
      return serveFile(file);
    } catch (err) {
      return new Response(String(err.message || err), { status: 502 });
    }
  });
  // only the camera may be requested; everything else is refused
  session.defaultSession.setPermissionRequestHandler((wc, permission, cb, details) =>
    cb(permission === "media" && (details.mediaTypes || ["video"]).every(t => t === "video")));
  session.defaultSession.setPermissionCheckHandler((wc, permission) => permission === "media");
  createWindow();
});

app.on("window-all-closed", () => app.quit());
