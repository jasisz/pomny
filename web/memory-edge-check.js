const [w]=arguments;const enc=s=>{const r=unescape(encodeURIComponent(s)),b=new Uint8Array(r.length);for(let i=0;i<r.length;i++)b[i]=r.charCodeAt(i);return b};const dec=b=>{let s='';for(const c of b)s+=String.fromCharCode(c);return decodeURIComponent(escape(s))}
let x;const put=s=>{const b=enc(s),lack=b.length-x.memory.buffer.byteLength;if(lack>0)x.__rt_memory_grow(Math.ceil(lack/65536));new Uint8Array(x.memory.buffer).set(b);return x.__rt_string_from_lm(b.length)},get=s=>{const n=x.__rt_string_to_lm(s);return dec(new Uint8Array(x.memory.buffer,0,n))}
let passed=0;
function assert(value,why){if(!value)throw Error(why);passed++}
try{
 x=new WebAssembly.Instance(new WebAssembly.Module(read(w,"binary")),{aver:{console_print(){},disk_read_text(){}}}).exports;
 function open(source,flight=false){const game=flight?x.flying(put(source),x.__rt_aint_from_i64(0n)):x.open(put(source)),names=get(x.names(game));assert(!names.startsWith("error"),names);return {game,m:x.start(game),buttons:names.split("\n").filter(l=>l.startsWith("button ")).map(l=>l.split("|")[1])}}
 function snap(o){const saved=get(x.kept(o.game,o.m)),view=get(x.view(o.game,o.m)),raw=get(x.memorySnapshot(o.game,o.m));assert(x.fits(o.game,put(saved)),"edge save fits");const restored=x.back(o.game,put(saved));assert(get(x.view(o.game,restored))===view,"edge restored answers/events");assert(get(x.memorySnapshot(o.game,restored))===raw,"edge restored snapshot");assert(get(x.kept(o.game,restored))===saved,"edge canonical save");o.m=restored;return JSON.parse(raw)}
 function step(o,name,...args){const i=o.buttons.indexOf(name);assert(i>=0,"button "+name);const event=[i,...args].join("\t");assert(x.may(o.game,o.m,put(event)),"allowed "+name);o.m=x.happen(o.game,o.m,put(event));return snap(o)}
 const textSource="kind T\nhappen write T\nask you : T of last write";
 for(const flight of [false,true]){
  const o=open(textSource,flight),initial=snap(o);
  if(flight)assert(initial.scopes[0].texts.every(t=>t.state==="unset"),"unassigned slots");
  for(const value of ["","none","hidden","line\nquote \" slash \\ nul \u0000 "+"żółw🙂".repeat(4000)]){
   const s=step(o,"write ##T",value),texts=s.scopes.flatMap(r=>r.texts);
   assert(texts.some(t=>t.state==="value"&&t.value===value),"literal text round trip");
   assert(texts.some(t=>t.empty===(value==="")),"empty flag");
  }
 }
 const box=open(read("examples/boxes.pomny"));step(box,"make","box");step(box,"fill @ #N","box","12");step(box,"take @ #N","box","3");let s=step(box,"scrap @","box");assert(s.entities.length===0,"scrap removes identity");assert(s.scopes.flatMap(r=>r.numbers).map(n=>n.value).join(",")==="3","taken amount survives scrap");
 const letter=open(read("examples/letter.pomny"));step(letter,"write Ola ##T","hello","note");step(letter,"open Jan @","note");s=step(letter,"burn Jan @","note");assert(s.entities.length===0&&s.totals.texts==="0","burn removes text and identity");
 const booking=open(read("examples/flight.pomny"));step(booking,"reserve","A");step(booking,"reserve","B");step(booking,"cancel @","A");s=step(booking,"cancel @","B");assert(s.entities.length===0&&s.totals.numbers==="0","cancel removes identities without stored crowd count");
 const chat=open(read("examples/chat.pomny"));step(chat,"join Ola");step(chat,"join Jan");const before=step(chat,"post Ola ##T","old","note");s=step(chat,"edit Ola @ ##T","note","new");assert(before.scopes.find(r=>r.owner==="note").texts[0].key===s.scopes.find(r=>r.owner==="note").texts[0].key,"editing has stable text key");assert(!JSON.stringify(s).includes('"value":"old"'),"old text is gone");
 const crowd=open(read("examples/dance.pomny"));for(let i=0;i<8;i++)step(crowd,"arrive","person"+i);s=snap(crowd);assert(s.entities.length===8&&s.pairs==="0"&&s.pairDefaults==="7"&&s.finishedPairs==="0","eight identities share seven defaults without 28 pair memories");const saved=get(x.kept(crowd.game,crowd.m)),previous=JSON.stringify(s);crowd.m=x.back(crowd.game,put(saved));assert(JSON.stringify(snap(crowd))===previous,"larger scoped snapshot survives restore");
 const closedSource="kind U\nhappen\n    come new U\n    close U to:U if U is not to and not closed(U)-with(to)\nword\n    closed(U)-with(V:U) = close U to:V or close U:V to:U ever\n    open(U)-with(V:U) = not closed(U)-with(V), while not closed(U)-with(V)\nask U : come U ever, each other:U: open(U)-with(other)";
 for(const flight of [false,true]){
  const o=open(closedSource,flight);for(const name of ["a","b","c"])step(o,"come",name);
  let s=step(o,"close @ @","a","c");assert(s.pairs==="0"&&s.finishedPairs==="1","finished exception keeps identity only");
  const close=o.buttons.indexOf("close @ @");assert(!x.may(o.game,o.m,put([close,"c","a"].join("\t"))),"restored finished pair stays refused");
  s=step(o,"close @ @","b","c");assert(s.finishedPairs==="0"&&s.pairDefaults==="1"&&s.closedPairColumns==="1","fully finished column replaces default and markers with one boundary");
  step(o,"come","d");assert(!x.may(o.game,o.m,put([close,"a","c"].join("\t"))),"new arrival never revives old finished pairs");
 }
 const landing=x.flying(put("happen a if not a ever\nask you : a ever"),x.__rt_aint_from_i64(1n)),landed={game:landing,m:x.start(landing)};const far=snap(landed);landed.m=x.happen(landing,landed.m,put("0"));const near=snap(landed);assert(far.scopes[0].form==="facts"&&near.scopes[0].form==="situation","flight-to-map representation change");assert(!near.totals.starting,"landing is not reported as the original starting memory");
 const apart=open("kind U = Ola, Jan\napart U until sync\nhappen\n    on U\n    off U\n    sync\nask U : on since last off",true);snap(apart);step(apart,"on Ola");step(apart,"off Jan");const separateSave=get(x.kept(apart.game,apart.m));step(apart,"sync");const alternativesSave=get(x.kept(apart.game,apart.m));assert(/\nfar\t2\t2\n/.test(alternativesSave),"two common alternatives retained");step(apart,"on Jan");step(apart,"sync");
 // Recompute the checksum to exercise record validation, not just corruption detection.
 function signed(o,body){const mark=Number(get(x.kept(o.game,o.m)).split(" ")[1]);let hash=mark;for(const byte of enc(body))hash=(hash*1000003+byte+1)%2147483647;hash=(hash*1000003-6)%2147483647;if(hash<0)hash+=2147483647;return "pomny "+mark+" "+hash+"\n"+body}
 function refused(o,text){assert(!x.fits(o.game,put(text)),"malformed text accepted");const fresh=x.back(o.game,put(text)),start=x.start(o.game);assert(get(x.view(o.game,fresh))===get(x.view(o.game,start)),"malformed view starts fresh");assert(get(x.memorySnapshot(o.game,fresh))===get(x.memorySnapshot(o.game,start)),"malformed memory starts fresh")}
 const small=open("happen a\nask you : a ever",true);step(small,"a");const smallSave=get(x.kept(small.game,small.m)),body=smallSave.split("\n").slice(1).join("\n");assert(signed(small,body)===smallSave,"test checksum agrees with engine");
 for(let i=0;i<smallSave.length;i++)refused(small,smallSave.slice(0,i));
 for(const bad of ["",body.replace(/^pairs\t1\n/,""),body.replace("pairs\t1","pairs\t2"),"pairs\t1\n"+body,body+"\nunknown",body.replace("made\t0","made\t00"),body.replace("far\t1","far\t-1"),body.replace("far\t1","far\t999999999999999999999"),body.replace(/common\t[^\n]*/,"common\tx"),body.replace(/common\t[^\n]*\n/,""),body.replace("part\t0","part\t-1"),body.replace("part\t0","part\t999"),body.replace(/part[^\n]*$/,""),body.replace(/part[^\n]*$/,"thing\tstray\t0\t")])refused(small,signed(small,bad));
 const separateBody=separateSave.split("\n").slice(1).join("\n");for(const bad of [separateBody.replace(/day\t[^\n]*/,"day\t0"),separateBody.replace(/day\t[^\n]*/,"day\t999 1"),separateBody.replace("life\t1","life\t2")])refused(apart,signed(apart,bad));
 const mapped=open("happen a\nask you : a ever");refused(mapped,smallSave);refused(small,get(x.kept(mapped.game,mapped.m)));
 // Stored numeric indices stay sparse through caps and resets in both execution modes.
 const counterSource="kind X = 1..4\nhappen\n    tick X\n    clear X\nword n(X) = sum of 1 over tick X since last clear X\nask you : each X: n(X) > 2";
 for(const flight of [false,true]){
  const o=open(counterSource,flight);assert(snap(o).totals.numbers==="0","initial sparse zeros");
  for(let i=0;i<8;i++)step(o,"tick 4");
  const capped=snap(o),values=capped.scopes.flatMap(r=>r.numbers);
  assert(values.length===1&&values[0].value==="3"&&values[0].cap==="3","one saturated field survives repeated restores");
  const counterBody=get(x.kept(o.game,o.m)).split("\n").slice(1).join("\n"),field=counterBody.match(/\npart\t\d+\t\d+\t([^\n\t]+)/)[1],index=field.split(":")[0];
  if(flight)assert(Number(index)>0,"a sparse field beyond the first layout index");
  for(const bad of ["3",`${index}:0`,`${index}:3 ${index}:2`,"-1:3","999:3",`${index}:x`])refused(o,signed(o,counterBody.replace(field,bad)));
  assert(step(o,"clear 4").totals.numbers==="0","reset omits the zero field after restoring");
  assert(step(o,"tick 1").totals.numbers==="1","continued counter after reset and restore");
 }
 print("PASS "+passed+" edge checks: literals/long Unicode, deletion/edit, identities/pairs, restore, landing, alternatives/apart, malformed/truncated records");
}catch(e){print("FAIL "+e+"\n"+(e.stack||""));quit(1)}
