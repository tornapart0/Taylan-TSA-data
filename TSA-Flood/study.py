"""Offline comparison of fixed-feature graph and local forecasting models."""
from pathlib import Path
import csv
import json
import numpy as np

ROOT = Path(__file__).resolve().parent
MODELS = ('Persistence', 'Local network', 'Upstream GNN')
LEAD = 3

def write_csv(name, header, rows):
    folder = 'Data' if name == 'ai_river.csv' else 'Results'
    with (ROOT / folder / name).open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)

def synthetic():
    rng = np.random.default_rng(20261201)
    hours = 8760
    rainfall = np.zeros((hours, 3))
    for start in range(0, hours - 36, 24):
        if rng.random() < .44:
            width = int(rng.integers(3, 17))
            regional = rng.gamma(2, 3)
            for site in range(3):
                offset = start + int(rng.integers(0, 10))
                rainfall[offset:offset+width, site] += regional * rng.uniform(.05, 1.6) * np.sin(np.pi * (np.arange(width)+.5)/width)
    flow = np.full((hours, 3), 30.)
    for t in range(1, hours):
        flow[t] = 30 + .86*(flow[t-1]-30) + 2.5*rainfall[t] + rng.normal(0, 1, 3)
        flow[t, 1:] += .085*(flow[max(0,t-4), :-1]-30)
    write_csv('ai_river.csv', ['hour','station','rain_mm','flow_m3s'],
              ((t,s+1, rainfall[t,s], flow[t,s]) for t in range(hours) for s in range(3)))
    return rainfall, flow, list(range(hours))

def observed():
    with (ROOT/'Data'/'observed.csv').open() as f:
        rows = list(csv.DictReader(f))
    stations = sorted({r['node_id'] for r in rows})
    times = sorted({r['timestamp'] for r in rows})
    lookup = {(r['timestamp'],r['node_id']):r for r in rows}
    return (*[np.array([[float(lookup[t,s][key]) for s in stations] for t in times])
              for key in ['rain_mm','flow_m3s']], times)

def network(history, upstream, response, train, graph):
    # The directed edge passes the upstream station history to the outlet.
    # A matched control zeros this message with all other settings identical.
    features = np.column_stack((history, upstream if graph else np.zeros_like(upstream)))
    z = (features-features[train].mean(0))/features[train].std(0).clip(.00001)
    rng = np.random.default_rng(104)
    hidden = np.tanh(z @ rng.normal(0,.2,(z.shape[1],64)) + rng.normal(0,.3,64))
    design = np.column_stack((np.ones(len(z)), z, hidden))
    fit = design[train]
    coef = np.linalg.solve(fit.T@fit + np.eye(fit.shape[1]), fit.T@response[train])
    return design@coef

def episodes(mask):
    bounds = np.flatnonzero(np.diff(np.r_[False,mask,False]))
    return list(zip(bounds[::2],bounds[1::2]))

def run(label, rain, flow, times):
    issue = np.arange(11,len(flow)-LEAD)
    target = issue+LEAD
    train = target < int(.8*len(flow))
    test = ~train
    # Fit outlet change relative to persistence.
    base = flow[issue,-1]
    truth = flow[target,-1]
    def history(station):
        idx = issue[:,None] - np.arange(12)
        return np.column_stack((flow[idx,station],rain[idx,station]))
    local, neighbor = history(-1), history(-2)
    forecasts = [base]+[base+network(local,neighbor,truth-base,train,g) for g in (False,True)]
    level = float(np.quantile(flow[:int(.8*len(flow)),-1],.95))
    actual = truth[test]
    flags = actual >= level
    events = episodes(flags)
    table = []
    event_rows = []
    for name, pred in zip(MODELS,forecasts):
        y = pred[test]
        alarms = episodes(y >= level)
        leads = []
        for a,b in events:
            hits = np.flatnonzero(y[a:b]>=level)
            lead = LEAD-int(hits[0]) if len(hits) else None
            if lead is not None and lead>0:
                leads.append(lead)
            event_rows.append((name,times[target[test][a]],b-a,lead))
        false = sum(not flags[a:b].any() for a,b in alarms)
        table.append(dict(model=name,mae=float(np.abs(actual-y).mean()),episodes=len(events),
                          warned_early=len(leads), false_alarm_episodes=false,
                          median_early_hours=float(np.median(leads)) if leads else None))
    write_csv(label+'_predictions.csv',['issue','target','observed',*MODELS,'threshold'],
              zip([times[i] for i in issue[test]],[times[i] for i in target[test]],actual,
                  *[p[test] for p in forecasts],np.repeat(level,len(actual))))
    write_csv(label+'_events.csv',['model','onset','duration_hours','lead_hours_at_first_matching_forecast'],event_rows)
    return dict(test_hours=len(actual),threshold=level,results=table)

if __name__ == '__main__':
    results = {label:run(label,*data()) for label,data in [('simulated',synthetic),('observed',observed)]}
    (ROOT/'Results'/'results.json').write_text(json.dumps(results,indent=2))
    print(json.dumps(results,indent=2))
