"""Serialization must preserve precision without modifying simulator mathematics."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest

spec = importlib.util.spec_from_file_location('motion_geometry', Path(__file__).resolve().parents[1] / 'data-pipeline/motion_geometry.py')
geometry = importlib.util.module_from_spec(spec)
spec.loader.exec_module(geometry)


class GeometryProfileTests(unittest.TestCase):
    def simulator(self, point):
        original = {'vertices': {'1': [0.123457, 0.5]}, 'faces': {'1': [1, 2, 3]}}
        return SimpleNamespace(export=lambda: original, vertices={1: SimpleNamespace(pos=point)}), original

    def test_recorded_export_stays_identical_and_detached(self):
        simulator, original = self.simulator([0.1234567890123, 0.5])
        state = geometry.export_state(simulator)
        self.assertEqual(state, original)
        state['vertices']['1'][0] = 99
        self.assertEqual(original['vertices']['1'][0], 0.123457)

    def test_full_precision_changes_only_coordinates(self):
        point = [0.1234567890123, 0.5]
        simulator, original = self.simulator(point)
        state = geometry.export_state(simulator, 'float64')
        self.assertEqual(state['vertices']['1'], point)
        self.assertEqual(state['faces'], original['faces'])
        self.assertEqual(original['vertices']['1'][0], 0.123457)

    def test_bad_profiles_and_coordinates_fail_closed(self):
        simulator, _ = self.simulator([float('nan'), 0.5])
        for profile in ['unknown', 'float64']:
            with self.assertRaises(ValueError):
                geometry.export_state(simulator, profile)


if __name__ == '__main__':
    unittest.main()
