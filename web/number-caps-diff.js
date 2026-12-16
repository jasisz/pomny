// Compare all public answers and allowed events against a separately built baseline.
// jsc --maxPerThreadStackUsage=250000 web/number-caps-diff.js -- before.wasm after.wasm example
const [beforePath,afterPath,name]=arguments;
const example=name.replace(/-(long|growth)$/, "");
const snakeSequence=Function(read("web/number-caps-snake.js")+";return snakeSequence")();
const source=read(`examples/${example}.pomny`);
const code=read("web/memory-check.js");
const sequences=Function("return ("+code.slice(code.indexOf("const sequences=")+16,code.indexOf(";\nfunction assert"))+")")();
// Examples outside the original 25-panel set also receive concrete event probes.
Object.assign(sequences,{
 chat_offline:[["post Ola ##T","see you at 5","note"],["sync"],["edit Ola @ ##T","note","see you at 6"],["edit Jan @ ##T","note","see you at 7"],["sync"]],
 merge:[["push"],["begin tests"],["begin proofs"],["retarget"],["pass tests"],["pass proofs"],["merge"],["begin tests"],["begin proofs"],["pass tests"],["pass proofs"],["merge"]],
 purse_shared_safely:[["put Ola #N","10"],["sync"],["spend Jan #N","8"],["spend Ola #N","7"],["sync"]],
 route:[["start 1"],["go 7"],["prepend 4"],["go 3"],["end"]],
 servers:[["stock paris #N","10"],["price paris ##P","5 euro"],["sync"],["sell paris #N","8"],["sell tokyo #N","8"],["price paris ##P","6 euro"],["price tokyo ##P","7 euro"],["sync"]],
 shopping:[["want Ola milk ##N","2"],["sync"],["buy Jan milk"],["want Jan bread ##N","3"],["sync"]]
});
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
 sequence=snakeSequence(name)||sequence;
 const events=sequence.map(([label,...args])=>{const i=buttons.findIndex(b=>normalize(b)===normalize(label));assert(i>=0,`button ${label}`);return [i,...args].join("\t")});
 // Probe every button and every concrete event in the sequence at every prefix.
 const probes=[...new Set([...buttons.map((_,i)=>String(i)),...events])];
 let m=x.start(g),accepted=0,restored=0,stepCount=0;const checkpoints=[];
 const observe=()=>{
  const view=get(x.view(g,m)).split("\n");view.splice(1,1); // retained magnitudes intentionally differ
  const saved=get(x.kept(g,m));
  if(name==="snake-growth"&&[2,8,14].includes(stepCount)){
   const snapshot=JSON.parse(get(x.memorySnapshot(g,m)));
   checkpoints.push({length:({2:1,8:3,14:6})[stepCount],numbers:snapshot.totals.numbers,entries:snapshot.scopes.flatMap(s=>s.numbers).map(n=>({name:n.name,value:n.value}))});
  }
  const fits=x.fits(g,put(saved));assert(!requireRestore||fits,"save fits in map and flight mode");
  if(fits){const copy=x.back(g,put(saved));assert(get(x.view(g,copy))===get(x.view(g,m)),"save/restore view");assert(get(x.memorySnapshot(g,copy))===get(x.memorySnapshot(g,m)),"save/restore snapshot");restored++}
  return {view,may:probes.map(e=>!!x.may(g,m,put(e)))};
 };
 const states=[observe()];
 for(const event of events){if(x.may(g,m,put(event)))accepted++;m=x.happen(g,m,put(event));stepCount++;states.push(observe())}
 const totals=JSON.parse(get(x.memorySnapshot(g,m))).totals;
 return {names,states,accepted,restored,totals,checkpoints,openAndRunMs:Date.now()-time,probes:probes.length};
}
try{
 const before=run(beforePath,false),after=run(afterPath,true);
 assert(before.names===after.names,"names or situations changed");
 assert(JSON.stringify(before.states)===JSON.stringify(after.states),"answers or allowed events changed");
 assert(before.accepted===after.accepted,"accepted count");
 print(`PASS ${name} prefixes=${after.states.length} event_checks=${after.states.length*after.probes} accepted=${after.accepted} restores=${after.restored} numbers=${before.totals.numbers}->${after.totals.numbers} before_ms=${before.openAndRunMs} after_ms=${after.openAndRunMs}`);
 for(let i=0;i<after.checkpoints.length;i++)print(`KEPT length=${after.checkpoints[i].length} before=${before.checkpoints[i].numbers} after=${after.checkpoints[i].numbers} entries=${JSON.stringify(after.checkpoints[i].entries)}`);
}catch(e){print(`FAIL ${name}: ${e}\n${e.stack||""}`);quit(1)}
