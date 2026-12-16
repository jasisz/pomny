// Focused pre-change comparisons, including refusal, restoration and stamp compatibility.
// jsc --maxPerThreadStackUsage=250000 web/number-caps-relative.js -- BEFORE.wasm AFTER.wasm
const [beforePath,afterPath]=arguments;
const base="happen\n    tick\n    grow\n    clear\n    gate if n >= limit\nword\n    limit = 1 + sum of 1 over grow\n    n = sum of 1 over tick since last clear + sum of 1 over grow since last clear\nask you : limit, n < limit, n <= limit, n >= limit, n > limit";
const repeated=(name,n)=>Array.from({length:n},()=>[name]);
const sequence=[...repeated("tick",20),...repeated("grow",30),["clear"],["gate"],["tick"],["grow"],["clear"]];
const cases=[
 {name:"matched",source:base,sequence,cap:true},
 {name:"threshold outruns",source:base.replace("1 + sum of 1 over grow","1 + sum of 2 over grow"),sequence,cap:false},
 {name:"exact read",source:base+", n",sequence,cap:false},
 {name:"subtraction read",source:base+", limit - n",sequence,cap:false},
 {name:"negative increment",source:base.replace("sum of 1 over tick","sum of (0 - 1) over tick"),sequence,cap:false},
 {name:"partial reset",source:base.replace("sum of 1 over tick since last clear","sum of 1 over tick"),sequence,cap:false},
 {name:"threshold reset",source:base.replace("1 + sum of 1 over grow","1 + sum of 1 over grow since last clear"),sequence,cap:false},
 {name:"reset adds one",source:base.replace("\nask you"," + sum of 1 over clear since last clear\nask you"),sequence,cap:true},
 {name:"landing",source:base.replace("    tick\n","    tick if not stop ever\n").replace("word\n","    stop\nword\n"),sequence:[...repeated("tick",20),["stop"],...sequence],cap:true},
 {name:"apart",source:"kind U = Ola, Jan\napart U until sync\nhappen\n    tick U\n    grow U\n    sync\nword\n    limit = 1 + sum of 1 over grow\n    n = sum of 1 over tick + sum of 1 over grow\nask U : limit, n > limit",sequence:[...repeated("tick Ola",8),["grow Jan"],["sync"],["grow Ola"],["tick Jan"],["sync"]],cap:false},
 {name:"new",source:"kind B\nhappen\n    make new B\n    tick B\n    grow B\n    clear B\nword\n    limit(B) = 1 + sum of 1 over grow B\n    n(B) = sum of 1 over tick B since last clear B + sum of 1 over grow B since last clear B\nask B : (limit(B), while make B ever), (n(B) > limit(B), while make B ever)",sequence:[["make","box"],...Array.from({length:8},()=>["tick @","box"]),["grow @","box"],["clear @","box"],["make","spare"],["tick @","spare"]],cap:false}
];
let checks=0,prefixes=0;
function assert(ok,why){if(!ok)throw Error(why);checks++}
function engine(path){
 const x=new WebAssembly.Instance(new WebAssembly.Module(read(path,"binary")),{aver:{console_print(){},disk_read_text(){}}}).exports;
 const put=s=>{const r=unescape(encodeURIComponent(s)),n=r.length;if(n>x.memory.buffer.byteLength)x.__rt_memory_grow(Math.ceil((n-x.memory.buffer.byteLength)/65536));const b=new Uint8Array(x.memory.buffer);for(let i=0;i<n;i++)b[i]=r.charCodeAt(i);return x.__rt_string_from_lm(n)};
 const get=s=>{const n=x.__rt_string_to_lm(s),b=new Uint8Array(x.memory.buffer,0,n);let r="";for(const c of b)r+=String.fromCharCode(c);return decodeURIComponent(escape(r))};
 return {x,put,get};
}
const normalized=s=>s.split("\n").filter((_,i)=>i!==1).join("\n");
try{
 for(const fixture of cases)for(const mode of [0,-1,1]){
  const engines=[engine(beforePath),engine(afterPath)];
  const opened=engines.map(({x,put,get})=>{const g=mode===0?x.open(put(fixture.source)):x.flying(put(fixture.source),x.__rt_aint_from_i64(BigInt(Math.max(0,mode))));return {g,names:get(x.names(g)),m:x.start(g)}});
  assert(opened[0].names===opened[1].names,fixture.name+" names");
  if(opened[0].names.startsWith("error")){assert(fixture.name==="new","unexpected refusal");continue}
  const buttons=opened[0].names.split("\n").filter(s=>s.startsWith("button ")).map(s=>s.split("|")[1]);
  const events=fixture.sequence.map(([name,...args])=>{const i=buttons.indexOf(name);assert(i>=0,"missing "+name);return [i,...args].join("\t")});
  const probes=[...new Set([...buttons.map((_,i)=>String(i)),...events])];let capped=false,zero=false;
  function observe(){
   const states=engines.map(({x,put,get},i)=>{
    const o=opened[i],view=get(x.view(o.g,o.m)),saved=get(x.kept(o.g,o.m)),snap=get(x.memorySnapshot(o.g,o.m));
    assert(x.fits(o.g,put(saved)),fixture.name+" save fits");const copy=x.back(o.g,put(saved));
    assert(get(x.view(o.g,copy))===view&&get(x.memorySnapshot(o.g,copy))===snap,fixture.name+" restore");o.m=copy;
    return {view:normalized(view),may:probes.map(e=>!!x.may(o.g,o.m,put(e))),saved,snapshot:JSON.parse(snap)};
   });
   assert(states[0].view===states[1].view,fixture.name+" answers");
   assert(JSON.stringify(states[0].may)===JSON.stringify(states[1].may),fixture.name+" permissions");
   const relative=states[1].snapshot.scopes.some(s=>s.numberDefault==="mixed");capped||=relative;
   zero||=states[1].snapshot.scopes.some(s=>s.numbers.some(n=>n.value==="0"&&n.absentAbove));
   const {x,put,get}=engines[1],o=opened[1],oldFits=!!x.fits(o.g,put(states[0].saved));
   assert(oldFits===(mode===0&&!fixture.cap),fixture.name+" old save stamp");
   if(oldFits)assert(normalized(get(x.view(o.g,x.back(o.g,put(states[0].saved)))))===states[0].view,"unchanged old mapped save");
   prefixes++;
  }
  observe();for(const event of events){engines.forEach(({x,put},i)=>{const o=opened[i];o.m=x.happen(o.g,o.m,put(event))});observe()}
  assert(capped===(mode!==-1&&fixture.cap),fixture.name+" conservative cap decision");
  if(fixture.name==="matched"&&mode===0)assert(zero,"exact reset zero retained");
 }
 print(`PASS ${cases.length} focused programs in map/raw/landing modes, ${prefixes} prefixes, ${checks} checks`);
}catch(e){print(`FAIL ${e}\n${e.stack||""}`);quit(1)}
