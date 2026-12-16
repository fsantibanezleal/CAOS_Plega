"""Evidence reuse must fall back to full tests for cross-workspace changes."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('scope', Path(__file__).resolve().parents[1] / 'browser_scope.py')
scope = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scope)


class BrowserScopeTests(unittest.TestCase):
    def test_changed_legacy_input_and_missing_baseline_require_full_checks(self):
        self.assertEqual(scope.choose_scope({'a': 'old'}, {'a': 'new'}), 'full')
        self.assertEqual(scope.choose_scope({}, {'a': 'new'}), 'full')
        self.assertEqual(scope.choose_scope({'a': 'same'}, {'a': 'same'}), 'guide')

    def test_shared_renderer_dependencies_and_legacy_assets_are_protected(self):
        for path in ['frontend/src/App.tsx', 'frontend/src/style.css',
                     'frontend/src/KineticStudio.tsx', 'frontend/src/origami/OrigamiAtlas.tsx',
                     'frontend/package-lock.json', 'frontend/index.html',
                     'frontend/public/fonts/license.txt', 'data/artifacts/integrity.json',
                     'scripts/release.py', 'frontend/verify-workshop.mjs']:
            self.assertTrue(scope.protected(path), path)
        for path in ['frontend/public/lessons/walrus/walrus.fold.json',
                     'data/guide/motion-sources/walrus.json', 'frontend/src/guide/lesson-manifest.json',
                     'frontend/src/vendor/fold-viewer/components.tsx',
                     'frontend/src/vendor/fold-viewer/styles.css']:
            self.assertFalse(scope.protected(path), path)


if __name__ == '__main__':
    unittest.main()
