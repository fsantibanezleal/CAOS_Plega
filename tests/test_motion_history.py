"""Checkpoint history regressions; no simulator or source prose is required."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('motion_history', Path(__file__).resolve().parents[1] / 'data-pipeline/motion_history.py')
history = importlib.util.module_from_spec(spec)
spec.loader.exec_module(history)


def tool(name, parameters, success=True):
    return {'event': 'tool_call', 'tool': name, 'input': parameters,
            'output': {'success': success, 'private_prose': 'must not be emitted'}}


def finish(*frames):
    return {'event': 'finish', 'checkpoints': list(frames), 'stop_reason': 'all_frames_solved'}


class MotionHistoryTests(unittest.TestCase):
    def test_selects_open_attempt_without_a_critic_or_save(self):
        events = [tool('save_checkpoint', {'frame_n': 1}),
                  tool('fold', {'edge': [1, 3], 'direction': 1, 'notes': 'private'}),
                  {'event': 'comparator_selection', 'chosen_node': 'n1', 'frame_index': 2},
                  finish(1, 2)]
        self.assertEqual(history.resolve_actions(events), [
            {'function': 'fold', 'params': {'edge': [1, 3], 'direction': 1}}])

    def test_abandoned_branch_never_leaks_into_selected_construction(self):
        events = [tool('save_checkpoint', {'frame_n': 1}),
                  tool('rotate', {'angle': 45}), tool('ask_critic', {'frame_n': 2}),
                  tool('restore_checkpoint', {'frame_n': 1}),
                  tool('rotate', {'angle': 90}),
                  {'event': 'comparator_selection', 'chosen_node': 'n1', 'frame_index': 2},
                  tool('flip', {'axis': 'x'}), tool('save_checkpoint', {'frame_n': 3}),
                  finish(1, 2, 3)]
        self.assertEqual(history.resolve_actions(events), [
            {'function': 'rotate', 'params': {'angle': 45}},
            {'function': 'flip', 'params': {'axis': 'x'}}])

    def test_failed_restore_closes_attempt_but_does_not_change_geometry_path(self):
        events = [tool('save_checkpoint', {'frame_n': 1}),
                  tool('rotate', {'angle': 45}),
                  tool('restore_checkpoint', {'frame_n': 99}, success=False),
                  tool('flip', {'axis': 'x'}),
                  {'event': 'comparator_selection', 'chosen_node': 'n2', 'frame_index': 2},
                  finish(1, 2)]
        self.assertEqual([a['function'] for a in history.resolve_actions(events)], ['rotate', 'flip'])

    def test_missing_selected_attempt_and_incomplete_history_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Unavailable selected'):
            history.resolve_actions([{'event': 'comparator_selection', 'chosen_node': 'n9', 'frame_index': 2}])
        with self.assertRaisesRegex(ValueError, 'complete construction'):
            history.resolve_actions([tool('fold', {'edge': [1, 2], 'direction': 1})])

    def test_unknown_final_checkpoint_is_not_silently_replaced(self):
        with self.assertRaisesRegex(ValueError, 'unavailable checkpoint'):
            history.resolve_actions([tool('save_checkpoint', {'frame_n': 1}), finish(1, 2)])


if __name__ == '__main__':
    unittest.main()
