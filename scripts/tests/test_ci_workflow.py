"""Release safety and cost boundaries independent of application implementation."""
from pathlib import Path
import unittest

WORKFLOW = Path(__file__).resolve().parents[2] / '.github/workflows/deploy-pages.yml'


class WorkflowTests(unittest.TestCase):
    def test_only_release_branch_builds_automatically(self):
        text = WORKFLOW.read_text(encoding='utf-8')
        self.assertIn('branches: [main]', text)
        self.assertNotIn('pull_request:', text)
        self.assertIn('workflow_dispatch:', text)
        for path in ['frontend/**', 'data/**', 'scripts/**', 'VERSION', 'docs/asset-licenses.json',
                     '.gitattributes', '.gitignore', '.npmrc', 'pyproject.toml', '.github/workflows/**']:
            self.assertIn("- '" + path + "'", text)

    def test_checks_cancel_but_publication_queues(self):
        text = WORKFLOW.read_text(encoding='utf-8')
        verify, publish = text.split('\n  deploy:\n')
        self.assertIn('cancel-in-progress: true', verify)
        self.assertIn('cancel-in-progress: false', publish)
        self.assertIn('needs: verify', publish)
        self.assertNotIn('npm', publish)
        self.assertNotIn('setup-node', publish)

    def test_release_guards_and_browser_dependencies_are_not_skipped(self):
        text = WORKFLOW.read_text(encoding='utf-8')
        for command in ['--require-clean --revision "$GITHUB_SHA"', 'scripts/project.py verify-ui',
                        'scripts/release.py verify', 'plega.fasl-work.com',
                        'playwright install --with-deps chromium']:
            self.assertIn(command, text)
        self.assertIn("hashFiles('frontend/package-lock.json')", text)
        self.assertNotIn('cache: pip', text)  # Standard-library-only Python has no cache to save.
        self.assertNotIn('ubuntu-latest', text.split('\n  deploy:\n')[0])

    def test_no_duplicate_python_suite_or_prebuild_verification(self):
        text = WORKFLOW.read_text(encoding='utf-8')
        self.assertNotIn('scripts/project.py test', text)
        self.assertNotIn('scripts/project.py verify-data', text)
        self.assertEqual(text.count('scripts/project.py build '), 1)
        self.assertIn('shell: bash', text)


if __name__ == '__main__':
    unittest.main()
