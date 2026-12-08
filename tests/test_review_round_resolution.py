from __future__ import annotations

import sys
import unittest
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / 'paperspine5/core/03_联合开发/src'
sys.path.insert(0, str(CORE))

from paperspine_figure_integration.p1_application import DomainError, _apply_event, _finding_to_resolve


class ReviewRoundResolutionTests(unittest.TestCase):
    def setUp(self):
        self.task = {'findings': [
            {'review_id': 'round-1', 'finding_id': 'F01', 'status': 'open'},
            {'review_id': 'round-2', 'finding_id': 'F01', 'status': 'open'},
        ]}
        self.payload = {'finding_id': 'F01', 'resolution_artifact_ids': ['draft'],
                        'explanation': 'Revised text'}

    def replay(self, task, task_version, **fields):
        return _apply_event(task, {
            'event_type': 'finding.resolved', 'command_id': f'resolve-{task_version}',
            'task_version': task_version, 'payload': {**self.payload, **fields},
        })

    def test_explicit_review_resolves_only_that_round(self):
        with self.assertRaises(DomainError) as error:
            _finding_to_resolve(self.task, self.payload)
        self.assertEqual(error.exception.value['details']['review_ids'], ['round-1', 'round-2'])

        payload = {**self.payload, 'review_id': 'round-2'}
        self.assertEqual(_finding_to_resolve(self.task, payload)['review_id'], 'round-2')
        resolved = self.replay(self.task, 3, review_id='round-2')
        self.assertEqual([item['status'] for item in resolved['findings']], ['open', 'resolved'])
        self.assertEqual(_finding_to_resolve(resolved, self.payload)['review_id'], 'round-1')

    def test_legacy_events_resolve_open_findings_in_submission_order(self):
        first = self.replay(self.task, 3)
        self.assertEqual([item['status'] for item in first['findings']], ['resolved', 'open'])
        second = self.replay(first, 4)
        self.assertEqual([item['status'] for item in second['findings']], ['resolved', 'resolved'])
