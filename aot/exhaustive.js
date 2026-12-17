// jsc --maxPerThreadStackUsage=250000 aot/exhaustive.js -- OUT
// Exhaust a finite no-argument public API through begin/may/whyNot/happen.
const [dir] = arguments;
const meta = JSON.parse(read(dir + '/manifest.json'));
const bytes = read(dir + '/compiled.wasm', 'binary');
const module = new WebAssembly.Module(bytes);
if (WebAssembly.Module.imports(module).length) throw Error('host imports');
const x = new WebAssembly.Instance(module, {}).exports;
const dec = b => {
    let s = '';
    for (const n of b) s += String.fromCharCode(n);
    return decodeURIComponent(escape(s));
};
const get = s => {
    const n = x.__rt_string_to_lm(s);
    return dec(new Uint8Array(x.memory.buffer, 0, n));
};
const integer = n => x.__rt_aint_from_i64(BigInt(n));
const tables = x.load(), empty = x.argsEmpty();
const first = x.begin(tables);
const keyOf = state => get(x.stored(state));
const states = [first], seen = new Map([[keyOf(first), 0]]);
let attempts = 0, accepted = 0, refused = 0;
for (let at = 0; at < states.length; ++at) {
    const state = states[at], before = keyOf(state);
    get(x.render(tables, state));
    for (let event = 0; event < meta.events.length; ++event) {
        const id = integer(event), may = Boolean(x.may(tables, state, id, empty));
        const why = get(x.whyNot(tables, state, id, empty));
        if (may !== (why === '')) throw Error(`permission/refusal ${at}:${event}`);
        const next = x.happen(tables, state, id, empty), key = keyOf(next);
        attempts++;
        if (may) {
            accepted++;
            if (!seen.has(key)) {
                seen.set(key, states.length);
                states.push(next);
                if (states.length > 100000) throw Error('state limit');
            }
        } else {
            refused++;
            if (key !== before) throw Error(`refusal changed state ${at}:${event}`);
        }
    }
}
print(JSON.stringify({status:'PASS', states:states.length, attempts, accepted, refused}));
