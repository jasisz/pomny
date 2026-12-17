// Generate event files by scanning finite, argument-free event families.
// The engine then replays these, and a separate pass compares every prefix.
const [dir, seedText, stepsText] = arguments;
const metadata=JSON.parse(read(dir+'/manifest.json'));
const x=new WebAssembly.Instance(new WebAssembly.Module(read(dir+'/compiled.wasm','binary')),{}).exports;
const integer=n=>x.__rt_aint_from_i64(BigInt(n));
const table=x.load(),args=x.argsEmpty();let state=x.begin(table);
const events=metadata.events.map((label,i)=>({label,i,e:integer(i)})).filter(e=>!e.label.includes('@')&&!e.label.includes('#'));
let seed=Number(seedText)>>>0;
const random=n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n;};
for(let step=0;step<Number(stepsText)&&events.length;step++) {
    let event=events[random(events.length)];
    if(step%5!==0) {
        const start=random(events.length);
        for(let i=0;i<events.length;i++) {
            const candidate=events[(start+i)%events.length];
            if(x.may(table,state,candidate.e,args)){event=candidate;break;}
        }
    }
    print(event.label);state=x.happen(table,state,event.e,args);
}
