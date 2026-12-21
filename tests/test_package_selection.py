"""Check module selection using GNU make without an OpenWrt SDK."""

from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
MODULES = {
    "apps": ("plugin-apps", "ENABLE_PLUGIN_APPS"),
    "debugfs": ("plugin-debugfs", "ENABLE_PLUGIN_DEBUGFS"),
    "perf": ("plugin-perf", "ENABLE_PLUGIN_PERF"),
    "slabinfo": ("plugin-slabinfo", "ENABLE_PLUGIN_SLABINFO"),
    "python": ("plugin-pythond", "ENABLE_PLUGIN_PYTHON"),
    "charts": ("plugin-chartsd", "ENABLE_PLUGIN_CHARTS"),
    "network-viewer": ("plugin-network-viewer", "ENABLE_PLUGIN_NETWORK_VIEWER"),
    "local-listeners": ("plugin-local-listeners", "ENABLE_PLUGIN_LOCAL_LISTENERS"),
    "cgroup-network": ("plugin-cgroup-network", "ENABLE_PLUGIN_CGROUP_NETWORK"),
    "nfacct": ("plugin-nfacct", "ENABLE_PLUGIN_NFACCT"),
    "cups": ("plugin-cups", "ENABLE_PLUGIN_CUPS"),
    "go": ("plugin-go", "ENABLE_PLUGIN_GO"),
    "scripts": ("plugin-scripts", "ENABLE_PLUGIN_SCRIPTS"),
    "statsd": ("plugin-statsd", "ENABLE_PLUGIN_STATSD"),
    "otel": ("plugin-otel", "ENABLE_PLUGIN_OTEL"),
    "netflow": ("plugin-netflow", "ENABLE_PLUGIN_NETFLOW"),
    "systemd-journal": ("plugin-systemd-journal", "ENABLE_PLUGIN_SYSTEMD_JOURNAL"),
    "ebpf": ("plugin-ebpf", "ENABLE_PLUGIN_EBPF"),
}


def evaluate(selected, core_features=True, dump=False, external=False, legacy=False):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "include").mkdir()
        (root / "rules.mk").write_text("")
        (root / "include/cmake.mk").write_text("")
        (root / "include/nls.mk").write_text("")
        go = root / "feeds/packages/lang/golang/golang-values.mk"
        go.parent.mkdir(parents=True)
        go.write_text("GO_ARCH:=amd64\n")
        if legacy:
            rust = root / "feeds/packages/lang/rust/rust-values.mk"
            rust.parent.mkdir(parents=True)
            rust.write_text("RUSTC_TARGET_ARCH:=aarch64-unknown-linux-musl\n")
        else:
            (root / "include/rust-values.mk").write_text("RUSTC:=/host/bin/rustc\nCARGO:=/host/bin/cargo\n")
        (root / "include/package.mk").write_text(
            "BuildPackage = $(info PACKAGE=$(1))\n"
            "Download = $(info DOWNLOAD=$(1))\n"
        )
        harness = root / "check.mk"
        harness.write_text(
            "include Makefile\n"
            "$(info COMPONENTS=$(strip $(NETDATA_COMPONENTS)))\n"
            "$(info OPTIONS=$(strip $(CMAKE_OPTIONS)))\n"
            "$(info DEPENDS=$(PKG_BUILD_DEPENDS))\n"
            "$(info TOOLS=$(RUSTC) $(CARGO))\n"
            "$(info OTEL=$(strip $(call Package/netdata-plugin-otel)))\n"
            "$(info PYTHON=$(strip $(call Package/netdata-plugin-python)))\n"
            "$(info CUPS=$(strip $(call Package/netdata-plugin-cups)))\n"
            "$(info CUPS_INSTALL=$(strip $(call Package/netdata-plugin-cups/install,/stage)))\n"
            "$(info INSTALL=$(strip $(call Package/netdata-plugin-apps/install,/stage)))\n"
            "$(info MYSQL=$(strip $(call Package/netdata-collector-mysql/install,/stage)))\n"
            "all:;\n"
        )
        command = [shutil.which("make") or "make", "--no-print-directory", "-f", str(harness),
                   "TOPDIR=" + root.as_posix(), "INCLUDE_DIR=" + (root / "include").as_posix(),
                   "PKG_INSTALL_DIR=/install", "STAGING_DIR=/target", "STAGING_DIR_HOSTPKG=/hostpkg",
                   "DL_DIR=/downloads", "HOSTCC=host-gcc", "HOST_CFLAGS=-O2", "HOST_LDFLAGS=-L/host/lib"]
        command.extend("CONFIG_PACKAGE_netdata-plugin-" + name + "=m" for name in selected)
        if core_features:
            command.extend(["CONFIG_NETDATA_DBENGINE=y", "CONFIG_NETDATA_LIBUNWIND=y"])
        if dump:
            command.append("DUMP=1")
        if external:
            command.extend(["CONFIG_NETDATA_EXTERNAL_TOOLCHAINS=y", "NETDATA_GO_ROOT=/external/go",
                            "NETDATA_RUST_TARGET=x86_64-unknown-linux-musl",
                            "NETDATA_RUSTC=/external/rustc", "NETDATA_CARGO=/external/cargo"])
        if "dashboard" in selected:
            command.append("CONFIG_PACKAGE_netdata-dashboard-v3=m")
        result = subprocess.run(command, cwd=ROOT / "netdata", capture_output=True, text=True)
        if result.returncode:
            raise AssertionError(result.stdout + result.stderr)
        return result.stdout


