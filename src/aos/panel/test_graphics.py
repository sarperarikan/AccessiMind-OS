"""Exercise the WSL session's graphics policy without a physical adapter."""
import runpy
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

desktop = runpy.run_path(str(Path(__file__).parent / "session/am-desktop"))


class GraphicsTests(unittest.TestCase):
    def choose(self, env, results, available=True):
        with patch.object(subprocess, "check_output", side_effect=results) as probe:
            mode = desktop["configure_graphics"](env, available)
        return mode, probe

    def test_prefer_verified_adapter(self):
        env = {"DISPLAY": ":75"}
        mode, probe = self.choose(env, ["llvmpipe", "D3D12 (Intel Arc)"])
        self.assertEqual(mode, "d3d12")
        self.assertEqual(env["GALLIUM_DRIVER"], "d3d12")
        self.assertNotIn("GALLIUM_DRIVER", probe.call_args_list[0].kwargs["env"])
        self.assertEqual(probe.call_args.kwargs["env"]["DISPLAY"], ":75")

    def test_keep_native_or_explicit_choice(self):
        env = {}
        self.assertEqual(self.choose(env, ["AMD Radeon"])[0], "native")
        self.assertEqual(env, {})
        for key in ("GALLIUM_DRIVER", "LIBGL_ALWAYS_SOFTWARE", "MESA_LOADER_DRIVER_OVERRIDE"):
            self.assertEqual(self.choose({key: "1"}, [])[1].call_count, 0)

    def test_no_forcing_on_failure(self):
        for result in ("D3D12 (Microsoft Basic Render Driver)", "softpipe", "",
                       subprocess.TimeoutExpired("gpu", 3), subprocess.CalledProcessError(1,"gpu"), OSError()):
            env = {}
            self.assertEqual(self.choose(env, ["llvmpipe", result])[0], "standard")
            self.assertEqual(env, {})
        self.assertEqual(self.choose({}, [], False)[1].call_count, 0)


if __name__ == "__main__":
    unittest.main()
