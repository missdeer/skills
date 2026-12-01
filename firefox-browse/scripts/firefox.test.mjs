import assert from 'node:assert/strict';
import { test } from 'node:test';
import { mkdtemp, readFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { BiDi, endpoint, requestsFrom, run, interactiveRequests } from './firefox.mjs';
import { PassThrough } from 'node:stream';
import { createInterface } from 'node:readline';

class Socket extends EventTarget {
  constructor() {
    super();
    this.readyState = 0;
    this.sent = [];
    queueMicrotask(() => { this.readyState = 1; this.dispatchEvent(new Event('open')); });
  }
  send(json) { this.sent.push(JSON.parse(json)); }
  reply(message) { this.dispatchEvent(new MessageEvent('message', { data: JSON.stringify(message) })); }
  close() { this.readyState = 3; this.dispatchEvent(new Event('close')); }
}

test('accepts only local session endpoints and rejects malformed requests before execution', () => {
  assert.equal(endpoint(), 'ws://127.0.0.1:9222/session');
  for (const url of ['ws://example.com/session', 'http://127.0.0.1/session',
    'ws://127.0.0.1/session/other', 'ws://user@localhost/session', 'ws://localhost/session?x=1']) {
    assert.throws(() => endpoint(url));
  }
  for (const request of [[], null, { method: 'session.end', params: {} },
    { method: 'script.evaluate', params: [] },
    { method: 'browsingContext.navigate', params: {}, output: 'file' }]) {
    assert.throws(() => requestsFrom(request));
  }
});

test('routes responses by id while ignoring events and propagates protocol errors', async () => {
  const client = new BiDi(undefined, Socket);
  await client.ready;
  const first = client.send('first');
  const second = client.send('second');
  await Promise.resolve();
  client.socket.reply({ type: 'event', method: 'log.entryAdded' });
  client.socket.reply({ id: 2, type: 'success', result: { second: true } });
  client.socket.reply({ id: 1, type: 'success', result: { first: true } });
  assert.deepEqual(await first, { first: true });
  assert.deepEqual(await second, { second: true });
  const failed = client.send('bad');
  await Promise.resolve();
  client.socket.reply({ id: 3, type: 'error', error: 'no such frame', message: 'gone' });
  await assert.rejects(failed, /no such frame: gone/);
  assert.equal(client.pending.size, 0);
  client.socket.close();
});

test('rejects pending calls on disconnect and on timeout', async () => {
  const client = new BiDi(undefined, Socket, 30);
  await client.ready;
  await assert.rejects(client.send('slow'), /Timed out: slow/);
  const pending = client.send('disconnected');
  await Promise.resolve();
  client.socket.close();
  await assert.rejects(pending, /closed/);
  assert.equal(client.pending.size, 0);
});

function fakeClient(respond) {
  return {
    calls: [],
    socket: { readyState: 1, close() { this.readyState = 3; } },
    async send(method, params) {
      this.calls.push({ method, params });
      return respond(method, params);
    },
  };
}

test('interactive requests reuse the session and its returned context until quit', async () => {
  const input = new PassThrough();
  const lines = createInterface({ input, terminal: false });
  const client = fakeClient((method, params) => {
    if (method === 'browsingContext.getTree') return { contexts: [{ context: 'session-specific-id' }] };
    if (method === 'script.evaluate') assert.equal(params.target.context, 'session-specific-id');
    return {};
  });
  const output = [];
  try {
    await run(interactiveRequests(lines), client, value => {
      output.push(value);
      if (value.method === 'browsingContext.getTree') {
        input.write(JSON.stringify({ method: 'script.evaluate', params: {
          expression: 'document.title', target: { context: value.result.contexts[0].context }, awaitPromise: true,
        } }) + '\nquit\n');
      }
    });
    assert.equal(output.length, 2);
    assert.deepEqual(client.calls.map(c => c.method),
      ['session.new', 'browsingContext.getTree', 'script.evaluate', 'session.end']);
  } finally {
    lines.close();
    input.destroy();
  }
});

test('stops a batch on page exceptions and ends only its own session', async () => {
  const client = fakeClient(method => method === 'script.evaluate'
    ? { type: 'exception', exceptionDetails: { text: 'missing element' } } : {});
  await assert.rejects(run([
    { method: 'script.evaluate', params: {} },
    { method: 'browsingContext.navigate', params: {} },
  ], client, () => {}), /missing element/);
  assert.deepEqual(client.calls.map(c => c.method), ['session.new', 'script.evaluate', 'session.end']);
  assert.equal(client.socket.readyState, 3);
});

test('does not end another session when session.new fails', async () => {
  const client = fakeClient(() => { throw new Error('session not created'); });
  await assert.rejects(run({ method: 'browsingContext.getTree', params: {} }, client), /session not created/);
  assert.deepEqual(client.calls.map(c => c.method), ['session.new']);
  assert.equal(client.socket.readyState, 3);
});

test('saves screenshot bytes, emits path, and refuses to overwrite an existing file', async () => {
  const directory = await mkdtemp(join(tmpdir(), 'firefox-browse-'));
  try {
    const path = join(directory, 'page.png');
    const bytes = Buffer.from('screenshot fixture');
    const request = { method: 'browsingContext.captureScreenshot', params: { context: 'tab' }, output: path };
    const client = () => fakeClient(method => method === request.method ? { data: bytes.toString('base64') } : {});
    const output = [];
    await run(request, client(), value => output.push(value));
    assert.deepEqual(await readFile(path), bytes);
    assert.deepEqual(output, [{ method: request.method, result: { path } }]);
    await assert.rejects(run(request, client()), /EEXIST/);
    assert.deepEqual(await readFile(path), bytes);
  } finally {
    await rm(directory, { recursive: true });
  }
});
