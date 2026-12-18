/* Thin cross-host Wasm transport for Pomny checks.
 *
 * JSC/Node CLI:
 *   wasm-loader.js trace MODULE.wasm PLAN
 *   wasm-loader.js graph MODULE.wasm EVENT_COUNT
 *
 * The loader performs no comparison and contains no expected Pomny behavior.
 * It only marshals strings/integers, invokes exports, and prints observations.
 * In a browser, PomnyWasmLoader.instantiate(bytes, imports) exposes the same
 * low-level string and integer adapters to the page's own script.
 */
(function (root) {
  "use strict";

  const bytesOf = value => value instanceof Uint8Array ? value : new Uint8Array(value);
  const encode = text => {
    const raw = unescape(encodeURIComponent(text)), bytes = new Uint8Array(raw.length);
    for (let at = 0; at < raw.length; ++at) bytes[at] = raw.charCodeAt(at);
    return bytes;
  };
  const decode = bytes => {
    let raw = "";
    for (const byte of bytes) raw += String.fromCharCode(byte);
    return decodeURIComponent(escape(raw));
  };
  const hex = text => Array.from(encode(text), byte => byte.toString(16).padStart(2, "0")).join("");
  const bytesHex = bytes => Array.from(bytesOf(bytes), byte => byte.toString(16).padStart(2, "0")).join("");

  function adapters(instance) {
    const x = instance.exports;
    const put = text => {
      const bytes = encode(text);
      const lacking = bytes.length - x.memory.buffer.byteLength;
      if (lacking > 0) x.__rt_memory_grow(Math.ceil(lacking / 65536));
      new Uint8Array(x.memory.buffer).set(bytes);
      return x.__rt_string_from_lm(bytes.length);
    };
    const get = value => {
      const length = x.__rt_string_to_lm(value);
      return decode(new Uint8Array(x.memory.buffer, 0, length));
    };
    const integer = value => x.__rt_aint_from_i64(BigInt(value));
    const number = value => Number(x.__rt_aint_to_i64_checked(value));
    const list = values => {
      let result = x.argsEmpty();
      for (let at = values.length - 1; at >= 0; --at) result = x.argPush(put(values[at]), result);
      return result;
    };
    return {x, put, get, integer, number, list};
  }

  function instantiate(bytes, imports = {}) {
    const module = new WebAssembly.Module(bytesOf(bytes));
    const instance = new WebAssembly.Instance(module, imports);
    return {module, instance, ...adapters(instance)};
  }

  function nowNs() {
    if (typeof preciseTime === "function") return preciseTime() * 1e9;
    if (root.performance && typeof root.performance.now === "function") return root.performance.now() * 1e6;
    return Date.now() * 1e6;
  }

  function instantiateTimed(bytes) {
    const t0 = nowNs(), module = new WebAssembly.Module(bytesOf(bytes)), t1 = nowNs();
    const instance = new WebAssembly.Instance(module, {}), t2 = nowNs();
    return {api: {module, instance, ...adapters(instance)}, compileNs: t1 - t0, instantiateNs: t2 - t1};
  }

  function prepare(bytes, planText, sourceText, kind) {
    const timed = instantiateTimed(bytes), api = timed.api, {x, put, integer, list} = api;
    const t0 = nowNs();
    const tables = sourceText === undefined ? x.load() : x.load(put(sourceText), put(kind));
    const initial = x.begin(tables), t1 = nowNs();
    const states = [], events = [], values = [];
    let state = initial;
    for (const raw of planText.split(/\r?\n/)) {
      if (!raw) continue;
      if (raw === "R") { state = initial; continue; }
      const fields = raw.split("\t"), event = integer(fields.shift()), args = list(fields);
      states.push(state); events.push(event); values.push(args);
      state = x.happen(tables, state, event, args);
    }
    return {timed, api, tables, initial, states, events, values, loadBeginNs: t1 - t0};
  }

  function trace(bytes, planText) {
    const api = instantiate(bytes), {x, get, integer, list} = api;
    const tables = x.load();
    let state;
    const rows = [];
    for (const raw of planText.split(/\r?\n/)) {
      if (!raw) continue;
      if (raw === "R") {
        state = x.begin(tables);
        rows.push(`I\t${hex(get(x.render(tables, state)))}\t${hex(get(x.stored(state)))}`);
        continue;
      }
      if (state === undefined) throw new Error("plan event before reset");
      const fields = raw.split("\t"), event = integer(fields.shift()), args = list(fields);
      const may = Boolean(x.may(tables, state, event, args));
      const why = get(x.whyNot(tables, state, event, args));
      state = x.happen(tables, state, event, args);
      rows.push(`E\t${may ? 1 : 0}\t${hex(why)}\t${hex(get(x.render(tables, state)))}\t${hex(get(x.stored(state)))}`);
    }
    return rows.join("\n") + "\n";
  }

  function graph(bytes, eventCount) {
    const api = instantiate(bytes), {x, get, integer} = api;
    const tables = x.load(), args = x.argsEmpty(), first = x.begin(tables);
    const states = [first], keys = [get(x.stored(first))], ids = new Map([[keys[0], 0]]), rows = [];
    for (let at = 0; at < states.length; ++at) {
      const state = states[at];
      rows.push(`G\t${at}\t${hex(keys[at])}\t${hex(get(x.render(tables, state)))}`);
      for (let event = 0; event < eventCount; ++event) {
        const value = integer(event), may = Boolean(x.may(tables, state, value, args));
        const why = get(x.whyNot(tables, state, value, args));
        const next = x.happen(tables, state, value, args), key = get(x.stored(next));
        let target = ids.get(key);
        if (target === undefined) {
          target = states.length;
          ids.set(key, target); states.push(next); keys.push(key);
          if (states.length > 200000) throw new Error("graph state limit");
        }
        rows.push(`T\t${at}\t${event}\t${may ? 1 : 0}\t${hex(why)}\t${target}`);
      }
    }
    return rows.join("\n") + "\n";
  }

  function cold(bytes, sourceText, kind) {
    const p = prepare(bytes, "", sourceText, kind), timed = p.timed;
    return `C\t${Math.round(timed.compileNs)}\t${Math.round(timed.instantiateNs)}\t${Math.round(p.loadBeginNs)}\n`;
  }

  function timedCalls(bytes, planText, phase, count, sourceText, kind) {
    const p = prepare(bytes, planText, sourceText, kind), {x, get, number} = p.api;
    if (!p.states.length) throw new Error("timing plan has no events");
    const ring = new Array(64); let sink = 0;
    const start = nowNs();
    for (let i = 0; i < count; ++i) {
      const j = i % p.states.length, state = p.states[j], event = p.events[j], args = p.values[j];
      if (phase === "happen") {
        const next = x.happen(p.tables, state, event, args); ring[i % 64] = next; sink += number(x.stat(next));
      } else if (phase === "render") ring[i % 64] = x.render(p.tables, state);
      else if (phase === "happenRender") ring[i % 64] = x.render(p.tables, x.happen(p.tables, state, event, args));
      else if (phase === "may") sink += Number(Boolean(x.may(p.tables, state, event, args)));
      else if (phase === "whyNot") ring[i % 64] = x.whyNot(p.tables, state, event, args);
      else if (phase === "stored") ring[i % 64] = x.stored(state);
      else throw new Error("unknown timing phase " + phase);
    }
    const elapsed = nowNs() - start;
    if (ring[0] !== undefined && phase !== "happen") sink += String(get(ring[0])).length;
    return `M\t${phase}\t${count}\t${Math.round(elapsed)}\t${sink}\n`;
  }

  const api = {instantiate, adapters, trace, graph, cold, timedCalls, hex};
  root.PomnyWasmLoader = api;

  function cli() {
    const node = typeof process !== "undefined" && process.versions && process.versions.node;
    const args = node ? process.argv.slice(2) : Array.from(root.arguments || []);
    if (!args.length) return;
    const fs = node ? require("fs") : null;
    const readBytes = path => node ? fs.readFileSync(path) : read(path, "binary");
    const readText = path => node ? fs.readFileSync(path, "utf8") : read(path);
    const emit = text => node ? process.stdout.write(text) : print(text.replace(/\n$/, ""));
    const [mode, wasm, input] = args;
    if (mode === "trace") emit(trace(readBytes(wasm), readText(input)));
    else if (mode === "graph") emit(graph(readBytes(wasm), Number(input)));
    else if (mode === "cold") emit(cold(readBytes(wasm), input && input !== "-" ? readText(input) : undefined, args[3]));
    else if (mode === "time") emit(timedCalls(readBytes(wasm), readText(input), args[3], Number(args[4]), args[5] && args[5] !== "-" ? readText(args[5]) : undefined, args[6]));
    else if (mode === "size") emit(`Z\t${readBytes(wasm).byteLength}\n`);
    else if (mode === "hex") emit(bytesHex(readBytes(wasm)) + "\n");
    else throw new Error("wasm-loader trace MODULE PLAN | graph MODULE EVENT_COUNT | cold MODULE [SOURCE|- MODE] | time MODULE PLAN PHASE COUNT [SOURCE|- MODE] | size FILE | hex FILE");
  }

  if (typeof window === "undefined") {
    try { cli(); }
    catch (error) {
      const text = "LOADER ERROR: " + String(error) + "\n" + (error.stack || "");
      if (typeof process !== "undefined" && process.stderr) { process.stderr.write(text + "\n"); process.exitCode = 1; }
      else { print(text); if (typeof quit === "function") quit(1); }
    }
  }
})(globalThis);
