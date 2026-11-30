/* Air Quality Atlas — JSON data loaded from GitHub Actions output. */
(()=>{
"use strict";
const REGIONS=["서울","부산","대구","인천","광주","대전","울산","세종","경기","강원","충북","충남","전북","전남","경북","경남","제주"];
const POS={서울:[39,17],인천:[24,23],경기:[48,28],강원:[72,17],충북:[56,40],충남:[30,44],세종:[40,44],대전:[42,54],전북:[34,63],광주:[28,75],전남:[19,83],경북:[74,46],대구:[65,61],경남:[62,79],부산:[77,86],울산:[88,70],제주:[24,96]};
const $=id=>document.getElementById(id);
const el=(tag,cls,txt)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(txt!==undefined)n.textContent=txt;return n};
const fmt=(v,d=1)=>v===null||v===undefined||v===""||!Number.isFinite(Number(v))?"—":Number(v).toFixed(d);
let latest={regions:[],stations:[],summary:{},health:{}},history={series:[]},metric="pm25_mean",selected="전체";
const METRICS={pm25_mean:["PM2.5","㎍/㎥"],pm10_mean:["PM10","㎍/㎥"],o3_mean:["O₃","ppm"]};

function selectOptions(id,all=false){
 const sel=$(id);sel.replaceChildren();
 if(all){const o=el("option","","전체");o.value="전체";sel.append(o);}
 for(const region of REGIONS){const o=el("option","",region);o.value=region;sel.append(o);}
}
function renderSummary(){
 const s=latest.summary||{},h=latest.health||{},count=s.regions_fresh||0;
 $("kpi-pm25").textContent=fmt(s.pm25_mean);
 $("kpi-pm10").textContent=fmt(s.pm10_mean);
 $("kpi-o3").textContent=fmt(s.o3_mean,3);
 $("kpi-stations").textContent=s.stations_fresh??"—";
 $("kpi-coverage").textContent="수집 시도: "+count+" / 17";
 const warning=$("data-warning");
 if(!count){warning.className="notice";warning.textContent="아직 관측 데이터가 없습니다. AIRKOREA_API_KEY Secret을 등록하고 Actions에서 첫 수집을 실행해 주세요.";}
 else if(!h.complete){warning.className="notice warn";warning.textContent="부분 수집 "+count+"/17개 시도. 실패 지역은 오래된 값으로 구분하며 전국 평균에서 제외합니다. 실패: "+(h.failed_regions||[]).join(" · ");}
 else{warning.className="notice ok";warning.textContent="전국 17개 시도 수집 완료. 수치는 관측 가능한 측정소의 산술평균이며 지역의 공식 평균을 의미하지 않습니다.";}
 const stamp=latest.generated_at_kst?String(latest.generated_at_kst).replace("T"," ").replace("+09:00"," KST"):"—";
 $("freshness-label").textContent=count?"최종 수집 · "+stamp:"첫 수집 대기";
 $("top-status").textContent=count===17?"17 REGIONS UPDATED":count?count+"/17 REGIONS":"WAITING FOR DATA";
 $("top-date").textContent=count?stamp.slice(0,16):"—";
 document.querySelector(".status-dot").style.background=count===17?"#6fe5ca":count?"#e9b477":"#92a2b4";
}
function chooseRegion(region){
 selected=region;$("region-filter").value=region;renderMap();renderBars();renderStations();
}
function renderMap(){
 const root=$("region-map");root.replaceChildren();
 const regions=new Map((latest.regions||[]).map(r=>[r.name,r]));
 for(const name of REGIONS){
  const r=regions.get(name),pos=POS[name],b=el("button","map-point");
  b.type="button";b.setAttribute("aria-label",name+" 지역 선택");
  b.style.left=pos[0]+"%";b.style.top=pos[1]+"%";
  if(!r||r.status!=="fresh")b.classList.add("no-data");
  if(selected===name)b.classList.add("selected");
  b.title=name+" · "+(r?.status||"unavailable")+" · PM2.5 "+fmt(r?.pm25_mean);
  b.append(el("span","point-circle"),el("span","point-label",name));
  b.addEventListener("click",()=>chooseRegion(selected===name?"전체":name));
  root.append(b);
 }
}
function renderBars(){
 const root=$("region-bars");root.replaceChildren();
 const info=METRICS[metric];$("chart-unit").textContent=info[0]+" · "+info[1];
 const regs=(latest.regions||[]).filter(r=>r.status==="fresh"&&r[metric]!=null).sort((a,b)=>b[metric]-a[metric]);
 if(!regs.length){root.append(el("p","empty","비교할 수 있는 최신 측정값이 없습니다."));return;}
 const max=Math.max(...regs.map(r=>r[metric]),0.0001);
 for(const r of regs){
  const btn=el("button","bar-row");btn.type="button";
  if(selected===r.name)btn.classList.add("selected");
  const track=el("span","bar-track"),fill=el("span","bar-fill");
  fill.style.width=Math.max(1,r[metric]/max*100)+"%";track.append(fill);
  btn.append(el("span","",r.name),track,el("small","",fmt(r[metric],metric==="o3_mean"?3:1)));
  btn.addEventListener("click",()=>chooseRegion(r.name));root.append(btn);
 }
}
function renderStations(){
 const tbody=$("station-rows");tbody.replaceChildren();
 const q=$("station-search").value.trim().toLowerCase();
 const rows=(latest.stations||[]).filter(s=>(selected==="전체"||selected===s.region)&&String(s.name||"").toLowerCase().includes(q));
 rows.sort((a,b)=>a.region.localeCompare(b.region,"ko")||a.name.localeCompare(b.name,"ko"));
 const shown=rows.slice(0,130);
 if(!shown.length){const tr=el("tr"),td=el("td","empty","조회 가능한 측정소가 없습니다.");td.colSpan=7;tr.append(td);tbody.append(tr);}
 for(const s of shown){
  const tr=el("tr",s.timely?"":"stale-row");
  for(const v of [s.region,s.name,s.measured_at||"—",fmt(s.pm25),fmt(s.pm10),fmt(s.o3,3)])tr.append(el("td","",v));
  const td=el("td");td.append(el("span",s.timely?"status-pill":"status-pill old",s.timely?"유효":"오래됨"));tr.append(td);tbody.append(tr);
 }
 $("table-count").textContent=shown.length+"개 표시 / 전체 "+rows.length+"개"+(rows.length>130?" · 최대 130개 표시":"");
}
const SVG="http://www.w3.org/2000/svg";
function svg(tag,attrs={}){
 const n=document.createElementNS(SVG,tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));return n;
}
function renderTrend(){
 const root=$("trend-chart");root.replaceChildren();
 const region=$("trend-region").value||"서울";
 let rows=(history.series||[]).filter(s=>s.region===region&&(s.pm25_mean!=null||s.pm10_mean!=null)).sort((a,b)=>String(a.collected_at_kst).localeCompare(String(b.collected_at_kst)));
 if(rows.length<2){root.append(el("p","empty",region+"에서 최소 2회 수집되면 그래프가 표시됩니다."));return;}
 if(rows.length>90){const step=Math.ceil(rows.length/90);rows=rows.filter((_,i)=>i%step===0||i===rows.length-1);}
 const W=960,H=300,L=50,R=20,T=18,B=40,w=W-L-R,h=H-T-B;
 const values=rows.flatMap(x=>[x.pm25_mean,x.pm10_mean]).filter(x=>x!=null&&Number.isFinite(Number(x)));
 const max=Math.max(10,Math.ceil(Math.max(...values)*1.15/10)*10);
 const chart=svg("svg",{viewBox:"0 0 "+W+" "+H,role:"img","aria-label":region+" PM2.5/PM10 trend"});
 for(let i=0;i<=4;i++){
  const y=T+h-i/4*h;chart.append(svg("line",{x1:L,x2:W-R,y1:y,y2:y,class:"gridline"}));
  const label=svg("text",{x:L-8,y:y+4,"text-anchor":"end",class:"axis-label"});label.textContent=String(Math.round(max*i/4));chart.append(label);
 }
 for(const [key,cls,color] of [["pm25_mean","line-pm25","#69e3df"],["pm10_mean","line-pm10","#79a9ef"]]){
  let seg=[];
  const flush=()=>{if(seg.length){chart.append(svg("polyline",{points:seg.map(p=>p.join(",")).join(" "),class:cls}));seg=[];}};
  rows.forEach((r,i)=>{const val=r[key];if(val==null||!Number.isFinite(Number(val))){flush();return;}seg.push([L+i/(rows.length-1)*w,T+h-val/max*h]);});
  flush();
  rows.forEach((r,i)=>{
   if(r[key]==null||!Number.isFinite(Number(r[key])))return;
   const c=svg("circle",{cx:L+i/(rows.length-1)*w,cy:T+h-r[key]/max*h,r:3,fill:color});
   const tip=svg("title");tip.textContent=String(r.collected_at_kst)+" · "+key+" "+fmt(r[key]);c.append(tip);chart.append(c);
  });
 }
 for(const i of [0,Math.floor((rows.length-1)/2),rows.length-1]){
  const label=svg("text",{x:L+i/(rows.length-1)*w,y:H-9,"text-anchor":i===0?"start":i===rows.length-1?"end":"middle",class:"axis-label"});
  label.textContent=String(rows[i].collected_at_kst).slice(5,16).replace("T"," ");chart.append(label);
 }
 root.append(chart);
}
function renderGangwon(){
 const r=(latest.regions||[]).find(x=>x.name==="강원");
 $("gangwon-pm25").textContent=fmt(r?.pm25_mean);
 $("gangwon-pm10").textContent=fmt(r?.pm10_mean);
 $("gangwon-info").textContent=r?"측정소 "+r.station_count+"개 · 유효 "+r.timely_count+"개 · 상태 "+r.status:"첫 수집 대기 중";
 const names=new Set(latest.chuncheon_station_names||["중앙로","석사동","퇴계동","신사우동","온의동"]);
 const rows=(latest.stations||[]).filter(s=>s.region==="강원"&&names.has(s.name));
 const root=$("chuncheon-list");root.replaceChildren();
 if(!rows.length){root.append(el("p","empty","수집된 춘천 측정소 자료가 없습니다."));return;}
 for(const s of rows){
  const item=el("div","chuncheon-item"),label=el("div");
  label.append(el("strong","",s.name),el("span","",(s.measured_at||"")+(s.timely?" · 유효":" · 오래됨")));
  item.append(label,el("div","chuncheon-value",fmt(s.pm25)+" / "+fmt(s.pm10)+" ㎍/㎥"));root.append(item);
 }
}
function setupMenu(){
 const b=$("menu-button"),backdrop=$("backdrop");
 const close=()=>{document.body.classList.remove("mobile-open");backdrop.hidden=true;b.setAttribute("aria-expanded","false");};
 b.addEventListener("click",()=>{const on=!document.body.classList.contains("mobile-open");document.body.classList.toggle("mobile-open",on);backdrop.hidden=!on;b.setAttribute("aria-expanded",String(on));});
 backdrop.addEventListener("click",close);
 document.addEventListener("keydown",e=>{if(e.key==="Escape")close();});
 document.querySelectorAll(".nav-item").forEach(a=>a.addEventListener("click",close));
 function active(){const hash=location.hash||"#overview";document.querySelectorAll('.nav-item[href^="#"]').forEach(a=>a.classList.toggle("active",a.getAttribute("href")===hash));}
 window.addEventListener("hashchange",active);active();
}
async function main(){
 selectOptions("region-filter",true);selectOptions("trend-region");setupMenu();
 $("region-filter").addEventListener("change",e=>chooseRegion(e.target.value));
 $("station-search").addEventListener("input",renderStations);
 $("trend-region").addEventListener("change",renderTrend);
 document.querySelectorAll(".metric-tab").forEach(button=>button.addEventListener("click",()=>{
  metric=button.dataset.metric;document.querySelectorAll(".metric-tab").forEach(x=>{x.classList.toggle("active",x===button);x.setAttribute("aria-pressed",String(x===button));});renderBars();
 }));
 try{
  const suffix="?v="+Date.now();
  const [a,b]=await Promise.all([fetch("data/latest.json"+suffix),fetch("data/history.json"+suffix)]);
  if(!a.ok||!b.ok)throw Error("HTTP "+a.status+"/"+b.status);
  latest=await a.json();history=await b.json();
 }catch(err){
  console.error("AirKorea JSON unavailable",err);
  $("data-warning").textContent="데이터 파일을 읽을 수 없습니다: "+err.message;
 }
 renderSummary();renderMap();renderBars();renderStations();renderTrend();renderGangwon();
}
main();
})();
