"""Synthetic statistical checks; no physical SAGE results or GP calibration."""
from pathlib import Path
import hashlib
import json
import platform
import unittest

import numpy as np
from gp_summary_contract import (average_absolute_effect_draws,
                                 summarize_effect_draws, sampling_variance_bounds)

HERE = Path(__file__).resolve().parent


def summary(draws, names=('a', 'b'), **changes):
    kwargs = dict(evaluation_id='synthetic-fixture-v1',
                  response_definition='Synthetic linear response; arbitrary effect units',
                  effect_definitions={n: 'Declared synthetic nonnegative effect; fixed support' for n in names})
    kwargs.update(changes)
    return summarize_effect_draws(draws, names, **kwargs)


class SummaryChecks(unittest.TestCase):
    def test_expectation_of_absolute_not_absolute_of_expectation(self):
        signed = np.array([[[10, 2]], [[-10, 2]]])
        absolute = average_absolute_effect_draws(signed)
        result = summary(absolute)['parameters']
        self.assertEqual(result[0]['posterior_expected_absolute_effect'], 10)
        self.assertEqual(result[0]['point_rank'], 1)
        self.assertEqual(abs(signed.mean(axis=0)[0, 0]), 0)

    def test_quadrature_population_is_fixed_and_weighted(self):
        signed = np.array([[[1, 3], [-5, 1]], [[-1, -3], [5, -1]]])
        actual = average_absolute_effect_draws(signed, [.25, .75])
        np.testing.assert_allclose(actual, [[4, 1.5], [4, 1.5]])
        np.testing.assert_allclose(average_absolute_effect_draws(signed), [[3, 2], [3, 2]])

    def test_joint_posterior_alignment_changes_rank_distribution(self):
        aligned = np.array([[1, 2], [2, 3], [3, 4]])
        independent_reordering = aligned.copy()
        independent_reordering[:, 1] = aligned[::-1, 1]
        first, second = summary(aligned), summary(independent_reordering)
        self.assertEqual(first['parameters'][0]['rank_interval'], [2, 2])
        self.assertEqual(second['parameters'][0]['rank_interval'], [1, 2])
        self.assertEqual(first['parameters'][0]['posterior_expected_absolute_effect'],
                         second['parameters'][0]['posterior_expected_absolute_effect'])

    def test_point_rank_is_not_mean_posterior_rank_and_interval_is_not_padded(self):
        draws = np.ones((100, 2))
        draws[:, 1] = 2
        draws[0, 0] = 1000
        first = summary(draws)['parameters'][0]
        self.assertAlmostEqual(first['posterior_expected_absolute_effect'], 10.99)
        self.assertEqual(first['point_rank'], 1)
        self.assertEqual(first['rank_interval'], [2, 2])
        self.assertTrue(first['point_rank_outside_interval'])

    def test_exact_ties_are_midranks_and_permutation_equivariant(self):
        draws = np.array([[2, 2, 1], [4, 4, 1]])
        base = summary(draws, ('a', 'b', 'c'))['parameters']
        permuted = summary(draws[:, [2, 0, 1]], ('c', 'a', 'b'))['parameters']
        self.assertEqual([r['point_rank'] for r in base], [1.5, 1.5, 3])
        self.assertEqual({r['name']: r for r in base}, {r['name']: r for r in permuted})

    def test_single_parameter_zero_effect_has_rank_one(self):
        row = summary([[0], [0]], ('a',))['parameters'][0]
        self.assertEqual(row['point_rank'], 1)
        self.assertEqual(row['rank_interval'], [1, 1])

    def test_reject_invalid_effects(self):
        for value in ([[1, -1], [2, 3]], [[1, np.nan], [2, 3]],
                      [[1, np.inf], [2, 3]], [[1, 2]], [], [1, 2]):
            with self.subTest(value=value), self.assertRaises(ValueError):
                summary(value)
        for value in ([[1, 2]], np.zeros((2, 0, 2))):
            with self.assertRaises(ValueError):
                average_absolute_effect_draws(value)

    def test_reject_undeclared_population_or_effect_conventions(self):
        for change in ({'evaluation_id': ''}, {'response_definition': ''},
                       {'effect_definitions': {'a': 'effect'}},
                       {'interval_mass': 0}, {'interval_mass': 1}, {'interval_mass': np.nan}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                summary([[1, 2], [2, 3]], **change)
        with self.assertRaises(ValueError):
            summary([[1, 2], [2, 3]], ('a', 'a'))

    def test_reject_wrong_weights_without_silent_renormalization(self):
        for weights in ([1, 1], [-1, 2], [1], [np.nan, 0], [0, 0]):
            with self.subTest(weights=weights), self.assertRaises(ValueError):
                average_absolute_effect_draws(np.ones((2, 2, 2)), weights)

    def test_variance_bounds_are_not_standard_deviation_bounds(self):
        self.assertEqual(sampling_variance_bounds(.04)['upper'], .08)
        result = sampling_variance_bounds([.04, .09])
        np.testing.assert_allclose(result['lower'], [.04, .09])
        np.testing.assert_allclose(result['upper'], [.08, .18])
        self.assertFalse(result['numerical_jitter_included'])

    def test_zero_invalid_variance_or_multiplier_needs_explicit_policy(self):
        for value in (0, -1, np.nan, np.inf, [], [[1, 2]], [1, 0]):
            with self.subTest(value=value), self.assertRaises(ValueError):
                sampling_variance_bounds(value)
        for multiple in (0, 1, -1, np.inf, np.nan):
            with self.assertRaises(ValueError):
                sampling_variance_bounds(1, upper_multiple=multiple)
        with self.assertRaises(ValueError):
            sampling_variance_bounds(np.finfo(float).max)


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(SummaryChecks)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    report = {
        'all_passed': result.wasSuccessful(), 'test_groups': result.testsRun,
        'failures': len(result.failures), 'errors': len(result.errors),
        'machine': platform.node(), 'python': platform.python_version(), 'numpy': np.__version__,
        'scope': 'Synthetic statistics and defensive input checks only; no GP fit or SAGE simulation',
        'source_sha256': {n: hashlib.sha256((HERE / n).read_bytes()).hexdigest()
                          for n in ('gp_summary_contract.py', 'check_gp_summary.py')},
    }
    (HERE / 'GP_SUMMARY_CHECKS.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    raise SystemExit(0 if result.wasSuccessful() else 1)
