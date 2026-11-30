from pathlib import Path
from datetime import datetime,date,timedelta
from graphlib import TopologicalSorter
from collections import Counter
import csv,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'Hyperscale-Data-Center/notebooks'))
from audit_xer import read_xer
folder=root/'Residential-Tower-Project-Controls'
files=folder/'01_P6_Exports'
def scenario(s):
    data=read_xer(next(files.glob('*'+s+'.xer')))
    tasks={r['task_code']:r for r in data['TASK']}
    ids={r['task_id']:k for k,r in tasks.items()}
    edges={(ids[r['pred_task_id']],ids[r['task_id']],r['pred_type'],float(r['lag_hr_cnt'] or 0)) for r in data['TASKPRED']}
    return data,tasks,edges
u,old,edges=scenario('UPD01')
a,new,links=scenario('REC-A')
assert edges==links and all(t=='PR_FS' and lag==0 for _,_,t,lag in edges)
assert u['CALENDAR'][0]['clndr_data']==a['CALENDAR'][0]['clndr_data']
assert {k:v for k,v in u['SCHEDOPTIONS'][0].items() if k!='proj_id'}=={k:v for k,v in a['SCHEDOPTIONS'][0].items() if k!='proj_id'}
origin=date(2027,1,1)
def hours(value):
    dt=datetime.fromisoformat(value)
    days=(dt.date()-origin).days
    weeks,extra=divmod(days,7)
    return 8*(6*weeks+sum((origin.weekday()+n)%7!=6 for n in range(extra)))+max(0,min(8,dt.hour-8))
pred={k:[] for k in old}
for p,s,_,_ in edges:pred[s].append(p)
order=list(TopologicalSorter(pred).static_order())
def model(which):
    gains={}
    for k in order:
        start=hours(old[k]['early_start_date'])
        shift=0
        if pred[k]:
            latest=max(hours(old[p]['early_end_date']) for p in pred[k])
            revised=max(hours(old[p]['early_end_date'])-gains[p] for p in pred[k])
            shift=latest-revised
        delta=float(old[k]['remain_drtn_hr_cnt'])-float(new[k]['remain_drtn_hr_cnt']) if k in which else 0
        gains[k]=shift+delta
    return gains
four={k for k in old if new[k]['target_drtn_hr_cnt']!=old[k]['target_drtn_hr_cnt']}
five={k for k in old if new[k]['remain_drtn_hr_cnt']!=old[k]['remain_drtn_hr_cnt']}
g4,g5=model(four),model(five)
print('extra',[(k,old[k]['task_name'],old[k]['remain_drtn_hr_cnt'],new[k]['remain_drtn_hr_cnt']) for k in five-four])
rows=[]
for k in old:
    actual=hours(old[k]['early_end_date'])-hours(new[k]['early_end_date'])
    rows.append(dict(activity=k,stored_gain_hours=actual,four_edit_gain=g4[k],five_edit_gain=g5[k],residual=actual-g5[k]))
assert all(r['residual']==0 for r in rows)
print('five residuals',Counter(r['residual'] for r in rows),'four matched',sum(r['stored_gain_hours']==r['four_edit_gain'] for r in rows),'handover',next(r for r in rows if r['activity']=='M-HANDOVER'))
with (folder/'Validation/Recovery-A-attribution.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
