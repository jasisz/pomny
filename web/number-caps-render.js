// Pure production-renderer checks: no browser profile, host effects or network.
const [directory]=arguments;
const page=read("web/page.html"),panel=page.slice(page.indexOf("// A small keyed tree"),page.indexOf("// thing: what it happens"));
const {memoryNumbers,memoryScope,memoryScopeDetails}=Function(panel+"\nreturn {memoryNumbers,memoryScope,memoryScopeDetails}")();
const script=read("web/memory-check.js"),names=Object.keys(Function("return ("+script.slice(script.indexOf("const sequences=")+16,script.indexOf(";\nfunction assert"))+")")());
let checks=0;
function assert(ok,why){if(!ok)throw Error(why);checks++}
function nodes(root){const all=[],todo=[root];while(todo.length){const n=todo.pop();all.push(n);todo.push(...n.children)}return all}
function valid(root){for(const node of nodes(root)){const keys=node.children.map(n=>n.key);assert(new Set(keys).size===keys.length,"unique sibling keys")}}
try{
 let clipped,relative;
 for(const name of names){
  const snapshots=read(`${directory}/after-${name}.txt`).split("\n").filter(l=>l.startsWith("initial ")||l.startsWith("after ")).map(l=>JSON.parse(l.slice(l.indexOf("{"))));
  for(const snapshot of snapshots)for(const scope of snapshot.scopes){
   const shown=memoryScope(scope),details=memoryScopeDetails(scope);valid(shown);valid(details);
   if(scope.form==="situation")assert(nodes(details).some(n=>n.text.includes(`Situation ${scope.situation} of ${scope.size}`)),"map label remains in Details");
   if(scope.stopped){const ending=scope.endings==="1"?"The only situation where nothing more can happen":`One of ${scope.endings} situations where nothing more can happen`;assert(nodes(shown).some(n=>n.text===ending+(scope.distinctions.length?" · "+scope.distinctions.join(" · "):"")),"terminal wording and distinctions remain visible")}
   assert(nodes(details).some(n=>n.text===(scope.numberDefault==="mixed"?"Other unlisted numeric fields are 0.":"Unlisted numeric fields are 0."))===(BigInt(scope.numberSlots)>0n),"default disclosed only for numeric slots");
   for(const d of scope.numberDefaults||[])assert(nodes(shown).some(n=>n.text===d.text),"moving default visible even for empty family");
   const text=nodes(shown).map(n=>n.text).join(" ");
   for(const number of scope.numbers){if(number.precision){assert(text.includes(`more than ${BigInt(number.cap)-1n}`)||text.includes(`>${BigInt(number.cap)-1n}`),"visible precision");clipped=number}if(number.absentAbove)relative=number}
   if(!scope.numbers.length)assert(!nodes(shown).some(n=>n.key.startsWith("number/")||n.cls==="number-grid"),"no phantom default fields");
  }
 }
 assert(!!clipped,"a real clipped fixture");
 const square=memoryNumbers([{...clipped,groupName:"visits count",square:["4","1"]}]);
 assert(nodes(square[0]).some(n=>n.text==="visits at (4, 1):"),"proved square name replaces expanded coordinates");
 assert(nodes(square[0]).some(n=>n.text===`more than ${BigInt(clipped.cap)-1n}`),"bound replaces the saturated stored value");
 const exact=memoryNumbers([{...clipped,groupName:"visits count",square:["4","1"],precision:"",value:"0"}]);
 assert(nodes(exact[0]).some(n=>n.text==="visits count at (4, 1):")&&nodes(exact[0]).some(n=>n.text==="0"),"exact counts retain their qualifier and zero");
 const grid=memoryNumbers(Array.from({length:9},(_,i)=>({...clipped,key:`test/${i}`,group:"test",groupName:"count",square:[String(i+1),"1"]})));
 assert(nodes(grid[0]).filter(n=>n.tag==="td"&&n.text===`>${BigInt(clipped.cap)-1n}`).length===9,"grid uses bounds, not exact counts");
 assert(!!relative,"a real relative fixture");
 const recent=memoryNumbers(Array.from({length:9},(_,i)=>({...relative,key:`recent/${i}`,group:"recent",groupName:"count",square:[String(i%3+1),String(Math.floor(i/3)+1)]})).filter((_,i)=>i!==4));
 assert(nodes(recent[0]).some(n=>n.tag==="td"&&n.text===">"),"unlisted relative grid cell is a bound");
 assert(nodes(recent[0]).some(n=>n.tag==="caption"&&n.text.includes(`more than ${relative.absentAbove}`)),"relative grid default disclosed");
 print(`PASS ${checks} production render-tree checks`);
}catch(e){print(`FAIL ${e}\n${e.stack||""}`);quit(1)}