class PackageSelection(unittest.TestCase):
    def test_core_only(self):
        output = evaluate([])
        self.assertIn("COMPONENTS=netdata\n", output)
        self.assertIn("DOWNLOAD=netdata-sqlite", output)
        self.assertNotIn("DOWNLOAD=netdata-dashboard", output)
        self.assertNotIn("DOWNLOAD=netdata-ebpf-core", output)
        self.assertIn("DEPENDS=protobuf/host", output)
        self.assertNotIn("-DRust_CARGO_TARGET=", output)
        self.assertIn("-DUSE_LTO=On", output)
        for component, option in MODULES.values():
            self.assertIn("-D" + option + "=Off", output)

    def test_individual_modules(self):
        for name, (component, option) in MODULES.items():
            with self.subTest(module=name):
                output = evaluate([name])
                self.assertIn("COMPONENTS=netdata " + component + "\n", output)
                self.assertIn("-D" + option + "=On", output)

    def test_minimal_core(self):
        output = evaluate([], core_features=False)
        self.assertIn("-DENABLE_DBENGINE=Off", output)
        self.assertIn("-DENABLE_LIBUNWIND=Off", output)

    def test_cups_ships_buildonly_library_and_runtime_dependencies(self):
        output = evaluate(["cups"])
        self.assertIn("DEPENDS:=+netdata +libcups +libpng +libjpeg +libusb-1.0 +zlib", output)
        self.assertIn("/install/plugin-cups/. /stage/", output)
        self.assertIn("/target/usr/lib/libcups.so.* /stage/usr/lib/", output)

    @unittest.skipUnless(shutil.which("cmake") and shutil.which("go"), "CMake and Go required")
    def test_snmp_profile_generator_uses_host_go_platform(self):
        patch = (ROOT / "netdata/patches/007-run-snmp-profile-generator-on-build-host.patch").read_text()
        arguments = []
        for line in patch.splitlines():
            if line.startswith("+                "):
                arguments.extend(line[1:].split())
        self.assertIn("GOENV=off", arguments)
        for variable in ("GOOS", "GOARCH", "GOARM", "GOARM64", "GOMIPS", "GOMIPS64"):
            self.assertIn("--unset=" + variable, arguments)
        env = dict(os.environ, GOOS="linux", GOARCH="arm64", GOARM="7", GOARM64="v8.0")
        result = subprocess.run(["cmake", "-E", "env", *arguments, "go", "env",
                                 "GOOS", "GOARCH", "GOHOSTOS", "GOHOSTARCH"],
                                env=env, capture_output=True, text=True, check=True)
        platform = result.stdout.splitlines()
        self.assertEqual(platform[:2], platform[2:])

    def test_metadata_discovers_conditional_host_toolchains(self):
        output = evaluate([], dump=True)
        for plugin in ("go", "scripts", "statsd"):
            self.assertIn("PACKAGE_netdata-plugin-" + plugin + "&&NETDATA_FEED_TOOLCHAINS:golang1.27/host", output)
        for plugin in ("otel", "netflow", "systemd-journal"):
            self.assertIn("PACKAGE_netdata-plugin-" + plugin + "&&NETDATA_FEED_TOOLCHAINS:libstd-rust", output)
        dependencies = next(line for line in output.splitlines() if line.startswith("DEPENDS="))
        self.assertNotIn("!", dependencies)
        self.assertIn("NETDATA_FEED_TOOLCHAINS:tcl/host", dependencies)

    def test_bundled_sources_use_download_cache_and_host_compiler(self):
        output = evaluate(["ebpf"])
        self.assertIn("DOWNLOAD=netdata-ebpf-core", output)
        self.assertIn("-DSQLITE_SOURCE_ARCHIVE=/downloads/sqlite-src-3530400.zip", output)
        self.assertIn("-DEBPF_CORE_SOURCE_ARCHIVE=/downloads/netdata-ebpf-co-re-glibc-v1.7.0.3.tar.xz", output)
        self.assertIn('-DNETDATA_HOST_CC:STRING="host-gcc"', output)
        patch = (ROOT / "netdata/patches/006-use-local-bundled-source-archives.patch").read_text()
        self.assertIn('"CC_FOR_BUILD=${NETDATA_HOST_CC}"', patch)
        self.assertIn('+                CONFIGURE_COMMAND "${CMAKE_COMMAND}" -E env ${SQLITE_HOST_ENV}', patch)

    def test_25_12_uses_feed_rust(self):
        metadata = evaluate([], legacy=True, dump=True)
        self.assertIn("NETDATA_FEED_TOOLCHAINS:rust/host", metadata)
        self.assertNotIn("libstd-rust", metadata)
        output = evaluate(["otel"], legacy=True)
        self.assertIn("-DRust_CARGO_TARGET=aarch64-unknown-linux-musl", output)
        self.assertIn("-DRust_COMPILER=/target/host/bin/rustc", output)
        self.assertIn("-DRust_CARGO=/target/host/bin/cargo", output)

    def test_external_sdk_toolchains_are_explicit(self):
        output = evaluate(["go", "otel"], external=True)
        self.assertIn("-DRust_COMPILER=/external/rustc", output)
        self.assertIn("-DRust_CARGO=/external/cargo", output)
        self.assertIn("-DRust_RESOLVE_RUSTUP_TOOLCHAINS=Off", output)
        self.assertIn("-DRust_CARGO_TARGET=x86_64-unknown-linux-musl", output)

    def test_all_modules_and_dashboard(self):
        output = evaluate([*MODULES, "dashboard"])
        self.assertIn("DOWNLOAD=netdata-dashboard", output)
        self.assertIn("+python3-yaml", output)
        self.assertIn("/install/plugin-apps/. /stage/", output)
        for name in MODULES:
            self.assertIn("PACKAGE=netdata-plugin-" + name + "\n", output)
        self.assertIn("PACKAGE=netdata-collector-snmp\n", output)
        self.assertNotIn("PACKAGE=netdata-collector-systemdunits\n", output)
        self.assertIn("/install/plugin-go/usr/lib/netdata/conf.d/go.d/mysql.conf", output)
        self.assertIn("golang1.27/host", output)
        self.assertNotIn("rust/host", output)
        self.assertIn("TOOLS=/host/bin/rustc /host/bin/cargo", output)
        self.assertIn("+NETDATA_FEED_TOOLCHAINS&&RUST_PREFER_DYNAMIC:libstd-rust", output)


if __name__ == "__main__":
    unittest.main()
