// Compiled independent history judge; one example per process.
const [wasm,name,mode="0"]=arguments;
try{
 const mod=new WebAssembly.Module(read(wasm,"binary"));
 const imports={aver:new Proxy({}, {get:(_,name)=>()=>{throw Error("unexpected host effect "+String(name))}})};
 const x=new WebAssembly.Instance(mod,imports).exports;
 const put=s=>{const r=unescape(encodeURIComponent(s)),n=r.length;if(n>x.memory.buffer.byteLength)x.__rt_memory_grow(Math.ceil((n-x.memory.buffer.byteLength)/65536));const b=new Uint8Array(x.memory.buffer);for(let i=0;i<n;i++)b[i]=r.charCodeAt(i);return x.__rt_string_from_lm(n)};
 const get=s=>{const n=x.__rt_string_to_lm(s),b=new Uint8Array(x.memory.buffer,0,n);let r="";for(const c of b)r+=String.fromCharCode(c);return decodeURIComponent(escape(r))};
 const snakeSequence=Function(read("web/number-caps-snake.js")+";return snakeSequence")(),sequence=snakeSequence(name);
 const started=Date.now(),result=sequence?get(x.finiteTrace(put(read("examples/snake.pomny")),put(sequence.map(s=>s[0]).join("\n")),x.__rt_aint_from_i64(BigInt(mode)))):get(x.smoke(put(read(`examples/${name}.pomny`))));
 if(sequence&&result)throw Error(result);
 if(!sequence&&!result.startsWith("PASS"))throw Error(result);
 print(`${name}: ${sequence?`PASS ${sequence.length+1} prefixes, all 193 event probes`:result} ms=${Date.now()-started}`);
}catch(e){print(`FAIL ${name}: ${e}\n${e.stack||""}`);quit(1)}
