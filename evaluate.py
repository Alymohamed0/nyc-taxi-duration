"""Rebuild the published benchmark from the labelled competition file."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits


def features(df):
    lat, lon, end_lat, end_lon = (np.radians(df[c]) for c in
        ('pickup_latitude', 'pickup_longitude', 'dropoff_latitude', 'dropoff_longitude'))
    dy, dx = end_lat - lat, end_lon - lon
    a = np.sin(dy/2)**2 + np.cos(lat)*np.cos(end_lat)*np.sin(dx/2)**2
    km = 12742 * np.arcsin(np.sqrt(a.clip(0, 1)))
    bearing = np.arctan2(np.sin(dx)*np.cos(end_lat),
                         np.cos(lat)*np.sin(end_lat)-np.sin(lat)*np.cos(end_lat)*np.cos(dx))
    t = df.pickup_datetime.dt
    return pd.DataFrame(dict(km=km, bearing=bearing, lat=lat, lon=lon,
                             end_lat=end_lat, end_lon=end_lon,
                             hour=t.hour, weekday=t.dayofweek,
                             grid_km=6371*(abs(dy)+abs(dx)*np.cos((lat+end_lat)/2))))


def baseline(x, y, test):
    # Half-kilometre bins, capped at 30 km. Fall back for unseen cells.
    def keys(f):
        return pd.DataFrame(dict(band=np.floor(f.km*2).clip(upper=60),
                                 hour=f.hour, weekend=f.weekday >= 5))
    table = keys(x).assign(seconds=y).groupby(['band','hour','weekend']).seconds.median()
    return table.reindex(pd.MultiIndex.from_frame(keys(test))).fillna(y.median()).to_numpy()


def score(group):
    return dict(n=len(group), baseline=round(float(group.reference.mean()), 3),
                mae=round(float(group.error.mean()), 3),
                p90=round(float(group.error.quantile(.9)), 3),
                within5=round(float((group.error <= 5).mean()*100), 2))


def export_browser_model(model):
    # Numeric splits only. The dependency versions pin sklearn's node layout.
    trees = []
    for (tree,) in model._predictors:
        rows = []
        for node in tree.nodes:
            if node['is_leaf']:
                rows.append([float(node['value'])])
            else:
                rows.append([int(node['feature_idx']), float(node['num_threshold']),
                             int(node['left']), int(node['right'])])
        trees.append(rows)
    routes = [(40.7527,-73.9772,40.7580,-73.9855),
              (40.7506,-73.9935,40.6413,-73.7781),
              (40.7061,-74.0087,40.7794,-73.9631)]
    checks = []
    for i,(a,b,c,d) in enumerate(routes):
        trip = pd.DataFrame(dict(pickup_latitude=[a],pickup_longitude=[b],
                                 dropoff_latitude=[c],dropoff_longitude=[d],
                                 pickup_datetime=pd.to_datetime([f'2016-06-0{i+6} {8+i*5}:00'])))
        seconds = float(np.expm1(model.predict(features(trip))[0]))
        checks.append([[a,b,c,d,8+i*5,i],seconds])
    payload = dict(base=float(model._baseline_prediction.item()), trees=trees,
                   names=list(model.feature_names_in_), checks=checks)
    Path('model.js').write_text('const taxiModel = '+json.dumps(payload,separators=(',',':'))+';\n',
                                encoding='utf8')


def run(file):
    cols = ['id','pickup_datetime','pickup_latitude','pickup_longitude',
            'dropoff_latitude','dropoff_longitude','trip_duration']
    df = pd.read_csv(file, usecols=cols, parse_dates=['pickup_datetime'])
    if df.id.duplicated().any() or df.isna().any().any() or (df.trip_duration <= 0).any():
        raise ValueError('Expected unique, complete records with positive durations')
    # Restrict the geography using only inputs available at booking.
    keep = np.logical_and.reduce([df[c].between(40.5,40.95) if c.endswith('latitude')
                                  else df[c].between(-74.27,-73.68) for c in cols[2:6]])
    clean = df.loc[keep]
    train = clean.loc[clean.pickup_datetime.between('2016-01-01','2016-05-31',inclusive='left')]
    test = clean.loc[clean.pickup_datetime.between('2016-06-01','2016-07-01',inclusive='left')]
    print('Raw / in bounds / train / holdout:', len(df),len(clean),len(train),len(test),flush=True)
    # Verify the embargo keeps every training label available before evaluation.
    completed = train.pickup_datetime + pd.to_timedelta(train.trip_duration, unit='s')
    if completed.max() >= test.pickup_datetime.min():
        raise ValueError('Some training trips overlap the holdout')
    x, z = features(train), features(test)
    y = train.trip_duration
    ref = baseline(x, y, z)
    model = HistGradientBoostingRegressor(max_iter=160, learning_rate=.1, max_leaf_nodes=63,
                                          early_stopping=False, random_state=42)
    with threadpool_limits(limits=4):
        model.fit(x, np.log1p(y))
        predicted = np.expm1(model.predict(z))
    export_browser_model(model)
    actual = test.trip_duration.to_numpy()
    errors = pd.DataFrame(dict(error=abs(actual-predicted)/60, reference=abs(actual-ref)/60,
                               hour=z.hour, weekend=z.weekday>=5, km=z.km))
    results = dict(raw=len(df), inside=len(clean), train=len(x), all=score(errors))
    results['under_two_hours'] = score(errors[actual <= 7200])
    for key, sub in [('all_days',errors), ('weekdays',errors[~errors.weekend]),
                     ('weekends',errors[errors.weekend])]:
        results[key] = dict(total=score(sub), hourly=[score(g) for _,g in sub.groupby('hour')])
    results['distance'] = [score(g) for _,g in errors.groupby(
        pd.cut(errors.km,[0,2,5,10,np.inf],right=False),observed=True)]
    print(results['all'], results['distance'])
    Path('metrics.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('csv', type=Path)
    run(parser.parse_args().csv)
