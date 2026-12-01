#!/usr/bin/env node
import { readFile, writeFile } from 'node:fs/promises';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { createInterface } from 'node:readline';

export function endpoint(value = 'ws://127.0.0.1:9222/session') {
  const url = new URL(value);
  if (url.protocol !== 'ws:' || !['127.0.0.1', 'localhost', '[::1]'].includes(url.hostname)
      || url.pathname !== '/session' || url.username || url.password || url.search || url.hash) {
    throw new Error('FIREFOX_BIDI_URL must be ws://<loopback>:<port>/session');
  }
  return url.href;
}

export class BiDi {
  constructor(url, Socket = WebSocket, timeout = 20_000) {
    this.socket = new Socket(endpoint(url));
    this.timeout = timeout;
    this.nextId = 0;
    this.pending = new Map();
    this.ready = new Promise((resolveReady, rejectReady) => {
      const timer = setTimeout(() => {
        rejectReady(new Error('Firefox connection timed out; check --remote-debugging-port'));
        this.socket.close();
      }, timeout);
      this.socket.addEventListener('open', () => { clearTimeout(timer); resolveReady(); }, { once: true });
      const failed = () => {
        clearTimeout(timer);
        const error = new Error('Firefox connection failed or closed; check its BiDi port and profile');
        rejectReady(error);
        for (const request of this.pending.values()) request.reject(error);
      };
      this.socket.addEventListener('error', failed);
      this.socket.addEventListener('close', failed);
    });
    this.socket.addEventListener('message', event => {
      let response;
      try { response = JSON.parse(event.data); }
      catch {
        for (const request of this.pending.values()) request.reject(new Error('Invalid BiDi JSON response'));
        return;
      }
      const request = this.pending.get(response.id);
      if (!request) return; // Events have no command id.
      if (response.type === 'error') request.reject(new Error(`${response.error}: ${response.message}`));
      else request.resolve(response.result);
    });
  }

  async send(method, params = {}) {
    await this.ready;
    const id = ++this.nextId;
    return new Promise((resolveResult, rejectResult) => {
      const timer = setTimeout(() => finish(rejectResult, new Error(`Timed out: ${method}; inspect page before retrying`)), this.timeout);
      const finish = (callback, value) => {
        clearTimeout(timer);
        this.pending.delete(id);
        callback(value);
      };
      this.pending.set(id, {
        resolve: value => finish(resolveResult, value),
        reject: error => finish(rejectResult, error),
      });
      try { this.socket.send(JSON.stringify({ id, method, params })); }
      catch (error) { finish(rejectResult, error); }
    });
  }
}

export function requestsFrom(value) {
  const requests = Array.isArray(value) ? value : [value];
  if (!requests.length) throw new Error('Request array must not be empty');
  for (const request of requests) {
    if (!request || typeof request.method !== 'string' || !request.method.includes('.')
        || request.method.startsWith('session.') || !request.params
        || typeof request.params !== 'object' || Array.isArray(request.params)) {
      throw new Error('Each request needs method and object params; session.* is managed by this script');
    }
    if (request.output !== undefined && (request.method !== 'browsingContext.captureScreenshot'
        || typeof request.output !== 'string' || !request.output)) {
      throw new Error('output must be a nonempty screenshot file path');
    }
  }
  return requests;
}

export async function* interactiveRequests(lines) {
  const iterator = lines[Symbol.asyncIterator]();
  yield { method: 'browsingContext.getTree', params: {} };
  for await (const line of iterator) {
    if (line.trim() === 'quit') return;
    if (line.trim()) yield* requestsFrom(JSON.parse(line));
  }
}

export async function run(requests, client, emit = value => console.log(JSON.stringify(value))) {
  let session = false;
  let primaryError;
  try {
    if (!requests?.[Symbol.asyncIterator]) requests = requestsFrom(requests);
    await client.send('session.new', { capabilities: {} });
    session = true;
    for await (const request of requests) {
      let result = await client.send(request.method, request.params);
      if (result?.type === 'exception') {
        throw new Error(`Page JavaScript failed: ${result.exceptionDetails?.text ?? 'unknown exception'}`);
      }
      if (request.output) {
        const path = resolve(request.output);
        await writeFile(path, Buffer.from(result.data, 'base64'), { flag: 'wx' });
        result = { path };
      }
      emit({ method: request.method, result });
    }
  } catch (error) {
    primaryError = error;
    throw error;
  } finally {
    try {
      if (session && client.socket.readyState === 1) await client.send('session.end');
    } catch (error) {
      if (!primaryError) throw error;
    } finally {
      client.socket.close();
    }
  }
}

async function main() {
  const args = process.argv.slice(2);
  if (args[0] === '--help') {
    console.log('Usage: node firefox.mjs [--interactive|request.json|-]\nInteractive: initial tab list, then one JSON request per line; quit ends the session.\nDefault: browsingContext.getTree. FIREFOX_BIDI_URL overrides the local endpoint.');
    return;
  }
  if (args.length > 1) throw new Error('Expected one JSON file, - for stdin, or no arguments');
  if (args[0] === '--interactive') {
    const lines = createInterface({ input: process.stdin, terminal: false });
    try {
      await run(interactiveRequests(lines), new BiDi(process.env.FIREFOX_BIDI_URL));
    } finally {
      lines.close();
      process.stdin.pause();
    }
    return;
  }
  const source = args[0] === '-' ? readFileSync(0, 'utf8')
    : args[0] ? await readFile(args[0], 'utf8') : null;
  const requests = requestsFrom(source === null
    ? { method: 'browsingContext.getTree', params: {} } : JSON.parse(source));
  await run(requests, new BiDi(process.env.FIREFOX_BIDI_URL));
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  main().catch(error => { console.error(error.message); process.exitCode = 1; });
}
