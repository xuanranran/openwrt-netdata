# openwrt-netdata

![GitHub Release](https://img.shields.io/github/v/release/xuanranran/openwrt-netdata)
![Build Status](https://img.shields.io/github/actions/workflow/status/xuanranran/openwrt-netdata/build.yml)

📊 Real-time performance monitoring for OpenWrt — Netdata v2.13.2 + LuCI interface.

## How to build

- Enter in your OpenWrt dir

- OpenWrt official Snapshots or ImmortalWrt

  *1. get netdata code & building*
  ```shell
  git clone https://github.com/xuanranran/openwrt-netdata package/netdata-feed
  make menuconfig # choose Administration -> netdata / LUCI -> Applications -> luci-app-netdata
  make package/netdata-feed/netdata/compile V=s
  make package/netdata-feed/luci-app-netdata/compile V=s
  ```

--------------

## How to install prebuilt packages

- Login OpenWrt terminal (SSH)

- Install `curl` package on OpenWrt SNAPSHOT
  ```shell
  apk update
  apk add curl ca-bundle jsonfilter
  ```

- Execute install script (Multi-architecture support)
  ```shell
  script=$(mktemp /tmp/netdata-install.XXXXXXXX) && \
    curl -q -fsSL --proto '=https' --proto-redir '=https' \
      https://raw.githubusercontent.com/xuanranran/openwrt-netdata/master/install.sh -o "$script" && \
    sh "$script"
  rm -f "$script"
  ```

  The optional mirror only transports the release archive. Its SHA-256 must
  match the digest returned directly by GitHub. The installer then verifies
  the APK manifest before installing local unsigned packages. Releases without
  a digest or manifest are rejected. This is not a detached package signature.

--------------

## Supported architectures

| Architecture | SDK |
|---|---|
| x86_64 | SNAPSHOT |
| aarch64_generic | SNAPSHOT |

--------------

## Package Modules

Select packages under `Administration -> Netdata`. All native components share
one source build; only selected optional collectors are enabled in CMake.

| Package | Contents |
|---|---|
| `netdata` | Agent, built-in system collectors, DBENGINE and cloud support |
| `netdata-dashboard-v3` | V3 web assets, versioned and SHA-256 verified |
| `netdata-plugin-logread` | OpenWrt logd, kernel and application file Logs function |
| `netdata-plugin-apps` | Per-process CPU, memory and I/O monitoring |
| `netdata-plugin-debugfs` | DebugFS collectors |
| `netdata-plugin-perf` | Linux performance counters |
| `netdata-plugin-slabinfo` | Kernel SLAB allocator monitoring |
| `netdata-plugin-python` | Python collectors and their stock configuration |
| `netdata-plugin-charts` | Bash chart collectors and their stock configuration |
| `netdata-plugin-network-viewer` | Network connection viewer |
| `netdata-plugin-local-listeners` | Local listening socket helper |
| `netdata-plugin-cgroup-network` | Cgroup network namespace helper |
| `netdata-plugin-nfacct` | Netfilter accounting |
| `netdata-plugin-cups` | CUPS print server monitoring |
| `netdata-plugin-ipmi` | Go IPMI plugin: local OpenIPMI, remote BMC sensors and event logs |
| `netdata-plugin-go` | Go collector engine; install individual collector profiles below |
| `netdata-plugin-scripts` | Nagios-compatible external scripts |
| `netdata-plugin-statsd` | StatsD receiver |
| `netdata-plugin-otel` | OpenTelemetry metrics, logs and traces |
| `netdata-plugin-netflow` | NetFlow, IPFIX and sFlow receiver |
| `netdata-plugin-systemd-journal` | Read journal files using the Rust provider; no journald daemon required |
| `netdata-plugin-ebpf` | 64-bit kernel eBPF CO-RE monitoring |
| `netdata-tools-log2journal` | Convert text logs to journal export format |

`luci-app-netdata` selects the agent, V3 dashboard and logread plugin. Installing
the agent alone does not require the dashboard download or a Rust/Go toolchain.
Go and Rust toolchains are build dependencies only when their plugins are selected.
Rust receivers and eBPF currently target x86_64/aarch64; kernel support, privileges
and suitable source data are still required at runtime. The journal reader reads
existing journal files; it does not turn OpenWrt logd into journald. OpenWrt Logs
continues to use `netdata-plugin-logread`.

### Individual Go Collectors

`Administration -> Netdata Go collectors` contains individual
`netdata-collector-*` configuration packages. Examples include:

| Function | Examples |
|---|---|
| Network devices | `snmp`, `snmp-traps`, `snmp-topology`, `panos` |
| Managed networks | `meraki` |
| Routers and DNS | `dnsmasq`, `dnsmasq-dhcp`, `dns-query`, `unbound`, `pihole` |
| VPN | `wireguard`, `openvpn`, `openvpn-status-log` |
| Databases | `mysql`, `postgres`, `redis`, `mongodb`, `mssql`, `oracledb` |
| Web servers | `nginx`, `apache`, `lighttpd`, `phpfpm`, `web-log` |
| Containers | `docker`, `docker-engine`, `k8s-state`, `k8s-kubelet` |
| Hardware | `smartctl`, `nvme`, `redfish`, `upsd`, `smbios-memory` |
| NVIDIA Jetson | `jetson` (requires the device's `tegrastats` utility) |
| Endpoint checks | `ping`, `httpcheck`, `portcheck`, `x509check`, `s3check` |
| Generic metrics | `prometheus`, `cloudwatch`, `azure-monitor` |

These packages contain stock configuration templates, not separate Go binaries.
They enable their module in generated stock `go.d.conf`; removing a profile
disables it there. The Go engine still contains all upstream Go collector code.
`/etc/netdata/go.d.conf` remains a user override. Configure jobs, credentials and
any external commands required by a collector under `/etc/netdata/go.d/`.
Local `logind` and `systemdunits` collectors are excluded on procd systems.

Package definitions live in `netdata/packages/*.mk`; common CMake options live
in `netdata/build-options.mk`. Collector definitions are grouped by function in
`netdata/packages/collectors/`. DBENGINE storage and libunwind stack traces can be
selected under the agent's `Core features` menu. ML anomaly detection, Prometheus
remote-write, WebRTC, the cgroup lookup server and the MCP stdio bridge also have
individual options. They are compiled into the agent
rather than shipped as separate executables. Installation uses CMake components to
keep files owned by exactly one package. Optional collectors may also need to
be enabled in `/etc/netdata/netdata.conf` after installation.
Built-in proc, diskspace, timex, cgroups, TC, idlejitter, health, registry and
exporting defaults have their own menu. These set the initial stock configuration;
they do not remove compiled code or overwrite an existing user configuration.

### Scope and Build Requirements

Go requires Go 1.27 or newer, including standalone IPMI, eBPF and the NetFlow
IP-intelligence downloader. Both the official `golang1.27` host package
(`lib/go-1.27`) and sbwml's `golang` host package (`lib/go-cross`) are supported.
Rust modules require Rust 1.91 or
newer and use OpenWrt's core Rust toolchain when available, or the packages feed
on 25.12. Some optional upstream components fetch their
pinned build dependencies (Corrosion, Cargo/Go modules, dlib, libbpf, eBPF objects,
snappy or libdatachannel); their builds need network access. SDK builds do not test runtime compatibility on real devices.

Windows/macOS plugins and systemd units are not applicable to OpenWrt/procd.
FreeIPMI, Xen and the MongoDB exporter are not exposed as selectable builds yet:
the official feed lacks the required libipmimonitoring, Xen host libraries or
libmongoc packaging. IBM collectors require additional vendor libraries/CGO and
are also excluded. Monitoring a remote MongoDB server is supported by the Go
`netdata-collector-mongodb` profile. These exclusions are dependency limitations,
not a claim that those features are impossible to port.

The SDK workflow builds all listed modules for x86_64 and aarch64 SNAPSHOT.
It downloads and verifies the official SDK, builds target code and dependencies,
and publishes only from master after both architectures succeed. Only x86_64 persists an SDK
cache, scoped to the SDK archive hash; older reference caches are pruned per branch.
Completed SDK dependencies are cached even after a package build fails so retries
do not rebuild them. Netdata itself is cleaned before each build.
SDK CI uses official prebuilt Go and Rust host toolchains with the matching musl
Rust target. Both SDK and normal builds pass explicit compiler paths to avoid
picking up an unrelated system Rust.
Netdata, SQLite 3.55.0 and the V3 dashboard are pinned by SHA-256. The original
7.144.0 archive in `assets/` is a snapshot of https://app.netdata.cloud/agent.tar.gz
for use with Netdata only (NCUL1, see the included license). The Chinese UI
files are separate. For dashboard updates, commit the unmodified archive first,
then update the commit URL, filename and digest in `netdata/packages/dashboard.mk`.
The installer upgrades optional modules already installed on the device and skips
new optional modules. Install their APK/IPK files separately to add collectors.

## Runtime Notes

### Upgrading to 2.13.2

Logread now requires a signed-in Netdata identity in the same space with
sensitive-data access. A LuCI session alone does not grant that permission.
To restore the previous anonymous Logs behavior **only on a trusted network**,
set `command options = --allow-anonymous` under `[plugin:logread]` in
`/etc/netdata/netdata.conf` and restart Netdata. This allows all permitted
dashboard clients to read system and application logs. Remove the option and
restart to require authorization again. For existing configurations, also
review `[web]` and set `allow netdata.conf from = localhost` as in new installs.

### Upgrading from 2.12.2

The default LuCI installation still selects the agent, V3 dashboard and OpenWrt
logread plugin. IPMI, Jetson and Meraki monitoring are optional; upgrading does not
enable these collectors. Existing user configuration and Cloud identity are kept.

For optional collectors, review custom configurations before upgrading:

- Prometheus replaced `max_time_series` and `max_time_series_per_metric` with
  `max_input_series` and `max_output_series_per_context`; these are not exact aliases.
- OTLP listener settings now live under `receivers.otlp.protocols`; legacy
  `endpoint` settings remain accepted with a deprecation warning.
- SNMP table, WireGuard and x509check chart IDs changed. Historical data remains
  under the former IDs; dashboards targeting chart IDs may need updating.
- Upstream changed access requirements for several built-in investigation
  Functions. This feed preserves those requirements and the separate logread plugin.

DEM is not packaged here. Its synthetic browser tests require a separate browser
runtime and are not part of the OpenWrt base installation.

Local regression tests are maintained outside this repository. CI checks Python
and shell syntax, validates the SDK configuration and builds the selected packages;
it does not depend on a checked-in test directory.

Release references: [2.12.3](https://github.com/netdata/netdata/releases/tag/v2.12.3),
[2.13.0](https://github.com/netdata/netdata/releases/tag/v2.13.0),
[2.13.1](https://github.com/netdata/netdata/releases/tag/v2.13.1).

- Netdata web interface is available at `http://<router-ip>:19999/v3/`
- Access via LuCI: `System → Netdata`
- Health monitoring is enabled by default and can be disabled in the feature menu
- Python/cgroups/apps plugins are disabled by default
