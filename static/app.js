"use strict";
const $ = id => document.getElementById(id);
const currency = new Intl.NumberFormat("pt-BR", {style:"currency", currency:"BRL"});
const number = new Intl.NumberFormat("pt-BR");
const percent = n => number.format(n) + "%";
const fields = ["start","end","region","category","channel"];
let data = null, activeQuery = "", requestId = 0;
const cell = (tr, value) => {const td = document.createElement("td"); td.textContent=value; tr.append(td);};
function table(id, rows) {
  const body=$(id);body.replaceChildren();
  for(const values of rows){const tr=document.createElement("tr");values.forEach(v=>cell(tr,v));body.append(tr);}
}
function filtersQuery(){return new URLSearchParams(fields.map(id=>[id,$(id).value])).toString();}
function bars(id, items, total){
  const el=$(id);el.replaceChildren();
  if(!items.length){el.textContent="Sem vendas para o filtro.";return;}
  for(const item of items){
    const outer=document.createElement("div"),label=document.createElement("div"),name=document.createElement("span"),value=document.createElement("b"),track=document.createElement("div"),fill=document.createElement("div");
    label.className="bar-label";name.textContent=item.label;value.textContent=currency.format(item.revenue);
    label.append(name,value);track.className="track";fill.className="fill";fill.style.width=(total?100*item.revenue/total:0)+"%";track.append(fill);outer.append(label,track);el.append(outer);
  }
}
function drawTrend(){
  if(!data)return;
  const canvas=$("trend"),rect=canvas.getBoundingClientRect(),ratio=window.devicePixelRatio||1;
  canvas.width=Math.max(1,Math.round(rect.width*ratio));canvas.height=Math.round(rect.height*ratio);
  const ctx=canvas.getContext("2d");ctx.scale(ratio,ratio);
  const w=rect.width,h=rect.height,left=74,right=14,top=12,bottom=35,plotW=w-left-right,plotH=h-top-bottom;
  if(plotW<=0)return;
  const rows=data.monthly,approx=Math.max(1,...rows.map(r=>r.revenue)),max=Math.ceil(approx/Math.pow(10,Math.floor(Math.log10(approx))))*Math.pow(10,Math.floor(Math.log10(approx)));
  ctx.font="11px system-ui";ctx.fillStyle="#66758b";ctx.textAlign="right";ctx.textBaseline="middle";
  for(let i=0;i<=4;i++){let y=top+plotH*i/4;ctx.strokeStyle="#e6edf5";ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(w-right,y);ctx.stroke();ctx.fillText("R$ "+number.format(Math.round(max*(1-i/4)/1000))+" mil",left-8,y);}
  if(!rows.length){ctx.textAlign="center";ctx.fillText("Sem dados no período",w/2,h/2);return;}
  const step=plotW/rows.length,bw=Math.max(2,Math.min(step*.32,22));
  rows.forEach((r,i)=>{const x=left+(i+.5)*step;for(const [v,color,offset] of [[r.revenue,"#1b5fd1",-bw-1],[r.profit,"#18a487",1]]){let bh=Math.max(0,v/max*plotH);ctx.fillStyle=color;ctx.fillRect(x+offset,top+plotH-bh,bw,bh);}if(i%Math.ceil(rows.length/Math.max(1,Math.floor(plotW/40)))===0){ctx.fillStyle="#66758b";ctx.textAlign="center";ctx.textBaseline="top";ctx.fillText(r.label.slice(5)+"/"+r.label.slice(2,4),x,top+plotH+10);}});
}
function render(){
  const t=data.totals;
  for(const k of ["revenue","profit","ticket"])$(k).textContent=currency.format(t[k]);
  $("margin").textContent=percent(t.margin);$("orders").textContent=number.format(t.orders);$("units").textContent=number.format(t.units)+" unidades";
  for(const id of ["regions","categories","channels"])bars(id,data[id],t.revenue);
  table("months",data.monthly.map(r=>[r.label,currency.format(r.revenue),currency.format(r.profit)]));
  table("products",data.products.map(r=>[r.label,r.category,number.format(r.units),currency.format(r.revenue),currency.format(r.profit),percent(r.revenue?Math.round(r.profit/r.revenue*1000)/10:0)]));
  $("product-count").textContent=data.products.length+" produtos";
  $("forecast-method").textContent=data.forecast.method;$("forecast-source").textContent=data.forecast.months_used.length?"Base: "+data.forecast.months_used.join(", "):"";
  $("forecast").replaceChildren();
  for(const point of data.forecast.points){const card=document.createElement("div"),label=document.createElement("small"),value=document.createElement("strong");label.textContent=point.label;value.textContent=currency.format(point.revenue);card.append(label,value);$("forecast").append(card);}
  drawTrend();
}
async function refresh(){
  const id=++requestId,query=filtersQuery();$("status").textContent="Atualizando indicadores...";$("export").disabled=true;
  try{
    const res=await fetch("/api/dashboard?"+query);if(!res.ok)throw new Error("Verifique o período e tente novamente.");
    const result=await res.json();if(id!==requestId)return;
    data=result;activeQuery=query;render();$("status").textContent=number.format(data.totals.orders)+" vendas no período selecionado";$("export").disabled=false;
  }catch(err){if(id===requestId)$("status").textContent="Não foi possível carregar: "+err.message;}
}
async function init(){
  try{
    const res=await fetch("/api/filters");if(!res.ok)throw new Error("Erro ao carregar filtros.");
    const options=await res.json();
    for(const [id,key] of [["region","regions"],["category","categories"],["channel","channels"]])for(const v of options[key]){const opt=document.createElement("option");opt.value=v;opt.textContent=v;$(id).append(opt);}
    for(const id of ["start","end"]){$(id).min=options.start;$(id).max=options.end;}
    await refresh();
  }catch(err){$("status").textContent=err.message;}
}
$("filters").addEventListener("submit",e=>{e.preventDefault();refresh();});
$("reset").addEventListener("click",()=>{$("filters").reset();refresh();});
$("export").addEventListener("click",()=>{if(data)window.location.href="/api/export?"+activeQuery;});
window.addEventListener("resize",drawTrend);init();
