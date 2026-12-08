import unittest
from scripts.release_info import release_info


class ReleaseInfoTests(unittest.TestCase):
    def test_stable(self):
        info = release_info('v0.1.0', '0.1.0', '# Changelog\n\n## v0.1.0\n- First\n## v0.0.1\n- Old\n')
        self.assertFalse(info['prerelease'])
        self.assertEqual(info['notes'], '- First\n')

    def test_beta_specific(self):
        info = release_info('v0.2.0-beta.1', '0.2.0-beta.1', '## v0.2.0\n- Stable\n## v0.2.0-beta.1\n- Beta\n')
        self.assertTrue(info['prerelease'])
        self.assertEqual(info['notes'], '- Beta\n')

    def test_rc_fallback(self):
        info = release_info('v0.2.0-rc.2', '0.2.0-rc.2', '## v0.2.0\n- Future\n')
        self.assertTrue(info['prerelease'])
        self.assertEqual(info['notes'], '- Future\n')

    def test_wrong_version(self):
        with self.assertRaises(ValueError):
            release_info('v0.2.0', '0.1.0', '## v0.2.0\n- New\n')

    def test_missing_notes(self):
        with self.assertRaises(ValueError):
            release_info('v0.2.0', '0.2.0', '## v0.1.0\n- Old\n')

    def test_empty_notes(self):
        with self.assertRaises(ValueError):
            release_info('v0.2.0', '0.2.0', '## v0.2.0\n\n')

    def test_invalid_tag(self):
        with self.assertRaises(ValueError):
            release_info('v0.2.0-dev', '0.2.0-dev', '## v0.2.0\n- New\n')
