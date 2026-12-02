import os
import tempfile
import unittest

from bind_zone_sync.bind_zone_sync import (
    extract_zone_from_soa,
    parse_primary_zones_from_file,
    parse_secondary_zones_from_file,
)
from tests._helpers import FIXTURES


class TestParseZones(unittest.TestCase):
    """Test zone parsing functions directly."""

    def test_parse_primary_zones_no_dir(self):
        directory, zones = parse_primary_zones_from_file(str(FIXTURES / "primary-no-dir.conf"))
        self.assertEqual(directory, "")
        self.assertEqual(len(zones), 2)
        names = [z[0] for z in zones]
        self.assertIn("app1.example.net", names)
        self.assertIn("app2.example.net", names)

    def test_parse_primary_zones_skips_commented_zone_blocks(self):
        tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".conf", delete=False)
        tmp.write(
            'zone "active.example.net" { type primary; file "/tmp/active.db"; };\n'
            '// zone "slash-space.example.net" { type primary; file "/tmp/slash-space.db"; };\n'
            '//zone "slash.example.net" { type primary; file "/tmp/slash.db"; };\n'
            '# zone "hash-space.example.net" { type primary; file "/tmp/hash-space.db"; };\n'
            '#zone "hash.example.net" { type primary; file "/tmp/hash.db"; };\n'
        )
        tmp.close()
        try:
            _, zones = parse_primary_zones_from_file(tmp.name)
            self.assertEqual([zone[0] for zone in zones], ["active.example.net"])
        finally:
            os.unlink(tmp.name)

    def test_parse_primary_zones_with_dir(self):
        directory, zones = parse_primary_zones_from_file(str(FIXTURES / "primary-with-dir.conf"))
        self.assertEqual(directory, "/usr/local/etc/namedb/zones")
        self.assertEqual(len(zones), 2)

    def test_parse_secondary_zones_no_dir(self):
        directory, zones = parse_secondary_zones_from_file(str(FIXTURES / "secondary-no-dir.conf"))
        self.assertEqual(directory, "")
        self.assertEqual(len(zones), 2)

    def test_parse_secondary_zones_with_dir(self):
        directory, zones = parse_secondary_zones_from_file(str(FIXTURES / "secondary-with-dir.conf"))
        self.assertEqual(directory, "/usr/local/etc/namedb/zones")
        self.assertEqual(len(zones), 2)

    def test_excludes_localhost(self):
        """Localhost and loopback zones are excluded."""
        tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".conf", delete=False)
        tmp.write(
            'zone "localhost" { type primary; file "/tmp/localhost.db"; };\n'
            'zone "app1.example.net" { type primary; file "/tmp/app1.db"; };\n'
        )
        tmp.close()
        try:
            _, zones = parse_primary_zones_from_file(tmp.name)
            names = [z[0] for z in zones]
            self.assertNotIn("localhost", names)
            self.assertIn("app1.example.net", names)
        finally:
            os.unlink(tmp.name)


class TestExtractZoneFromSOA(unittest.TestCase):
    """Test SOA zone extraction from db files."""

    def test_extract_from_origin_directive(self):
        """Extract zone name from $ORIGIN directive."""
        zone = extract_zone_from_soa(str(FIXTURES / "app1.example.net.db"))
        self.assertEqual(zone, "app1.example.net")

    def test_extract_from_origin_directive_app2(self):
        """Extract zone name from $ORIGIN directive — second file."""
        zone = extract_zone_from_soa(str(FIXTURES / "app2.example.net.db"))
        self.assertEqual(zone, "app2.example.net")

    def test_extract_from_soa_owner_name(self):
        """Extract zone name from SOA owner when no $ORIGIN is present."""
        zone = extract_zone_from_soa(str(FIXTURES / "app3.example.net.db"))
        self.assertEqual(zone, "app3.example.net")

    def test_extract_from_nonexistent_file(self):
        """Return None for a file that doesn't exist."""
        zone = extract_zone_from_soa("/nonexistent/file.db")
        self.assertIsNone(zone)


if __name__ == "__main__":
    unittest.main()