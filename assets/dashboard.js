"use strict";
const model = JSON.parse(document.getElementById("model").textContent);
const $ = id => document.getElementById(id);
const money = value => new Intl.NumberFormat("en", {style:"currency",currency:"USD",maximumFractionDigits:0}).format(value);
const million = value => "USD " + (value / 1e6).toFixed(3) + "M";
const ratio = value => value == null ? "Unavailable" : value.toFixed(4);
const dated = value => new Intl.DateTimeFormat("en", {dateStyle:"medium",timeZone:"UTC"}).format(new Date(value.slice(0,10)+"T00:00:00Z"));
function options(select, values) {
  select.replaceChildren(...values.map(value => new Option(value,value)));
}
function metricCards(items) {
  $("metrics").replaceChildren(...items.map(([label,value]) => {
    const card=document.createElement("div");
    const title=document.createElement("span");
    const number=document.createElement("strong");
    card.className="metric";
    title.textContent=label;
    number.textContent=value;
    card.append(title,number);
    return card;
  }));
}
function barChart(container, title, items, format, reference=0) {
  const heading=document.createElement("h3");
  heading.textContent=title;
  const maximum=Math.max(reference,1,...items.map(([,value])=>value));
  container.replaceChildren(heading);
  for(const [label,value] of items) {
    const row=document.createElement("div");
    row.className="chart-row";
    const text=document.createElement("span");
    text.textContent=label;
    const track=document.createElement("div");
    track.className="track";
    track.setAttribute("aria-hidden","true");
    const bar=document.createElement("span");
    bar.style.width=Math.max(0,value/maximum*100)+"%";
    track.append(bar);
    const number=document.createElement("strong");
    number.textContent=format(value);
    row.append(text,track,number);
    container.append(row);
  }
}
if(model.kind==="tower"){
  const scenarios=[...model.scenarios,{
    Scenario:"Recovery A without shoring cut",
    Scheduled_Finish:"2028-05-19",
    Delay_vs_Baseline_Calendar_Days:6,
    Recovery_vs_Update_Calendar_Days:12
  }];
  const selector=$("scenario");
  options(selector,scenarios.map(r=>r.Scenario));
  selector.value="Recovery A";
  const controls=["day-cost","a-cost","b-cost"].map($);
  function update(){
    const s=scenarios.find(r=>r.Scenario===selector.value);
    metricCards([
      ["Modeled handover",dated(s.Scheduled_Finish)],
      ["Residual delay",s.Delay_vs_Baseline_Calendar_Days+" days"],
      ["Days recovered vs. update",s.Recovery_vs_Update_Calendar_Days===""?"Not applicable":s.Recovery_vs_Update_Calendar_Days+" days"]
    ]);
    const values=controls.map(input=>input.valueAsNumber);
    if(values.some(value=>!Number.isFinite(value)||value<0)){
      $("decision").textContent="Enter three nonnegative amounts to compare the alternatives.";
      return;
    }
    const [day,aCost,bCost]=values;
    const aDays=s.Scenario==="Recovery A without shoring cut"?12:15;
    const premium=(aDays-13)*day;
    const a=aDays*day-aCost,b=13*day-bCost;
    const breakEven=premium<0 ? "A needs to cost at least "+money(-premium)+" less than B to break even." : "A can cost up to "+money(premium)+" more than B at break-even.";
    $("decision").textContent="Illustrative net benefit vs. the update. A "+money(a)+", B "+money(b)+". "+breakEven+" "+(a===b?"The options tie under these inputs.":(a>b?"A":"B")+" has the higher modeled net benefit.");
  }
  selector.addEventListener("change",update);
  controls.forEach(input=>input.addEventListener("input",update));
  barChart($("chart"),"Handover timeline measured as days after baseline",scenarios.map(s=>[s.Scenario+" · "+dated(s.Scheduled_Finish),s.Delay_vs_Baseline_Calendar_Days]),value=>value+" days");
  barChart($("trend"),"Productivity increase required at constant scope",model.productivity.map(r=>[r.Activity,r.Required_output_increase_pct]),value=>value+"%");
  update();
} else {
  const period=$("period"),wbs=$("wbs");
  options(period,model.periods.map(p=>p.name));
  period.value=model.periods.at(-1).name;
  function update(){
    const p=model.periods.find(r=>r.name===period.value);
    const previousScope=wbs.value;
    options(wbs,["Project total",...p.packages.map(r=>r.name)]);
    if([...wbs.options].some(o=>o.value===previousScope))wbs.value=previousScope;
    const project=wbs.value==="Project total";
    const d=project?p:p.packages.find(r=>r.name===wbs.value);
    const items=[["Budget at completion",million(d.BAC)],["CPI",ratio(d.CPI)],["SPI",ratio(d.SPI)],
      ["Cost variance",million(d.CV)],["Schedule variance in value",million(d.SV)]];
    if(project)items.push(["Primary final cost",million(p.EAC)],["Estimate to complete",million(p.ETC)],["Variance at completion",million(p.VAC)],["Readiness for service",dated(p.finish)]);
    metricCards(items);
    $("quality").textContent="Data date "+dated(p.date)+". "+(p.name==="Update 02"?"712 AC source flags available, 96 missing.":"AC source status is unpopulated in this snapshot.")+" "+(project?"All cost forecasts use synthetic workbook data.":"Package ratios use package totals. Forecast scenarios remain project-level.");
    const amount=value=>million(value);
    barChart($("chart"),"Planned value, earned value and actual cost",[["Planned value",d.PV],["Earned value",d.EV],["Actual cost",d.AC]],amount);
    barChart($("comparisons"),"Project EAC scenarios and budget",[
      ["Budget",p.BAC],...model.forecasts.filter(f=>f.Period===p.name).map(f=>[f.Assumption,f.EAC_USDm*1e6])
    ],amount);
  }
  barChart($("trend"),"Project CPI and SPI by reporting period",model.periods.flatMap(p=>[[p.name+" CPI",p.CPI],[p.name+" SPI",p.SPI]]),ratio,1);
  period.addEventListener("change",update);
  wbs.addEventListener("change",update);
  update();
}
