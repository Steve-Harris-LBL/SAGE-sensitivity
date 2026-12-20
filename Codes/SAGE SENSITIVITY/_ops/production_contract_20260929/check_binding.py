"""Meaningful migration guards using saved files and synthetic bad inputs only."""
import json
from pathlib import Path
import unittest

import baseline_binding as binding


class MigrationChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base, cls.certificate = binding.load_verified_baseline()

    def test_reference_and_paired_arm_change(self):
        static = binding.map_preparation_settings({}, self.base, 'static')
        evolving = binding.map_preparation_settings({}, self.base, 'evolving')
        self.assertTrue(all(self.base[k] == v for k, v in static.items()))
        self.assertEqual({**static, 'price_model': 'basis'}, evolving)

    def test_old_bundle_cannot_masquerade_as_current(self):
        for name in binding.EXPECTED:
            observed = dict(binding.EXPECTED)
            observed[name] = '0' * 64
            with self.subTest(name=name), self.assertRaises(ValueError):
                binding.validate_hashes(observed, self.certificate)

    def test_stale_certificate_rejected(self):
        stale = dict(self.certificate, calibrated_parameter_sha256='0' * 64)
        with self.assertRaises(ValueError):
            binding.validate_hashes(binding.EXPECTED, stale)

    def test_all_inactive_coordinates_rejected(self):
        for key, value in binding.INACTIVE.items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                binding.map_preparation_settings({key: value}, self.base)

    def test_unreviewed_shape_eta_and_hardware_rejected(self):
        for key in ('eta_bol', 'gasper_beta', 'cycle_anchor_ratio', 'cycle_depth_slope',
                    'cycle_rate_slope', 'capacity_kwh', 'SoH_EOL', 'simulation_years'):
            with self.subTest(key=key), self.assertRaises(ValueError):
                binding.map_preparation_settings({key: 1}, self.base)

    def test_duration_is_not_silently_snapped(self):
        for duration in (2, 3, 4):
            self.assertEqual(binding.map_preparation_settings({'num_discharge_hours': duration},
                             self.base)['num_discharge_hours'], duration)
        for duration in (2.5, 0, 5):
            with self.subTest(duration=duration), self.assertRaises(ValueError):
                binding.map_preparation_settings({'num_discharge_hours': duration}, self.base)

    def test_energy_guard_uses_passed_bundle_not_global_file(self):
        with self.assertRaises(ValueError):
            binding.check_discharge_capacity({**self.base, 'capacity_kwh': 1})
        binding.check_discharge_capacity(self.base)

    def test_relative_price_reference_and_ambiguity(self):
        o = binding.map_preparation_settings({'degradation_price_ratio': 1}, self.base)
        self.assertEqual(o['degradation_price_usd_per_unit_fade'],
                         self.base['degradation_price_usd_per_unit_fade'])
        with self.assertRaises(ValueError):
            binding.map_preparation_settings({'degradation_price_ratio': 1,
                'degradation_price_usd_per_unit_fade': 1}, self.base)

    def test_nonfinite_and_negative_settings_rejected(self):
        for v in (float('nan'), float('inf'), -1, True):
            with self.subTest(v=v), self.assertRaises(ValueError):
                binding.map_preparation_settings({'cycle_loss_scale': v}, self.base)
        with self.assertRaises(ValueError):
            binding.map_preparation_settings({'degradation_price_ratio': 1e308}, self.base)

    def test_explicit_zero_loss_control_keeps_other_component(self):
        o = binding.map_preparation_settings({'cycle_loss_scale': 0}, self.base)
        self.assertEqual(o['cycle_loss_scale'], 0)
        self.assertNotIn('calendar_loss_scale', o)

    def test_quality_spread_mapping_preserves_source_base(self):
        original = dict(self.base)
        o = binding.map_preparation_settings({'sigma_manufacturing_quality': .2}, self.base)
        self.assertEqual(self.base, original)
        self.assertEqual(set(o), {'price_model', 'sigma_manufacturing_quality'})

    def test_binding_is_not_campaign_approval(self):
        report = binding.build_contract()
        self.assertFalse(report['execution_authorized'])
        self.assertFalse(report['old_price_bounds_contain_new_reference'])
        self.assertEqual(set(report['inactive_fields_in_old_box']),
                         {'E_a_cal', 'alpha_cal', 'beta_cal', 'calendar_fade_at_horizon'})


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(MigrationChecks)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    report = {'tests_run': result.testsRun, 'all_passed': result.wasSuccessful(),
              'failures': [(str(t), s) for t, s in result.failures],
              'errors': [(str(t), s) for t, s in result.errors],
              'scope': 'Saved-file identity and synthetic migration guards; no simulation or GP.',
              'source_hashes': binding.EXPECTED,
              'binding_script_sha256': binding.digest(Path(binding.__file__)),
              'check_script_sha256': binding.digest(Path(__file__))}
    (Path(__file__).parent / 'BINDING_CHECKS.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    raise SystemExit(0 if result.wasSuccessful() else 1)
