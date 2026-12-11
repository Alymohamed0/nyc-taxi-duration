const el = id => document.getElementById(id);
const locations = [
  ['Grand Central Terminal',40.7527,-73.9772], ['Times Square',40.7580,-73.9855],
  ['Penn Station',40.7506,-73.9935], ['JFK Airport',40.6413,-73.7781],
  ['Wall Street',40.7061,-74.0087], ['The Met',40.7794,-73.9631],
  ['LaGuardia Airport',40.7769,-73.8740], ['Columbus Circle',40.7681,-73.9819],
  ['Washington Square Park',40.7308,-73.9973], ['Brooklyn Bridge Park',40.7024,-73.9967]
];
const start=el('start'), end=el('end'), day=el('day'), hour=el('hour');
for(const field of [start,end]) locations.forEach(([name],i)=>field.add(new Option(name,i)));
['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'].forEach((s,i)=>day.add(new Option(s,i)));
for(let i=0;i<24;i++) hour.add(new Option(String(i).padStart(2,'0')+':00',i));
end.value='5';
hour.value='17';
function update(){
  const from=locations[start.value].slice(1), to=locations[end.value].slice(1);
  const ride=h=>estimate(taxiModel,...from,...to,h,+day.value);
  const {seconds,km}=ride(+hour.value);
  el('eta').textContent=Math.round(seconds/60)+' min';
  el('distance').textContent=km.toFixed(1)+' km straight-line distance';
  const comparisons=[8,13,18,22].map(h=>[h,ride(h).seconds/60]);
  const max=Math.max(...comparisons.map(pair=>pair[1]));
  el('compare').innerHTML=comparisons.map(([h,m])=>
    '<div class="bar"><span>'+String(h).padStart(2,'0')+':00</span><i style="width:'+m/max*100+'%"></i><b>'+Math.round(m)+' min</b></div>').join('');
  const [range,rate]=km<2?['under 2 km','89.66']:km<5?['from 2 to under 5 km','81.93']:
    km<10?['from 5 to under 10 km','67.48']:['of 10 km or more','49.85'];
  el('caution').textContent='For June 2016 test trips '+range+', '+rate+'% of estimates were within five minutes of the recorded duration. This rate covers the whole distance band.';
}
for(const field of [start,end,day,hour]) field.onchange=()=>{
  if(start.value===end.value) {
    const other=field===start?end:start;
    other.selectedIndex=(field.selectedIndex+1)%locations.length;
  }
  update();
};
el('swap').onclick=()=>{[start.value,end.value]=[end.value,start.value];update();};
update();
