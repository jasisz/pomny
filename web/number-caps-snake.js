// Shared by the baseline and independent-judge harnesses. No example is changed.
function snakeSequence(name) {
  if(name === "snake-long") return read("examples/snake.events").split("\n").map(s=>s.split("--")[0].trim()).filter(Boolean).map(s=>[s]);
  if(name !== "snake-growth") return null;
  // A cycle through all 64 squares, including its closing edge.
  const cycle=[];
  for(let x=1;x<=8;x++)cycle.push([x,1]);
  for(let y=2;y<=8;y++)for(let i=0;i<7;i++)cycle.push([y%2?i+2:8-i,y]);
  for(let y=8;y>=2;y--)cycle.push([1,y]);
  const steps=[["start"],["go 1 1"],["flower 2 1"],["eat 2 1"],["go 1 1"],["go 2 1"]];
  // The two moves above revisit the tail at equality, then grow to length 20.
  for(let i=2;i<20;i++)steps.push([`flower ${cycle[i].join(" ")}`],[`eat ${cycle[i].join(" ")}`]);
  // More than two laps: discarded ages cannot re-enter the body as length grows.
  for(let i=20;i<160;i++)steps.push([`go ${cycle[i%64].join(" ")}`]);
  steps.push(["start"],[`go ${cycle[159%64].join(" ")}`],["eat 8 8"]);
  return steps;
}
