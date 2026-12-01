"""Offline river-network discharge forecast research starter."""
import argparse
from bisect import bisect_right
import csv
from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path
import random
import shutil

FILES = ('nodes.csv', 'edges.csv', 'observations.csv')
HOUR = timedelta(hours=1)
SATELLITE = 'satellite.csv'


def satellite_features(path, ids, times):
    """Join each hour to the latest acquisition available at that hour."""
    by_station = [[] for _ in ids]
    for row in read_csv(path):
        acquired, available = utc(row['acquired_utc']), utc(row['available_utc'])
        if available < acquired:
            raise ValueError('An image cannot be available before acquisition.')
        values = [float(row[key]) for key in ('vv_db', 'vh_db', 'elevation_m')]
        if not all(math.isfinite(value) for value in values):
            raise ValueError('Satellite features must have finite values.')
        by_station[ids[row['node_id']]].append((available, acquired, values))
    if not any(by_station):
        raise ValueError('satellite.csv has no usable rows.')
    features = [[] for _ in times]
    for scenes in by_station:
        scenes.sort()
        dates = [scene[0] for scene in scenes]
        newest = None
        position = 0
        for i, stamp in enumerate(times):
            end = bisect_right(dates, stamp, lo=position)
            for _, acquired, values in scenes[position:end]:
                if newest is None or acquired > newest[0]:
                    newest = acquired, values
            position = end
            age = (stamp-newest[0])/HOUR if newest else math.inf
            features[i].append([*newest[1], age, 1.0] if newest and age <= 30*24
                               else [0.0, 0.0, 0.0, 0.0, 0.0])
    return features


