"""Independent baseline handover path check for the single-calendar, FS-only tower baseline."""
from graphlib import TopologicalSorter
from datetime import datetime,timedelta
from rebuild import tower, read_xer, save
data=read_xer(next((tower/"01_P6_Exports").glob("*BL01.xer")))
tasks={t["task_id"]:t for t in data["TASK"]}
pred={k:[] for k in tasks}
for edge in data["TASKPRED"]:
    assert edge["pred_type"]=="PR_FS" and float(edge["lag_hr_cnt"] or 0)==0
    pred[edge["task_id"]].append(edge["pred_task_id"])
assert len({r["clndr_id"] for r in tasks.values()})==1
calendar=next(c for c in data["CALENDAR"] if c["clndr_id"]==next(iter(tasks.values()))["clndr_id"])
assert calendar["clndr_data"].count("f|16:00|s|08:00")==6 and "Exceptions()()" in calendar["clndr_data"]
finish={}
parent={}
for k in TopologicalSorter(pred).static_order():
    parent[k]=max(pred[k],key=finish.get,default=None)
    finish[k]=finish.get(parent[k],0)+float(tasks[k]["target_drtn_hr_cnt"] or 0)
k=next(k for k,t in tasks.items() if t["task_code"]=="M-HANDOVER")
total=finish[k]
path=[]
while k is not None:
    t=tasks[k]
    path.append(dict(Activity=t["task_code"],Description=t["task_name"],Cumulative_work_hours=finish[k],Exported_float_hours=t["total_float_hr_cnt"]))
    k=parent[k]
save(tower/"Validation","Baseline-longest-path.csv",list(reversed(path)))
start=datetime.fromisoformat(data["PROJECT"][0]["plan_start_date"])
cursor=start
hours=total
while hours>0:
    if cursor.weekday()==6 or cursor.hour>=16:
        cursor=(cursor+timedelta(days=1)).replace(hour=8,minute=0)
        continue
    cursor=max(cursor,cursor.replace(hour=8,minute=0))
    segment=min(hours,(cursor.replace(hour=16,minute=0)-cursor).total_seconds()/3600)
    cursor+=timedelta(hours=segment)
    hours-=segment
print("Single representative longest baseline path:",len(path),"activities;",total,"hours from",start,"to",cursor,"vs stored",data["PROJECT"][0]["scd_end_date"])
