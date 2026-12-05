import assert from 'node:assert/strict';
import { test } from 'node:test';
import { runInNewContext } from 'node:vm';
import { workerDriver } from './worker_driver.mjs';

async function processSegments(options) {
  const inits = [];
  const terminatedAt = [];
  const fetched = [];
  const posted = [];
  const window = {
    __CCTVCodec: { getInstance: () => ({ dct: bytes => Uint8Array.from(new Uint8Array(bytes), b => b + 1).buffer }) },
    __CCTVWorkerFactory() {
      return {
        postMessage(message) {
          if (message.action === 'init') {
            inits.push(JSON.parse(JSON.stringify(message.options)));
            this.onmessage({ data: { action: 'setModuleInitialized' } });
          }
          if (message.action === 'flush') {
            for (const type of ['video', 'audio']) {
              this.onmessage({ data: { action: 'data', segment: {
                type, initSegment: new Uint8Array([1]), data: new Uint8Array([2, 3]),
              } } });
            }
            this.onmessage({ data: { action: 'done', type: 'transmuxed' } });
          }
        },
        terminate() { terminatedAt.push(fetched.length); },
      };
    },
  };
  const result = await runInNewContext(workerDriver({ port: 17892, ...options }), {
    window, ArrayBuffer, Uint8Array, setTimeout, clearTimeout,
    console: { log() {} },
    async fetch(url, request) {
      if (request) posted.push([new URL(url).searchParams.get('type'), [...new Uint8Array(request.body)]]);
      else fetched.push(Number(new URL(url).pathname.match(/\/(\d+)\.ts$/)[1]));
      return { arrayBuffer: async () => new ArrayBuffer(1) };
    },
  }, { timeout: 1000 });
  return { inits, terminatedAt, fetched, posted, result };
}

test('the executed worker uses captured defaults, resets at boundaries and decrypts video only', async () => {
  const output = await processSegments({ segmentCount: 101 });
  assert.deepEqual(output.inits, Array.from({ length: 3 }, () => ({
    remux: false, alignGopsAtEnd: false, keepOriginalTimestamps: true, loaderType: 'main',
    moduleURI: 'https://player.cntv.cn/h5vod/cctv.worker.js', mediaTagID: '_video_player',
  })));
  assert.deepEqual(output.terminatedAt, [50, 100, 101]);
  assert.deepEqual(output.fetched, Array.from({ length: 101 }, (_, i) => i));
  assert.equal(output.result.length, 101);
  assert.deepEqual(output.posted.slice(0, 4), [
    ['video', [1]], ['video', [3, 4]], ['audio', [1]], ['audio', [2, 3]],
  ]);
});

test('reset interval is relative to start and accepts a captured media tag override', async () => {
  const output = await processSegments({ segmentStart: 7, segmentCount: 5, resetEvery: 2, mediaTagID: 'captured-tag' });
  assert.deepEqual(output.fetched, [7, 8, 9, 10, 11]);
  assert.deepEqual(output.terminatedAt, [2, 4, 5]);
  assert.ok(output.inits.every(init => init.mediaTagID === 'captured-tag'));
  const disabled = await processSegments({ segmentCount: 3, resetEvery: 0 });
  assert.equal(disabled.inits.length, 1);
  assert.deepEqual(disabled.terminatedAt, [3]);
});
