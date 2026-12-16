const [w]=arguments;const enc=s=>{const r=unescape(encodeURIComponent(s)),b=new Uint8Array(r.length);for(let i=0;i<r.length;i++)b[i]=r.charCodeAt(i);return b};const dec=b=>{let s='';for(const c of b)s+=String.fromCharCode(c);return decodeURIComponent(escape(s))}
let x;const put=s=>{const b=enc(s),lack=b.length-x.memory.buffer.byteLength;if(lack>0)x.__rt_memory_grow(Math.ceil(lack/65536));new Uint8Array(x.memory.buffer).set(b);return x.__rt_string_from_lm(b.length)},get=s=>{const n=x.__rt_string_to_lm(s);return dec(new Uint8Array(x.memory.buffer,0,n))}
let passed=0;
function assert(value,why){if(!value)throw Error(why);passed++}
try{
 x=new WebAssembly.Instance(new WebAssembly.Module(read(w,"binary")),{aver:{console_print(){},disk_read_text(){}}}).exports;
 function open(source,flight=false){const game=flight?x.flying(put(source),x.__rt_aint_from_i64(0n)):x.open(put(source)),names=get(x.names(game));assert(!names.startsWith("error"),names);return {game,m:x.start(game),buttons:names.split("\n").filter(l=>l.startsWith("button ")).map(l=>l.split("|")[1])}}
 function snap(o){return JSON.parse(get(x.memorySnapshot(o.game,o.m)))}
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
 const crowd=open(read("examples/dance.pomny"));for(let i=0;i<8;i++)step(crowd,"arrive","person"+i);s=snap(crowd);assert(s.entities.length===8&&s.pairs==="28","eight identities and 28 existing pairs");const saved=get(x.kept(crowd.game,crowd.m)),previous=JSON.stringify(s);crowd.m=x.back(crowd.game,put(saved));assert(JSON.stringify(snap(crowd))===previous,"larger scoped snapshot survives restore");
 const landing=x.flying(put("happen a if not a ever\nask you : a ever"),x.__rt_aint_from_i64(1n));let m=x.start(landing);const far=JSON.parse(get(x.memorySnapshot(landing,m)));m=x.happen(landing,m,put("0"));const near=JSON.parse(get(x.memorySnapshot(landing,m)));assert(far.scopes[0].form==="facts"&&near.scopes[0].form==="situation","flight-to-map representation change");assert(!near.totals.starting,"landing is not reported as the original starting memory");
 print("PASS "+passed+" edge checks: text literals/long Unicode, burn/scrap/cancel/edit, 8 identities/28 pairs, restore, landing");
}catch(e){print("FAIL "+e+"\n"+(e.stack||""));quit(1)}