def write_csv(path, fields, rows):
    with path.open('w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(fields)
        writer.writerows(rows)


def read_csv(path):
    with path.open(newline='', encoding='utf-8-sig') as file:
        return list(csv.DictReader(file))


def utc(value):
    stamp = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if stamp.tzinfo is None or stamp.utcoffset() != timedelta(0):
        raise ValueError('Observation timestamps must be in UTC with a Z or +00:00 suffix.')
    return stamp.astimezone(timezone.utc)


def number(value, minimum=0):
    value = float(value)
    if not math.isfinite(value) or value < minimum:
        raise ValueError('Values must be finite and nonnegative in the documented units.')
    return value


def read_dataset(folder):
    metadata = json.loads((folder / 'metadata.json').read_text())
    if metadata.get('kind') not in ('synthetic', 'observed') or not metadata.get('provenance'):
        raise ValueError('metadata.json must declare kind (synthetic or observed) and provenance.')
    nodes = read_csv(folder / FILES[0])
    names = [n['node_id'].strip() for n in nodes]
    if not names or not all(names) or len(set(names)) != len(names):
        raise ValueError('The node list must contain unique nonempty IDs.')
    ids = {name: i for i, name in enumerate(names)}
    thresholds = [number(n['threshold_m3s']) for n in nodes]
    edges = [(ids[e['upstream_id']], ids[e['downstream_id']]) for e in read_csv(folder / FILES[1])]
    if not edges or len(set(edges)) != len(edges) or any(a == b for a, b in edges):
        raise ValueError('Supply distinct directed upstream-to-downstream edges with no self-links.')
    timeseries = {}
    for row in read_csv(folder / FILES[2]):
        time = utc(row['timestamp'])
        index = ids[row['node_id']]
        observations = timeseries.setdefault(time, {})
        if index in observations:
            raise ValueError(f'Duplicate observation for {row["node_id"]} at {time}.')
        observations[index] = [number(row['rain_mm']), number(row['flow_m3s'])]
    times = sorted(timeseries)
    if not times:
        raise ValueError('No observations supplied.')
    if any(b - a != HOUR for a, b in zip(times, times[1:])):
        raise ValueError('Export hourly data with no gaps. This starter does not impute missing hours.')
    for time in times:
        if len(timeseries[time]) != len(nodes):
            raise ValueError(f'Missing station observation at {time}.')
    values = [[timeseries[time][i] for i in range(len(nodes))] for time in times]
    if (folder / SATELLITE).is_file():
        satellite = satellite_features(folder / SATELLITE, ids, times)
        values = [[observation + sat for observation, sat in zip(hour, features)]
                  for hour, features in zip(values, satellite)]
    return metadata, names, thresholds, edges, times, values


def synthesize(folder, hours, seed):
    if hours < 120:
        raise ValueError('Use at least 120 hours of synthetic data.')
    folder.mkdir(parents=True, exist_ok=False)
    names = ['headwater_a', 'headwater_b', 'upper', 'tributary', 'middle', 'outlet']
    links = [(0, 2), (1, 2), (2, 4), (3, 4), (4, 5)]
    write_csv(folder / FILES[0], ['node_id', 'threshold_m3s'],
              zip(names, [8, 8, 14, 8, 22, 27]))
    write_csv(folder / FILES[1], ['upstream_id', 'downstream_id'],
              ((names[a], names[b]) for a, b in links))
    upstream = [[a for a, b in links if b == i] for i in range(len(names))]
    rng = random.Random(seed)
    initial = datetime(2020, 1, 1, tzinfo=timezone.utc)

    def observations():
        flow = [2.0] * len(names)
        storm = 0
        for hour in range(hours):
            storm = 0.72 * storm + (rng.uniform(4, 22) if rng.random() < 0.075 else 0)
            rainfall = [max(0, storm * rng.uniform(0.55, 1.35) + rng.gauss(0, 0.35)) for _ in names]
            flow = [0.56 * flow[i] + 0.45 * rainfall[i] + 0.25 +
                    0.30 * sum(flow[j] for j in upstream[i]) for i in range(len(names))]
            timestamp = (initial + hour * HOUR).isoformat().replace('+00:00', 'Z')
            for name, rain, discharge in zip(names, rainfall, flow):
                yield timestamp, name, f'{rain:.5f}', f'{discharge:.5f}'

    write_csv(folder / FILES[2], ['timestamp', 'node_id', 'rain_mm', 'flow_m3s'], observations())
    (folder / 'metadata.json').write_text(json.dumps({
        'kind': 'synthetic', 'seed': seed, 'hours': hours, 'interval': 'hourly',
        'provenance': 'Simulated storms and simplified upstream routing. No field observations.',
        'thresholds': 'Artificial discharge thresholds for research demonstration only.',
    }, indent=2) + '\n')


def prepare(source, destination):
    metadata, names, _, edges, times, _ = read_dataset(source)
    destination.mkdir(parents=True, exist_ok=False)
    extras = tuple(name for name in (SATELLITE, 'satellite-provenance.json') if (source / name).is_file())
    for name in (*FILES, 'metadata.json', *extras):
        shutil.copy2(source / name, destination / name)
    print(f'Prepared {len(names)} nodes, {len(edges)} links and {len(times)} UTC hours ({metadata["kind"]}).')


def train(source, output, lookback, horizon, epochs, seed):
    import torch
    from torch import nn
    from torch.utils.data import DataLoader, TensorDataset

    metadata, names, thresholds, edges, times, data = read_dataset(source)
    if min(lookback, horizon, epochs) < 1:
        raise ValueError('Lookback, horizon and epochs must be positive.')
    torch.manual_seed(seed)
    torch.set_num_threads(2)
    raw = torch.tensor(data, dtype=torch.float32)
    train_end, validation_end = int(len(times) * 0.60), int(len(times) * 0.80)
    issue = torch.arange(lookback - 1, len(times) - horizon)
    target = issue + horizon
    train_rows = target < train_end
    valid_rows = (target >= train_end) & (target < validation_end)
    test_rows = target >= validation_end
    if not all(mask.any() for mask in (train_rows, valid_rows, test_rows)):
        raise ValueError('The history is too short for chronological train, validation and test splits.')
    mean = raw[:train_end].mean(dim=(0, 1))
    scale = raw[:train_end].std(dim=(0, 1), unbiased=False).clamp_min(1e-6)
    history = ((raw - mean) / scale)[issue[:, None] - torch.arange(lookback-1, -1, -1)]
    y = raw[target, :, 1]
    normalized_y = (y - mean[1]) / scale[1]
    upstream, downstream = torch.tensor(edges, dtype=torch.long).T
    degree = torch.bincount(downstream, minlength=len(names)).clamp_min(1).view(1, 1, -1, 1)

    class RiverGNN(nn.Module):
        def __init__(self):
            super().__init__()
            self.encode = nn.Linear(2 * raw.shape[-1], 24)
            self.temporal = nn.GRU(24, 32, batch_first=True)
            self.head = nn.Linear(32, 1)

        def forward(self, x):
            received = torch.zeros_like(x).index_add_(2, downstream, x.index_select(2, upstream))
            encoded = self.encode(torch.cat([x, received / degree], dim=-1)).relu()
            batch, steps, stations, channels = encoded.shape
            station_history = encoded.transpose(1, 2).reshape(batch * stations, steps, channels)
            _, hidden = self.temporal(station_history)
            return self.head(hidden[-1]).reshape(batch, stations)

    model = RiverGNN()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.003)
    batches = DataLoader(TensorDataset(history[train_rows], normalized_y[train_rows]), batch_size=64, shuffle=True)
    best_loss, best_epoch, best = float('inf'), 0, None
    for epoch in range(epochs):
        model.train()
        for inputs, targets in batches:
            optimizer.zero_grad()
            nn.functional.mse_loss(model(inputs), targets).backward()
            optimizer.step()
        model.eval()
        with torch.no_grad():
            loss = nn.functional.mse_loss(model(history[valid_rows]), normalized_y[valid_rows]).item()
        if loss < best_loss:
            best_loss, best_epoch = loss, epoch + 1
            best = {k: v.detach().clone() for k, v in model.state_dict().items()}
    if best is None:
        raise ValueError('Training produced no finite validation result.')
    model.load_state_dict(best)
    with torch.no_grad():
        predicted = (model(history[test_rows]) * scale[1] + mean[1]).clamp_min(0)
    observed = y[test_rows]
    persistence = raw[issue[test_rows], :, 1]
    threshold = torch.tensor(thresholds)

    def metrics(forecast):
        error = forecast - observed
        actual_event, forecast_event = observed >= threshold, forecast >= threshold
        tp = int((actual_event & forecast_event).sum())
        fp = int((~actual_event & forecast_event).sum())
        fn = int((actual_event & ~forecast_event).sum())
        return {'mae_m3s': error.abs().mean().item(), 'rmse_m3s': error.square().mean().sqrt().item(),
                'threshold_hits': tp, 'threshold_false_alarms': fp, 'threshold_misses': fn,
                'critical_success_index': tp / (tp + fp + fn) if tp + fp + fn else None}

    output.mkdir(parents=True, exist_ok=False)
    torch.save({'weights': best, 'node_ids': names, 'edges': edges, 'lookback': lookback, 'horizon': horizon,
                'mean': mean, 'scale': scale, 'thresholds': thresholds, 'dataset_kind': metadata['kind'],
                'satellite_features': raw.shape[-1] > 2},
               output / 'checkpoint.pt')
    report = {'dataset_kind': metadata['kind'], 'lookback_hours': lookback, 'horizon_hours': horizon,
              'best_epoch': best_epoch, 'satellite_features': raw.shape[-1] > 2,
              'train_targets': int(train_rows.sum()),
              'validation_targets': int(valid_rows.sum()), 'test_targets': int(test_rows.sum()),
              'test_start_utc': times[int(target[test_rows][0])].isoformat(),
              'gnn': metrics(predicted), 'persistence': metrics(persistence)}
    (output / 'metrics.json').write_text(json.dumps(report, indent=2) + '\n')
    write_csv(output / 'test_predictions.csv',
              ['issued_utc', 'target_utc', 'node_id', 'observed_m3s', 'gnn_m3s', 'persistence_m3s', 'threshold_m3s'],
              ((times[int(t)].isoformat(), times[int(t+horizon)].isoformat(), name,
                round(observed[i, j].item(), 5), round(predicted[i, j].item(), 5),
                round(persistence[i, j].item(), 5), thresholds[j])
               for i, t in enumerate(issue[test_rows]) for j, name in enumerate(names)))
    print(json.dumps(report, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    make = commands.add_parser('synthetic')
    make.add_argument('output', type=Path)
    make.add_argument('--hours', type=int, default=1100)
    make.add_argument('--seed', type=int, default=17)
    clean = commands.add_parser('prepare')
    clean.add_argument('source', type=Path)
    clean.add_argument('output', type=Path)
    fit = commands.add_parser('train')
    fit.add_argument('source', type=Path)
    fit.add_argument('output', type=Path)
    fit.add_argument('--lookback', type=int, default=12)
    fit.add_argument('--horizon', type=int, default=3)
    fit.add_argument('--epochs', type=int, default=24)
    fit.add_argument('--seed', type=int, default=17)
    args = parser.parse_args()
    try:
        if args.command == 'synthetic':
            synthesize(args.output, args.hours, args.seed)
        elif args.command == 'prepare':
            prepare(args.source, args.output)
        else:
            train(args.source, args.output, args.lookback, args.horizon, args.epochs, args.seed)
    except (ValueError, OSError, KeyError) as error:
        parser.exit(1, f'Error: {error}\n')


if __name__ == '__main__':
    main()
