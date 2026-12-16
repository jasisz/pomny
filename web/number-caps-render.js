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
 let clipped;
 for(const name of names){
  const snapshots=read(`${directory}/after-${name}.txt`).split("\n").filter(l=>l.startsWith("initial ")||l.startsWith("after ")).map(l=>JSON.parse(l.slice(l.indexOf("{"))));
  for(const snapshot of snapshots)for(const scope of snapshot.scopes){
   const shown=memoryScope(scope),details=memoryScopeDetails(scope);valid(shown);valid(details);
   assert(nodes(details).some(n=>n.text==="Unlisted numeric fields are 0."),"default disclosed");
   const text=nodes(shown).map(n=>n.text).join(" ");
   for(const number of scope.numbers)if(number.precision){assert(text.includes(number.precision)||text.includes(`>${BigInt(number.cap)-1n}`),"visible precision");clipped=number}
   if(!scope.numbers.length)assert(!nodes(shown).some(n=>n.key.startsWith("number/")||n.cls==="number-grid"),"no phantom default fields");
  }
 }
 assert(!!clipped,"a real clipped fixture");
 const grid=memoryNumbers(Array.from({length:9},(_,i)=>({...clipped,key:`test/${i}`,group:"test",groupName:"count",square:[String(i+1),"1"]})));
 assert(nodes(grid[0]).filter(n=>n.tag==="td"&&n.text===`>${BigInt(clipped.cap)-1n}`).length===9,"grid uses bounds, not exact counts");
 print(`PASS ${checks} production render-tree checks`);
}catch(e){print(`FAIL ${e}\n${e.stack||""}`);quit(1)}
