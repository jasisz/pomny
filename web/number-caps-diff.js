// Compare all public answers and allowed events against a separately built baseline.
// jsc --maxPerThreadStackUsage=250000 web/number-caps-diff.js -- before.wasm after.wasm example
const [beforePath,afterPath,name]=arguments;
const example=name.replace(/-long$/, "");
const source=read(`examples/${example}.pomny`);
const code=read("web/memory-check.js");
const sequences=Function("return ("+code.slice(code.indexOf("const sequences=")+16,code.indexOf(";\nfunction assert"))+")")();
function assert(ok,why){if(!ok)throw Error(why)}
function engine(path){
 const x=new WebAssembly.Instance(new WebAssembly.Module(read(path,"binary")),{aver:{console_print(){},disk_read_text(){}}}).exports;
 const put=s=>{const r=unescape(encodeURIComponent(s)),n=r.length;if(n>x.memory.buffer.byteLength)x.__rt_memory_grow(Math.ceil((n-x.memory.buffer.byteLength)/65536));const b=new Uint8Array(x.memory.buffer);for(let i=0;i<n;i++)b[i]=r.charCodeAt(i);return x.__rt_string_from_lm(n)};
 const get=s=>{const n=x.__rt_string_to_lm(s),b=new Uint8Array(x.memory.buffer,0,n);let r="";for(const c of b)r+=String.fromCharCode(c);return decodeURIComponent(escape(r))};
 return {x,put,get};
}
const normalize=s=>s.replace(/@2/g,"@").replace(/:/g," ").replace(/\s+/g," ").trim();
function run(path,requireRestore){
 const {x,put,get}=engine(path),time=Date.now(),g=x.open(put(source)),names=get(x.names(g));assert(!names.startsWith("error"),names);
 const buttons=names.split("\n").filter(s=>s.startsWith("button ")).map(s=>s.split("|")[1]);
 let sequence=sequences[example];
 if(name==="snake-long")sequence=[...read("examples/snake.events").split("\n").map(s=>s.split("--")[0].trim()).filter(Boolean).map(s=>[s])];
 const events=sequence.map(([label,...args])=>{const i=buttons.findIndex(b=>normalize(b)===normalize(label));assert(i>=0,`button ${label}`);return [i,...args].join("\t")});
 // Probe every button and every concrete event in the sequence at every prefix.
 const probes=[...new Set([...buttons.map((_,i)=>String(i)),...events])];
 let m=x.start(g),accepted=0,restored=0;
 const observe=()=>{
  const view=get(x.view(g,m)).split("\n");view.splice(1,1); // retained magnitudes intentionally differ
  const saved=get(x.kept(g,m));
  const fits=x.fits(g,put(saved));assert(!requireRestore||fits,"save fits in map and flight mode");
  if(fits){const copy=x.back(g,put(saved));assert(get(x.view(g,copy))===get(x.view(g,m)),"save/restore view");assert(get(x.memorySnapshot(g,copy))===get(x.memorySnapshot(g,m)),"save/restore snapshot");restored++}
  return {view,may:probes.map(e=>!!x.may(g,m,put(e)))};
 };
 const states=[observe()];
 for(const event of events){if(x.may(g,m,put(event)))accepted++;m=x.happen(g,m,put(event));states.push(observe())}
 const totals=JSON.parse(get(x.memorySnapshot(g,m))).totals;
 return {names,states,accepted,restored,totals,openAndRunMs:Date.now()-time,probes:probes.length};
}
try{
 const before=run(beforePath,false),after=run(afterPath,true);
 assert(before.names===after.names,"names or situations changed");
 assert(JSON.stringify(before.states)===JSON.stringify(after.states),"answers or allowed events changed");
 assert(before.accepted===after.accepted,"accepted count");
 print(`PASS ${name} prefixes=${after.states.length} event_checks=${after.states.length*after.probes} accepted=${after.accepted} restores=${after.restored} numbers=${before.totals.numbers}->${after.totals.numbers} before_ms=${before.openAndRunMs} after_ms=${after.openAndRunMs}`);
}catch(e){print(`FAIL ${name}: ${e}\n${e.stack||""}`);quit(1)}
