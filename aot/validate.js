// JavaScriptCore: jsc --maxPerThreadStackUsage=250000 aot/validate.js -- OUT [cold]
// Witnesses come from Pomny's reference APIs; this file never derives a map.
const [dir, mode] = arguments;
const now = typeof performance !== "undefined" ? () => performance.now() : () => preciseTime() * 1000;
const equal = (a, b) => JSON.stringify(a) === JSON.stringify(b);
function assert(ok, message) { if (!ok) throw Error(message); }
function decode(bytes) {
    let text = "";
    for (const byte of bytes) text += String.fromCharCode(byte);
    return decodeURIComponent(escape(text));
}
try {
    const meta = JSON.parse(read(dir + "/manifest.json"));
    const bytes = read(dir + "/compiled.wasm", "binary");
    const t0 = now();
    const module = new WebAssembly.Module(bytes);
    assert(WebAssembly.Module.imports(module).length === 0, "delivered module must have no host imports");
    const t1 = now();
    const x = new WebAssembly.Instance(module, {}).exports;
    const t2 = now();
    const tables = x.load();
    const initial = x.start();
    const t3 = now();
    const int = n => x.__rt_aint_from_i64(BigInt(n));
    const number = n => Number(x.__rt_aint_to_i64_checked(n));
    const state = ids => x.state(...ids.map(int));
    const kept = s => meta.parts.map((_, p) => number(x["part" + p](s)));
    function view(s) {
        const text = x.view(tables, s);
        const len = x.__rt_string_to_lm(text);
        return JSON.parse(decode(new Uint8Array(x.memory.buffer, 0, len)));
    }
    const cold = {compileMs: t1 - t0, instantiateMs: t2 - t1, tablesAndStartMs: t3 - t2, totalMs: t3 - t0};
    if (mode === "cold") {
        assert(equal(kept(initial), meta.parts.map(p => p.start)), "cold start");
        print(JSON.stringify({cold}));
    } else {
        const reference = JSON.parse(read(dir + "/reference.json"));
        const eventInts = meta.events.map((_, e) => int(e));
        assert(equal(reference.events, meta.events), "event numbering");
        assert(equal(kept(initial), reference.start), "start correspondence");
        assert(equal(view(initial), reference.startAnswers), "start answers");
        assert(reference.parts.length === meta.parts.length, "part count");
        reference.parts.forEach((rows, p) => assert(rows.length === meta.parts[p].situations, "row count"));
        const total = meta.parts.reduce((n, p) => n * p.situations, 1);
        assert(total <= 200000, "validation product exceeds bounded harness limit");
        const tuples = [], states = [];
        function enumerate(p, ids) {
            if (p === meta.parts.length) { tuples.push(ids); states.push(state(ids)); return; }
            for (let at = 0; at < meta.parts[p].situations; at++) enumerate(p + 1, ids.concat(at));
        }
        enumerate(0, []);
        function expectedAnswers(ids) {
            const parts = reference.parts.map((rows, p) => rows[ids[p]].answers);
            if (parts.length === 1) return parts[0];
            return meta.queries.flatMap(q => parts[q.part].filter(a => a.who === q.who && a.label === q.label));
        }
        let attempts = 0, allowed = 0, refused = 0, invalidAttempts = 0;
        const tv = now();
        for (let i = 0; i < states.length; i++) {
            const s = states[i], ids = tuples[i];
            assert(equal(kept(s), ids), "state constructor " + i);
            assert(equal(view(s), expectedAnswers(ids)), "answers at " + ids);
            for (let e = 0; e < meta.events.length; e++) {
                const refs = reference.parts.map((rows, p) => rows[ids[p]].attempts[e]);
                assert(refs.every(r => r[2]), "reference has erased dynamic state at " + ids + "/" + e);
                const permission = refs.every(r => r[0]);
                assert(Boolean(x.may(tables, s, eventInts[e])) === permission, "permission at " + ids + "/" + e);
                const expected = permission ? refs.map(r => r[1]) : ids;
                const next = x.happen(tables, s, eventInts[e]);
                assert(equal(kept(next), expected), "successor at " + ids + "/" + e);
                assert(equal(view(next), expectedAnswers(expected)), "successor answers at " + ids + "/" + e);
                attempts++; if (permission) allowed++; else refused++;
            }
            for (const e of [-1, meta.events.length, 1000000]) {
                assert(!x.may(tables, s, int(e)), "invalid event permission");
                assert(equal(kept(x.happen(tables, s, int(e))), ids), "invalid attempt changed state");
                invalidAttempts++;
            }
        }
        const validationMs = now() - tv;
        // Every table row must be reachable; the validation is not padded by dead rows.
        if (meta.parts.length === 1) {
            const reached = new Set([reference.start[0]]), queue = [...reached];
            for (let i = 0; i < queue.length; i++) {
                for (const [may, target] of reference.parts[0][queue[i]].attempts) {
                    if (may && !reached.has(target)) { reached.add(target); queue.push(target); }
                }
            }
            assert(reached.size === states.length, "unreachable table rows");
        }
        // All event calls below begin at a real table situation, with a repeatable mixture
        // of accepted and refused attempts. Event IDs and input states are preconstructed.
        let sink = 0;
        function bench(iterations) {
            const t = now();
            for (let i = 0; i < iterations; i++) {
                const next = x.happen(tables, states[i % states.length], eventInts[i % eventInts.length]);
                sink += number(x.part0(next));
            }
            return (now() - t) * 1000000 / iterations;
        }
        bench(20000);
        const eventNs = Array.from({length: 5}, () => bench(200000));
        // Reset and long-play stress use the same immutable tables.
        for (let game = 0; game < 1000; game++) {
            let s = x.start();
            for (let i = 0; i < 100; i++) s = x.happen(tables, s, eventInts[i % eventInts.length]);
            assert(kept(s).every((n, p) => n >= 0 && n < meta.parts[p].situations), "long play");
        }
        const games = [];
        function play(label, events) {
            let s = x.start();
            const trace = [{event: "start", kept: kept(s), answers: view(s)}];
            for (const name of events) {
                const e = meta.events.indexOf(name);
                assert(e >= 0 && x.may(tables, s, eventInts[e]), "demo event: " + name);
                s = x.happen(tables, s, eventInts[e]);
                trace.push({event: name, kept: kept(s), answers: view(s)});
            }
            games.push({label, trace});
            return s;
        }
        if (equal(meta.events, ["marry", "leave"])) {
            const end = play("marry / leave", ["marry", "leave", "marry", "leave"]);
            assert(equal(kept(end), kept(initial)), "marriage cycle");
        }
        if (meta.events.includes("put x 1 1")) {
            const terminals = states.filter(s => eventInts.every(e => !x.may(tables, s, e)));
            assert(terminals.length === 3, "exactly three terminal situations: x win, o win, draw");
            for (const s of terminals) {
                const cells = view(s).filter(a => /^(cross|nought)/.test(a.label));
                assert(cells.length === 18 && cells.every(a => equal(a.answers, ["hidden"])), "every terminal forgets every board cell");
            }
            const win = play("x wins row 1", ["put x 1 1", "put o 1 2", "put x 2 1", "put o 2 2", "put x 3 1"]);
            const otherWin = play("x wins row 2", ["put x 1 2", "put o 1 1", "put x 2 2", "put o 2 1", "put x 3 2"]);
            const oWin = play("o wins column 2", ["put x 1 1", "put o 2 1", "put x 1 2", "put o 2 2", "put x 3 3", "put o 2 3"]);
            const draw = play("draw", ["put x 1 1", "put o 2 1", "put x 3 1", "put o 2 2", "put x 1 2", "put o 3 2", "put x 2 3", "put o 1 3", "put x 3 3"]);
            assert(equal(kept(win), kept(otherWin)), "different winning boards must have the same kept state");
            for (const s of [win, otherWin, oWin, draw]) {
                assert(eventInts.every(e => !x.may(tables, s, e)), "terminal permissions");
            }
            assert(view(win).find(a => a.label === "won(x)").answers[0] === "yes", "x win answer");
            assert(view(oWin).find(a => a.label === "won(o)").answers[0] === "yes", "o win answer");
            assert(view(draw).filter(a => a.label.startsWith("won(")).every(a => equal(a.answers, ["no"])), "draw answers");
        }
        print(JSON.stringify({status: "PASS", situations: states.length, attempts, allowed, refused, invalidAttempts,
            validationMs, cold, eventNs, benchmark: "happen + one part projection + Int unbox, JS/Wasm boundary included", sink, games}));
    }
} catch (error) {
    print(JSON.stringify({status: "FAIL", error: String(error), stack: error.stack}));
    quit(1);
}
