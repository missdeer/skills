import fs from "node:fs";
import fsp from "node:fs/promises";
import http from "node:http";
import path from "node:path";
import { workerDriver } from "./worker_driver.mjs";

const args = new Map();
for (let i = 2; i < process.argv.length; i++) {
  if (process.argv[i].startsWith("--")) args.set(process.argv[i], process.argv[i + 1]);
}

const debugBase = args.get("--debug") || "http://127.0.0.1:9222";
const pageUrl = args.get("--page-url");
const outDir = path.resolve(args.get("--out-dir") || "worker_out");
const tsDir = path.resolve(args.get("--ts-dir") || "ts_temp");
const driverPath = args.get("--driver") || "vhs_drm2.driver.js";
const mediaTagID = args.get("--media-tag-id") || undefined;
const resetEvery = args.get("--reset-every") ? Number(args.get("--reset-every")) : undefined;
const segmentStart = Number(args.get("--start") || 0);
const port = Number(args.get("--port") || 17892);

if (!pageUrl) throw new Error("Missing --page-url <CCTV page URL>");

const tsFiles = (await fsp.readdir(tsDir))
  .filter((name) => /^\d+\.ts$/i.test(name))
  .map((name) => Number(path.basename(name, ".ts")))
  .sort((a, b) => a - b);
const segmentCount = Number(args.get("--count") || (tsFiles.at(-1) - segmentStart + 1));

await fsp.rm(outDir, { recursive: true, force: true });
await fsp.mkdir(outDir, { recursive: true });

const outStreams = new Map();
const stats = {};
function outputStream(type) {
  const name = type || "unknown";
  if (!outStreams.has(name)) {
    outStreams.set(name, fs.createWriteStream(path.join(outDir, `${name}.mp4frag`)));
    stats[name] = { chunks: 0, bytes: 0 };
  }
  return outStreams.get(name);
}

const server = http.createServer((req, res) => {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers", "content-type");
  if (req.method === "OPTIONS") return void (res.writeHead(204), res.end());
  const u = new URL(req.url, `http://127.0.0.1:${port}`);
  if (req.method === "GET" && u.pathname.startsWith("/ts/")) {
    fs.createReadStream(path.join(tsDir, path.basename(u.pathname)))
      .on("error", () => {
        res.writeHead(404);
        res.end();
      })
      .pipe(res);
    return;
  }
  if (req.method === "POST" && u.pathname === "/out") {
    const type = u.searchParams.get("type") || "unknown";
    const ws = outputStream(type);
    req.on("data", (buf) => {
      stats[type].chunks++;
      stats[type].bytes += buf.length;
      ws.write(buf);
    });
    req.on("end", () => {
      res.writeHead(204);
      res.end();
    });
    return;
  }
  res.writeHead(404);
  res.end();
});
await new Promise((resolve) => server.listen(port, "127.0.0.1", resolve));

const target = await (await fetch(`${debugBase}/json/new?${encodeURIComponent(pageUrl)}`, { method: "PUT" })).json();
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((resolve, reject) => {
  ws.addEventListener("open", resolve, { once: true });
  ws.addEventListener("error", reject, { once: true });
});

let nextId = 1;
const pending = new Map();
ws.addEventListener("message", (event) => {
  const msg = JSON.parse(event.data);
  if (msg.id && pending.has(msg.id)) {
    const { resolve, reject } = pending.get(msg.id);
    pending.delete(msg.id);
    msg.error ? reject(new Error(JSON.stringify(msg.error))) : resolve(msg.result);
  }
});
function cdp(method, params = {}) {
  const id = nextId++;
  ws.send(JSON.stringify({ id, method, params }));
  return new Promise((resolve, reject) => pending.set(id, { resolve, reject }));
}

await cdp("Page.enable");
await cdp("Runtime.enable");
await new Promise((resolve) => setTimeout(resolve, 12000));

const patch = await fsp.readFile(driverPath, "utf8");
const injected = await cdp("Runtime.evaluate", {
  expression: `${patch}\n//# sourceURL=vhs_drm2.driver.injected.js\ntrue`,
  returnByValue: true,
  awaitPromise: true,
});
if (injected.exceptionDetails) throw new Error(JSON.stringify(injected.exceptionDetails, null, 2));

const driver = workerDriver({ mediaTagID, resetEvery, segmentStart, segmentCount, port });

const result = await cdp("Runtime.evaluate", {
  expression: driver,
  returnByValue: true,
  awaitPromise: true,
  userGesture: true,
});
if (result.exceptionDetails) {
  throw new Error(JSON.stringify(result.exceptionDetails, null, 2));
}

await fsp.writeFile(path.join(outDir, "segments.json"), JSON.stringify(result.result.value, null, 2));
for (const stream of outStreams.values()) {
  await new Promise((resolve) => stream.end(resolve));
}
await fsp.writeFile(path.join(outDir, "stats.json"), JSON.stringify(stats, null, 2));
server.close();
ws.close();
console.log(`processed ${result.result.value.length} segments`);
console.log(stats);
