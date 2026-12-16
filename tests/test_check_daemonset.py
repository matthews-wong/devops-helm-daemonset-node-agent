import copy
import subprocess
import unittest

import yaml

from scripts.check_daemonset import check, find_daemonset

CHART = "charts/node-agent"


def render(*values_files):
    cmd = ["helm", "template", "na", CHART]
    for path in values_files:
        cmd += ["-f", path]
    out = subprocess.run(cmd, check=True, capture_output=True, text=True).stdout
    return find_daemonset(yaml.safe_load_all(out))


class RenderedChartTest(unittest.TestCase):
    def test_defaults_pass(self):
        self.assertEqual(check(render()), [])

    def test_prod_values_pass(self):
        self.assertEqual(check(render(f"{CHART}/values-prod.yaml")), [])

    def test_dev_values_pass(self):
        self.assertEqual(check(render(f"{CHART}/values-dev.yaml")), [])


class RegressionTest(unittest.TestCase):
    def setUp(self):
        self.good = render()
        self.pod = lambda ds: ds["spec"]["template"]["spec"]

    def test_missing_tolerations_reported(self):
        ds = copy.deepcopy(self.good)
        del self.pod(ds)["tolerations"]
        self.assertTrue(any("tolerations" in p for p in check(ds)))

    def test_writable_host_path_reported(self):
        ds = copy.deepcopy(self.good)
        for mount in self.pod(ds)["containers"][0]["volumeMounts"]:
            if mount["name"] == "host-log":
                mount["readOnly"] = False
        self.assertTrue(any("read-write" in p for p in check(ds)))

    def test_missing_probe_reported(self):
        ds = copy.deepcopy(self.good)
        del self.pod(ds)["containers"][0]["livenessProbe"]
        self.assertIn("livenessProbe", " ".join(check(ds)))

    def test_missing_limits_reported(self):
        ds = copy.deepcopy(self.good)
        del self.pod(ds)["containers"][0]["resources"]["limits"]["memory"]
        self.assertTrue(any("limits" in p for p in check(ds)))

    def test_find_daemonset_errors_without_one(self):
        with self.assertRaises(ValueError):
            find_daemonset([{"kind": "ConfigMap"}])


if __name__ == "__main__":
    unittest.main()
