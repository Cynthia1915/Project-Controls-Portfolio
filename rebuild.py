"""Run from any directory with Python 3.10+ and openpyxl installed."""
import csv
import json
import sys
from collections import Counter
from datetime import datetime
from html import escape
from pathlib import Path
from statistics import median
from openpyxl import load_workbook
from portfolio_presentation import render as dashboard

root = Path(__file__).resolve().parent
dc = root / "Hyperscale-Data-Center"
tower = root / "Residential-Tower-Project-Controls"
sys.path.insert(0, str(dc / "notebooks"))
sys.path.insert(0, str(tower / "02_Python_ETL"))
from audit_xer import read_xer, audit
from analyze_scenarios import run

def save(folder, name, rows):
    with (folder / name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

LABELS = {
    "Project_ID": "Scenario ID", "Scheduled_Finish": "Modeled handover",
    "In_Progress": "In progress", "Not_Started": "Not started",
    "Nonpositive_Float_Activities": "Activities at zero or negative float",
    "Delay_vs_Baseline_Calendar_Days": "Delay vs. baseline (calendar days)",
    "Recovery_vs_Update_Calendar_Days": "Recovery vs. update (calendar days)",
    "Hours_before": "Update remaining hours", "Hours_after": "Recovery remaining hours",
    "Required_output_increase_pct": "Required output increase (%)",
    "shift_calendar_days": "Finish movement (calendar days)",
    "float_hours": "Exported float (hours)", "EAC_USDm": "EAC (USD million)",
    "ETC_USDm": "ETC (USD million)", "RFS": "Readiness for service",
}


def display(key, value):
    if key in {"Scheduled_Finish", "RFS"}:
        return datetime.fromisoformat(value).strftime("%d %b %Y")
    if key in {"EAC_USDm", "ETC_USDm"}:
        return f"{value:,.3f}"
    return str(value) if value != "" else "Not applicable"


def table(rows):
    return "<div class=scroll tabindex=0><table><thead><tr>" + "".join("<th>"+escape(LABELS.get(k, k.replace("_", " ").capitalize()))+"</th>" for k in rows[0]) + "</tr></thead><tbody>" + "".join("<tr>"+"".join("<td>"+escape(display(k,v))+"</td>" for k,v in row.items())+"</tr>" for row in rows)+"</tbody></table></div>"

def bars(rows, label, value, unit):
    maximum=max(float(r[value]) for r in rows) or 1
    return "".join(f'<div style="margin:10px 0"><strong>{escape(str(r[label]))}</strong> &nbsp; {r[value]:g} {unit}<div style="background:#edf4f2;height:10px"><div style="height:10px;background:#16736b;width:{100*r[value]/maximum:.2f}%"></div></div></div>' for r in rows)

def sheet(book,name):
    rows=iter(book[name].values)
    headers=next(rows)
    return [dict(zip(headers,row)) for row in rows if row[0] is not None]

def dc_analysis():
    book=load_workbook(next((dc/"data").glob("*.xlsx")),read_only=True,data_only=True)
    summary=sheet(book,"PROJECT_SUMMARY_HISTORY")
    activities=sheet(book,"ACTIVITY_STATUS_HISTORY")
    packages=sheet(book,"WBS_PERFORMANCE_HISTORY")
    comparisons=[]
    trends=[]
    forecasts=[]
    periods=[]
    for s in summary:
        period=s["Update_ID"]
        rows=[r for r in activities if r["Update_ID"]==period]
        assert len(rows)==len({r["Activity_ID"] for r in rows})==s["Total_Activities"]
        wbs=[r for r in packages if r["Update_ID"]==period]
        amounts={}
        for metric in ("BAC","PV","EV","AC"):
            amounts[metric]=sum(r[metric] or 0 for r in rows)
            for source,value in [("activity",amounts[metric]),("WBS",sum(r[metric] or 0 for r in wbs))]:
                comparisons.append(dict(period=period,metric=metric,source=source,calculated=value,reported=s[metric],delta=value-s[metric],tolerance=1))
        bac,pv,ev,ac=[amounts[k] for k in ("BAC","PV","EV","AC")]
        cpi,spi=ev/ac,ev/pv
        eac=bac/cpi
        for k,v in dict(CPI=cpi,SPI=spi,CV=ev-ac,SV=ev-pv,Primary_EAC=eac,Primary_ETC=eac-ac,Primary_VAC=bac-eac).items():
            comparisons.append(dict(period=period,metric=k,source="recalculation",calculated=v,reported=s[k],delta=v-s[k],tolerance=.00001 if k in ("CPI","SPI") else 1))
        trends.append(dict(Period=period,CPI=round(cpi,4),SPI=round(spi,4),EAC_USDm=round(eac/1e6,3),ETC_USDm=round((eac-ac)/1e6,3),RFS=str(s["Forecast_Finish"].date())))
        scenarios = [
            ("Remaining work at budget", "AC + (BAC - EV)", ac + bac - ev),
            ("Current cost efficiency (primary)", "BAC / CPI", eac),
            ("CPI/SPI - workbook, full BAC", "BAC / (CPI * SPI)", bac / (cpi * spi)),
            ("CPI/SPI - remaining-work sensitivity", "AC + (BAC - EV) / (CPI * SPI)", ac + (bac - ev) / (cpi * spi)),
        ]
        for label, formula, value in scenarios:
            forecasts.append(dict(Period=period, Assumption=label, Formula=formula, EAC_USDm=round(value / 1e6, 3)))
        package_cards = []
        for w in wbs:
            b, planned, earned, actual = (w[k] or 0 for k in ("BAC", "PV", "EV", "AC"))
            package_cards.append(dict(name=w["Level1_WBS"], BAC=b, PV=planned, EV=earned, AC=actual,
                                 CPI=earned / actual if actual else None,
                                 SPI=earned / planned if planned else None,
                                 CV=earned-actual, SV=earned-planned))
        periods.append(dict(
            name=period, date=str(s["Data_Date"].date()), finish=str(s["Forecast_Finish"].date()),
            BAC=bac, PV=pv, EV=ev, AC=ac, CPI=cpi, SPI=spi, CV=ev-ac, SV=ev-pv,
            EAC=eac, ETC=eac-ac, VAC=bac-eac,
            packages=package_cards,
        ))
        workbook_combined = s["EAC_CPI_SPI"]
        combined = bac / (cpi * spi)
        comparisons.append(dict(period=period, metric="EAC_CPI_SPI", source="workbook formula recalculation", calculated=combined, reported=workbook_combined, delta=combined-workbook_combined, tolerance=1))
    for row in comparisons:
        row["result"]="PASS" if abs(row["delta"])<=row["tolerance"] else "REVIEW"
    save(dc,"KPI-reconciliation.csv",comparisons)
    save(dc,"Forecast-sensitivity.csv",forecasts)
    latest=[r for r in activities if r["Update_ID"]==summary[-1]["Update_ID"]]
    exposure=Counter(str(r["Level1_WBS"]) for r in latest if r["Total_Float_Days"] is not None and float(r["Total_Float_Days"])<=0)
    drivers=[dict(Package=k,Nonpositive_float_activities=v) for k,v in exposure.most_common(6)]
    exceptions=sum(r["result"]=="REVIEW" for r in comparisons)
    dashboard(dc,"Data center performance review","February 2026 reporting cycle. Review transformer procurement and energization interfaces before commissioning. Confirm the latest supplier dates and trace their effect on readiness for service in P6.",[
        ("Performance by data date",table(trends)+"<p>External modeled cost data. CPI and SPI use aggregated earned value divided by actual cost and planned value respectively. The July 19 forecast is four calendar days beyond the July 15 baseline in both periods.</p>"),
        ("Forecast over the USD 120M budget",bars([dict(Period=r["Period"],Overrun=round(r["EAC_USDm"]-120,3)) for r in trends],"Period","Overrun","USD million")),
        ("Cost forecast sensitivity",table(forecasts)+"<p>Budget is USD 120 million. The primary forecast carries current cost efficiency into remaining work. The workbook CPI/SPI formula applies both indices to the full BAC. The remaining-work sensitivity preserves incurred AC and applies both indices only to unearned budget. The two variants illustrate different assumptions. Neither assigns a probability. <a href='Forecast-sensitivity.csv'>Download the scenario formulas and outputs</a>.</p>"),
        ("Schedule exposure",table(drivers) if drivers else "<p>No nonpositive float rows.</p>"),
        ("Early warnings and action","<p>Both performance indices fell below 1 and declined in February. Cost control should reconcile accruals and remaining-work estimates by WBS before the next forecast. Planning should validate the driving path to RFS-040 and review lag assumptions at design release and integrated testing. Nonpositive float counts identify screening priorities, not causal risk contributions.</p>"),
        ("Management action register",table([
            dict(Priority="1",Owner="Cost control",Action="Confirm accrual completeness and remaining-work estimates",Evidence="February AC source gap and CPI decline",Gate="Before next forecast"),
            dict(Priority="2",Owner="Planning and commissioning",Action="Trace driving links to RFS-040 and verify utility and supplier dates",Evidence="Readiness four days behind baseline; 47 nonpositive-float activities across testing and utility energization",Gate="Before the readiness review"),
        ])),
        ("Workbook coverage","<p>Update 02 labels 712 activity AC sources available and 96 missing. Missing records contribute zero to the submitted numeric total. Update 01 has no populated AC source-status field. Confirm package completeness before interpreting the forecast as cost assurance.</p>"),
        ("Assurance and AI-assisted interpretation",f'<p>{exceptions} reconciliation checks require review. <a href="KPI-reconciliation.csv">Download calculations and tolerances</a>. Native P6 expense actuals were reported as zero. This reconciliation tests workbook consistency only.</p><p>Optional analyst prompt: Using only the two displayed periods, quantify the movement in CPI and primary EAC, cite each input, distinguish arithmetic from possible causes, and request evidence for every proposed cause. A controls reviewer signs off on the narrative. No model-generated numerical forecast is used.</p>')],
        dict(kind="dc", periods=periods, forecasts=forecasts))
    return trends,exceptions

def tower_analysis():
    out=tower/"Validation"
    out.mkdir(exist_ok=True)
    inputs=tower/"01_P6_Exports"
    summary,changes,edges=run(inputs,out)
    qa=[]
    tasks={}
    for path in sorted(inputs.glob("*.xer")):
        data=read_xer(path)
        checks,findings=audit(data)
        code=path.stem
        tasks[code]={r["task_code"]:r for r in data["TASK"]}
        (out/(code+"-QA.json")).write_text(json.dumps(dict(summary=checks,findings=findings),indent=2),encoding="utf-8")
        t=data["TASK"]
        qa.append(dict(Scenario=code,WBS=checks["wbs_elements"],Calendars=len({r["clndr_id"] for r in t}),Positive_lags=checks["positive_lag_links"],Leads=checks["negative_lag_links"],Constraints=sum(bool(r.get("cstr_type")) for r in t),Nonpositive_float=sum(float(r["total_float_hr_cnt"])<=0 for r in t if r["total_float_hr_cnt"]),Milestones=sum("Mile" in r["task_type"] for r in t)))
    save(out,"Quality-summary.csv",qa)
    movement=[]
    for baseline,scenario in [("BL01","UPD01"),("UPD01","REC-A"),("UPD01","REC-B")]:
        ref=tasks["RES-TWR-"+baseline]
        for code,r in tasks["RES-TWR-"+scenario].items():
            a=ref[code]["early_end_date"]
            b=r["early_end_date"]
            if a and b:
                days=(datetime.fromisoformat(b)-datetime.fromisoformat(a)).total_seconds()/86400
                movement.append(dict(comparison=baseline+" to "+scenario,activity=code,name=r["task_name"],shift_calendar_days=days,float_hours=r["total_float_hr_cnt"]))
    save(out,"Activity-movement.csv",movement)
    delays=sorted([r for r in movement if r["comparison"]=="BL01 to UPD01" and r["shift_calendar_days"]>0],key=lambda r:-r["shift_calendar_days"])[:5]
    productivity=[]
    for code, before in sorted(tasks["RES-TWR-UPD01"].items()):
        after = tasks["RES-TWR-REC-A"][code]
        old = float(before["remain_drtn_hr_cnt"] or 0)
        new = float(after["remain_drtn_hr_cnt"] or 0)
        if 0 < new < old:
            basis = "Remaining only" if before["target_drtn_hr_cnt"] == after["target_drtn_hr_cnt"] else "Target and remaining"
            productivity.append(dict(Activity=code, Duration_basis=basis, Hours_before=old, Hours_after=new, Required_output_increase_pct=round(100*(old/new-1),2)))
    save(out,"Productivity.csv",productivity)
    dashboard(tower,"Residential tower recovery decision","An 18-day finish variance requires a choice between compression and overlap. Investigate A first, subject to field validation of the five remaining-duration reductions. If shoring remains at 152 hours, A models May 19 under the same propagation assumptions. B models May 18. Validate shoring before treating A as faster. Assess B with the commissioning team.",[
        ("Residual delay against baseline",bars(summary,"Scenario","Delay_vs_Baseline_Calendar_Days","calendar days")),("Forecast comparison",table(summary)),("Activity-level delays",table(delays) if delays else "No positive shifts."),
        ("Schedule integrity",table(qa)+'<p>Inspect each scenario QA JSON for open ends, cycle and reference checks. Review the actual driving path and calendars in P6 before accepting causal attribution. <a href="Validation/Activity-movement.csv">Full activity comparisons</a></p>'),
        ("Recovery A attribution","<p>Recovery A shortens four target durations by 80 working hours in total. It also cuts remaining shoring work on EXC-020 from 152 to 128 hours. On the common six-day calendar the five remaining-duration edits reproduce all 265 early finishes, including 255 advances. The shoring assumption requires a field basis before authorization. <a href='Validation/Recovery-A-attribution.csv'>Activity-level counterfactual</a>.</p>"),
        ("Productivity required for Recovery A",table(productivity)+"<p>Equivalent scope and working time per shift assumed. Crew-equivalent multiplier equals original duration divided by revised duration at constant labor productivity. Verify site capacity, shifts, plant and inspection coverage.</p>"),
        ("Management decision matrix",table([dict(Criterion="Stored finish / recovery",A="May 16 / 15 days",B="May 18 / 13 days"),dict(Criterion="Schedule credibility",A="255 early finishes explained; verify shoring productivity",B="Four early finishes shift; verify handoffs"),dict(Criterion="Execution risk",A="Crew and plant capacity",B="Concurrent workfaces, testing and safety"),dict(Criterion="Financial gate",A="Obtain incremental compression quote",B="Price supervision and overlap risk")])),
        ("Time-cost decision","<p>Let D be the avoidable cost per calendar day and CA and CB the incremental costs. Against the update, net benefits are 15D minus CA and 13D minus CB. With the stored dates reproduced, A is financially preferable when CA minus CB is below 2D. At an illustrative D of USD 10,000/day the premium ceiling is USD 20,000. This sensitivity is not a project estimate. A verified budget, earned progress weights, actual cost, crew rates and acceleration quotations are unavailable for tower EVM or a priced implementation decision.</p>")],
        dict(kind="tower", scenarios=summary, productivity=productivity))
    return len(movement)

if __name__=="__main__":
    print("Tower activity comparisons:",tower_analysis())
    print("Data center trends and exceptions:",dc_analysis())

