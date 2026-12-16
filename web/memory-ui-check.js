const result=[],check=(truth,why)=>{if(!truth)throw Error(why);result.push(why)},wait=ms=>new Promise(r=>setTimeout(r,ms)),byKey=(root,key)=>[...root.querySelectorAll("[data-memory-key]")].find(n=>n.dataset.memoryKey===key);
function render(name,index,action=true){asked=name;now.memory=snapshots[name][index<0?snapshots[name].length-1:index];acting=action;drawMemory()}
const current=root=>[...root.querySelectorAll("[data-memory-key]")].filter(n=>!n.closest('.gone,.technical,details:not([open])'));
(async()=>{try{
 render("boxes",2,false);check(document.getAnimations().length===0,"initial baseline has no animation");
 const thing=byKey($("memory"),'thing/'+JSON.stringify(["B","box"])),number=byKey(thing,"number/0/0/1;1/0/-1"),amount=byKey(number,"amount"),details=$("memory").querySelector("details");details.open=true;details.querySelector("summary").focus();
 render("boxes",3);check(byKey(thing,"number/0/0/1;1/0/-1")===number&&byKey(number,"amount")===amount,"changed numeric value keeps its DOM identity");check(amount.textContent==="9","changed number displays the new value");check(details.open&&document.activeElement===details.querySelector("summary"),"bottom disclosure and keyboard focus survive updates");check(amount.getAnimations().length===1,"changed value highlights in place");
 await wait(300);render("boxes",3);check(document.getAnimations().length===0,"unchanged snapshot causes no animation");
 render("boxes",0);check(thing.getAttribute("aria-hidden")==="true"&&thing.inert,"forgotten whole object leaves accessible current memory immediately");check($("where").textContent==="Starting memory","empty state is one short line and totals update immediately");
 await wait(100);render("boxes",2);check(byKey($("memory"),'thing/'+JSON.stringify(["B","box"]))===thing&&!thing.inert,"undo during fade restores the same object");
 render("boxes",0);await wait(380);check(!thing.isConnected,"forgotten object removed after 350 ms");check($("memory").children.length===1,"empty boxes has only the quiet Details row");
 render("boxes",-1,false);check($("where").textContent.includes("2 boxes: box, spare"),"things are counted once with their names");check($("memory").querySelectorAll('li>.memory-heading>.badge').length===2,"each thing has its situation inline with its name");
 render("chat",3,false);const text=byKey($("memory"),"text/0");render("chat",4);check(byKey($("memory"),"text/0")===text&&byKey($("memory").querySelector(".technical"),"text/0").textContent.includes("Hello again"),"edited text replaces the existing text field");
 for(const name of Object.keys(snapshots)){
  render(name,-1,false);check($("memory").children.length>0&&(current($("memory")).length>0||$("where").textContent.length>0),name+" has a nonblank panel");
  check(!/Situation \d+ of/.test($("where").innerText+" "+$("memory").innerText),name+" keeps arbitrary labels in Details only");
  const technical=$("memory").querySelector(".technical"),data=now.memory;
  check(Boolean(byKey(technical,"fields"))===(data.totals.numbers!=="0"||data.totals.texts!=="0"),name+" omits empty field totals");
  check(technical.querySelectorAll('[data-memory-key="number-default"]').length===data.scopes.filter(s=>BigInt(s.numberSlots)>0n).length,name+" explains zero defaults only for numeric slots");
  check(data.scopes.filter(s=>s.form==="situation").every(s=>byKey(technical,s.key).textContent.includes(`Situation ${s.situation} of ${s.size}`)),name+" retains map labels in Details");
  check([...$("memory").querySelectorAll("summary")].filter(n=>n.textContent==="Details").length===1,name+" has one bottom Details disclosure");
  check($("memory").scrollWidth<=$("memory").clientWidth,name+" fits a 390px container");
 }
 render("tictactoe",-1,false);check($("where").textContent==="One of 4523 situations","playing reports the map count without an arbitrary label");
 render("tictactoe-win",-1,false);check($("where").textContent==="One of 3 situations where nothing more can happen · won(x): yes · won(o): no","finished win reports terminal count and differing answers");check($("where").scrollWidth<=$("where").clientWidth,"long terminal wording wraps at 390px");
 render("tictactoe-draw",-1,false);check($("where").textContent==="One of 3 situations where nothing more can happen · won(x): no · won(o): no","draw reports both negative winning answers without domain-specific wording");
 render("grammar",-1,false);check([...$("memory").querySelectorAll(".scope>.memory-heading>.badge")].map(n=>n.textContent).join("|")==="One of 2 situations|One of 12 situations|One of 2 situations","independent parts retain separate situation lines");
 render("meadow",-1,false);check($("memory").querySelectorAll(".fact-list").length===2,"meadow has two readable fact groups");check([...$("memory").querySelectorAll(".fact-list")].every(n=>!/[XY]:/.test(n.textContent)),"meadow preview has plain coordinates");check($("memory").querySelector(".subordinate")!==null,"plant flag is subordinate");
 render("checkers",3,false);const held=byKey($("memory"),"facts/held");check(held.textContent.includes("At (4,3)")&&held.textContent.includes("pick since last put"),"held piece keeps both entries without a fabricated global square");
 render("checkers",4,false);check($("memory").querySelectorAll(".fact-list").length===3,"checkers has three fact groups after put");
 render("trial",-1,false);check([...$("memory").querySelectorAll('[data-memory-key="zero-numbers"]')].length===0,"default numeric fields are absent");check(current($("memory")).filter(n=>n.classList.contains('memory-row')).length===1,"trial keeps its one changing number prominent");
 render("coffee",-1,false);check(byKey($("memory"),"number/0/0/1;1/0/-1").textContent==="money7","coffee uses the proved exact sum name");check(!current($("memory")).some(n=>n.classList.contains('badge')&&n.textContent.includes('of 1')),"Situation 1 of 1 is hidden");check($("memory").querySelector('.technical pre').textContent.includes('sum of N over put'),"coffee retains the exact expression under Details");
 render("snake",0,false);check($("memory").querySelectorAll(".number-grid").length===0,"default square entries allocate no grid");check(current($("memory")).filter(n=>n.classList.contains('memory-row')).length===0,"default numeric entries allocate no rows");check($("memory").querySelector('.technical').textContent.includes("Unlisted numeric fields are 0"),"proved default is disclosed");
 render("snake",-1,false);check($("memory").querySelectorAll(".number-grid").length===0,"one recent age needs no grid");check(current($("memory")).some(n=>n.textContent.includes("more than 0")),"saturated values have an honest visible label");check(current($("memory")).some(n=>n.textContent.includes("(6, 4)")),"sparse food entry retains its square");check(current($("memory")).some(n=>n.textContent.includes("ago: only 1 of 64 squares are kept; the rest are more than length")),"relative default is visible in the main panel");
 render("snake",1,false);const grid=$("memory").querySelector(".number-grid");check(!!grid&&grid.textContent.includes("unlisted squares are more than length"),"startup ages disclose the relative grid default");check([...grid.querySelectorAll('td')].every(n=>n.getAnimations().length===0),"snake pulses the group rather than individual cells");
 render("snake",2,false);check(!$("memory").querySelector(".number-grid"),"expired ages disappear after the first move");
 render("snake",0,false);check($("memory").querySelectorAll(".number-grid").length===0,"undo to defaults removes grids");
 const original=snapshots.snake[1];snapshots.snake[1]=JSON.parse(JSON.stringify(original));for(const scope of snapshots.snake[1].scopes)for(const n of scope.numbers)n.groupName="";render("snake",1,false);check($("memory").querySelector(".number-group h3").textContent==="Numbers by square 1","unnamed square group has a neutral name");snapshots.snake[1]=original;
 render("lights",0,false);render("lights",1);const lit=byKey($("memory"),"facts/tapped");await wait(320);check(lit.getAnimations().length===0,"light highlight finishes with no active animation");check(getComputedStyle(lit).backgroundColor==="rgba(0, 0, 0, 0)","light fact returns to the normal panel background");check(getComputedStyle($("kept")).backgroundColor!=="rgb(255, 200, 61)","panel does not retain yellow in this theme");
 $("kept").style.transform="translateY(2000px)";render("lights",2);await wait(320);$("kept").style.transform="";check(current($("memory")).every(n=>n.getAnimations().length===0),"offscreen highlights also finish");check(getComputedStyle(lit).backgroundColor==="rgba(0, 0, 0, 0)","offscreen fact returns to normal background");
 const media=window.matchMedia;window.matchMedia=q=>({matches:q.includes("prefers-reduced-motion")});render("boxes",2,false);render("boxes",0);check(!$("memory").querySelector(".gone")&&document.getAnimations().length===0,"reduced motion is immediate without highlights");window.matchMedia=media;
 render("grammar",-1,false);check($("memory").querySelectorAll('.scope>.memory-heading>.badge').length===3,"independent situations each have their own line");
 $("result").textContent="PASS "+result.length+" UI checks\n"+result.join("\n");
 const show=new URLSearchParams(location.search).get("show");
 if(show==="all"){
  const sheet=document.createElement("main");sheet.style="display:grid;grid-template-columns:repeat(4,360px);gap:20px;align-items:start;padding:20px;background:var(--field)";
  for(const name of Object.keys(snapshots)){render(name,-1,false);const section=document.createElement("section"),label=el("h2",name);label.style="color:white;font-size:14px;margin-bottom:8px";section.append(label,$("kept").cloneNode(true));sheet.append(section)}
  document.body.replaceChildren(sheet);document.body.style="display:block;width:1540px";
 }else if(show){render(show,Number(new URLSearchParams(location.search).get("step")||-1),false);$("result").style.display="none"}

}catch(e){$("result").textContent="FAIL "+e.stack}})();
