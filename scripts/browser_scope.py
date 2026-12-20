"""Reuse legacy-browser evidence only when its complete input set is unchanged.

The baseline's full guide/atlas/studio/workshop gate passed in run37105766153.
New guide lessons still run every-step browser checks against the staged artifact.
Any protected source/dependency change falls back to the complete browser suite.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE = '1d0551e3d31bf92a97aa5ee978c4b387cdd30c78'
GUIDE_PREFIXES = ('frontend/public/lessons/', 'data/guide/motion-sources/',
                  'scripts/tests/', 'frontend/src/test/')
GUIDE_FILES = {'data/guide/motion-candidates.json', 'data/guide/foldspec/crane-es.json',
               'data-pipeline/build_motion_lessons.py', 'data-pipeline/motion_history.py',
               'data-pipeline/motion_geometry.py',
               'scripts/import_motion_history.py', 'scripts/replay_motion_sources.py',
               'scripts/browser_scope.py', 'scripts/project.py', 'frontend/verify-guide.mjs',
               'frontend/src/vendor/fold-viewer/components.tsx',
               'frontend/src/vendor/fold-viewer/styles.css',
               'frontend/src/vendor/fold-viewer/PROVENANCE.md',
               'frontend/src/guide/lesson-manifest.json', 'frontend/public/licenses/motion-sources.txt'}


def protected(path):
    return (path.startswith(('frontend/', 'data/', 'data-pipeline/', 'scripts/', 'requirements'))
            and not path.startswith(GUIDE_PREFIXES) and path not in GUIDE_FILES)


def fingerprint(revision):
    paths = subprocess.check_output(['git', 'ls-tree', '-rz', '--full-tree', revision], cwd=ROOT)
    result = {}
    for record in paths.split(b'\0'):
        if not record:
            continue
        metadata, raw_path = record.split(b'\t', 1)
        path = raw_path.decode('utf-8')
        if not protected(path):
            continue
        oid = metadata.split()[-1].decode()
        if path in {'frontend/package.json', 'frontend/package-lock.json'}:
            value = json.loads(subprocess.check_output(['git', 'show', f'{revision}:{path}'], cwd=ROOT))
            value.pop('version', None)
            if 'packages' in value:
                value['packages'][''].pop('version', None)
            result[path] = json.dumps(value, sort_keys=True, separators=(',', ':'))
        else:
            result[path] = oid
    return result


def choose_scope(previous, current):
    return 'guide' if previous and previous == current else 'full'


def main():
    try:
        previous, current = fingerprint(BASELINE), fingerprint('HEAD')
        scope = choose_scope(previous, current)
        print(f'scope={scope}')
        print(f'Protected legacy inputs: {len(current)}; baseline: {BASELINE}', file=sys.stderr)
    except (subprocess.CalledProcessError, ValueError, KeyError):
        print('scope=full')
        print('Baseline unavailable or unrecognized; full browser suite required.', file=sys.stderr)


if __name__ == '__main__':
    main()
