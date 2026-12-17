// jsc --maxPerThreadStackUsage=250000 aot/profile_scoped.js -- OUT TRACE [ENGINE.wasm]
// Phase profiler for the shared scoped API. It intentionally uses the same
// calls and corpus as validate_all.js, but reports each exported phase alone.
const [dir, tracePath, enginePath, onlyPhase] = arguments;
const hasEngine = Boolean(enginePath && enginePath !== '-');
const time = () => preciseTime() * 1000;
const exact = text => JSON.parse(text.replace(
    /"(?:\\[\s\S]|[^"\\])*"|(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)/g,
    (token, number) => number === undefined ? token : JSON.stringify(number)));
const enc = s => Uint8Array.from(unescape(encodeURIComponent(s)), c => c.charCodeAt(0));
const bytes = read(hasEngine ? enginePath : dir + '/compiled.wasm', 'binary');
const t0 = time(), module = new WebAssembly.Module(bytes), t1 = time();
const x = new WebAssembly.Instance(module, {}).exports, t2 = time();
const integer = n => x.__rt_aint_from_i64(BigInt(n));
const put = s => {
    const b = enc(s);
    if (b.length > x.memory.buffer.byteLength)
        x.__rt_memory_grow(Math.ceil((b.length - x.memory.buffer.byteLength) / 65536));
    new Uint8Array(x.memory.buffer).set(b);
    return x.__rt_string_from_lm(b.length);
};
const args = values => {
    let result = x.argsEmpty();
    for (let i = values.length - 1; i >= 0; --i) result = x.argPush(put(values[i]), result);
    return result;
};
const meta = hasEngine ? JSON.parse(read(dir + '/manifest.json')) : null;
const tLoad0 = time();
const tables = hasEngine ? x.load(put(read(dir + '/source.pomny')), put(meta.mode)) : x.load();
const tLoad1 = time();
const initial = x.begin(tables), tBegin = time();
const initialRendered = x.render(tables, initial), tRender = time();

const trace = exact(read(tracePath));
const states = [], events = [], values = [], rows = [];
let state = initial;
for (let i = 1; i < trace.length && states.length < 2048; ++i) {
    const row = trace[i], event = integer(row.event), eventArgs = args(row.args);
    states.push(state); events.push(event); values.push(eventArgs); rows.push(row);
    state = x.happen(tables, state, event, eventArgs);
}
if (!states.length) throw Error('profile trace has no events');

if (onlyPhase === 'eventDetails') {
    const details = [];
    for (let j = 0; j < states.length; ++j) {
        const count = 20, next = x.happen(tables, states[j], events[j], values[j]);
        let start = time();
        for (let i = 0; i < count; ++i) x.happen(tables, states[j], events[j], values[j]);
        const happenNs = (time() - start) * 1e6 / count;
        start = time();
        for (let i = 0; i < count; ++i) x.render(tables, next);
        const renderNs = (time() - start) * 1e6 / count;
        const before = trace[j].stored;
        details.push({at: j + 1, label: rows[j].label, may: rows[j].may,
                      cells: before.cells.length, people: before.people.length,
                      happenNs, renderNs});
    }
    details.sort((a, b) => b.happenNs - a.happenNs);
    print(JSON.stringify({status: 'PASS', engine: hasEngine, details}));
    quit();
}

const ring = new Array(64);
let sink = 0;
function run(name, count) {
    const start = time();
    for (let i = 0; i < count; ++i) {
        const j = i % states.length;
        switch (name) {
        case 'happen':
            ring[i % ring.length] = x.happen(tables, states[j], events[j], values[j]);
            break;
        case 'render':
            ring[i % ring.length] = x.render(tables, states[j]);
            break;
        case 'happenRender': {
            const next = x.happen(tables, states[j], events[j], values[j]);
            ring[i % ring.length] = x.render(tables, next);
            break;
        }
        case 'may':
            sink += Boolean(x.may(tables, states[j], events[j], values[j]));
            break;
        case 'whyNot':
            ring[i % ring.length] = x.whyNot(tables, states[j], events[j], values[j]);
            break;
        case 'stored':
            ring[i % ring.length] = x.stored(states[j]);
            break;
        }
    }
    return (time() - start) * 1e6 / count;
}
function measure(name) {
    const estimate = run(name, 100);
    const count = Math.max(100, Math.min(20000, Math.floor(150000000 / Math.max(estimate, 1))));
    run(name, count);
    const samples = [];
    for (let i = 0; i < 5; ++i) samples.push(run(name, count));
    samples.sort((a, b) => a - b);
    return {medianNs: samples[2], samples, callsPerRound: count};
}
const phases = {};
for (const name of onlyPhase ? [onlyPhase] : ['happen', 'render', 'happenRender', 'may', 'whyNot', 'stored'])
    phases[name] = measure(name);
print(JSON.stringify({
    status: 'PASS', engine: hasEngine, traceEvents: states.length,
    cold: {compileMs: t1 - t0, instantiateMs: t2 - t1,
           loadMs: tLoad1 - tLoad0, beginMs: tBegin - tLoad1,
           initialRenderMs: tRender - tBegin},
    phases, sink, initialRendered: Boolean(initialRendered)
}));
