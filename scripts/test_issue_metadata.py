"""Offline regression tests for the issue metadata cutover."""

from contextlib import redirect_stdout
from copy import deepcopy
from io import BytesIO, StringIO
import json
import os
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, unquote, urlsplit
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).parent


class MetadataTests(unittest.TestCase):
    def setUp(self):
        self.labels = [
            {'name': f'fixture:{n}', 'id': n} for n in range(100)
        ] + [{'name': 'project:kitt', 'id': 1000}]
        self.milestones = [{'title': 'Project: kitt', 'number': 11}]
        self.writes = []

    def github(self, request):
        url = urlsplit(request.full_url)
        path = unquote(url.path).removeprefix('/repos/example/tracker')
        method = request.get_method()
        if method == 'GET':
            source = {'/labels': self.labels, '/milestones': self.milestones}[path]
            params = parse_qs(url.query)
            self.assertEqual(params['per_page'], ['100'])
            start = (int(params['page'][0]) - 1) * 100
            return BytesIO(json.dumps(source[start:start + 100]).encode())

        payload = json.loads(request.data)
        self.writes.append((method, path, payload))
        if path.startswith('/labels/'):
            label = next(row for row in self.labels if row['name'] == path.removeprefix('/labels/'))
            label['name'] = payload['new_name']
        elif path == '/labels':
            self.labels.append({'name': payload['name'], 'id': 2000 + len(self.labels)})
        elif path.startswith('/milestones/'):
            number = int(path.removeprefix('/milestones/'))
            milestone = next(row for row in self.milestones if row['number'] == number)
            milestone['title'] = payload['title']
        elif path == '/milestones':
            self.milestones.append({'title': payload['title'], 'number': 100 + len(self.milestones)})
        else:
            self.assertEqual(path, '/issues/7')
            self.assertEqual(method, 'PATCH')
        return BytesIO(b'{}')

    def run_script(self, script, **environment):
        env = {'GITHUB_REPOSITORY': 'example/tracker', 'GITHUB_TOKEN': 'example', **environment}
        with patch.dict(os.environ, env, clear=True), patch('urllib.request.urlopen', self.github), redirect_stdout(StringIO()):
            runpy.run_path(str(SCRIPTS / script), run_name='__main__')

    def triage(self, slug):
        issue = {'issue': {'number': 7, 'title': '[TASK] Fixture',
                           'body': f'### Project ID\n\n{slug}\n', 'labels': []}}
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'event.json'
            path.write_text(json.dumps(issue))
            self.run_script('triage_issue.py', GITHUB_EVENT_PATH=str(path))
        return self.writes[-1][2]

    def test_cutover_keeps_metadata_identity_and_supports_reruns(self):
        self.run_script('sync_metadata.py')
        self.assertIn({'name': 'project:kitt', 'id': 1000}, self.labels)
        self.assertIn({'title': 'Project: kitt', 'number': 11}, self.milestones)
        pending = self.triage('clank')
        self.assertIn('project:kitt', pending['labels'])
        self.assertEqual(pending['milestone'], 11)

        self.writes.clear()
        self.run_script('sync_metadata.py', APPLY_PROJECT_SLUG_MIGRATIONS='true')
        self.assertIn({'name': 'project:clank', 'id': 1000}, self.labels)
        self.assertIn({'title': 'Project: clank', 'number': 11}, self.milestones)
        self.assertTrue(all(method == 'PATCH' for method, _, _ in self.writes))
        for value in ('kitt', 'clank'):
            migrated = self.triage(value)
            self.assertIn('project:clank', migrated['labels'])
            self.assertEqual(migrated['milestone'], 11)

        expected = deepcopy((self.labels, self.milestones))
        self.run_script('sync_metadata.py')
        self.run_script('sync_metadata.py', APPLY_PROJECT_SLUG_MIGRATIONS='true')
        self.assertEqual((self.labels, self.milestones), expected)

    def test_conflicting_milestones_prevent_all_writes(self):
        self.milestones.append({'title': 'Project: clank', 'number': 12})
        with self.assertRaisesRegex(ValueError, 'Both .* exist'):
            self.run_script('sync_metadata.py', APPLY_PROJECT_SLUG_MIGRATIONS='true')
        self.assertEqual(self.writes, [])

    def test_fresh_repository_gets_only_the_current_names(self):
        self.labels.clear()
        self.milestones.clear()
        self.run_script('sync_metadata.py')
        self.assertIn('project:clank', {label['name'] for label in self.labels})
        self.assertNotIn('project:kitt', {label['name'] for label in self.labels})
        self.assertIn('Project: clank', {ms['title'] for ms in self.milestones})
        self.assertNotIn('Project: kitt', {ms['title'] for ms in self.milestones})


if __name__ == '__main__':
    unittest.main()
