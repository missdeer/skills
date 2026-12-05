export function workerDriver({ mediaTagID = "_video_player", resetEvery = 50, segmentStart = 0, segmentCount, port }) {
  return `
(async () => {
  if (typeof window.__CCTVWorkerFactory !== "function") throw new Error("worker factory missing");
  if (!window.__CCTVCodec) throw new Error("CCTV codec missing");
  let worker;
  async function startWorker() {
    worker = window.__CCTVWorkerFactory();
    const ready = new Promise((resolve) => {
      const prev = worker.onmessage;
      worker.onmessage = (event) => {
        if (event.data && event.data.action === "setModuleInitialized") resolve(event.data);
        if (prev) prev.call(worker, event);
      };
    });
    worker.postMessage({ action: "init", options: {
      remux: false,
      alignGopsAtEnd: false,
      keepOriginalTimestamps: true,
      loaderType: "main",
      moduleURI: "https://player.cntv.cn/h5vod/cctv.worker.js",
      mediaTagID: ${JSON.stringify(mediaTagID)}
    }});
    await ready;
  }
  await startWorker();

  function bytesFrom(value, byteOffset, byteLength) {
    if (!value) return new Uint8Array(0);
    if (value instanceof ArrayBuffer) return new Uint8Array(value, byteOffset || 0, byteLength || value.byteLength);
    if (ArrayBuffer.isView(value)) return new Uint8Array(value.buffer, value.byteOffset, value.byteLength);
    if (value.data) return bytesFrom(value.data, value.byteOffset, value.byteLength);
    return new Uint8Array(0);
  }
  function maybeDecryptVideo(type, bytes) {
    if (type !== "video" || !bytes || !bytes.byteLength) return bytes;
    return new Uint8Array(window.__CCTVCodec.getInstance().dct(bytes.slice().buffer));
  }
  async function postBytes(type, bytes) {
    if (!bytes || !bytes.byteLength) return;
    await fetch("http://127.0.0.1:${port}/out?type=" + encodeURIComponent(type || "unknown"), {
      method: "POST",
      mode: "cors",
      headers: { "content-type": "application/octet-stream" },
      body: bytes.slice().buffer
    });
  }
  async function transmuxOne(index) {
    const input = await (await fetch("http://127.0.0.1:${port}/ts/" + index + ".ts")).arrayBuffer();
    const outputs = [];
    const done = new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error("timeout segment " + index)), 30000);
      worker.onmessage = (event) => {
        const d = event.data || {};
        if (d.action === "data") {
          outputs.push({ segment: d.segment, byteOffset: d.byteOffset || 0, byteLength: d.byteLength || 0 });
        } else if (d.action === "done" && d.type === "transmuxed") {
          clearTimeout(timer);
          resolve();
        }
      };
    });
    worker.postMessage({ action: "push", data: input, byteOffset: 0, byteLength: input.byteLength }, [input]);
    worker.postMessage({ action: "flush" });
    await done;
    for (const output of outputs) {
      const seg = output.segment;
      const type = seg.type || "unknown";
      const media = bytesFrom(seg.data, output.byteOffset, output.byteLength);
      const decrypted = maybeDecryptVideo(type, media);
      await postBytes(type, bytesFrom(seg.initSegment));
      await postBytes(type, decrypted);
    }
    return outputs.map((output) => {
      const seg = output.segment;
      const media = bytesFrom(seg.data, output.byteOffset, output.byteLength);
      return {
        type: seg.type,
        init: bytesFrom(seg.initSegment).byteLength,
        data: media.byteLength,
        decryptedData: maybeDecryptVideo(seg.type, media).byteLength,
        byteOffset: output.byteOffset,
        byteLength: output.byteLength
      };
    });
  }

  const result = [];
  for (let i = ${segmentStart}; i < ${segmentStart + segmentCount}; i++) {
    if (i > ${segmentStart} && ${resetEvery} > 0 && (i - ${segmentStart}) % ${resetEvery} === 0) {
      worker.terminate();
      await startWorker();
    }
    const item = await transmuxOne(i);
    result.push({ index: i, item });
    if ((i - ${segmentStart}) % 20 === 0) console.log("processed", i, item);
  }
  worker.terminate();
  return result;
})()
`;
}
