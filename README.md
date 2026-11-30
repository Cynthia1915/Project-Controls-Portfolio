# Cynthia Salloum | Planning, Project Controls and Digital PMO

I am a civil engineer and project coordinator with a master's in Engineering Management. In these two independent, simulated case studies, I use Primavera P6, Python and earned value analysis to answer two management questions: which recovery plan is worth funding, and when should a stable milestone forecast trigger a cost review?

[Open the recruiter portfolio and executive dashboards](https://cynthia1915.github.io/Project-Controls-Portfolio/)

## Residential Tower | Choosing a recovery plan

A 265-activity tower schedule forecasts handover 18 days late. A calendar-based check reproduces the baseline finish. Five remaining-duration edits explain all 255 earlier activity finishes in Recovery A. The decision turns on one shoring estimate: A finishes May 16 if the estimate holds, or May 19 if it does not. The resequencing alternative finishes May 18. Validate shoring productivity and price the alternatives before committing crews.

[![Tower management dashboard showing residual delay by recovery scenario](Residential-Tower-Project-Controls/dashboard-preview.png)](Residential-Tower-Project-Controls/README.md)

[Read the case study](Residential-Tower-Project-Controls/README.md) | [Review the decision brief](Residential-Tower-Project-Controls/05_Reports/Executive_Decision_Brief.md) | [Inspect the activity-level evidence](Residential-Tower-Project-Controls/Validation/Recovery-A-attribution.csv)

## Hyperscale Data Center | Forecasting final cost

Two reporting periods forecast the same readiness date, four days beyond baseline. Yet the CPI-based final cost rises from USD 122.26M to USD 123.21M against a synthetic USD 120M budget. Activity and WBS totals reconcile. The next management review should challenge package accruals, remaining work and commissioning interfaces, including 96 February activities with missing actual-cost source indicators.

[![Data center dashboard comparing cost forecasts across two reporting periods](Hyperscale-Data-Center/dashboard-preview.png)](Hyperscale-Data-Center/README.md)

[Read the case study](Hyperscale-Data-Center/README.md) | [Inspect the KPI reconciliation](Hyperscale-Data-Center/KPI-reconciliation.csv) | [Compare forecast assumptions](Hyperscale-Data-Center/Forecast-sensitivity.csv)

## View the dashboards

Use GitHub's **Code > Download ZIP**, extract the archive and open [index.html](index.html) in a browser. Both dashboards run offline after extracting the complete archive, including the shared assets folder. Use the tower recovery selector and illustrative time-cost inputs to compare decisions. The data-center period and work-package selectors read the reporting workbook values embedded by rebuild.py. The root XER files are retained for existing links. The reproducible tower analysis reads the copies under the tower case study. Public copies use a generic export account label.

## Reproduce the analysis

Open the dashboards locally in a browser. With Python 3.10+ and openpyxl installed, run the commands below from this directory. Results are written beside the case studies. The tower program reads four XER files and the PMO program reads the Excel activity, WBS and summary history. The baseline path calculation checks the single-calendar, finish-to-start baseline and selects one representative path when ties exist.

```sh
python -B rebuild.py
python -B baseline_path.py
python -B recovery_attribution.py
python -B -m unittest discover -s Residential-Tower-Project-Controls/tests
python -B -m unittest discover -s Hyperscale-Data-Center/notebooks/tests
```



The workbook reconciliation tests project totals to USD 1 and indices to 0.00001. These checks establish internal agreement with simulated records. Reliable probabilistic completion dates require native data-center network and calendar exports and calibrated duration uncertainty.
