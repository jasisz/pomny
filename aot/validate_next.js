// jsc --maxPerThreadStackUsage=250000 aot/validate_next.js -- OUT [cold]
const [dir, mode] = arguments;
const now = typeof performance !== "undefined" ? () => performance.now() : () => preciseTime() * 1000;
const equal = (a, b) => JSON.stringify(a) === JSON.stringify(b);
function assert(ok, why) { if (!ok) throw Error(why); }
function decode(bytes) {
    let text = "";
    for (const byte of bytes) text += String.fromCharCode(byte);
    return decodeURIComponent(escape(text));
}
try {
    const meta = JSON.parse(read(dir + "/manifest.json"));
    const flight = meta.mode === "flight";
    const bytes = read(dir + "/compiled.wasm", "binary");
    const t0 = now();
    const module = new WebAssembly.Module(bytes);
    assert(WebAssembly.Module.imports(module).length === 0, "unexpected delivery imports");
    const t1 = now();
    const x = new WebAssembly.Instance(module, {}).exports;
    const t2 = now();
    const tables = x.load(), initial = x.start();
    const t3 = now();
    const cold = {compileMs: t1-t0, instantiateMs: t2-t1, tablesAndStartMs: t3-t2, totalMs: t3-t0};
    const int = n => x.__rt_aint_from_i64(BigInt(n));
    const number = n => Number(x.__rt_aint_to_i64_checked(n));
    function json(text) {
        const length = x.__rt_string_to_lm(text);
        return JSON.parse(decode(new Uint8Array(x.memory.buffer, 0, length)));
    }
    const view = state => json(x.view(tables, state));
    const kept = state => [number(x.part0(state)), json(x.stored(state))];
    if (mode === "cold") {
        assert(number(x.part0(initial)) === meta.start, "cold initial situation");
        print(JSON.stringify({cold}));
    } else {
        const ref = JSON.parse(read(dir + "/reference.json"));
        const eventInts = meta.events.map((_, e) => int(e));
        let finiteAttempts = 0, numericSampleAttempts = 0, localFactAttempts = 0, historyAttempts = 0, allowed = 0, refused = 0;
        let maxKept = 0, maxLength = 0;
        const benchStates = [], benchEvents = [], benchMay = [];
        const tv = now();
        assert(equal(kept(initial), [ref.start, ref.initial]), "initial retained state");
        if (flight) assert(equal(view(initial), ref.startAnswers), "initial flight answers");
        const lampSlots = new Map();
        if (flight) {
            meta.events.forEach((name, e) => {
                const match = name.match(/^tap (\d+) (\d+)$/);
                if (match) {
                    assert(ref.acts[e].length === 1 && ref.acts[e][0][1] === 1, "lamp write schema");
                    lampSlots.set(match[1] + "," + match[2], ref.acts[e][0][0]);
                }
            });
        }
        function puzzle(answers, entries) {
            if (!flight) return;
            const facts = new Map(entries);
            assert(answers.length === 25, "all lamps answered");
            for (const answer of answers) {
                const match = answer.label.match(/^light\((\d+)\)-by\((\d+)\)$/);
                assert(match, "lamp answer label");
                const x = Number(match[1]), y = Number(match[2]);
                let lit = y === 3 || (x === 2 && y === 1) || (x !== 5 && y !== 1);
                for (const [a, b] of [[x,y], [x-1,y], [x+1,y], [x,y-1], [x,y+1]]) {
                    if (facts.get(lampSlots.get(a + "," + b)) === 1) lit = !lit;
                }
                assert(equal(answer.answers, [lit ? "yes" : "no"]), "independent lamp rule " + answer.label);
            }
        }
        for (let at = 0; at < meta.situations; at++) {
            const s = x.state(int(at));
            const raw = new Map(ref.rows[at].steps.map(step => [step.event, step]));
            for (let event = 0; event < meta.events.length; event++) {
                const index = at * meta.events.length + event;
                const target = raw.has(event) ? raw.get(event).target : -1;
                assert(number(x.target(tables, s, eventInts[event])) === target, "finite target " + index);
                assert(number(x.guardId(tables, s, eventInts[event])) === meta.guards[index], "finite guard index " + index);
                assert(number(x.updateId(tables, s, eventInts[event])) === meta.updates[index], "finite update index " + index);
                finiteAttempts++;
            }
            for (let q = 0; q < ref.questions.length; q++) {
                assert(number(x.answerId(tables, s, int(q))) === meta.answers[at * ref.questions.length + q], "answer table index");
            }
            for (const event of [-1, meta.events.length, 1000000]) {
                assert(!x.may(tables, s, int(event)), "invalid event permission");
                assert(equal(kept(x.happen(tables, s, int(event))), kept(s)), "invalid event mutated state");
            }
        }
        for (let pattern = 0; pattern < (flight ? 1 : 4); pattern++) {
            const rows = JSON.parse(read(dir + "/sample-" + pattern + ".json"));
            assert(rows.length === (flight ? JSON.parse(read(dir + "/cases.json")).length : meta.situations), "sample row count");
            for (const row of rows) {
                let state = x.state(int(row.at));
                for (const [slot, value] of row.numbers) state = x.withNumber(state, int(slot), int(value));
                assert(equal(view(state), row.answers), "sample answers " + pattern + "/" + row.at);
                puzzle(view(state), kept(state)[1]);
                for (let e = 0; e < meta.events.length; e++) {
                    const [permission, target, numbers] = row.attempts[e];
                    assert(Boolean(x.may(tables, state, eventInts[e])) === permission, "sample permission");
                    assert(equal(kept(x.happen(tables, state, eventInts[e])), [target, numbers]), "sample successor " + pattern + "/" + row.at + "/" + e);
                    if (flight) localFactAttempts++; else numericSampleAttempts++;
                }
            }
        }
        const histories = JSON.parse(read(dir + "/histories.json"));
        const games = [];
        for (let h = 0; h < histories.length; h++) {
            const trace = JSON.parse(read(dir + "/trace-" + h + ".json"));
            assert(trace.length === histories[h].attempts + 1, "history length");
            let state = x.start(), length20 = 0, accepted = 0, rejected = 0;
            for (let i = 0; i < trace.length; i++) {
                const entry = trace[i];
                if (i) {
                    const event = int(entry.event);
                    assert(Boolean(x.may(tables, state, event)) === entry.may, "history permission " + h + "/" + i);
                    if (i % 31 === 0 && benchStates.length < 2048) {
                        benchStates.push(state); benchEvents.push(event); benchMay.push(entry.may);
                    }
                    state = x.happen(tables, state, event);
                    historyAttempts++;
                    if (entry.may) { allowed++; accepted++; } else { refused++; rejected++; }
                }
                assert(equal([kept(state)], entry.state), "history kept state " + h + "/" + i);
                const answers = view(state);
                assert(equal(answers, entry.answers), "history answers " + h + "/" + i);
                if (flight) puzzle(answers, kept(state)[1]);
                else {
                    const length = Number(answers.find(a => a.who === "snake" && a.label === "length").answers[0]);
                    maxLength = Math.max(maxLength, length);
                    length20 += length === 20;
                }
                maxKept = Math.max(maxKept, kept(state)[1].length);
            }
            if (flight) {
                assert(equal(kept(state), kept(initial)), "all untaps must erase all retained facts");
                assert(equal(view(state), view(initial)), "all untaps restore initial answers");
            } else assert(length20 >= 2048, "growth to 20 followed by long laps");
            games.push({seed: histories[h].seed, attempts: trace.length-1, accepted, refused: rejected, length20Prefixes: length20});
        }
        let sink = 0;
        const observedStates = new Array(256);
        function bench(indices, iterations) {
            const start = now();
            for (let i = 0; i < iterations; i++) {
                const j = indices[i & 2047];
                const next = x.happen(tables, benchStates[j], benchEvents[j]);
                observedStates[i & 255] = next;
                sink += number(x.part0(next));
            }
            const elapsed = now() - start;
            // Make the complete returned state escape. A flight's situation
            // projection is a constant and must not be the only observation.
            // Exact sparse-state reads happen outside the measured interval.
            for (const state of observedStates) {
                for (const [key, value] of kept(state)[1]) sink += key + value;
            }
            return elapsed * 1e6 / iterations;
        }
        const ids = benchStates.map((_, i) => i);
        const schedule = items => Array.from({length: 2048}, (_, i) => items[i % items.length]);
        const all = schedule(ids), accepted = schedule(ids.filter(i => benchMay[i])), rejected = schedule(ids.filter(i => !benchMay[i]));
        // Warm each call distribution before measuring, and use longer runs for
        // sub-microsecond flight operations. Interleave subsets to reduce drift.
        const warm = flight ? 200000 : 10000;
        bench(all, warm); bench(accepted, warm); bench(rejected, warm);
        const eventNs = [], acceptedNs = [], refusedNs = [];
        for (let round = 0; round < 5; round++) {
            eventNs.push(bench(all, flight ? 1000000 : 20000));
            acceptedNs.push(bench(accepted, flight ? 1000000 : 10000));
            refusedNs.push(bench(rejected, flight ? 1000000 : 20000));
        }
        print(JSON.stringify({status: "PASS", cold, finiteAttempts, numericSampleAttempts, localFactAttempts, historyAttempts, allowed, refused,
            maxKept, maxLength, games, eventNs, acceptedNs, refusedNs, benchmarkAcceptedShare: all.filter(i => benchMay[i]).length / all.length,
            benchmarkIterations: flight ? 1000000 : 20000, benchmarkResultEscape: "256-state ring, full sparse entries read outside timing",
            validationMs: now()-tv, sink}));
    }
} catch (error) {
    print(JSON.stringify({status: "FAIL", error: String(error), stack: error.stack}));
    quit(1);
}
