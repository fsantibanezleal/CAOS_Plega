"""Import one hash-bound public action history using the optional simulator.

Raw logs are local explicit inputs, never published. Output contains only the
same sanitized geometric fields admitted by the offline lesson compiler.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'data-pipeline'))
from motion_history import resolve_history

REVISION = 'f6d4fc6aaf4dfa2c82a8b5f7274c198498f4f122'


def import_source(log, name, simulator):
    candidates = json.loads((ROOT / 'data/guide/motion-candidates.json').read_bytes())
    record = next((item for item in candidates['records'] if item['name'] == name), None)
    if record is None:
        raise ValueError('Model is not a reviewed source candidate')
    raw = log.read_bytes()
    if hashlib.sha256(raw).hexdigest() != record['sourceSha256']:
        raise ValueError('Source log differs from its reviewed hash')
    history = resolve_history([json.loads(line) for line in raw.splitlines()])
    if history['final_geometry'] is None:
        raise ValueError('Final checkpoint lacks recorded geometry')
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=simulator, text=True).strip()
    if revision != REVISION:
        raise ValueError('Simulator revision differs from the authoring pin')
    import numpy
    if numpy.__version__ != '2.2.6':
        raise ValueError('Authoring requires NumPy2.2.6')
    sys.path.insert(0, str(simulator / 'src'))
    from origami.origami import Origami
    sim = Origami()
    trajectory = []
    for operation in history['actions']:
        before = json.loads(json.dumps(sim.export()))
        kind, parameters = operation['function'], operation['params']
        moving = []
        if kind == 'fold':
            moving = list(sim.fold(tuple(parameters['edge']), int(parameters['direction'])))
        elif kind == 'unfold':
            edge = parameters.get('edge') or next(a['params']['edge'] for a in reversed(trajectory) if a['function'] == 'fold')
            moving = list(sim.unfold(tuple(edge)))
        elif kind == 'rotate':
            sim.rotate(float(parameters['angle']))
        elif kind == 'flip':
            sim.flip(parameters['axis'])
        elif kind == 'add_vertex':
            sim.add_vertex(tuple(parameters['edge']), float(parameters['position']))
        else:
            raise ValueError('Unsupported geometric operation')
        after = json.loads(json.dumps(sim.export()))
        trajectory.append({**operation, 'before': before, 'after': after,
                           'moving': moving, 'uv': sim.to_crease_pattern().vertices})
        sim = Origami(after)
    expected = history['final_geometry']
    actual = json.loads(json.dumps(sim.export()))
    if actual['vertices'].keys() != expected['vertices'].keys():
        raise ValueError('Final checkpoint vertex identity mismatch')
    error = max(abs(point[i] - expected['vertices'][key][i])
                for key, point in actual['vertices'].items() for i in (0, 1))
    if error > 1e-5 or actual['faces'] != expected['faces']:
        raise ValueError('Final geometric checkpoint mismatch')
    return {'name': name, 'sourceUrl': record['source'],
            'sourceSha256': record['sourceSha256'], 'license': 'CC-BY-SA-4.0',
            'actions': trajectory, 'endpointError': error}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--log', type=Path, required=True)
    parser.add_argument('--name', required=True)
    parser.add_argument('--simulator', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = import_source(args.log, args.name, args.simulator.resolve())
    # Exclusive output preserves an existing normalized trajectory.
    with args.output.open('xb') as stream:
        stream.write((json.dumps(result, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n').encode('utf-8'))
    print(f"Imported {result['name']}: {len(result['actions'])} geometric actions")


if __name__ == '__main__':
    main()
