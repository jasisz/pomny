const [w,f,moves,stage,scenario]=arguments;const enc=s=>{const r=unescape(encodeURIComponent(s)),b=new Uint8Array(r.length);for(let i=0;i<r.length;i++)b[i]=r.charCodeAt(i);return b};const dec=b=>{let s='';for(const c of b)s+=String.fromCharCode(c);return decodeURIComponent(escape(s))}
let x;const put=s=>{const b=enc(s),lack=b.length-x.memory.buffer.byteLength;if(lack>0)x.__rt_memory_grow(Math.ceil(lack/65536));new Uint8Array(x.memory.buffer).set(b);return x.__rt_string_from_lm(b.length)},get=s=>{const n=x.__rt_string_to_lm(s);return dec(new Uint8Array(x.memory.buffer,0,n))}
// Short accepted sequences from the approved design. A vector's trailing item names a new thing.
const sequences={
coffee:[["put #N","10"],["coffee"],["put #N","2"]],
marriage:[["marry"],["leave"],["marry"]],
fridge:[["cook Ola"],["cook Jan"],["eat Ola"],["meet"]],
water:[["dig 1 1"],["dig 2 1"],["dig 2 2"]],
bills:[["join","Ola"],["join","Jan"],["pay @ @ #N","Ola","Jan","12"],["pay @ @ #N","Jan","Ola","5"]],
purse:[["put Ola #N","10"],["sync"],["spend Ola #N","3"]],
letter:[["write Ola ##T","Hello Jan","note"],["open Jan @","note"]],
bank:[["open Ola"],["open Jan"],["deposit Ola #N","20"],["pay Ola Jan #N","7"]],
party:[["arrive","Ola"],["drink @","Ola"],["drink @","Ola"],["arrive","Jan"]],
dance:[["arrive","Ola"],["arrive","Jan"],["wave @ @","Ola","Jan"],["wave @ @","Jan","Ola"]],
love:[["save Ola #N","40"],["write Ola ##T","I miss you","note"],["meet"],["open Jan @","note"]],
wedding:[["love Ola"],["love Jan"],["propose Ola"],["accept Jan"]],
court:[["arrest Left ##T","theft","n1"],["confer"],["rule Left @ innocent","n1"],["rule Right @ guilty","n1"],["confer"],["hang Right @","n1"],["confer"]],
chat_offline:[["post Ola ##T","Hello","note"],["sync"],["edit Ola @ ##T","note","Hello again"],["edit Jan @ ##T","note","See you"],["sync"]],
servers:[["stock paris #N","10"],["price paris ##P","5 euro"],["sync"],["price paris ##P","6 euro"],["price tokyo ##P","7 euro"],["sync"]],
purse_shared_safely:[["put Ola #N","10"],["put Jan #N","5"],["sync"],["spend Ola #N","3"],["sync"]],
shopping:[["want Ola milk ##N","2"],["sync"],["buy Jan milk"],["sync"]],
chat:[["join Ola"],["join Jan"],["post Ola ##T","Hello","note"],["edit Ola @ ##T","note","Hello again"]],
boxes:[["make","box"],["fill @ #N","box","12"],["take @ #N","box","3"],["make","spare"]],
lights:[["tap 2 2"],["tap 4 4"],["untap 2 2"]],
"tictactoe-win":[["put x 1 1"],["put o 1 2"],["put x 2 1"],["put o 2 2"],["put x 3 1"]],
"tictactoe-draw":[["put x 1 1"],["put o 2 1"],["put x 3 1"],["put o 2 2"],["put x 1 2"],["put o 3 2"],["put x 2 3"],["put o 1 3"],["put x 3 3"]],
tictactoe:[["put x 1 1"],["put o 2 2"],["put x 3 1"],["put o 2 1"]],
rows:[["row","bottom"],["put @ 4 I","bottom"],["put @ 5 I","bottom"],["put @ 6 I","bottom"]],
snake:[["start"],["go 4 4"],["flower 6 4"],["go 5 4"]],
meadow:[["plant Ola 1 4"],["plant Jan 3 1"],["plant Ola 4 5"]],
checkers:[["pick 7 6"],["put white 6 5"],["pick 4 3"],["put black 3 4"]],
cards:[["deal Ola 3"],["deal Jan 2"],["reveal Ola"],["reveal Jan"]],
trial:[["approve"],["start"],["hire","Ada"],["screen","Pat"]],
flight:[["reserve","A"],["reserve","B"],["cancel @","A"]],
robot:[["start 0"],["move 7"],["move 3"]],
grammar:[["love Ola"],["love Jan"],["propose Jan"],["leave Jan"]]
};
function assert(ok,why){if(!ok)throw Error(why)}
function checkSnapshot(s){
 assert(s.version==="1","version");
 const nums=s.scopes.flatMap(r=>r.numbers),texts=s.scopes.flatMap(r=>r.texts),facts=s.scopes.flatMap(r=>r.facts);
 assert(String(nums.length)===s.totals.numbers,"numeric field count");
 assert(String(nums.filter(n=>n.value!=="0").length)===s.totals.nonzero,"nonzero count");
 assert(String(texts.length)===s.totals.texts,"text field count");
 assert(String(facts.length)===s.totals.facts,"fact count");
 assert(new Set(s.scopes.map(r=>r.key)).size===s.scopes.length,"unique scope keys");
 for(const row of s.scopes){assert(BigInt(row.numberSlots)>=BigInt(row.numbers.length),"numeric slots include sparse fields");assert(!row.stopped||(BigInt(row.endings)>0n&&BigInt(row.endings)<=BigInt(row.size)),"no-event count belongs to this map");assert(row.stopped||row.distinctions.length===0,"only no-event situations have distinctions");assert(row.numberDefault==="0"||row.numberDefault==="mixed"&&row.numberDefaults.length>0,"proved numeric default");assert(new Set(row.numbers.map(v=>v.key)).size===row.numbers.length,"unique number keys");for(const v of row.numbers){assert(!v.default&&(v.value!=="0"||v.absentAbove),"no default entry retained");if(BigInt(v.cap)>=0n){assert(BigInt(v.value)<=BigInt(v.cap),"cap respected");assert(v.precision===(v.value===v.cap?`kept only as more than ${BigInt(v.cap)-1n}`:""),"honest precision")}}}
 return s;
}
const expected={"coffee":["1","1","0"],"marriage":["0","0","0"],"fridge":["0","0","0"],"water":["0","0","3"],"bills":["1","1","0"],"purse":["2","2","0"],"letter":["0","0","0"],"bank":["2","2","0"],"party":["1","1","0"],"dance":["0","0","0"],"love":["1","1","0"],"wedding":["0","0","0"],"chat":["0","0","0"],"boxes":["2","2","0"],"lights":["0","0","1"],"tictactoe":["0","0","0"],"rows":["0","0","0"],"snake":["3","3","0"],"meadow":["0","0","5"],"checkers":["0","0","6"],"cards":["0","0","0"],"trial":["1","1","0"],"flight":["0","0","0"],"robot":["1","1","0"],"grammar":["0","0","0"]};
function checkFinal(name,s){
 if(name.startsWith("tictactoe")){
  const r=s.scopes[0];assert(r.endings==="3","three no-event situations in the map");
  assert(r.stopped===(name!=="tictactoe"),"playing versus finished situation");
  if(r.stopped)assert(JSON.stringify(r.distinctions)===JSON.stringify([`won(x): ${name==="tictactoe-win"?"yes":"no"}`,"won(o): no"]),"differing terminal answers");
 }
 if(expected[name])assert(JSON.stringify([s.totals.numbers,s.totals.nonzero,s.totals.facts])===JSON.stringify(expected[name]),"expected field/fact totals for "+name);
 const situations={marriage:["2","2"],fridge:["15","19"],bank:["5","8"],wedding:["7","7"],tictactoe:["431","4523"],snake:["38","66"],cards:["48","49"],robot:["5","11"]};
 if(situations[name])assert(JSON.stringify([s.scopes[0].situation,s.scopes[0].size])===JSON.stringify(situations[name]),"situation for "+name);
 if(name==="grammar")assert(JSON.stringify(s.scopes.map(r=>[r.situation,r.size]))===JSON.stringify([["2","2"],["12","12"],["2","2"]]),"independent parts");
 if(name==="meadow"||name==="checkers")assert(new Set(s.scopes[0].facts.map(f=>f.group)).size===(name==="meadow"?2:3),"readable fact groups");
 if(name==="trial"){assert(s.totals.marks==="23","neutral trial total");assert(s.entities.length===2&&s.pairs==="0"&&s.pairDefaults==="1","trial identities/shared pair default");assert(s.scopes.flatMap(r=>r.texts).every(t=>t.state==="unset"),"unassigned trial texts")}
 if(name==="snake"){const groups={};for(const n of s.scopes[0].numbers)if(n.group)groups[n.group]=(groups[n.group]||0)+1;assert(JSON.stringify(Object.values(groups).sort((a,b)=>a-b))==="[1,1]","one food entry and one recent age")}
}
Error.stackTraceLimit=100000;
try{
 x=new WebAssembly.Instance(new WebAssembly.Module(read(w,"binary")),{aver:{console_print(){},disk_read_text(){}}}).exports;
 const time=Date.now(),g=x.open(put(read(f))),names=get(x.names(g));assert(!names.startsWith("error"),names);
 let m=x.start(g);get(x.kept(g,m));const opened=Date.now()-time;
 const buttons=names.split("\n").filter(l=>l.startsWith("button ")).map(l=>l.split("|")[1]),example=scenario||f.split("/").pop().replace(".pomny","");
 if(stage==="open"){print("OPEN "+example+" open_ms="+opened);quit()}
 if(stage==="names"){print(names);quit()}
 const normalize=s=>s.replace(/@2/g,"@").replace(/:/g," ").replace(/\s+/g," ").trim();
 let restores=0,probes=0,restoreMs=0;
 const events=sequences[example].slice(0,+moves).map(([name,...args])=>{const i=buttons.findIndex(b=>normalize(b)===normalize(name));assert(i>=0,"missing button "+name);return [i,...args].join("\t")});
 const equal=(one,two)=>{assert(get(x.view(g,one))===get(x.view(g,two)),"restored view/answers/allowed states");assert(get(x.memorySnapshot(g,one))===get(x.memorySnapshot(g,two)),"restored memory panel");assert(get(x.kept(g,one))===get(x.kept(g,two)),"canonical saved text");for(const event of events){assert(x.may(g,one,put(event))===x.may(g,two,put(event)),"restored allowed event "+event);probes++}};
 const restore=one=>{const saved=get(x.kept(g,one)),before=Date.now();assert(x.fits(g,put(saved)),"save fits its program");const two=x.back(g,put(saved));restoreMs+=Date.now()-before;restores++;equal(one,two);return two};
 let resumed=restore(m);
 const snap=()=>{const saved=get(x.kept(g,m)),view=get(x.view(g,m)),before=Date.now(),raw=get(x.memorySnapshot(g,m)),ms=Date.now()-before,s=checkSnapshot(JSON.parse(raw));assert(get(x.kept(g,m))===saved,"inspection changed saved memory");assert(get(x.view(g,m))===view,"inspection changed answers or allowed events");equal(m,resumed);resumed=restore(resumed);return {s,raw,ms}};
 const initial=snap();print("== "+example);print("initial "+initial.raw);
 let accepted=0,inspectMs=initial.ms,last=initial;
 for(const [name,...args] of sequences[example].slice(0,+moves)){
  const i=buttons.findIndex(b=>normalize(b)===normalize(name));assert(i>=0,"missing button "+name+"; found "+JSON.stringify(buttons));
  const event=[i,...args].join("\t");assert(x.may(g,m,put(event)),"refused "+name+" "+args);
  assert(x.may(g,resumed,put(event)),"restored continuation refused "+name);m=x.happen(g,m,put(event));resumed=x.happen(g,resumed,put(event));accepted++;last=snap();inspectMs+=last.ms;print("after "+accepted+" "+JSON.stringify([name,...args])+" "+last.raw);
 }
 checkFinal(example,last.s);
 const saved=get(x.kept(g,m)),savedBytes=enc(saved).length;
 // Different event orders, repeated events, and refused events must also resume identically.
 for(const path of [[...events].reverse(),[...events,...events]]){
  let one=x.start(g),two=restore(one);
  for(const event of path){assert(x.may(g,one,put(event))===x.may(g,two,put(event)),"continuation permission");one=x.happen(g,one,put(event));two=x.happen(g,two,put(event));equal(one,two);two=restore(two)}
 }
 const initialView=get(x.view(g,x.start(g))),initialMemory=get(x.memorySnapshot(g,x.start(g)));
 for(const bad of ["",saved.slice(0,-1),saved+"\n",saved.replace(/^pomny [^ ]+/,"pomny -1"),saved.split("\n")[0],saved.replace("part\t","unknown\t")]){
  assert(!x.fits(g,put(bad)),"malformed/truncated text accepted");const fresh=x.back(g,put(bad));assert(get(x.view(g,fresh))===initialView&&get(x.memorySnapshot(g,fresh))===initialMemory,"malformed text did not start fresh");
 }
 print("PASS "+example+" accepted="+accepted+" restores="+restores+" probes="+probes+" saved_bytes="+savedBytes+" open_ms="+opened+" total_ms="+(Date.now()-time)+" restore_ms="+restoreMs+" inspect_ms="+inspectMs);
}catch(e){print("FAIL "+f+" "+e+"\n"+(e.stack||""));quit(1)}
