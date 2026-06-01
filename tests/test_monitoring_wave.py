import os
import shutil
import subprocess
import tempfile
import textwrap
import unittest
from io import BytesIO
from pathlib import Path

import app


class MonitoringWaveTests(unittest.TestCase):
    def setUp(self) -> None:
        self._original_metric_history = list(app._metric_history_samples)
        self._original_heartbeat_state = dict(app._heartbeat_state)
        self._original_alert_state = dict(app._alert_state)
        self._original_alert_history = list(app._alert_history)
        self._original_alert_emission_state = dict(app._alert_emission_state)
        self._original_runtime_alerts = {key: dict(value) for key, value in app._runtime_alerts.items()}
        self._original_ping_cache = dict(app._ping_cache) if isinstance(app._ping_cache, dict) else app._ping_cache
        self._original_host_overview_cache = dict(app._host_overview_cache) if isinstance(app._host_overview_cache, dict) else app._host_overview_cache
        self._original_automation_rules_state = {key: dict(value) for key, value in app._automation_rules_state.items()}
        self._original_config_dir = app.CONFIG_DIR
        self._original_data_dir = app.DATA_DIR
        self._original_config_path = app.CONFIG_PATH
        self._original_audit_log_path = app.AUDIT_LOG_PATH
        app._metric_history_samples.clear()
        app._heartbeat_state.clear()
        app._alert_state.clear()
        app._alert_history.clear()
        app._alert_emission_state.clear()
        app._runtime_alerts.clear()
        app._ping_cache = None
        app._host_overview_cache = None
        app._automation_rules_state.clear()

    def tearDown(self) -> None:
        app._metric_history_samples.clear()
        app._metric_history_samples.extend(self._original_metric_history)
        app._heartbeat_state.clear()
        app._heartbeat_state.update(self._original_heartbeat_state)
        app._alert_state.clear()
        app._alert_state.update(self._original_alert_state)
        app._alert_history.clear()
        app._alert_history.extend(self._original_alert_history)
        app._alert_emission_state.clear()
        app._alert_emission_state.update(self._original_alert_emission_state)
        app._runtime_alerts.clear()
        app._runtime_alerts.update({key: dict(value) for key, value in self._original_runtime_alerts.items()})
        app._ping_cache = dict(self._original_ping_cache) if isinstance(self._original_ping_cache, dict) else self._original_ping_cache
        app._host_overview_cache = dict(self._original_host_overview_cache) if isinstance(self._original_host_overview_cache, dict) else self._original_host_overview_cache
        app._automation_rules_state.clear()
        app._automation_rules_state.update({key: dict(value) for key, value in self._original_automation_rules_state.items()})
        app.CONFIG_DIR = self._original_config_dir
        app.DATA_DIR = self._original_data_dir
        app.CONFIG_PATH = self._original_config_path
        app.AUDIT_LOG_PATH = self._original_audit_log_path

    def configure_storage_paths(self, root: Path) -> None:
        app.CONFIG_DIR = root / "config"
        app.DATA_DIR = root / "data"
        app.CONFIG_PATH = app.CONFIG_DIR / "config.json"
        app.AUDIT_LOG_PATH = app.DATA_DIR / "actions.log"

    def create_stub_command(self, directory: Path, name: str, body: str = "#!/usr/bin/env bash\nexit 0\n") -> None:
        path = directory / name
        path.write_text(body, encoding="utf-8")
        path.chmod(0o755)

    def test_normalize_watched_ports_filters_invalid_remote_and_duplicate_entries(self) -> None:
        rows = app.normalize_watched_ports(
            [
                {"label": "Dashboard", "host": "127.0.0.1", "port": 3580},
                {"label": "Duplicate", "host": "localhost", "port": 3580},
                {"label": "Remote", "host": "192.168.1.50", "port": 22},
                11434,
                {"label": "Broken", "port": 70000},
            ]
        )

        self.assertEqual(rows[0], {"label": "Dashboard", "host": "127.0.0.1", "port": 3580})
        self.assertEqual(rows[1], {"label": "Remote", "host": "127.0.0.1", "port": 22})
        self.assertEqual(rows[2], {"label": "Port 11434", "host": "127.0.0.1", "port": 11434})
        self.assertEqual(len(rows), 3)

    def test_normalize_widget_cards_filters_unknown_duplicate_and_empty_values(self) -> None:
        self.assertEqual(
            app.normalize_widget_cards(["summary", " memory ", "SUMMARY", "", None, "unknown"]),
            ["summary", "memory"],
        )

    def test_normalize_dashboard_cards_filters_unknown_duplicate_and_empty_values(self) -> None:
        self.assertEqual(
            app.normalize_dashboard_cards(["summary", " disk_io ", "SUMMARY", "", None, "unknown"]),
            ["summary", "disk_io"],
        )

    def test_normalize_ping_targets_filters_public_duplicate_and_invalid_entries(self) -> None:
        rows = app.normalize_ping_targets(
            [
                {"label": "Loopback", "host": "127.0.0.1"},
                {"label": "Duplicate", "host": "localhost"},
                {"label": "Private", "host": "192.168.1.10"},
                {"label": "Public", "host": "8.8.8.8"},
                {"label": "Invalid", "host": "example.com"},
            ]
        )

        self.assertEqual(rows[0], {"label": "Loopback", "host": "127.0.0.1"})
        self.assertEqual(rows[1], {"label": "Duplicate", "host": "localhost"})
        self.assertEqual(rows[2], {"label": "Private", "host": "192.168.1.10"})
        self.assertEqual(len(rows), 3)

    def test_sanitize_config_normalizes_dashboard_contract(self) -> None:
        config = app.sanitize_config(
            {
                "dashboard": {
                    "layout": "VERTICAL",
                    "cards": ["heartbeat", "developer", "HEARTBEAT", "invalid"],
                }
            }
        )

        self.assertEqual(config["dashboard"]["layout"], "vertical")
        self.assertEqual(config["dashboard"]["cards"], ["heartbeat", "developer"])

    def test_sanitize_config_falls_back_to_default_dashboard_contract(self) -> None:
        config = app.sanitize_config({"dashboard": {"layout": "stacked", "cards": "gpu"}})

        self.assertEqual(config["dashboard"]["layout"], "normal")
        self.assertEqual(config["dashboard"]["cards"], app.DEFAULT_CONFIG["dashboard"]["cards"])

    def test_sanitize_config_normalizes_widget_contract(self) -> None:
        config = app.sanitize_config(
            {
                "widget": {
                    "expanded": True,
                    "layout": "VERTICAL",
                    "cards": ["cpu", "fan_control", "CPU", "invalid"],
                }
            }
        )

        self.assertEqual(config["widget"]["expanded"], True)
        self.assertEqual(config["widget"]["layout"], "vertical")
        self.assertEqual(config["widget"]["cards"], ["cpu", "fan_control"])

    def test_sanitize_config_falls_back_to_default_widget_contract(self) -> None:
        config = app.sanitize_config({"widget": {"expanded": 0, "layout": "stacked", "cards": "gpu"}})

        self.assertEqual(config["widget"]["expanded"], False)
        self.assertEqual(config["widget"]["layout"], "normal")
        self.assertEqual(config["widget"]["cards"], app.DEFAULT_CONFIG["widget"]["cards"])

    def test_sanitize_config_normalizes_ping_contract(self) -> None:
        config = app.sanitize_config(
            {
                "ping": {
                    "targets": [
                        {"label": "Loopback", "host": "127.0.0.1"},
                        {"label": "Public", "host": "1.1.1.1"},
                    ],
                    "cacheSeconds": 999,
                }
            }
        )

        self.assertEqual(config["ping"]["targets"], [{"label": "Loopback", "host": "127.0.0.1"}])
        self.assertEqual(config["ping"]["cacheSeconds"], 300)

    def test_sanitize_config_normalizes_alert_cooldown(self) -> None:
        config = app.sanitize_config({"alerts": {"cooldownSeconds": 99999}})

        self.assertEqual(config["alerts"]["cooldownSeconds"], 3600)

    def test_load_config_migrates_legacy_widget_settings_and_persists_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            self.configure_storage_paths(Path(temp_dir))
            app.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            app.CONFIG_PATH.write_text(
                '{\n  "widget": {\n    "expanded": true\n  }\n}\n',
                encoding="utf-8",
            )

            config = app.load_config()
            persisted = app.CONFIG_PATH.read_text(encoding="utf-8")

        self.assertEqual(config["widget"]["expanded"], True)
        self.assertEqual(config["widget"]["layout"], "normal")
        self.assertEqual(config["widget"]["cards"], app.DEFAULT_CONFIG["widget"]["cards"])
        self.assertIn('"layout": "normal"', persisted)
        self.assertIn('"cards": [', persisted)

    def test_merge_dict_preserves_widget_siblings_on_partial_expanded_update(self) -> None:
        base = app.default_config()
        base["widget"]["layout"] = "vertical"
        base["widget"]["cards"] = ["summary", "cpu", "fan_control"]
        merged = app.merge_dict(base, {"widget": {"expanded": True}})

        self.assertEqual(merged["widget"]["expanded"], True)
        self.assertEqual(merged["widget"]["layout"], "vertical")
        self.assertEqual(merged["widget"]["cards"], ["summary", "cpu", "fan_control"])

    def test_save_config_partial_widget_expanded_preserves_existing_layout_and_cards(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            self.configure_storage_paths(Path(temp_dir))
            app.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            initial = app.default_config()
            initial["widget"]["layout"] = "vertical"
            initial["widget"]["cards"] = ["summary", "cpu", "fan_control"]
            initial["widget"]["expanded"] = False
            app.save_config(initial)

            current = app.load_config()
            partial = {"widget": {"expanded": True}}
            next_config = app.save_config(app.merge_dict(current, partial))
            persisted = app.CONFIG_PATH.read_text(encoding="utf-8")

        self.assertEqual(next_config["widget"]["expanded"], True)
        self.assertEqual(next_config["widget"]["layout"], "vertical")
        self.assertEqual(next_config["widget"]["cards"], ["summary", "cpu", "fan_control"])
        self.assertIn('"expanded": true', persisted)
        self.assertIn('"layout": "vertical"', persisted)
        self.assertIn('"fan_control"', persisted)

    def test_load_config_merges_legacy_widget_then_partial_expanded_update_preserves_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            self.configure_storage_paths(Path(temp_dir))
            app.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            app.CONFIG_PATH.write_text(
                '{\n  "widget": {\n    "expanded": true\n  }\n}\n',
                encoding="utf-8",
            )

            current = app.load_config()
            self.assertEqual(current["widget"]["layout"], "normal")
            self.assertEqual(current["widget"]["cards"], app.DEFAULT_CONFIG["widget"]["cards"])

            partial = {"widget": {"expanded": False}}
            next_config = app.save_config(app.merge_dict(current, partial))
            persisted = app.CONFIG_PATH.read_text(encoding="utf-8")

        self.assertEqual(next_config["widget"]["expanded"], False)
        self.assertEqual(next_config["widget"]["layout"], "normal")
        self.assertEqual(next_config["widget"]["cards"], app.DEFAULT_CONFIG["widget"]["cards"])
        self.assertIn('"expanded": false', persisted)
        self.assertIn('"layout": "normal"', persisted)

    def test_collect_metrics_exposes_sanitized_dashboard_and_widget_config(self) -> None:
        original_collect_watched_ports = app.collect_watched_ports
        original_collect_developer_services = app.collect_developer_services
        original_build_heartbeat_payload = app.build_heartbeat_payload
        original_collect_memory_metrics = app.collect_memory_metrics
        original_collect_sensor_metrics = app.collect_sensor_metrics
        original_collect_gpu_metrics = app.collect_gpu_metrics
        original_collect_gpu_process_metrics = app.collect_gpu_process_metrics
        original_collect_disk_metrics = app.collect_disk_metrics
        original_collect_disk_io_metrics = app.collect_disk_io_metrics
        original_collect_process_swap_metrics = app.collect_process_swap_metrics
        original_build_gpu_process_summary_by_pid = app.build_gpu_process_summary_by_pid
        original_collect_top_processes = app.collect_top_processes
        original_collect_cpu_metrics = app.collect_cpu_metrics
        original_collect_network_metrics = app.collect_network_metrics
        original_read_uptime_seconds = app.read_uptime_seconds
        original_build_alert_records = app.build_alert_records
        original_process_alert_records = app.process_alert_records
        original_query_nvidia_fan_control = app.query_nvidia_fan_control
        original_build_ping_payload = app.build_ping_payload
        original_read_recent_audit_entries = app.read_recent_audit_entries
        original_append_metric_history_sample = app.append_metric_history_sample
        original_getloadavg = app.os.getloadavg

        temp_dir_context = tempfile.TemporaryDirectory()
        try:
            self.configure_storage_paths(Path(temp_dir_context.name))
            app.collect_watched_ports = lambda config: {"watched": [], "summary": {"count": 0, "open": 0, "closed": 0}}
            app.collect_developer_services = lambda rows: {"services": [], "summary": {"count": 0, "active": 0, "inactive": 0}}
            app.build_heartbeat_payload = lambda now=None: {"timestamp": 0, "entries": [], "summary": {"count": 0, "fresh": 0, "stale": 0, "error": 0, "warn": 0}}
            app.collect_memory_metrics = lambda: {"ram": {"percent": 0}, "swap": {"percent": 0}}
            app.collect_sensor_metrics = lambda: ([], [], [])
            app.collect_gpu_metrics = lambda: ([], [], [])
            app.collect_gpu_process_metrics = lambda gpu_metrics: ([], [])
            app.collect_disk_metrics = lambda: []
            app.collect_disk_io_metrics = lambda: []
            app.collect_process_swap_metrics = lambda limit=None: []
            app.build_gpu_process_summary_by_pid = lambda rows: {}
            app.collect_top_processes = lambda swap_by_pid=None, gpu_by_pid=None: []
            app.collect_cpu_metrics = lambda: {"totalPercent": 0, "perCorePercent": [], "frequencyMHz": None, "sampleAgeSeconds": 0}
            app.collect_network_metrics = lambda: []
            app.read_uptime_seconds = lambda: 0.0
            app.build_alert_records = lambda memory, disks, temperatures, gpu_metrics, config: []
            app.process_alert_records = lambda records: (["No immediate pressure detected. Metrics are within a normal range."], [])
            app.query_nvidia_fan_control = lambda config=None: {"available": False, "supported": False, "reason": "", "fanIds": [], "targets": [], "writeAllowed": False, "readOnly": True, "readOnlyReason": "", "mode": "unavailable", "curveService": {"exists": False, "active": False, "subState": "dead", "unitFileState": "disabled"}, "profile": "balanced", "profileLabel": "Balanced", "availableProfiles": [], "manualSpeed": 60, "safeRange": {"min": 35, "max": 90}, "advancedRange": {"min": 25, "max": 100}, "speedRange": {"min": 35, "max": 90}}
            app.build_ping_payload = lambda config, now=None: {"available": False, "targets": [], "summary": {"count": 0, "reachable": 0, "unreachable": 0, "unknown": 0, "status": "unavailable"}, "checkedAt": 0, "nextRefreshAt": 30, "cacheAgeSeconds": 0, "cacheTtlSeconds": 30, "cached": False, "command": ""}
            app.read_recent_audit_entries = lambda limit=12: []
            app.append_metric_history_sample = lambda sample: None
            app.os.getloadavg = lambda: (0.0, 0.0, 0.0)

            payload = app.collect_metrics()
        finally:
            temp_dir_context.cleanup()
            app.collect_watched_ports = original_collect_watched_ports
            app.collect_developer_services = original_collect_developer_services
            app.build_heartbeat_payload = original_build_heartbeat_payload
            app.collect_memory_metrics = original_collect_memory_metrics
            app.collect_sensor_metrics = original_collect_sensor_metrics
            app.collect_gpu_metrics = original_collect_gpu_metrics
            app.collect_gpu_process_metrics = original_collect_gpu_process_metrics
            app.collect_disk_metrics = original_collect_disk_metrics
            app.collect_disk_io_metrics = original_collect_disk_io_metrics
            app.collect_process_swap_metrics = original_collect_process_swap_metrics
            app.build_gpu_process_summary_by_pid = original_build_gpu_process_summary_by_pid
            app.collect_top_processes = original_collect_top_processes
            app.collect_cpu_metrics = original_collect_cpu_metrics
            app.collect_network_metrics = original_collect_network_metrics
            app.read_uptime_seconds = original_read_uptime_seconds
            app.build_alert_records = original_build_alert_records
            app.process_alert_records = original_process_alert_records
            app.query_nvidia_fan_control = original_query_nvidia_fan_control
            app.build_ping_payload = original_build_ping_payload
            app.read_recent_audit_entries = original_read_recent_audit_entries
            app.append_metric_history_sample = original_append_metric_history_sample
            app.os.getloadavg = original_getloadavg

        self.assertEqual(payload["config"]["dashboard"]["layout"], "normal")
        self.assertEqual(payload["config"]["dashboard"]["cards"], app.DEFAULT_CONFIG["dashboard"]["cards"])
        self.assertEqual(payload["config"]["widget"]["expanded"], False)
        self.assertEqual(payload["config"]["widget"]["layout"], "normal")
        self.assertEqual(payload["config"]["widget"]["cards"], app.DEFAULT_CONFIG["widget"]["cards"])
        self.assertIn("health", payload)
        self.assertIn("ping", payload)
        self.assertIn("thermal", payload["cpu"])

    def test_build_heartbeat_payload_marks_stale_entries(self) -> None:
        app.upsert_heartbeat({"source": "agent-a", "status": "ok", "ttlSeconds": 10, "message": "fresh"}, now=100)
        app.upsert_heartbeat({"source": "agent-b", "status": "warn", "ttlSeconds": 5, "message": "aging"}, now=100)

        payload = app.build_heartbeat_payload(now=107)

        self.assertEqual(payload["summary"]["count"], 1)
        self.assertEqual(payload["summary"]["fresh"], 1)
        self.assertEqual(payload["summary"]["stale"], 0)
        self.assertEqual(payload["entries"][0]["source"], "agent-a")
        self.assertFalse(payload["entries"][0]["stale"])
        self.assertEqual(len(payload["entries"]), 1)

    def test_upsert_heartbeat_rejects_registry_growth_when_full(self) -> None:
        original_limit = app.MAX_HEARTBEAT_ENTRIES
        app.MAX_HEARTBEAT_ENTRIES = 2
        try:
            app.upsert_heartbeat({"source": "agent-a", "status": "ok"}, now=100)
            app.upsert_heartbeat({"source": "agent-b", "status": "ok"}, now=100)
            with self.assertRaises(ValueError):
                app.upsert_heartbeat({"source": "agent-c", "status": "ok"}, now=100)
        finally:
            app.MAX_HEARTBEAT_ENTRIES = original_limit

    def test_upsert_heartbeat_rejects_missing_source(self) -> None:
        with self.assertRaises(ValueError):
            app.upsert_heartbeat({"status": "ok"}, now=50)

    def test_parse_diskstats_text_filters_partitions_and_virtual_devices(self) -> None:
        sample = textwrap.dedent(
            """
            8       0 sda 120 0 1024 40 240 0 2048 60 12 18 24 0 0 0 0 0 0
            8       1 sda1 30 0 256 10 15 0 128 8 2 3 4 0 0 0 0 0 0
            259     0 nvme0n1 300 0 4096 33 500 0 8192 44 10 20 30 0 0 0 0 0 0
            259     1 nvme0n1p1 10 0 64 2 20 0 32 2 1 1 1 0 0 0 0 0 0
            7       0 loop0 1 0 2 0 1 0 2 0 0 0 0 0 0 0 0 0 0
            """
        ).strip()

        parsed = app.parse_diskstats_text(sample)

        self.assertEqual(set(parsed), {"sda", "nvme0n1"})
        self.assertEqual(parsed["sda"]["readSectors"], 1024)
        self.assertEqual(parsed["nvme0n1"]["writtenSectors"], 8192)

    def test_build_disk_io_metrics_calculates_rates(self) -> None:
        current = {
            "sda": {
                "readsCompleted": 120,
                "readSectors": 1400,
                "writesCompleted": 240,
                "writtenSectors": 2600,
                "ioTimeMs": 350,
            }
        }
        previous = {
            "sda": {
                "readsCompleted": 100,
                "readSectors": 1000,
                "writesCompleted": 200,
                "writtenSectors": 2000,
                "ioTimeMs": 150,
            }
        }

        rows = app.build_disk_io_metrics(current, previous, 2.0, {"sda": {"model": "Fast Disk"}})

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["model"], "Fast Disk")
        self.assertEqual(rows[0]["readBytesPerSecond"], 102400.0)
        self.assertEqual(rows[0]["writeBytesPerSecond"], 153600.0)
        self.assertEqual(rows[0]["busyPercent"], 10.0)

    def test_collect_process_swap_metrics_reads_proc_status(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            proc_root = Path(temp_dir)
            process_a = proc_root / "101"
            process_b = proc_root / "202"
            process_a.mkdir()
            process_b.mkdir()

            (process_a / "status").write_text(
                "Name:\tpython\nVmRSS:\t2048 kB\nVmSwap:\t512 kB\n",
                encoding="utf-8",
            )
            (process_b / "status").write_text(
                "Name:\tchrome\nVmRSS:\t1024 kB\nVmSwap:\t4096 kB\n",
                encoding="utf-8",
            )

            rows = app.collect_process_swap_metrics(proc_root=proc_root, limit=4)

        self.assertEqual([row["pid"] for row in rows], [202, 101])
        self.assertEqual(rows[0]["swap"], 4096 * 1024)
        self.assertEqual(rows[1]["rss"], 2048 * 1024)

    def test_collect_process_swap_metrics_without_limit_keeps_all_rows(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            proc_root = Path(temp_dir)
            for pid, swap_kib in ((101, 512), (202, 1024), (303, 256)):
                process_dir = proc_root / str(pid)
                process_dir.mkdir()
                (process_dir / "status").write_text(
                    f"Name:\tproc{pid}\nVmRSS:\t1024 kB\nVmSwap:\t{swap_kib} kB\n",
                    encoding="utf-8",
                )

            rows = app.collect_process_swap_metrics(proc_root=proc_root, limit=None)

        self.assertEqual([row["pid"] for row in rows], [202, 101, 303])

    def test_parse_nvidia_process_csv_maps_gpu_details(self) -> None:
        sample = textwrap.dedent(
            """
            GPU-abc, 4242, python, 512
            GPU-def, 3131, blender, 2048
            """
        ).strip()

        rows = app.parse_nvidia_process_csv(
            sample,
            {
                "GPU-abc": {"name": "RTX A", "index": 0},
                "GPU-def": {"name": "RTX B", "index": 1},
            },
        )

        self.assertEqual([row["pid"] for row in rows], [3131, 4242])
        self.assertEqual(rows[0]["gpuName"], "RTX B")
        self.assertEqual(rows[1]["usedMemoryMiB"], 512)

    def test_build_gpu_process_summary_by_pid_aggregates_multi_gpu_rows(self) -> None:
        summary = app.build_gpu_process_summary_by_pid(
            [
                {"pid": 4242, "gpuName": "RTX A", "usedMemoryMiB": 512},
                {"pid": 4242, "gpuName": "RTX B", "usedMemoryMiB": 1024},
                {"pid": 3131, "gpuName": "RTX B", "usedMemoryMiB": 256},
            ]
        )

        self.assertEqual(summary[4242]["usedMemoryMiB"], 1536)
        self.assertEqual(summary[4242]["gpuName"], "RTX A, RTX B")
        self.assertEqual(summary[3131]["usedMemoryMiB"], 256)

    def test_parse_ping_latency_ms_reads_common_ping_output(self) -> None:
        self.assertEqual(app.parse_ping_latency_ms("64 bytes from 127.0.0.1: icmp_seq=1 ttl=64 time=0.031 ms"), 0.03)
        self.assertIsNone(app.parse_ping_latency_ms("Destination Host Unreachable"))

    def test_parse_os_release_text_extracts_pretty_name_and_id(self) -> None:
        parsed = app.parse_os_release_text(
            'NAME="Fedora Linux"\nPRETTY_NAME="Fedora Linux 42"\nID=fedora\nVERSION_ID="42"\n'
        )

        self.assertEqual(parsed["PRETTY_NAME"], "Fedora Linux 42")
        self.assertEqual(parsed["ID"], "fedora")
        self.assertEqual(parsed["VERSION_ID"], "42")

    def test_nvidia_environment_discovers_graphical_session_hints(self) -> None:
        original_environ = os.environ.copy()
        original_getuid = app.os.getuid
        original_home = app.Path.home

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            runtime_dir = root / "run" / "user" / "1000"
            home_dir = root / "home"
            runtime_dir.mkdir(parents=True)
            home_dir.mkdir(parents=True)
            (runtime_dir / "wayland-0").write_text("", encoding="utf-8")
            (runtime_dir / "bus").write_text("", encoding="utf-8")
            (runtime_dir / "xauth_test").write_text("cookie", encoding="utf-8")
            (home_dir / ".Xauthority").write_text("fallback", encoding="utf-8")

            try:
                os.environ.clear()
                os.environ["XDG_RUNTIME_DIR"] = str(runtime_dir)
                app.os.getuid = lambda: 1000
                app.Path.home = classmethod(lambda cls: home_dir)

                environment = app.nvidia_environment()
            finally:
                os.environ.clear()
                os.environ.update(original_environ)
                app.os.getuid = original_getuid
                app.Path.home = original_home

        self.assertEqual(environment["DISPLAY"], ":0")
        self.assertEqual(environment["XDG_RUNTIME_DIR"], str(runtime_dir))
        self.assertEqual(environment["WAYLAND_DISPLAY"], "wayland-0")
        self.assertEqual(environment["XAUTHORITY"], str(runtime_dir / "xauth_test"))
        self.assertEqual(environment["DBUS_SESSION_BUS_ADDRESS"], f"unix:path={runtime_dir / 'bus'}")
        self.assertEqual(environment["XDG_SESSION_TYPE"], "wayland")

    def test_nvidia_environment_replaces_stale_session_hints(self) -> None:
        original_environ = os.environ.copy()
        original_getuid = app.os.getuid
        original_home = app.Path.home

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            runtime_dir = root / "run" / "user" / "1000"
            home_dir = root / "home"
            runtime_dir.mkdir(parents=True)
            home_dir.mkdir(parents=True)
            (runtime_dir / "wayland-0").write_text("", encoding="utf-8")
            (runtime_dir / "bus").write_text("", encoding="utf-8")
            (runtime_dir / "xauth_live").write_text("cookie", encoding="utf-8")
            stale_dir = root / "stale"
            stale_dir.mkdir()

            try:
                os.environ.clear()
                os.environ.update(
                    {
                        "XDG_RUNTIME_DIR": str(runtime_dir),
                        "WAYLAND_DISPLAY": "wayland-stale",
                        "XAUTHORITY": str(stale_dir / "missing-xauth"),
                        "DBUS_SESSION_BUS_ADDRESS": f"unix:path={stale_dir / 'missing-bus'}",
                        "XDG_SESSION_TYPE": "tty",
                    }
                )
                app.os.getuid = lambda: 1000
                app.Path.home = classmethod(lambda cls: home_dir)

                environment = app.nvidia_environment()
            finally:
                os.environ.clear()
                os.environ.update(original_environ)
                app.os.getuid = original_getuid
                app.Path.home = original_home

        self.assertEqual(environment["WAYLAND_DISPLAY"], "wayland-0")
        self.assertEqual(environment["XAUTHORITY"], str(runtime_dir / "xauth_live"))
        self.assertEqual(environment["DBUS_SESSION_BUS_ADDRESS"], f"unix:path={runtime_dir / 'bus'}")
        self.assertEqual(environment["XDG_SESSION_TYPE"], "wayland")

    def test_local_x11_display_candidates_ignore_invalid_display_and_use_sockets(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            socket_dir = Path(tmpdir)
            (socket_dir / "X0").write_text("", encoding="utf-8")
            (socket_dir / "X2").write_text("", encoding="utf-8")

            candidates = app.local_x11_display_candidates({"DISPLAY": "remotehost:10.0"}, x11_socket_dir=socket_dir)

        self.assertEqual(candidates[:3], [":0", ":2", ":1"])

    def test_run_nvidia_settings_retries_alternate_display_and_xauthority(self) -> None:
        original_nvidia_environment = app.nvidia_environment
        original_variants = app.nvidia_environment_variants
        original_run_process = app.run_process

        attempts: list[tuple[str, str]] = []

        try:
            app.nvidia_environment = lambda: {"DISPLAY": ":9", "XAUTHORITY": "/stale", "PATH": os.environ.get("PATH", "")}
            app.nvidia_environment_variants = lambda env: [
                {**env, "DISPLAY": ":9", "XAUTHORITY": "/stale"},
                {**env, "DISPLAY": ":0", "XAUTHORITY": "/live"},
            ]

            def fake_run_process(command, env=None):
                attempts.append((str(env.get("DISPLAY") or ""), str(env.get("XAUTHORITY") or "")))
                if env.get("DISPLAY") == ":0" and env.get("XAUTHORITY") == "/live":
                    return app.subprocess.CompletedProcess(command, 0, "ok", "")
                return app.subprocess.CompletedProcess(command, 1, "", "display failure")

            app.run_process = fake_run_process
            process = app.run_nvidia_settings(["-q", "fans"], use_sudo=True)
        finally:
            app.nvidia_environment = original_nvidia_environment
            app.nvidia_environment_variants = original_variants
            app.run_process = original_run_process

        self.assertIsNotNone(process)
        self.assertEqual(process.returncode, 0)
        self.assertEqual(attempts, [(":9", "/stale"), (":0", "/live")])

    def test_parse_socket_address_handles_ipv4_ipv6_and_wildcards(self) -> None:
        self.assertEqual(app.parse_socket_address("127.0.0.1:3580"), ("127.0.0.1", 3580))
        self.assertEqual(app.parse_socket_address("[::1]:22"), ("::1", 22))
        self.assertEqual(app.parse_socket_address("*:53"), ("*", 53))
        self.assertEqual(app.parse_socket_address("0.0.0.0:*"), ("0.0.0.0", None))

    def test_parse_ss_snapshot_line_extracts_socket_and_process_fields(self) -> None:
        parsed = app.parse_ss_snapshot_line(
            'tcp LISTEN 0 4096 127.0.0.1:3580 0.0.0.0:* users:(("python3",pid=4242,fd=7))'
        )

        self.assertEqual(parsed["proto"], "tcp")
        self.assertEqual(parsed["localHost"], "127.0.0.1")
        self.assertEqual(parsed["localPort"], 3580)
        self.assertEqual(parsed["process"], "python3")
        self.assertEqual(parsed["pid"], 4242)

    def test_collect_firewall_summary_prefers_ufw_and_parses_defaults(self) -> None:
        original_which = app.shutil.which
        original_run_process = app.run_process

        try:
            app.shutil.which = lambda command: "/usr/sbin/ufw" if command == "ufw" else None
            app.run_process = lambda command, env=None: app.subprocess.CompletedProcess(
                command,
                0,
                "Status: active\nDefault: deny (incoming), allow (outgoing), disabled (routed)\n",
                "",
            )

            payload = app.collect_firewall_summary()
        finally:
            app.shutil.which = original_which
            app.run_process = original_run_process

        self.assertEqual(payload["backend"], "ufw")
        self.assertTrue(payload["enabled"])
        self.assertEqual(payload["defaultIncoming"], "deny")
        self.assertEqual(payload["defaultOutgoing"], "allow")

    def test_collect_firewalld_summary_detects_fedora_firewall(self) -> None:
        original_which = app.shutil.which
        original_run_process = app.run_process

        try:
            app.shutil.which = lambda command: "/usr/bin/firewall-cmd" if command == "firewall-cmd" else None
            app.run_process = lambda command, env=None: app.subprocess.CompletedProcess(
                command,
                0,
                "running\n",
                "",
            )

            payload = app.collect_firewall_summary()
        finally:
            app.shutil.which = original_which
            app.run_process = original_run_process

        self.assertEqual(payload["backend"], "firewalld")
        self.assertTrue(payload["enabled"])
        self.assertEqual(payload["defaultIncoming"], "unknown")
        self.assertEqual(payload["defaultOutgoing"], "unknown")

    def test_collect_firewalld_summary_handles_stopped_state(self) -> None:
        original_which = app.shutil.which
        original_run_process = app.run_process

        try:
            app.shutil.which = lambda command: "/usr/bin/firewall-cmd" if command == "firewall-cmd" else None
            app.run_process = lambda command, env=None: app.subprocess.CompletedProcess(
                command,
                0,
                "not running\n",
                "",
            )

            payload = app.collect_firewall_summary()
        finally:
            app.shutil.which = original_which
            app.run_process = original_run_process

        self.assertEqual(payload["backend"], "firewalld")
        self.assertFalse(payload["enabled"])

    def test_install_widget_renders_service_for_current_checkout(self) -> None:
        repo_root = Path(__file__).resolve().parent.parent
        service_path_parts = (".config", "systemd", "user", "linux-status-dashboard.service")

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            home_dir = root / "home"
            bin_dir = root / "bin"
            home_dir.mkdir(parents=True)
            bin_dir.mkdir(parents=True)

            self.create_stub_command(bin_dir, "systemctl")
            self.create_stub_command(bin_dir, "pkill")
            self.create_stub_command(bin_dir, "kpackagetool6")

            env = os.environ.copy()
            env["HOME"] = str(home_dir)
            env["PATH"] = f"{bin_dir}:{env.get('PATH', '')}"

            process = subprocess.run(
                ["bash", "./install-widget.sh"],
                cwd=repo_root,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(process.returncode, 0, msg=f"stdout:\n{process.stdout}\nstderr:\n{process.stderr}")

            service_path = home_dir.joinpath(*service_path_parts)
            self.assertTrue(service_path.exists())

            service_text = service_path.read_text(encoding="utf-8")
            python_bin = shutil.which("python3")

            self.assertIsNotNone(python_bin)
            self.assertIn(f"WorkingDirectory={repo_root}", service_text)
            self.assertIn(f"ExecStart={python_bin} -u {repo_root}/app.py", service_text)

    def test_uninstall_widget_removes_rendered_user_service(self) -> None:
        repo_root = Path(__file__).resolve().parent.parent
        service_path_parts = (".config", "systemd", "user", "linux-status-dashboard.service")

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            home_dir = root / "home"
            bin_dir = root / "bin"
            service_path = home_dir.joinpath(*service_path_parts)
            home_dir.mkdir(parents=True)
            bin_dir.mkdir(parents=True)
            service_path.parent.mkdir(parents=True, exist_ok=True)
            service_path.write_text("[Unit]\nDescription=test\n", encoding="utf-8")

            self.create_stub_command(bin_dir, "systemctl")
            self.create_stub_command(bin_dir, "kpackagetool6")

            env = os.environ.copy()
            env["HOME"] = str(home_dir)
            env["PATH"] = f"{bin_dir}:{env.get('PATH', '')}"

            process = subprocess.run(
                ["bash", "./uninstall-widget.sh"],
                cwd=repo_root,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(process.returncode, 0, msg=f"stdout:\n{process.stdout}\nstderr:\n{process.stderr}")
            self.assertFalse(service_path.exists())

    def test_build_host_overview_payload_uses_cache_and_reports_network_visible_risk(self) -> None:
        original_collect_host_identity = app.collect_host_identity
        original_collect_network_exposure = app.collect_network_exposure
        original_collect_firewall_summary = app.collect_firewall_summary
        calls = {"identity": 0, "network": 0, "firewall": 0}

        def fake_identity():
            calls["identity"] += 1
            return {
                "state": "ok",
                "summary": "workstation • Fedora 42 • kernel 6.8.9",
                "hostname": "workstation",
                "fqdn": "workstation.local",
                "sessionType": "wayland",
                "uptimeHuman": "1h 0m 0s",
                "os": {"prettyName": "Fedora 42", "id": "fedora", "versionId": "42"},
                "kernel": {"release": "6.8.9", "arch": "x86_64"},
                "addresses": [{"family": "ipv4", "value": "192.168.1.12", "scope": "private"}],
                "error": "",
                "notes": [],
            }

        def fake_network():
            calls["network"] += 1
            return {
                "state": "ok",
                "summary": "2 listeners • 1 local-only • 1 network-visible • 3 established",
                "counts": {
                    "listenersTotal": 2,
                    "localOnly": 1,
                    "networkVisible": 1,
                    "unknown": 0,
                    "established": 3,
                },
                "listeners": [],
                "connections": [],
                "error": "",
                "notes": [],
            }

        def fake_firewall():
            calls["firewall"] += 1
            return {
                "state": "ok",
                "summary": "UFW active • default incoming deny",
                "backend": "ufw",
                "enabled": True,
                "defaultIncoming": "deny",
                "defaultOutgoing": "allow",
                "error": "",
                "notes": [],
            }

        try:
            app.collect_host_identity = fake_identity
            app.collect_network_exposure = fake_network
            app.collect_firewall_summary = fake_firewall

            payload_a = app.build_host_overview_payload(now=100)
            payload_b = app.build_host_overview_payload(now=110)
        finally:
            app.collect_host_identity = original_collect_host_identity
            app.collect_network_exposure = original_collect_network_exposure
            app.collect_firewall_summary = original_collect_firewall_summary

        self.assertEqual(calls, {"identity": 1, "network": 1, "firewall": 1})
        self.assertEqual(payload_a["overall"]["risk"], "lan_visible")
        self.assertFalse(payload_a["meta"]["cached"])
        self.assertTrue(payload_b["meta"]["cached"])
        self.assertEqual(payload_b["meta"]["cacheAgeSeconds"], 10)

    def test_build_ping_payload_uses_cache_and_unavailable_fallback(self) -> None:
        original_which = app.shutil.which
        original_probe_ping_target = app.probe_ping_target

        try:
            app.shutil.which = lambda command: "/usr/bin/ping" if command == "ping" else None
            calls = []
            app.probe_ping_target = lambda host, timeout_seconds=1: calls.append(host) or {
                "reachable": True,
                "status": "reachable",
                "latencyMs": 0.5,
                "error": "",
            }

            payload_a = app.build_ping_payload({"ping": {"targets": [{"label": "Loopback", "host": "127.0.0.1"}], "cacheSeconds": 30}}, now=100)
            payload_b = app.build_ping_payload({"ping": {"targets": [{"label": "Loopback", "host": "127.0.0.1"}], "cacheSeconds": 30}}, now=110)

            app.shutil.which = lambda command: None
            app._ping_cache = None
            payload_c = app.build_ping_payload({"ping": {"targets": [{"label": "Loopback", "host": "127.0.0.1"}], "cacheSeconds": 30}}, now=200)
        finally:
            app.shutil.which = original_which
            app.probe_ping_target = original_probe_ping_target

        self.assertEqual(calls, ["127.0.0.1"])
        self.assertFalse(payload_a["cached"])
        self.assertTrue(payload_b["cached"])
        self.assertFalse(payload_c["available"])
        self.assertEqual(payload_c["targets"][0]["status"], "unavailable")

    def test_build_cpu_thermal_payload_prefers_package_and_extracts_cores(self) -> None:
        payload = app.build_cpu_thermal_payload(
            [
                {"category": "CPU", "label": "Tctl", "chip": "k10temp-pci-00c3", "value": 74.5},
                {"category": "CPU", "label": "Core 0", "chip": "k10temp-pci-00c3", "value": 68.0},
                {"category": "CPU", "label": "Core 1", "chip": "k10temp-pci-00c3", "value": 69.0},
                {"category": "GPU", "label": "GPU Core", "chip": "RTX", "value": 55.0},
            ]
        )

        self.assertTrue(payload["available"])
        self.assertEqual(payload["package"]["label"], "Tctl")
        self.assertEqual([row["core"] for row in payload["cores"]], [0, 1])
        self.assertEqual(payload["averageCoreCelsius"], 68.5)

    def test_build_system_health_penalizes_alerts_ping_and_curve_failure(self) -> None:
        health = app.build_system_health(
            {"loadAverage": [12.0, 8.0, 4.0], "cpuCount": 4},
            {"totalPercent": 97.0},
            {"ram": {"percent": 93.0}},
            [{"mountpoint": "/", "percent": 96}],
            {"package": {"label": "Tctl", "value": 91.0}, "available": True},
            [{"source": "cpu_temp", "severity": "critical", "message": "CPU temperature is 91.0°C."}],
            {"available": True, "mode": "curve", "curveService": {"exists": True, "active": False}, "readOnly": False},
            {"available": True, "summary": {"count": 1, "reachable": 0, "unreachable": 1}},
        )

        self.assertLess(health["score"], 55)
        self.assertEqual(health["status"], "critical")
        self.assertTrue(any(factor["key"] == "ping" and factor["impact"] < 0 for factor in health["factors"]))

    def test_build_metric_history_sample_aggregates_current_metrics(self) -> None:
        sample = app.build_metric_history_sample(
            123,
            {"totalPercent": 12.5},
            {"ram": {"percent": 66.2}},
            [
                {"rxBytesPerSecond": 100.0, "txBytesPerSecond": 40.0},
                {"rxBytesPerSecond": 50.0, "txBytesPerSecond": 10.0},
            ],
            [{"readBytesPerSecond": 512.0, "writeBytesPerSecond": 1024.0}],
            [{"temperature": 64}],
            [{"rpm": 1200}, {"rpm": 1400}],
            {"summaryTarget": 60, "mode": "manual", "profile": "balanced"},
        )

        self.assertEqual(sample["networkRxBytesPerSecond"], 150.0)
        self.assertEqual(sample["networkTxBytesPerSecond"], 50.0)
        self.assertEqual(sample["diskReadBytesPerSecond"], 512.0)
        self.assertEqual(sample["diskWriteBytesPerSecond"], 1024.0)
        self.assertEqual(sample["fanMaxRpm"], 1400)
        self.assertEqual(sample["fanTargetPercent"], 60)
        self.assertEqual(sample["fanProfile"], "balanced")

    def test_build_alert_records_include_runtime_fan_failures_and_recovery(self) -> None:
        config = app.default_config()

        app.record_runtime_alert(
            "fan_write_failure",
            "critical",
            "GPU fan write failed: permission denied",
            recovery_message="GPU fan write path recovered.",
        )
        active_records = app.build_alert_records({"ram": {"percent": 0}}, [], [], [], config)

        self.assertIn(
            {
                "source": "fan_write_failure",
                "severity": "critical",
                "value": None,
                "message": "GPU fan write failed: permission denied",
            },
            active_records,
        )

        app.clear_runtime_alert("fan_write_failure", "GPU fan write path recovered.")
        recovery_records = app.build_alert_records({"ram": {"percent": 0}}, [], [], [], config)

        self.assertIn(
            {
                "source": "fan_write_failure",
                "severity": "normal",
                "value": None,
                "message": "GPU fan write path recovered.",
            },
            recovery_records,
        )

    def test_process_alert_records_suppresses_duplicate_warning_inside_cooldown(self) -> None:
        original_load_config = app.load_config
        original_append_audit_log = app.append_audit_log
        original_notify_alert = app.notify_alert
        original_time = app.time.time
        audits = []
        notifications = []
        timestamps = iter([100, 110, 120])

        try:
            app.load_config = lambda: {"alerts": {"cooldownSeconds": 300}}
            app.append_audit_log = lambda actor, action, result, message, payload=None: audits.append(
                {"actor": actor, "action": action, "result": result, "message": message, "payload": payload or {}}
            )
            app.notify_alert = lambda summary, body, urgency: notifications.append(
                {"summary": summary, "body": body, "urgency": urgency}
            )
            app.time.time = lambda: next(timestamps)

            app.process_alert_records([
                {"source": "gpu_temp", "severity": "warning", "message": "GPU temperature is 85C.", "value": 85}
            ])
            app.process_alert_records([
                {"source": "gpu_temp", "severity": "normal", "message": "GPU temperature is 79C.", "value": 79}
            ])
            app.process_alert_records([
                {"source": "gpu_temp", "severity": "warning", "message": "GPU temperature is 85C.", "value": 85}
            ])
        finally:
            app.load_config = original_load_config
            app.append_audit_log = original_append_audit_log
            app.notify_alert = original_notify_alert
            app.time.time = original_time

        self.assertEqual([entry["result"] for entry in audits].count("warning"), 1)
        self.assertEqual([entry["urgency"] for entry in notifications].count("normal"), 1)

    def test_collect_diagnostics_returns_safe_fallbacks(self) -> None:
        original_load_config = app.load_config
        original_collect_watched_ports = app.collect_watched_ports
        original_collect_developer_services = app.collect_developer_services
        original_query_nvidia_fan_control = app.query_nvidia_fan_control
        original_inspect_config_state = app.inspect_config_state
        original_probe_tcp_port = app.probe_tcp_port
        original_detect_port_owner = app.detect_port_owner
        original_read_recent_audit_entries = app.read_recent_audit_entries
        original_read_recent_fan_events = app.read_recent_fan_events
        original_collect_recent_service_logs = app.collect_recent_service_logs
        original_which = app.shutil.which

        try:
            app.load_config = lambda: app.default_config()
            app.collect_watched_ports = lambda config: {"watched": [], "summary": {"count": 0, "open": 0, "closed": 0}}
            app.collect_developer_services = lambda rows: {
                "services": [
                    {
                        "id": "linux-status-dashboard",
                        "label": "Linux Status Dashboard",
                        "status": "active",
                        "active": True,
                        "detected": True,
                        "scope": "user",
                        "unit": "linux-status-dashboard.service",
                        "detail": "running",
                        "portOpen": True,
                        "ports": ["127.0.0.1:3580"],
                    }
                ],
                "summary": {"count": 1, "active": 1, "inactive": 0},
            }
            app.query_nvidia_fan_control = lambda config=None: {
                "available": False,
                "writeAllowed": False,
                "readOnlyReason": "sudo unavailable",
                "mode": "unavailable",
                "curveService": {"exists": False, "active": False},
                "fanIds": [],
            }
            app.inspect_config_state = lambda: {
                "path": "/tmp/config.json",
                "exists": False,
                "validJson": False,
                "sanitized": True,
                "error": "",
            }
            app.probe_tcp_port = lambda host, port, timeout_seconds=0.15: {
                "open": True,
                "status": "open",
                "latencyMs": 1.1,
                "error": "",
            }
            app.detect_port_owner = lambda port: "LISTEN 0 128 127.0.0.1:3580"
            app.read_recent_audit_entries = lambda limit=8: [{"action": "fan_mode_change", "result": "failure"}]
            app.read_recent_fan_events = lambda limit=6: []
            app.collect_recent_service_logs = lambda rows, limit=app.SERVICE_LOG_LINE_LIMIT: [
                {
                    "serviceId": "linux-status-dashboard",
                    "label": "Linux Status Dashboard",
                    "unit": "linux-status-dashboard.service",
                    "scope": "user",
                    "available": False,
                    "error": "journalctl is unavailable.",
                    "lines": [],
                }
            ]
            app.shutil.which = lambda command: None if command == "sensors" else f"/usr/bin/{command}"

            diagnostics = app.collect_diagnostics(port=3580, host="127.0.0.1")
        finally:
            app.load_config = original_load_config
            app.collect_watched_ports = original_collect_watched_ports
            app.collect_developer_services = original_collect_developer_services
            app.query_nvidia_fan_control = original_query_nvidia_fan_control
            app.inspect_config_state = original_inspect_config_state
            app.probe_tcp_port = original_probe_tcp_port
            app.detect_port_owner = original_detect_port_owner
            app.read_recent_audit_entries = original_read_recent_audit_entries
            app.read_recent_fan_events = original_read_recent_fan_events
            app.collect_recent_service_logs = original_collect_recent_service_logs
            app.shutil.which = original_which

        self.assertEqual(diagnostics["health"]["port"], 3580)
        self.assertTrue(diagnostics["health"]["portProbe"]["open"])
        self.assertFalse(diagnostics["commands"]["sensors"]["available"])
        self.assertEqual(diagnostics["serviceLogs"][0]["error"], "journalctl is unavailable.")
        self.assertFalse(diagnostics["config"]["exists"])

    def test_build_process_safety_record_blocks_protected_or_non_owned_processes(self) -> None:
        current_uid = 1000

        protected = app.build_process_safety_record(1, "systemd", 0, current_uid=current_uid)
        foreign = app.build_process_safety_record(4242, "python", 1001, current_uid=current_uid)

        self.assertFalse(protected["allowed"])
        self.assertIn("root-owned system process is protected", protected["reasons"])
        self.assertTrue(protected["protectedName"])
        self.assertFalse(foreign["allowed"])
        self.assertIn("process is not owned by the current dashboard user", foreign["reasons"])

    def test_validate_process_priority_action_rejects_unsafe_payloads(self) -> None:
        with self.assertRaisesRegex(ValueError, "Only the safe"):
            app.validate_process_priority_action({"action": "kill", "pid": 42})

        with self.assertRaisesRegex(ValueError, "valid numeric PID"):
            app.validate_process_priority_action({"action": "lower_priority", "pid": "abc"})

        with self.assertRaisesRegex(ValueError, "between 1 and"):
            app.validate_process_priority_action({"action": "lower_priority", "pid": 42, "increaseBy": 99})

    def test_handle_process_priority_action_blocks_protected_processes(self) -> None:
        original_collect_gpu_process_summary = app.collect_gpu_process_summary
        original_getpriority = app.os.getpriority
        original_setpriority = app.os.setpriority

        with tempfile.TemporaryDirectory() as temp_dir:
            proc_root = Path(temp_dir)
            process_dir = proc_root / "4242"
            process_dir.mkdir()
            (process_dir / "status").write_text(
                "Name:\tplasmashell\nUid:\t1000\t1000\t1000\t1000\nPPid:\t1\nThreads:\t4\nVmRSS:\t2048 kB\nVmSwap:\t0 kB\n",
                encoding="utf-8",
            )
            (process_dir / "cmdline").write_bytes(b"plasmashell\x00--replace\x00")

            called = {"setpriority": False}
            try:
                app.collect_gpu_process_summary = lambda: {}
                app.os.getpriority = lambda which, pid: 0
                app.os.setpriority = lambda which, pid, value: called.__setitem__("setpriority", True)

                ok, status, response = app.handle_process_priority_action(
                    {"action": "lower_priority", "pid": 4242, "increaseBy": 5},
                    proc_root=proc_root,
                    current_uid=1000,
                )
            finally:
                app.collect_gpu_process_summary = original_collect_gpu_process_summary
                app.os.getpriority = original_getpriority
                app.os.setpriority = original_setpriority

        self.assertFalse(ok)
        self.assertEqual(status, app.HTTPStatus.FORBIDDEN)
        self.assertFalse(called["setpriority"])
        self.assertIn("protected process name", response["process"]["safety"]["summary"])

    def test_handle_process_priority_action_lowers_nice_for_owned_process(self) -> None:
        original_collect_gpu_process_summary = app.collect_gpu_process_summary
        original_getpriority = app.os.getpriority
        original_setpriority = app.os.setpriority

        with tempfile.TemporaryDirectory() as temp_dir:
            proc_root = Path(temp_dir)
            process_dir = proc_root / "4242"
            process_dir.mkdir()
            (process_dir / "status").write_text(
                "Name:\tpython\nUid:\t1000\t1000\t1000\t1000\nPPid:\t77\nThreads:\t2\nVmRSS:\t1024 kB\nVmSwap:\t512 kB\nVmSize:\t4096 kB\n",
                encoding="utf-8",
            )
            (process_dir / "cmdline").write_bytes(b"python\x00worker.py\x00")

            nice_state = {"value": 3}
            try:
                app.collect_gpu_process_summary = lambda: {}
                app.os.getpriority = lambda which, pid: nice_state["value"]

                def fake_setpriority(which, pid, value):
                    nice_state["value"] = value

                app.os.setpriority = fake_setpriority

                ok, status, response = app.handle_process_priority_action(
                    {"action": "lower_priority", "pid": 4242, "increaseBy": 5},
                    proc_root=proc_root,
                    current_uid=1000,
                )
            finally:
                app.collect_gpu_process_summary = original_collect_gpu_process_summary
                app.os.getpriority = original_getpriority
                app.os.setpriority = original_setpriority

        self.assertTrue(ok)
        self.assertEqual(status, app.HTTPStatus.OK)
        self.assertEqual(response["process"]["nice"], 8)
        self.assertTrue(response["process"]["safeAction"]["allowed"])
        self.assertIn("local-only safe intervention", response["message"])

    def test_append_metric_history_sample_replaces_fast_duplicate_and_prunes_old(self) -> None:
        app.append_metric_history_sample({"ts": 100, "cpuTotalPercent": 1.0})
        app.append_metric_history_sample({"ts": 100, "cpuTotalPercent": 2.0})
        app.append_metric_history_sample({"ts": 100 + app.METRIC_HISTORY_RETENTION_SECONDS + 1, "cpuTotalPercent": 3.0})

        samples = app.get_metric_history_samples()

        self.assertEqual(len(samples), 1)
        self.assertEqual(samples[0]["cpuTotalPercent"], 3.0)

    def test_read_cpu_governor_returns_dict_with_current_and_available(self) -> None:
        result = app.read_cpu_governor()
        self.assertIn("current", result)
        self.assertIn("available", result)
        self.assertIsInstance(result["available"], list)

    def test_read_cpu_frequency_range_returns_dict_with_min_and_max(self) -> None:
        result = app.read_cpu_frequency_range()
        self.assertIn("minMHz", result)
        self.assertIn("maxMHz", result)

    def test_collect_power_metrics_returns_valid_structure(self) -> None:
        result = app.collect_power_metrics()
        self.assertIn("available", result)
        self.assertIn("summary", result)
        self.assertIn("sources", result)
        self.assertIsInstance(result["sources"], list)

    def test_enrich_disk_with_health_adds_health_field(self) -> None:
        disk = {"device": "sda", "mountpoint": "/", "model": "TestDisk", "fstype": "ext4"}
        enriched = app.enrich_disk_with_health(disk)
        self.assertIn("health", enriched)
        self.assertIsInstance(enriched["health"], dict)

    def test_collect_disk_metrics_includes_device_field(self) -> None:
        disks = app.collect_disk_metrics()
        for disk in disks:
            self.assertIn("device", disk)

    def test_collect_power_metrics_filters_device_scoped_batteries(self) -> None:
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmpdir:
            power_supply_path = Path(tmpdir)
            (power_supply_path / "BAT1").mkdir()
            (power_supply_path / "BAT1" / "type").write_text("Battery\n")
            (power_supply_path / "BAT1" / "present").write_text("1\n")
            (power_supply_path / "BAT1" / "status").write_text("Discharging\n")
            (power_supply_path / "BAT1" / "capacity").write_text("80\n")
            (power_supply_path / "BAT1" / "scope").write_text("System\n")

            (power_supply_path / "headset_battery").mkdir()
            (power_supply_path / "headset_battery" / "type").write_text("Battery\n")
            (power_supply_path / "headset_battery" / "present").write_text("1\n")
            (power_supply_path / "headset_battery" / "status").write_text("Discharging\n")
            (power_supply_path / "headset_battery" / "capacity").write_text("50\n")
            (power_supply_path / "headset_battery" / "scope").write_text("Device\n")

            original_path = app.Path
            try:
                app.Path = lambda p: power_supply_path if p == "/sys/class/power_supply" else original_path(p)
                result = app.collect_power_metrics()
                self.assertTrue(result["available"])
                source_names = [s["name"] for s in result["sources"]]
                self.assertIn("BAT1", source_names)
                self.assertNotIn("headset_battery", source_names)
            finally:
                app.Path = original_path

    def test_collect_power_metrics_unavailable_when_only_device_batteries(self) -> None:
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmpdir:
            power_supply_path = Path(tmpdir)
            (power_supply_path / "headset_battery").mkdir()
            (power_supply_path / "headset_battery" / "type").write_text("Battery\n")
            (power_supply_path / "headset_battery" / "present").write_text("1\n")
            (power_supply_path / "headset_battery" / "status").write_text("Discharging\n")
            (power_supply_path / "headset_battery" / "capacity").write_text("50\n")
            (power_supply_path / "headset_battery" / "scope").write_text("Device\n")

            original_path = app.Path
            try:
                app.Path = lambda p: power_supply_path if p == "/sys/class/power_supply" else original_path(p)
                result = app.collect_power_metrics()
                self.assertFalse(result["available"])
                self.assertEqual(result["sources"], [])
            finally:
                app.Path = original_path

    def test_collect_cpu_metrics_includes_governor_and_frequency_range(self) -> None:
        cpu = app.collect_cpu_metrics()
        self.assertIn("governor", cpu)
        self.assertIn("availableGovernors", cpu)
        self.assertIn("frequencyRange", cpu)
        self.assertIsInstance(cpu["frequencyRange"], dict)

    def test_collect_metrics_includes_power_payload(self) -> None:
        original_collect_watched_ports = app.collect_watched_ports
        original_collect_developer_services = app.collect_developer_services
        original_build_heartbeat_payload = app.build_heartbeat_payload
        original_collect_memory_metrics = app.collect_memory_metrics
        original_collect_sensor_metrics = app.collect_sensor_metrics
        original_collect_gpu_metrics = app.collect_gpu_metrics
        original_collect_gpu_process_metrics = app.collect_gpu_process_metrics
        original_collect_disk_metrics = app.collect_disk_metrics
        original_collect_disk_io_metrics = app.collect_disk_io_metrics
        original_collect_process_swap_metrics = app.collect_process_swap_metrics
        original_build_gpu_process_summary_by_pid = app.build_gpu_process_summary_by_pid
        original_collect_top_processes = app.collect_top_processes
        original_collect_cpu_metrics = app.collect_cpu_metrics
        original_collect_network_metrics = app.collect_network_metrics
        original_read_uptime_seconds = app.read_uptime_seconds
        original_build_alert_records = app.build_alert_records
        original_process_alert_records = app.process_alert_records
        original_query_nvidia_fan_control = app.query_nvidia_fan_control
        original_build_ping_payload = app.build_ping_payload
        original_read_recent_audit_entries = app.read_recent_audit_entries
        original_append_metric_history_sample = app.append_metric_history_sample
        original_getloadavg = app.os.getloadavg

        temp_dir_context = tempfile.TemporaryDirectory()
        try:
            self.configure_storage_paths(Path(temp_dir_context.name))
            app.collect_watched_ports = lambda config: {"watched": [], "summary": {"count": 0, "open": 0, "closed": 0}}
            app.collect_developer_services = lambda rows: {"services": [], "summary": {"count": 0, "active": 0, "inactive": 0}}
            app.build_heartbeat_payload = lambda now=None: {"timestamp": 0, "entries": [], "summary": {"count": 0, "fresh": 0, "stale": 0, "error": 0, "warn": 0}}
            app.collect_memory_metrics = lambda: {"ram": {"percent": 0}, "swap": {"percent": 0}}
            app.collect_sensor_metrics = lambda: ([], [], [])
            app.collect_gpu_metrics = lambda: ([], [], [])
            app.collect_gpu_process_metrics = lambda gpu_metrics: ([], [])
            app.collect_disk_metrics = lambda: []
            app.collect_disk_io_metrics = lambda: []
            app.collect_process_swap_metrics = lambda limit=None: []
            app.build_gpu_process_summary_by_pid = lambda rows: {}
            app.collect_top_processes = lambda swap_by_pid=None, gpu_by_pid=None: []
            app.collect_cpu_metrics = lambda: {"totalPercent": 0, "perCorePercent": [], "frequencyMHz": None, "sampleAgeSeconds": 0, "governor": "powersave", "availableGovernors": ["powersave", "performance"], "frequencyRange": {"minMHz": 800, "maxMHz": 3600}}
            app.collect_network_metrics = lambda: []
            app.read_uptime_seconds = lambda: 0.0
            app.build_alert_records = lambda memory, disks, temperatures, gpu_metrics, config: []
            app.process_alert_records = lambda records: (["No immediate pressure detected. Metrics are within a normal range."], [])
            app.query_nvidia_fan_control = lambda config=None: {"available": False, "supported": False, "reason": "", "fanIds": [], "targets": [], "writeAllowed": False, "readOnly": True, "readOnlyReason": "", "mode": "unavailable", "curveService": {"exists": False, "active": False, "subState": "dead", "unitFileState": "disabled"}, "profile": "balanced", "profileLabel": "Balanced", "availableProfiles": [], "manualSpeed": 60, "safeRange": {"min": 35, "max": 90}, "advancedRange": {"min": 25, "max": 100}, "speedRange": {"min": 35, "max": 90}}
            app.build_ping_payload = lambda config, now=None: {"available": False, "targets": [], "summary": {"count": 0, "reachable": 0, "unreachable": 0, "unknown": 0, "status": "unavailable"}, "checkedAt": 0, "nextRefreshAt": 30, "cacheAgeSeconds": 0, "cacheTtlSeconds": 30, "cached": False, "command": ""}
            app.read_recent_audit_entries = lambda limit=12: []
            app.append_metric_history_sample = lambda sample: None
            app.os.getloadavg = lambda: (0.0, 0.0, 0.0)

            payload = app.collect_metrics()
        finally:
            temp_dir_context.cleanup()
            app.collect_watched_ports = original_collect_watched_ports
            app.collect_developer_services = original_collect_developer_services
            app.build_heartbeat_payload = original_build_heartbeat_payload
            app.collect_memory_metrics = original_collect_memory_metrics
            app.collect_sensor_metrics = original_collect_sensor_metrics
            app.collect_gpu_metrics = original_collect_gpu_metrics
            app.collect_gpu_process_metrics = original_collect_gpu_process_metrics
            app.collect_disk_metrics = original_collect_disk_metrics
            app.collect_disk_io_metrics = original_collect_disk_io_metrics
            app.collect_process_swap_metrics = original_collect_process_swap_metrics
            app.build_gpu_process_summary_by_pid = original_build_gpu_process_summary_by_pid
            app.collect_top_processes = original_collect_top_processes
            app.collect_cpu_metrics = original_collect_cpu_metrics
            app.collect_network_metrics = original_collect_network_metrics
            app.read_uptime_seconds = original_read_uptime_seconds
            app.build_alert_records = original_build_alert_records
            app.process_alert_records = original_process_alert_records
            app.query_nvidia_fan_control = original_query_nvidia_fan_control
            app.build_ping_payload = original_build_ping_payload
            app.read_recent_audit_entries = original_read_recent_audit_entries
            app.append_metric_history_sample = original_append_metric_history_sample
            app.os.getloadavg = original_getloadavg

        self.assertIn("power", payload)
        self.assertIn("governor", payload["cpu"])
        self.assertIn("availableGovernors", payload["cpu"])
        self.assertIn("frequencyRange", payload["cpu"])

    def test_normalize_partition_to_whole_disk_nvme(self) -> None:
        self.assertEqual(app.normalize_partition_to_whole_disk("nvme1n1p2"), "nvme1n1")
        self.assertEqual(app.normalize_partition_to_whole_disk("nvme0n1p1"), "nvme0n1")
        self.assertEqual(app.normalize_partition_to_whole_disk("nvme2n1p3"), "nvme2n1")

    def test_normalize_partition_to_whole_disk_sata(self) -> None:
        self.assertEqual(app.normalize_partition_to_whole_disk("sda2"), "sda")
        self.assertEqual(app.normalize_partition_to_whole_disk("sdb1"), "sdb")
        self.assertEqual(app.normalize_partition_to_whole_disk("sdc3"), "sdc")

    def test_normalize_partition_to_whole_disk_mmc(self) -> None:
        self.assertEqual(app.normalize_partition_to_whole_disk("mmcblk0p1"), "mmcblk0")
        self.assertEqual(app.normalize_partition_to_whole_disk("mmcblk1p2"), "mmcblk1")

    def test_normalize_partition_to_whole_disk_with_dev_prefix(self) -> None:
        self.assertEqual(app.normalize_partition_to_whole_disk("/dev/nvme1n1p2"), "nvme1n1")
        self.assertEqual(app.normalize_partition_to_whole_disk("/dev/sda2"), "sda")

    def test_normalize_partition_to_whole_disk_whole_disk_passthrough(self) -> None:
        self.assertEqual(app.normalize_partition_to_whole_disk("nvme1n1"), "nvme1n1")
        self.assertEqual(app.normalize_partition_to_whole_disk("sda"), "sda")
        self.assertEqual(app.normalize_partition_to_whole_disk("mmcblk0"), "mmcblk0")
        self.assertEqual(app.normalize_partition_to_whole_disk(""), "")

    def test_read_storage_health_returns_valid_structure(self) -> None:
        result = app.read_storage_health("nonexistent_device")
        self.assertIn("available", result)
        self.assertIn("health", result)
        self.assertIn("temperature", result)
        self.assertIn("percentageUsed", result)
        self.assertIn("criticalWarning", result)
        self.assertFalse(result["available"])

    def test_enrich_disk_with_health_normalizes_partition(self) -> None:
        app._storage_health_cache.clear()
        app._storage_health_cache["nvme1n1"] = {
            "available": True,
            "health": "healthy",
            "temperature": 45,
            "percentageUsed": 5,
            "criticalWarning": 0,
            "_cachedAt": 9999999999,
        }
        disk = {"device": "/dev/nvme1n1p2", "mountpoint": "/", "model": "TestNVMe", "fstype": "ext4"}
        enriched = app.enrich_disk_with_health(disk)
        self.assertIn("health", enriched)
        self.assertTrue(enriched["health"]["available"])
        self.assertEqual(enriched["health"]["health"], "healthy")

    def test_read_storage_health_includes_reason_field(self) -> None:
        result = app.read_storage_health("nonexistent_device")
        self.assertIn("reason", result)
        self.assertIsInstance(result["reason"], str)

    def test_read_storage_health_parses_json_on_nonzero_exit_code(self) -> None:
        original_run_process = app.run_process

        try:
            app.run_process = lambda command, env=None: app.subprocess.CompletedProcess(
                command,
                1,
                '{"error": {"string": "Permission denied"}, "smart_capability": "Unknown"}',
                "",
            )
            result = app.read_storage_health("nvme0n1")
            self.assertFalse(result["available"])
            self.assertIn("reason", result)
            self.assertIn("Permission denied", result["reason"])
        finally:
            app.run_process = original_run_process

    def test_read_storage_health_extracts_nvme_health_from_json(self) -> None:
        original_run_process = app.run_process

        try:
            app.run_process = lambda command, env=None: app.subprocess.CompletedProcess(
                command,
                0,
                '{"nvme_smart_health": {"temperature": 42, "percentage_used": 3, "critical_warning": 0}, "smart_status": {"passed": true}}',
                "",
            )
            result = app.read_storage_health("nvme0n1")
            self.assertTrue(result["available"])
            self.assertEqual(result["health"], "healthy")
            self.assertEqual(result["temperature"], 42)
            self.assertEqual(result["percentageUsed"], 3)
            self.assertIn("reason", result)
        finally:
            app.run_process = original_run_process

    def test_enrich_disk_with_health_preserves_reason_when_unavailable(self) -> None:
        original_run_process = app.run_process

        try:
            app._storage_health_cache.clear()
            app.run_process = lambda command, env=None: app.subprocess.CompletedProcess(
                command,
                1,
                '{"error": {"string": "Permission denied"}, "smart_capability": "Unknown"}',
                "",
            )
            disk = {"device": "/dev/sda", "mountpoint": "/", "model": "TestDisk", "fstype": "ext4"}
            enriched = app.enrich_disk_with_health(disk)
            self.assertIn("health", enriched)
            self.assertFalse(enriched["health"]["available"])
            self.assertIn("reason", enriched["health"])
            self.assertIn("Permission denied", enriched["health"]["reason"])
        finally:
            app.run_process = original_run_process

    def test_validate_service_action_payload_rejects_empty_service_id(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            app.validate_service_action_payload({})
        self.assertIn("serviceId", str(ctx.exception))

    def test_validate_service_action_payload_rejects_unknown_service(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            app.validate_service_action_payload({"serviceId": "unknown-service", "action": "restart"})
        self.assertIn("allowlist", str(ctx.exception))

    def test_validate_service_action_payload_rejects_disallowed_action(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            app.validate_service_action_payload({"serviceId": "nvidia-fan-curve", "action": "stop"})
        self.assertIn("Allowed", str(ctx.exception))

    def test_validate_service_action_payload_accepts_valid_payload(self) -> None:
        service_id, action = app.validate_service_action_payload({"serviceId": "nvidia-fan-curve", "action": "RESTART"})
        self.assertEqual(service_id, "nvidia-fan-curve")
        self.assertEqual(action, "restart")

    def test_collect_developer_services_includes_safe_action_metadata(self) -> None:
        original_systemctl_show = app.systemctl_show
        try:
            app.systemctl_show = lambda service_name, properties, scope="system": {
                "LoadState": "loaded",
                "ActiveState": "active",
                "SubState": "running",
                "UnitFileState": "enabled",
            }
            result = app.collect_developer_services([])
        finally:
            app.systemctl_show = original_systemctl_show

        services = result["services"]
        fan_curve = next((s for s in services if s["id"] == "nvidia-fan-curve"), None)
        self.assertIsNotNone(fan_curve)
        self.assertTrue(fan_curve["safeAction"]["allowed"])
        self.assertEqual(fan_curve["safeAction"]["actions"], ["restart"])

        dashboard_service = next((s for s in services if s["id"] == "linux-status-dashboard"), None)
        self.assertIsNotNone(dashboard_service)
        self.assertFalse(dashboard_service["safeAction"]["allowed"])
        self.assertEqual(dashboard_service["safeAction"]["actions"], [])

    def test_handle_service_action_restarts_allowlisted_user_service(self) -> None:
        original_systemctl_user_show = app.systemctl_user_show
        original_run_process = app.run_process
        original_load_config = app.load_config
        original_collect_watched_ports = app.collect_watched_ports
        original_collect_developer_services = app.collect_developer_services
        original_append_audit_log = app.append_audit_log
        audits = []

        try:
            app.systemctl_user_show = lambda service_name, properties: {
                "LoadState": "loaded",
                "ActiveState": "active",
                "SubState": "running",
                "UnitFileState": "enabled",
            }
            app.run_process = lambda command, env=None: app.subprocess.CompletedProcess(command, 0, "", "")
            app.load_config = lambda: app.default_config()
            app.collect_watched_ports = lambda config: {"watched": [], "summary": {"count": 0, "open": 0, "closed": 0}}
            app.collect_developer_services = lambda rows: {
                "services": [{"id": "nvidia-fan-curve", "label": "NVIDIA Fan Curve", "status": "active", "safeAction": {"allowed": True, "actions": ["restart"], "serviceId": "nvidia-fan-curve", "label": "NVIDIA Fan Curve"}}],
                "summary": {"count": 1, "active": 1, "inactive": 0},
            }
            app.append_audit_log = lambda actor, action, result, message, payload=None: audits.append(
                {"actor": actor, "action": action, "result": result, "message": message, "payload": payload or {}}
            )

            ok, status, response = app.handle_service_action({"serviceId": "nvidia-fan-curve", "action": "restart"})
        finally:
            app.systemctl_user_show = original_systemctl_user_show
            app.run_process = original_run_process
            app.load_config = original_load_config
            app.collect_watched_ports = original_collect_watched_ports
            app.collect_developer_services = original_collect_developer_services
            app.append_audit_log = original_append_audit_log

        self.assertTrue(ok)
        self.assertEqual(status, app.HTTPStatus.OK)
        self.assertEqual(response["service"]["id"], "nvidia-fan-curve")
        self.assertEqual(audits[-1]["result"], "success")

    def test_handle_service_action_blocks_missing_user_service(self) -> None:
        original_systemctl_user_show = app.systemctl_user_show
        try:
            app.systemctl_user_show = lambda service_name, properties: {"LoadState": "not-found"}
            ok, status, response = app.handle_service_action({"serviceId": "nvidia-fan-curve", "action": "restart"})
        finally:
            app.systemctl_user_show = original_systemctl_user_show

        self.assertFalse(ok)
        self.assertEqual(status, app.HTTPStatus.CONFLICT)
        self.assertIn("not installed", response.get("message", ""))

    def test_sanitize_config_normalizes_automation_contract(self) -> None:
        config = app.sanitize_config({"automation": {"fanCurveSelfHeal": {"enabled": 0, "cooldownSeconds": 999999}}})

        self.assertFalse(config["automation"]["fanCurveSelfHeal"]["enabled"])
        self.assertEqual(config["automation"]["fanCurveSelfHeal"]["cooldownSeconds"], app.AUTOMATION_MAX_COOLDOWN_SECONDS)

    def test_build_automation_payload_disabled(self) -> None:
        config = app.default_config()
        config["automation"]["fanCurveSelfHeal"]["enabled"] = False
        with app.AUTOMATION_LOCK:
            app._automation_rules_state["fanCurveSelfHeal"] = app.automation_rule_state_defaults()
            app._automation_rules_state["fanCurveSelfHeal"]["lastResult"] = "disabled"
            app._automation_rules_state["fanCurveSelfHeal"]["lastMessage"] = "Fan-curve self-heal is disabled."
        payload = app.build_automation_payload(
            config,
            now=100,
        )

        self.assertEqual(payload["rules"][0]["status"], "disabled")

    def test_evaluate_automation_rules_waits_for_threshold(self) -> None:
        config = app.default_config()
        fan_control = {"mode": "curve", "curveService": {"exists": True, "active": False}}
        triggered_a = app.evaluate_automation_rules(config, fan_control, [{"temperature": 85}], now=100)
        triggered_b = app.evaluate_automation_rules(config, fan_control, [{"temperature": 85}], now=101)
        payload = app.build_automation_payload(config, now=101)

        self.assertFalse(triggered_a)
        self.assertFalse(triggered_b)
        self.assertEqual(payload["rules"][0]["status"], "watching")
        self.assertEqual(payload["rules"][0]["consecutiveHits"], 2)

    def test_evaluate_automation_rules_triggers_restart_after_threshold(self) -> None:
        original_handle_service_action = app.handle_service_action
        try:
            calls = []
            app.handle_service_action = lambda payload: (calls.append(payload) or True, app.HTTPStatus.OK, {"ok": True, "message": "restarted"})
            config = app.default_config()
            fan_control = {"mode": "curve", "curveService": {"exists": True, "active": False}}
            app.evaluate_automation_rules(config, fan_control, [{"temperature": 85}], now=100)
            app.evaluate_automation_rules(config, fan_control, [{"temperature": 85}], now=101)
            triggered = app.evaluate_automation_rules(config, fan_control, [{"temperature": 85}], now=102)
            payload = app.build_automation_payload(config, now=102)
        finally:
            app.handle_service_action = original_handle_service_action

        self.assertTrue(triggered)
        self.assertEqual(calls[-1], {"serviceId": "nvidia-fan-curve", "action": "restart"})
        self.assertEqual(payload["rules"][0]["status"], "triggered")

    def test_build_automation_payload_reflects_healthy_state(self) -> None:
        config = app.default_config()
        triggered = app.evaluate_automation_rules(
            config,
            {"mode": "curve", "curveService": {"exists": True, "active": True}},
            [{"temperature": 60}],
            now=100,
        )

        self.assertFalse(triggered)
        payload = app.build_automation_payload(config, now=100)
        self.assertEqual(payload["rules"][0]["status"], "healthy")

    def test_do_post_service_action_rejects_non_local_client(self) -> None:
        payload = b'{"serviceId":"nvidia-fan-curve","action":"restart"}'
        responses = []

        class FakeHeaders:
            def get(self, key, default=None):
                if key == "Content-Length":
                    return str(len(payload))
                return default

        class FakeHandler:
            path = "/api/service-action"
            headers = FakeHeaders()
            rfile = BytesIO(payload)

            def is_local_client(self):
                return False

            def respond_with_json(self, payload, status=app.HTTPStatus.OK):
                responses.append((payload, status))

        app.DashboardHandler.do_POST(FakeHandler())

        self.assertEqual(len(responses), 1)
        body, status = responses[0]
        self.assertEqual(status, app.HTTPStatus.FORBIDDEN)
        self.assertFalse(body["ok"])
        self.assertIn("restricted to localhost", body["message"])

    def test_do_post_fan_control_rejects_non_local_client(self) -> None:
        payload = b'{"mode":"manual","manualSpeed":50}'
        responses = []

        class FakeHeaders:
            def get(self, key, default=None):
                if key == "Content-Length":
                    return str(len(payload))
                return default

        class FakeHandler:
            path = "/api/fan-control"
            headers = FakeHeaders()
            rfile = BytesIO(payload)

            def is_local_client(self):
                return False

            def respond_with_json(self, payload, status=app.HTTPStatus.OK):
                responses.append((payload, status))

        app.DashboardHandler.do_POST(FakeHandler())

        self.assertEqual(len(responses), 1)
        body, status = responses[0]
        self.assertEqual(status, app.HTTPStatus.FORBIDDEN)
        self.assertFalse(body["ok"])
        self.assertIn("restricted to localhost", body["message"])

    def test_do_post_config_rejects_non_local_client(self) -> None:
        payload = b'{"app":{"theme":"default"}}'
        responses = []

        class FakeHeaders:
            def get(self, key, default=None):
                if key == "Content-Length":
                    return str(len(payload))
                return default

        class FakeHandler:
            path = "/api/config"
            headers = FakeHeaders()
            rfile = BytesIO(payload)

            def is_local_client(self):
                return False

            def respond_with_json(self, payload, status=app.HTTPStatus.OK):
                responses.append((payload, status))

        app.DashboardHandler.do_POST(FakeHandler())

        self.assertEqual(len(responses), 1)
        body, status = responses[0]
        self.assertEqual(status, app.HTTPStatus.FORBIDDEN)
        self.assertFalse(body["ok"])
        self.assertIn("restricted to localhost", body["message"])

    def test_evaluate_automation_rules_disk_space_alert(self) -> None:
        config = app.default_config()
        config["automation"]["diskSpaceAlert"]["enabled"] = True
        config["alerts"]["diskCritical"] = 90
        
        # Test disks layout: unhealthy disk with 95% full
        disks = [{"mountpoint": "/", "percent": 95}]
        fan_control = {"mode": "curve", "curveService": {"exists": True, "active": True}}
        
        # Reset state
        with app.AUTOMATION_LOCK:
            app._automation_rules_state["diskSpaceAlert"] = app.automation_rule_state_defaults()

        # Call evaluate rules 3 times to trigger consecutive samples threshold
        app.evaluate_automation_rules(config, fan_control, [{"temperature": 50}], now=100, disks=disks)
        app.evaluate_automation_rules(config, fan_control, [{"temperature": 50}], now=101, disks=disks)
        triggered = app.evaluate_automation_rules(config, fan_control, [{"temperature": 50}], now=102, disks=disks)
        
        payload = app.build_automation_payload(config, now=102)

        self.assertEqual(payload["rules"][1]["status"], "triggered")
        self.assertEqual(payload["rules"][1]["consecutiveHits"], 0)
        self.assertIn("Disk space alert triggered for critical thresholds", payload["rules"][1]["lastMessage"])


    # ===== Phase 2 — Operational Intelligence Pack Tests =====

    def test_build_phase2_alerts_high_disk_generates_warning(self) -> None:
        alerts = app.build_phase2_alerts(
            {"totalPercent": 10},
            {"ram": {"percent": 30}, "swap": {"percent": 5}},
            [{"mountpoint": "/", "percent": 95}],
            [],
            [],
            {"alerts": {"memoryWarning": 90, "memoryCritical": 96, "diskWarning": 92, "diskCritical": 97, "gpuTempWarning": 80, "gpuTempCritical": 87, "cooldownSeconds": 300}},
            {"available": False},
            {"services": []},
            now=1000,
        )
        disk_alerts = [a for a in alerts if a["id"].startswith("high_disk:")]
        self.assertTrue(len(disk_alerts) > 0)
        self.assertIn(disk_alerts[0]["severity"], {"warning", "critical"})
        self.assertEqual(disk_alerts[0]["category"], "storage")

    def test_build_phase2_alerts_high_ram_generates_warning(self) -> None:
        alerts = app.build_phase2_alerts(
            {"totalPercent": 10},
            {"ram": {"percent": 94}, "swap": {"percent": 5}},
            [],
            [],
            [],
            {"alerts": {"memoryWarning": 90, "memoryCritical": 96, "diskWarning": 92, "diskCritical": 97, "gpuTempWarning": 80, "gpuTempCritical": 87, "cooldownSeconds": 300}},
            {"available": False},
            {"services": []},
            now=1000,
        )
        ram_alerts = [a for a in alerts if a["id"] == "high_ram"]
        self.assertTrue(len(ram_alerts) > 0)
        self.assertEqual(ram_alerts[0]["severity"], "warning")
        self.assertIn("RAM", ram_alerts[0]["title"])

    def test_build_phase2_alerts_fan_write_unavailable(self) -> None:
        alerts = app.build_phase2_alerts(
            {"totalPercent": 10},
            {"ram": {"percent": 30}, "swap": {"percent": 5}},
            [],
            [],
            [],
            {"alerts": {"memoryWarning": 90, "memoryCritical": 96, "diskWarning": 92, "diskCritical": 97, "gpuTempWarning": 80, "gpuTempCritical": 87, "cooldownSeconds": 300}},
            {"available": True, "writeAllowed": False, "readOnlyReason": "sudo unavailable"},
            {"services": []},
            now=1000,
        )
        fan_alerts = [a for a in alerts if a["id"] == "fan_write_unavailable"]
        self.assertTrue(len(fan_alerts) > 0)
        self.assertEqual(fan_alerts[0]["severity"], "warning")
        self.assertFalse(fan_alerts[0]["dismissible"])

    def test_build_phase2_alerts_service_down(self) -> None:
        alerts = app.build_phase2_alerts(
            {"totalPercent": 10},
            {"ram": {"percent": 30}, "swap": {"percent": 5}},
            [],
            [],
            [],
            {"alerts": {"memoryWarning": 90, "memoryCritical": 96, "diskWarning": 92, "diskCritical": 97, "gpuTempWarning": 80, "gpuTempCritical": 87, "cooldownSeconds": 300}},
            {"available": False},
            {"services": [{"id": "test-svc", "label": "Test Service", "active": False, "detected": True, "unit": "test.service", "status": "inactive"}]},
            now=1000,
        )
        svc_alerts = [a for a in alerts if "service_down:" in a["id"]]
        self.assertTrue(len(svc_alerts) > 0)
        self.assertEqual(svc_alerts[0]["severity"], "warning")
        self.assertIn("Test Service", svc_alerts[0]["title"])

    def test_build_phase2_alerts_no_alerts_when_healthy(self) -> None:
        alerts = app.build_phase2_alerts(
            {"totalPercent": 10},
            {"ram": {"percent": 30}, "swap": {"percent": 5}},
            [{"mountpoint": "/", "percent": 40}],
            [],
            [],
            {"alerts": {"memoryWarning": 90, "memoryCritical": 96, "diskWarning": 92, "diskCritical": 97, "gpuTempWarning": 80, "gpuTempCritical": 87, "cooldownSeconds": 300}},
            {"available": False},
            {"services": []},
            now=1000,
        )
        self.assertEqual(len(alerts), 0)

    def test_build_capability_matrix_returns_all_keys(self) -> None:
        caps = app.build_capability_matrix(
            {},
            {"available": False, "writeAllowed": False, "readOnlyReason": "no gpu"},
            [],
        )
        expected_keys = {
            "nvidiaTelemetry", "nvidiaFanWrite", "amdTelemetry", "sensors",
            "smartHealth", "docker", "systemdUser", "hostExposure",
            "plasmaWidgetTooling", "historyPersistence", "auditLog",
        }
        self.assertEqual(set(caps.keys()), expected_keys)
        for key in caps:
            self.assertIn("available", caps[key])
            self.assertIn("status", caps[key])
            self.assertIn("reason", caps[key])

    def test_build_doctor_payload_has_required_structure(self) -> None:
        payload = app.build_doctor_payload(
            app.default_config(),
            3580,
            "127.0.0.1",
            {"available": False, "writeAllowed": False, "readOnlyReason": "", "reason": ""},
            {"services": []},
        )
        self.assertIn("commands", payload)
        self.assertIn("capabilities", payload)
        self.assertIn("permissions", payload)
        self.assertIn("issues", payload)
        self.assertIsInstance(payload["commands"], dict)
        self.assertIsInstance(payload["issues"], list)

    def test_build_doctor_issues_fan_write(self) -> None:
        issues = app.build_doctor_issues(
            {},
            {"available": True, "writeAllowed": False, "readOnlyReason": "sudo unavailable"},
            {"nvidia_smi": {"available": True}, "sensors": {"available": True}, "smartctl": {"available": True}},
            {},
            {"portBindingConflict": {"status": "available"}, "configPathWritable": True, "dataPathWritable": True},
        )
        fan_issues = [i for i in issues if i["id"] == "fan_write_unavailable"]
        self.assertTrue(len(fan_issues) > 0)
        self.assertEqual(fan_issues[0]["severity"], "warning")
        self.assertFalse(fan_issues[0]["safeToAutoFix"])

    def test_build_doctor_issues_has_severity_and_suggestion(self) -> None:
        issues = app.build_doctor_issues(
            {},
            {"available": False},
            {"nvidia_smi": {"available": False}, "sensors": {"available": False}, "smartctl": {"available": False}},
            {},
            {"portBindingConflict": {"status": "available"}, "configPathWritable": True, "dataPathWritable": True},
        )
        for issue in issues:
            self.assertIn("id", issue)
            self.assertIn("severity", issue)
            self.assertIn(issue["severity"], {"info", "warning", "critical"})
            self.assertIn("title", issue)
            self.assertIn("message", issue)
            self.assertIn("evidence", issue)
            self.assertIn("suggestion", issue)
            self.assertFalse(issue["safeToAutoFix"])

    def test_build_system_health_good_when_no_alerts(self) -> None:
        health = app.build_system_health(
            {"loadAverage": [1.0, 0.8, 0.5], "cpuCount": 8},
            {"totalPercent": 20},
            {"ram": {"percent": 40}},
            [{"mountpoint": "/", "percent": 50}],
            {"package": {"label": "CPU", "value": 50}, "available": True},
            [],
            {"available": False, "reason": ""},
            {"available": False, "summary": {"count": 0, "reachable": 0, "unreachable": 0}},
        )
        self.assertGreaterEqual(health["score"], 80)
        self.assertIn(health["status"], {"excellent", "good"})

    def test_build_system_health_warning_when_warnings(self) -> None:
        health = app.build_system_health(
            {"loadAverage": [1.0, 0.8, 0.5], "cpuCount": 8},
            {"totalPercent": 20},
            {"ram": {"percent": 40}},
            [{"mountpoint": "/", "percent": 50}],
            {"package": {"label": "CPU", "value": 50}, "available": True},
            [{"source": "test", "severity": "warning", "message": "Test warning"}],
            {"available": False, "reason": ""},
            {"available": False, "summary": {"count": 0, "reachable": 0, "unreachable": 0}},
        )
        self.assertLess(health["score"], 100)
        self.assertIn(health["status"], {"good", "excellent"})

    def test_build_system_health_critical_when_critical(self) -> None:
        health = app.build_system_health(
            {"loadAverage": [1.0, 0.8, 0.5], "cpuCount": 8},
            {"totalPercent": 20},
            {"ram": {"percent": 40}},
            [{"mountpoint": "/", "percent": 50}],
            {"package": {"label": "CPU", "value": 50}, "available": True},
            [{"source": "test", "severity": "critical", "message": "Test critical"}],
            {"available": False, "reason": ""},
            {"available": False, "summary": {"count": 0, "reachable": 0, "unreachable": 0}},
        )
        self.assertLess(health["score"], 100)
        self.assertNotEqual(health["status"], "excellent")

    def test_build_system_health_score_range(self) -> None:
        health = app.build_system_health(
            {"loadAverage": [0.5, 0.3, 0.2], "cpuCount": 8},
            {"totalPercent": 5},
            {"ram": {"percent": 20}},
            [{"mountpoint": "/", "percent": 30}],
            {"package": {"label": "CPU", "value": 35}, "available": True},
            [],
            {"available": False, "reason": ""},
            {"available": False, "summary": {"count": 0, "reachable": 0, "unreachable": 0}},
        )
        self.assertGreaterEqual(health["score"], 0)
        self.assertLessEqual(health["score"], 100)

    def test_collect_audit_log_metadata_no_log(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self.configure_storage_paths(root)
            app.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            app.DATA_DIR.mkdir(parents=True, exist_ok=True)
            meta = app.collect_audit_log_metadata()
            self.assertFalse(meta["exists"])
            self.assertEqual(meta["totalApproxBytes"], 0)
            self.assertEqual(meta["entries"], 0)
            self.assertFalse(meta["rotationRecommended"])

    def test_collect_audit_log_metadata_with_entries(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self.configure_storage_paths(root)
            app.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            app.DATA_DIR.mkdir(parents=True, exist_ok=True)
            app.AUDIT_LOG_PATH.write_text(
                '{"ts": 1000, "actor": "system", "action": "test", "result": "success", "message": "test"}\n'
                '{"ts": 2000, "actor": "user", "action": "test2", "result": "success", "message": "test2"}\n',
                encoding="utf-8",
            )
            meta = app.collect_audit_log_metadata()
            self.assertTrue(meta["exists"])
            self.assertGreater(meta["totalApproxBytes"], 0)
            self.assertEqual(meta["entries"], 2)
            self.assertIsNotNone(meta["oldestEntryAt"])
            self.assertIsNotNone(meta["newestEntryAt"])

    def test_collect_audit_log_metadata_rotation_recommended(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self.configure_storage_paths(root)
            app.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            app.DATA_DIR.mkdir(parents=True, exist_ok=True)
            lines = '\n'.join(
                f'{{"ts": {1000 + i}, "actor": "system", "action": "test", "result": "success", "message": "entry{i}"}}'
                for i in range(100)
            )
            app.AUDIT_LOG_PATH.write_text(lines + '\n', encoding="utf-8")
            meta = app.collect_audit_log_metadata()
            self.assertTrue(meta["exists"])
            self.assertGreater(meta["entries"], 0)
            self.assertIsInstance(meta["rotationRecommended"], bool)

    def test_build_exposure_risk_labels_localhost_low(self) -> None:
        from backend.metrics.host import build_exposure_risk_labels
        labels = build_exposure_risk_labels([
            {"bind": "127.0.0.1:3580", "port": 3580, "process": "python3", "exposure": "local-only", "scope": "loopback", "proto": "tcp", "pid": 1234},
        ])
        self.assertEqual(len(labels), 1)
        self.assertEqual(labels[0]["risk"], "low")
        self.assertEqual(labels[0]["port"], 3580)

    def test_build_exposure_risk_labels_wildcard_high(self) -> None:
        from backend.metrics.host import build_exposure_risk_labels
        labels = build_exposure_risk_labels([
            {"bind": "0.0.0.0:53", "port": 53, "process": "systemd-resolved", "exposure": "network-visible", "scope": "wildcard", "proto": "tcp", "pid": 5678},
        ])
        self.assertEqual(len(labels), 1)
        risk = labels[0]["risk"]
        self.assertIn(risk, {"medium", "high"})
        self.assertEqual(labels[0]["port"], 53)

    def test_build_exposure_risk_labels_docker_medium(self) -> None:
        from backend.metrics.host import build_exposure_risk_labels
        labels = build_exposure_risk_labels([
            {"bind": "0.0.0.0:3000", "port": 3000, "process": "docker-proxy", "exposure": "network-visible", "scope": "wildcard", "proto": "tcp", "pid": 9999},
        ])
        self.assertEqual(len(labels), 1)
        self.assertEqual(labels[0]["risk"], "medium")
        self.assertIn("Docker", labels[0]["reason"])

    def test_build_exposure_risk_labels_empty_fallback(self) -> None:
        from backend.metrics.host import build_exposure_risk_labels
        labels = build_exposure_risk_labels([])
        self.assertEqual(len(labels), 0)

    def test_build_snapshot_payload_top_level_fields(self) -> None:
        snapshot = app.build_snapshot_payload(
            {"totalPercent": 20},
            {"ram": {"percent": 40}, "swap": {"percent": 5}},
            [{"mountpoint": "/", "percent": 50}],
            [],
            [],
            {"available": False, "mode": "unavailable", "writeAllowed": False},
            {"services": []},
            app.default_config(),
            host_overview=None,
            now=1000,
        )
        self.assertIn("generatedAt", snapshot)
        self.assertIn("healthScore", snapshot)
        self.assertIn("activeAlerts", snapshot)
        self.assertIn("diagnostics", snapshot)
        self.assertIn("capabilities", snapshot)
        self.assertIn("hostExposure", snapshot)
        self.assertIn("serviceStatus", snapshot)
        self.assertIn("fanControlState", snapshot)
        self.assertIn("systemSummary", snapshot)
        self.assertEqual(snapshot["generatedAt"], 1000)
        self.assertIsInstance(snapshot["activeAlerts"], list)
        self.assertIsInstance(snapshot["diagnostics"], dict)
        self.assertNotIn("rawCommandOutput", snapshot)
        self.assertNotIn("historyDump", snapshot)

    def test_collect_diagnostics_includes_doctor(self) -> None:
        original_load_config = app.load_config
        original_collect_watched_ports = app.collect_watched_ports
        original_collect_developer_services = app.collect_developer_services
        original_query_nvidia_fan_control = app.query_nvidia_fan_control
        original_inspect_config_state = app.inspect_config_state
        original_probe_tcp_port = app.probe_tcp_port
        original_detect_port_owner = app.detect_port_owner
        original_read_recent_audit_entries = app.read_recent_audit_entries
        original_read_recent_fan_events = app.read_recent_fan_events
        original_collect_recent_service_logs = app.collect_recent_service_logs
        original_which = app.shutil.which

        try:
            app.load_config = lambda: app.default_config()
            app.collect_watched_ports = lambda config: {"watched": [], "summary": {"count": 0, "open": 0, "closed": 0}}
            app.collect_developer_services = lambda rows: {"services": [], "summary": {"count": 0, "active": 0, "inactive": 0}}
            app.query_nvidia_fan_control = lambda config=None: {
                "available": False, "writeAllowed": False, "readOnlyReason": "", "mode": "unavailable", "curveService": {}, "fanIds": [],
            }
            app.inspect_config_state = lambda: {"path": "/tmp/config.json", "exists": False, "validJson": False, "sanitized": True, "error": ""}
            app.probe_tcp_port = lambda host, port, timeout_seconds=0.15: {"open": True, "status": "open", "latencyMs": 1.1, "error": ""}
            app.detect_port_owner = lambda port: "LISTEN 0 128 127.0.0.1:3580"
            app.read_recent_audit_entries = lambda limit=8: []
            app.read_recent_fan_events = lambda limit=6: []
            app.collect_recent_service_logs = lambda rows, limit=app.SERVICE_LOG_LINE_LIMIT: []
            app.shutil.which = lambda command: None

            diagnostics = app.collect_diagnostics(port=3580, host="127.0.0.1")
        finally:
            app.load_config = original_load_config
            app.collect_watched_ports = original_collect_watched_ports
            app.collect_developer_services = original_collect_developer_services
            app.query_nvidia_fan_control = original_query_nvidia_fan_control
            app.inspect_config_state = original_inspect_config_state
            app.probe_tcp_port = original_probe_tcp_port
            app.detect_port_owner = original_detect_port_owner
            app.read_recent_audit_entries = original_read_recent_audit_entries
            app.read_recent_fan_events = original_read_recent_fan_events
            app.collect_recent_service_logs = original_collect_recent_service_logs
            app.shutil.which = original_which

        self.assertIn("doctor", diagnostics)
        self.assertIn("capabilities", diagnostics)
        self.assertIn("commands", diagnostics["doctor"])
        self.assertIn("capabilities", diagnostics["doctor"])
        self.assertIn("permissions", diagnostics["doctor"])
        self.assertIn("issues", diagnostics["doctor"])

    def test_collect_metrics_includes_phase2_alerts(self) -> None:
        original_collect_watched_ports = app.collect_watched_ports
        original_collect_developer_services = app.collect_developer_services
        original_build_heartbeat_payload = app.build_heartbeat_payload
        original_collect_memory_metrics = app.collect_memory_metrics
        original_collect_sensor_metrics = app.collect_sensor_metrics
        original_collect_gpu_metrics = app.collect_gpu_metrics
        original_collect_gpu_process_metrics = app.collect_gpu_process_metrics
        original_collect_disk_metrics = app.collect_disk_metrics
        original_collect_disk_io_metrics = app.collect_disk_io_metrics
        original_collect_process_swap_metrics = app.collect_process_swap_metrics
        original_build_gpu_process_summary_by_pid = app.build_gpu_process_summary_by_pid
        original_collect_top_processes = app.collect_top_processes
        original_collect_cpu_metrics = app.collect_cpu_metrics
        original_collect_network_metrics = app.collect_network_metrics
        original_read_uptime_seconds = app.read_uptime_seconds
        original_build_alert_records = app.build_alert_records
        original_process_alert_records = app.process_alert_records
        original_query_nvidia_fan_control = app.query_nvidia_fan_control
        original_build_ping_payload = app.build_ping_payload
        original_read_recent_audit_entries = app.read_recent_audit_entries
        original_append_metric_history_sample = app.append_metric_history_sample
        original_getloadavg = app.os.getloadavg

        temp_dir_context = tempfile.TemporaryDirectory()
        try:
            self.configure_storage_paths(Path(temp_dir_context.name))
            app.collect_watched_ports = lambda config: {"watched": [], "summary": {"count": 0, "open": 0, "closed": 0}}
            app.collect_developer_services = lambda rows: {"services": [], "summary": {"count": 0, "active": 0, "inactive": 0}}
            app.build_heartbeat_payload = lambda now=None: {"timestamp": 0, "entries": [], "summary": {"count": 0, "fresh": 0, "stale": 0, "error": 0, "warn": 0}}
            app.collect_memory_metrics = lambda: {"ram": {"percent": 30}, "swap": {"percent": 5}}
            app.collect_sensor_metrics = lambda: ([], [], [])
            app.collect_gpu_metrics = lambda: ([], [], [])
            app.collect_gpu_process_metrics = lambda gpu_metrics: ([], [])
            app.collect_disk_metrics = lambda: [{"mountpoint": "/", "percent": 40}]
            app.collect_disk_io_metrics = lambda: []
            app.collect_process_swap_metrics = lambda limit=None: []
            app.build_gpu_process_summary_by_pid = lambda rows: {}
            app.collect_top_processes = lambda swap_by_pid=None, gpu_by_pid=None: []
            app.collect_cpu_metrics = lambda: {"totalPercent": 10, "perCorePercent": [], "frequencyMHz": None, "sampleAgeSeconds": 0}
            app.collect_network_metrics = lambda: []
            app.read_uptime_seconds = lambda: 0.0
            app.build_alert_records = lambda memory, disks, temperatures, gpu_metrics, config: []
            app.process_alert_records = lambda records: (["No immediate pressure detected."], [])
            app.query_nvidia_fan_control = lambda config=None: {"available": False, "writeAllowed": False, "readOnlyReason": "", "mode": "unavailable", "curveService": {}, "fanIds": [], "supported": False, "reason": "", "targets": [], "readOnly": True, "profile": "balanced", "profileLabel": "Balanced", "availableProfiles": [], "manualSpeed": 60, "safeRange": {"min": 35, "max": 90}, "advancedRange": {"min": 25, "max": 100}, "speedRange": {"min": 35, "max": 90}}
            app.build_ping_payload = lambda config, now=None: {"available": False, "targets": [], "summary": {"count": 0, "reachable": 0, "unreachable": 0, "unknown": 0, "status": "unavailable"}, "checkedAt": 0, "nextRefreshAt": 30, "cacheAgeSeconds": 0, "cacheTtlSeconds": 30, "cached": False, "command": ""}
            app.read_recent_audit_entries = lambda limit=12: []
            app.append_metric_history_sample = lambda sample: None
            app.os.getloadavg = lambda: (0.0, 0.0, 0.0)

            payload = app.collect_metrics()
        finally:
            temp_dir_context.cleanup()
            app.collect_watched_ports = original_collect_watched_ports
            app.collect_developer_services = original_collect_developer_services
            app.build_heartbeat_payload = original_build_heartbeat_payload
            app.collect_memory_metrics = original_collect_memory_metrics
            app.collect_sensor_metrics = original_collect_sensor_metrics
            app.collect_gpu_metrics = original_collect_gpu_metrics
            app.collect_gpu_process_metrics = original_collect_gpu_process_metrics
            app.collect_disk_metrics = original_collect_disk_metrics
            app.collect_disk_io_metrics = original_collect_disk_io_metrics
            app.collect_process_swap_metrics = original_collect_process_swap_metrics
            app.build_gpu_process_summary_by_pid = original_build_gpu_process_summary_by_pid
            app.collect_top_processes = original_collect_top_processes
            app.collect_cpu_metrics = original_collect_cpu_metrics
            app.collect_network_metrics = original_collect_network_metrics
            app.read_uptime_seconds = original_read_uptime_seconds
            app.build_alert_records = original_build_alert_records
            app.process_alert_records = original_process_alert_records
            app.query_nvidia_fan_control = original_query_nvidia_fan_control
            app.build_ping_payload = original_build_ping_payload
            app.read_recent_audit_entries = original_read_recent_audit_entries
            app.append_metric_history_sample = original_append_metric_history_sample
            app.os.getloadavg = original_getloadavg

        self.assertIn("phase2Alerts", payload)
        self.assertIsInstance(payload["phase2Alerts"], list)

    # ===== Phase 3 — History & Persistence Reliability Tests =====

    def test_sync_phase2_alerts_to_history_creates_new_records(self) -> None:
        app._persisted_alert_history.clear()
        now = 1000
        alerts = [
            {"id": "high_cpu", "dedupeKey": "high_cpu|300", "category": "system", "severity": "warning",
             "title": "CPU high", "message": "CPU at 85%", "value": 85, "threshold": 80, "unit": "%",
             "suggestion": "Check processes", "firstSeenAt": now, "lastSeenAt": now},
        ]
        result = app.sync_phase2_alerts_to_history(alerts, now=now)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["dedupeKey"], "high_cpu|300")
        self.assertEqual(result[0]["status"], "active")
        self.assertEqual(result[0]["occurrences"], 1)

    def test_sync_phase2_alerts_to_history_dedupe_increments_occurrences(self) -> None:
        app._persisted_alert_history.clear()
        now = 1000
        alerts = [
            {"id": "high_cpu", "dedupeKey": "high_cpu|300", "category": "system", "severity": "warning",
             "title": "CPU high", "message": "CPU at 85%", "value": 85, "threshold": 80, "unit": "%",
             "suggestion": "Check processes", "firstSeenAt": now},
        ]
        app.sync_phase2_alerts_to_history(alerts, now=now)
        result = app.sync_phase2_alerts_to_history(alerts, now=now + 10)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["occurrences"], 2)
        self.assertEqual(result[0]["lastSeenAt"], now + 10)

    def test_sync_phase2_alerts_to_history_resolves_removed_alerts(self) -> None:
        app._persisted_alert_history.clear()
        now = 1000
        alerts = [
            {"id": "high_cpu", "dedupeKey": "high_cpu|300", "category": "system", "severity": "warning",
             "title": "CPU high", "message": "CPU at 85%", "value": 85, "threshold": 80, "unit": "%",
             "suggestion": "", "firstSeenAt": now},
        ]
        app.sync_phase2_alerts_to_history(alerts, now=now)
        result = app.sync_phase2_alerts_to_history([], now=now + 10)
        self.assertEqual(result[0]["status"], "resolved")
        self.assertEqual(result[0]["resolvedAt"], now + 10)

    def test_load_alert_history_from_disk_restores_records(self) -> None:
        app._persisted_alert_history.clear()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            original_alerts_path = app.ALERTS_LOG_PATH
            app.ALERTS_LOG_PATH = root / "alerts.jsonl"
            try:
                app.ALERTS_LOG_PATH.write_text(
                    '{"dedupeKey":"k1","id":"a1","status":"active","severity":"warning","title":"Test","message":"test","firstSeenAt":100,"lastSeenAt":100,"occurrences":1}\n',
                    encoding="utf-8",
                )
                app.load_alert_history_from_disk()
                self.assertEqual(len(app._persisted_alert_history), 1)
                self.assertEqual(app._persisted_alert_history[0]["dedupeKey"], "k1")
            finally:
                app.ALERTS_LOG_PATH = original_alerts_path
                app._persisted_alert_history.clear()

    def test_load_alert_history_from_disk_corrupt_line_skipped(self) -> None:
        app._persisted_alert_history.clear()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            original_alerts_path = app.ALERTS_LOG_PATH
            app.ALERTS_LOG_PATH = root / "alerts.jsonl"
            try:
                app.ALERTS_LOG_PATH.write_text(
                    '{"dedupeKey":"k1","status":"active"}\nNOT_JSON\n{"dedupeKey":"k2","status":"active"}\n',
                    encoding="utf-8",
                )
                app.load_alert_history_from_disk()
                self.assertEqual(len(app._persisted_alert_history), 2)
            finally:
                app.ALERTS_LOG_PATH = original_alerts_path
                app._persisted_alert_history.clear()

    def test_build_alert_history_payload_shape_and_filter(self) -> None:
        app._persisted_alert_history.clear()
        app.sync_phase2_alerts_to_history(
            [{"id": "alert1", "dedupeKey": "k1", "severity": "warning", "title": "Test", "message": "test",
              "value": 85, "threshold": 80, "unit": "%", "suggestion": "", "firstSeenAt": 100}],
            now=100,
        )
        app.sync_phase2_alerts_to_history([], now=200)
        payload = app.build_alert_history_payload(limit=50)
        self.assertIn("generatedAt", payload)
        self.assertIn("summary", payload)
        self.assertIn("retention", payload)
        self.assertIn("items", payload)
        self.assertEqual(payload["summary"]["resolved"], 1)

        active_payload = app.build_alert_history_payload(status_filter="active", limit=10)
        self.assertEqual(len(active_payload["items"]), 0)

    def test_build_alert_history_payload_empty_graceful(self) -> None:
        app._persisted_alert_history.clear()
        payload = app.build_alert_history_payload()
        self.assertEqual(payload["summary"]["total"], 0)
        self.assertEqual(payload["items"], [])

    def test_build_events_payload_combines_sources(self) -> None:
        app._persisted_alert_history.clear()
        app.sync_phase2_alerts_to_history(
            [{"id": "alert1", "dedupeKey": "k1", "severity": "warning", "title": "Test", "message": "test",
              "value": 85, "threshold": 80, "unit": "%", "suggestion": "", "firstSeenAt": 100}],
            now=100,
        )
        payload = app.build_events_payload(limit=50)
        self.assertIn("generatedAt", payload)
        self.assertIn("summary", payload)
        self.assertIn("items", payload)
        self.assertGreaterEqual(len(payload["items"]), 1)
        event_types = set(e.get("type") for e in payload["items"])
        self.assertIn("alert", event_types)

    def test_build_events_payload_limit_and_safe(self) -> None:
        app._persisted_alert_history.clear()
        payload = app.build_events_payload(limit=5)
        self.assertIsInstance(payload["items"], list)
        for event in payload["items"]:
            self.assertIn("id", event)
            self.assertIn("type", event)
            self.assertIn("severity", event)
            self.assertIn("title", event)
            self.assertIn("message", event)
            self.assertIn("timestamp", event)
            self.assertIn("source", event)
            self.assertNotIn("rawCommandOutput", str(event.get("metadata", {})))
            self.assertNotIn("fullAuditBody", str(event.get("metadata", {})))

    def test_handle_audit_rotation_no_log(self) -> None:
        app._persisted_alert_history.clear()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            original_audit_path = app.AUDIT_LOG_PATH
            app.AUDIT_LOG_PATH = root / "actions.log"
            try:
                ok, msg, details = app.handle_audit_rotation()
                self.assertFalse(ok)
            finally:
                app.AUDIT_LOG_PATH = original_audit_path

    def test_handle_audit_rotation_creates_archive(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            original_audit_path = app.AUDIT_LOG_PATH
            app.AUDIT_LOG_PATH = root / "actions.log"
            try:
                app.AUDIT_LOG_PATH.write_text(
                    '{"ts":100,"actor":"system","action":"test","result":"success","message":"test"}\n',
                    encoding="utf-8",
                )
                ok, msg, details = app.handle_audit_rotation()
                self.assertTrue(ok)
                self.assertIn("archiveName", details)
                self.assertGreater(details["archiveSizeBytes"], 0)
                # New log contains only the rotation audit entry, not the original
                new_content = app.AUDIT_LOG_PATH.read_text(encoding="utf-8")
                self.assertIn("audit_log_rotation", new_content)
                self.assertNotIn("original", new_content)
                archives = list(root.glob("actions-*.log"))
                self.assertGreaterEqual(len(archives), 1)
            finally:
                app.AUDIT_LOG_PATH = original_audit_path

    def test_collect_audit_log_rotation_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            original_data_dir = app.DATA_DIR
            original_audit_path = app.AUDIT_LOG_PATH
            app.DATA_DIR = root
            app.AUDIT_LOG_PATH = root / "actions.log"
            try:
                meta = app.collect_audit_log_rotation_metadata()
                self.assertIn("exists", meta)
                self.assertIn("rotationReason", meta)
                self.assertIn("maxRecommendedBytes", meta)
                self.assertIn("archiveCandidates", meta)
                self.assertFalse(meta["exists"])

                app.AUDIT_LOG_PATH.write_text(
                    '{"ts":100,"actor":"system","action":"test","result":"success","message":"test"}\n',
                    encoding="utf-8",
                )
                meta = app.collect_audit_log_rotation_metadata()
                self.assertTrue(meta["exists"])
            finally:
                app.DATA_DIR = original_data_dir
                app.AUDIT_LOG_PATH = original_audit_path

    def test_build_history_payload_metadata_backward_compatible(self) -> None:
        payload = app.build_history_payload()
        self.assertIn("metadata", payload)
        self.assertIn("retentionSeconds", payload)
        self.assertIn("sampleCount", payload)
        self.assertIn("samples", payload)
        self.assertIn("fanEvents", payload)
        md = payload["metadata"]
        self.assertIn("storagePath", md)
        self.assertIn("entryCount", md)
        self.assertIn("maxEntries", md)
        self.assertIn("oldestEntryAt", md)
        self.assertIn("newestEntryAt", md)
        self.assertIn("retentionPolicy", md)

    def test_build_snapshot_payload_includes_phase3_summaries(self) -> None:
        snapshot = app.build_snapshot_payload(
            {"totalPercent": 20},
            {"ram": {"percent": 40}, "swap": {"percent": 5}},
            [{"mountpoint": "/", "percent": 50}],
            [],
            [],
            {"available": False, "mode": "unavailable", "writeAllowed": False},
            {"services": []},
            app.default_config(),
            host_overview=None,
            now=1000,
            alert_history_summary={"total": 1, "active": 1, "resolved": 0},
            audit_log_summary={"exists": True, "entries": 5, "totalApproxBytes": 1024, "rotationRecommended": False},
            history_storage_summary={"storagePath": "/tmp/h.jsonl", "entryCount": 50, "maxEntries": 720, "retentionSeconds": 3600},
            recent_events_summary={"total": 3, "severity": {"info": 2, "warning": 1}},
        )
        self.assertIn("alertHistorySummary", snapshot)
        self.assertIn("auditLogSummary", snapshot)
        self.assertIn("historyStorageSummary", snapshot)
        self.assertIn("recentEventsSummary", snapshot)
        self.assertEqual(snapshot["alertHistorySummary"]["total"], 1)

    def test_build_alert_history_payload_safe_bad_params(self) -> None:
        app._persisted_alert_history.clear()
        payload = app.build_alert_history_payload(status_filter="invalid", limit=-1)
        self.assertIn("items", payload)
        self.assertEqual(payload["summary"]["total"], 0)

    def test_sanitize_config_includes_phase3_cards(self) -> None:
        config = app.sanitize_config({})
        cards = config["dashboard"]["cards"]
        self.assertIn("alert_history", cards)
        self.assertIn("events", cards)
        self.assertIn("history_storage_status", cards)
        self.assertIn("audit_rotation_status", cards)

    def test_build_events_payload_no_raw_command_output(self) -> None:
        app._persisted_alert_history.clear()
        payload = app.build_events_payload(limit=50)
        raw = str(payload)
        self.assertNotIn("rawCommandOutput", raw)
        self.assertNotIn("fullAuditBody", raw)


if __name__ == "__main__":
    unittest.main()
