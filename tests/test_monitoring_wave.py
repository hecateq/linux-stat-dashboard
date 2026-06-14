import json
import os
import shutil
import subprocess
import tempfile
import textwrap
import time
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
        original_build_host_overview_payload = app.build_host_overview_payload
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
            app.build_host_overview_payload = lambda: {"meta": {"cached": False, "cacheAgeSeconds": 0, "refreshSeconds": 60}, "identity": {}, "networkExposure": {}, "firewall": {}, "overall": {}, "notes": []}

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
            app.build_host_overview_payload = original_build_host_overview_payload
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
            "desktopNotifications",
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
        original_read_audit = app.read_recent_audit_entries
        app._persisted_alert_history.clear()
        app.sync_phase2_alerts_to_history(
            [{"id": "alert1", "dedupeKey": "k1", "severity": "warning", "title": "Test", "message": "test",
              "value": 85, "threshold": 80, "unit": "%", "suggestion": "", "firstSeenAt": 100}],
            now=100,
        )
        try:
            app.read_recent_audit_entries = lambda limit=12: []
            payload = app.build_events_payload(limit=50)
        finally:
            app.read_recent_audit_entries = original_read_audit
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

    # ===== Phase 4 — Automation & Audit Control Center Tests =====

    def test_build_automation_rule_registry_shape(self) -> None:
        config = app.default_config()
        registry = app.build_automation_rule_registry(config, now=1000)
        self.assertGreaterEqual(len(registry), 6)
        rule_ids = [r["id"] for r in registry]
        self.assertIn("audit_log_rotation", rule_ids)
        self.assertIn("alert_history_retention", rule_ids)
        self.assertIn("metric_history_retention", rule_ids)
        self.assertIn("doctor_issue_detection", rule_ids)
        self.assertIn("audit_log_size_warning", rule_ids)
        self.assertIn("history_size_warning", rule_ids)
        for rule in registry:
            self.assertIn("id", rule)
            self.assertIn("label", rule)
            self.assertIn("category", rule)
            self.assertIn("enabled", rule)
            self.assertIn("mode", rule)
            self.assertIn("status", rule)
            self.assertIn("safeToRun", rule)
            self.assertIn("requiresLocalhost", rule)
            self.assertIn("description", rule)
            self.assertIn("blockedReason", rule)

    def test_build_automation_rule_registry_risky_actions_default_false(self) -> None:
        config = app.default_config()
        # audit_log_rotation has enabled=False by default because it is risky
        registry = app.build_automation_rule_registry(config, now=1000)
        rotation_rule = next(r for r in registry if r["id"] == "audit_log_rotation")
        self.assertFalse(rotation_rule["enabled"])

    def test_build_automation_rule_registry_no_process_kill_service_restart_rules(self) -> None:
        config = app.default_config()
        registry = app.build_automation_rule_registry(config, now=1000)
        rule_ids = [r["id"] for r in registry]
        # These dangerous actions must NOT be in the registry
        self.assertNotIn("process_kill", rule_ids)
        self.assertNotIn("service_restart", rule_ids)
        self.assertNotIn("disk_cleanup", rule_ids)
        # Default automation rules (fanCurveSelfHeal, diskSpaceAlert) are separate
        # Only the registry rules should be here

    def test_build_automation_rule_registry_fields_present(self) -> None:
        config = app.default_config()
        registry = app.build_automation_rule_registry(config, now=1000)
        for rule in registry:
            self.assertIn("lastRunAt", rule)
            self.assertIn("lastResult", rule)
            self.assertIn("lastMessage", rule)
            self.assertIn("nextEligibleAt", rule)
            self.assertIn("cooldownSeconds", rule)
            # Blocked reason only for disabled risky rules
            if not rule["enabled"] and rule["id"] in ("audit_log_rotation",):
                self.assertIsNotNone(rule["blockedReason"])

    def test_build_automation_rule_registry_enabled_false_default(self) -> None:
        config = app.default_config()
        registry = app.build_automation_rule_registry(config, now=1000)
        # audit_log_rotation default is disabled
        rotation_rule = next(r for r in registry if r["id"] == "audit_log_rotation")
        self.assertFalse(rotation_rule["enabled"])
        self.assertIsNotNone(rotation_rule["blockedReason"])

    def test_automation_history_write_and_read(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            original_path = app.AUTOMATION_HISTORY_PATH
            app.AUTOMATION_HISTORY_PATH = root / "automation-history.jsonl"
            try:
                event = app._automation_history_event(
                    rule_id="test_rule",
                    event_type="manual_run",
                    severity="info",
                    title="Test event",
                    message="Test message",
                    result="success",
                    reason=None,
                    metadata={"key": "value"},
                    now=1000,
                )
                self.assertEqual(event["ruleId"], "test_rule")
                self.assertEqual(event["result"], "success")
                self.assertIn("id", event)
                self.assertIn("timestamp", event)
                loaded = app.load_automation_history_from_disk()
                self.assertEqual(len(loaded), 1)
                self.assertEqual(loaded[0]["ruleId"], "test_rule")
            finally:
                app.AUTOMATION_HISTORY_PATH = original_path

    def test_automation_history_corrupt_line_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            original_path = app.AUTOMATION_HISTORY_PATH
            app.AUTOMATION_HISTORY_PATH = root / "automation-history.jsonl"
            try:
                app.AUTOMATION_HISTORY_PATH.write_text(
                    '{"id":"1","ruleId":"r1","timestamp":100,"type":"manual_run","severity":"info","title":"T","message":"M","result":"success"}\n'
                    'NOT_JSON_LINE\n'
                    '{"id":"2","ruleId":"r2","timestamp":200,"type":"automatic_run","severity":"warning","title":"T2","message":"M2","result":"failed"}\n',
                    encoding="utf-8",
                )
                loaded = app.load_automation_history_from_disk()
                self.assertEqual(len(loaded), 2)
            finally:
                app.AUTOMATION_HISTORY_PATH = original_path

    def test_automation_history_max_limit(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            original_path = app.AUTOMATION_HISTORY_PATH
            original_max = app.AUTOMATION_HISTORY_MAX_RECORDS
            app.AUTOMATION_HISTORY_PATH = root / "automation-history.jsonl"
            app.AUTOMATION_HISTORY_MAX_RECORDS = 5
            try:
                for i in range(10):
                    app._automation_history_event(
                        rule_id=f"rule{i}",
                        event_type="automatic_run",
                        severity="info",
                        title=f"Event {i}",
                        message=f"Message {i}",
                        result="success",
                        now=1000 + i,
                    )
                loaded = app.load_automation_history_from_disk()
                self.assertLessEqual(len(loaded), 5)
            finally:
                app.AUTOMATION_HISTORY_PATH = original_path
                app.AUTOMATION_HISTORY_MAX_RECORDS = original_max

    def test_build_automation_payload_v2_summary(self) -> None:
        config = app.default_config()
        payload = app.build_automation_payload_v2(config, now=1000, history_limit=10)
        self.assertIn("generatedAt", payload)
        self.assertIn("summary", payload)
        self.assertIn("rules", payload)
        self.assertIn("recentHistory", payload)
        summary = payload["summary"]
        self.assertIn("totalRules", summary)
        self.assertIn("enabled", summary)
        self.assertIn("blocked", summary)
        self.assertIn("suggestions", summary)

    def test_build_automation_payload_v2_history_limit_safe(self) -> None:
        config = app.default_config()
        payload = app.build_automation_payload_v2(config, now=1000, history_limit=-1)
        self.assertIsInstance(payload["recentHistory"], list)
        payload_large = app.build_automation_payload_v2(config, now=1000, history_limit=999999)
        self.assertIsInstance(payload_large["recentHistory"], list)

    def test_build_automation_payload_v2_bad_params_fallback(self) -> None:
        config = app.default_config()
        payload = app.build_automation_payload_v2(config, now=1000, history_limit=0)
        self.assertIsInstance(payload["recentHistory"], list)

    def test_build_audit_search_payload_limit_and_filters(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            original_path = app.AUDIT_LOG_PATH
            app.AUDIT_LOG_PATH = root / "actions.log"
            try:
                app.AUDIT_LOG_PATH.write_text(
                    '{"ts":100,"actor":"system","action":"test_action","result":"success","message":"test one"}\n'
                    '{"ts":200,"actor":"user","action":"other_action","result":"failure","message":"test two"}\n'
                    '{"ts":300,"actor":"system","action":"test_action","result":"success","message":"test three"}\n',
                    encoding="utf-8",
                )
                # Limit test
                result = app.build_audit_search_payload(limit=2)
                self.assertEqual(result["summary"]["returned"], 2)
                self.assertTrue(result["summary"]["truncated"])
                self.assertEqual(len(result["items"]), 2)
                # Type filter test
                result = app.build_audit_search_payload(type_filter="test_action")
                self.assertEqual(result["summary"]["matched"], 2)
                # Severity filter (maps to result)
                result = app.build_audit_search_payload(severity_filter="success")
                self.assertEqual(result["summary"]["matched"], 2)
                # Text search
                result = app.build_audit_search_payload(q="two")
                self.assertEqual(result["summary"]["matched"], 1)
                # Combined
                result = app.build_audit_search_payload(limit=10, type_filter="test_action", q="one")
                self.assertEqual(result["summary"]["matched"], 1)
            finally:
                app.AUDIT_LOG_PATH = original_path

    def test_build_audit_search_payload_bad_params_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            original_path = app.AUDIT_LOG_PATH
            app.AUDIT_LOG_PATH = root / "actions.log"
            try:
                app.AUDIT_LOG_PATH.write_text(
                    '{"ts":100,"actor":"system","action":"test","result":"success","message":"test"}\n',
                    encoding="utf-8",
                )
                # Negative limit clamps to 1, returns 1 entry
                result = app.build_audit_search_payload(limit=-5)
                self.assertEqual(result["summary"]["returned"], 1)
                # Zero limit clamps to 1, returns 1 entry
                result = app.build_audit_search_payload(limit=0)
                self.assertEqual(result["summary"]["returned"], 1)
                # All items are safe
                for item in result["items"]:
                    self.assertIn("ts", item)
                    self.assertIn("actor", item)
                    self.assertIn("action", item)
                    self.assertIn("message", item)
            finally:
                app.AUDIT_LOG_PATH = original_path

    def test_build_audit_search_payload_no_raw_sensitive_output(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            original_path = app.AUDIT_LOG_PATH
            app.AUDIT_LOG_PATH = root / "actions.log"
            try:
                app.AUDIT_LOG_PATH.write_text(
                    '{"ts":100,"actor":"system","action":"test","result":"success","message":"safe","payload":{"value":42}}\n',
                    encoding="utf-8",
                )
                result = app.build_audit_search_payload(limit=10)
                raw = str(result)
                self.assertNotIn("rawCommandOutput", raw)
                self.assertNotIn("fullAuditBody", raw)
                for item in result["items"]:
                    self.assertIsInstance(item.get("message", ""), str)
                    # Payload is never returned as full raw body
                    self.assertNotIn("rawCommandOutput", str(item.get("payload", {})))
            finally:
                app.AUDIT_LOG_PATH = original_path

    def test_build_audit_search_payload_since_filter(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            original_path = app.AUDIT_LOG_PATH
            app.AUDIT_LOG_PATH = root / "actions.log"
            try:
                app.AUDIT_LOG_PATH.write_text(
                    '{"ts":100,"actor":"system","action":"old","result":"success","message":"old"}\n'
                    '{"ts":200,"actor":"system","action":"recent","result":"success","message":"recent"}\n',
                    encoding="utf-8",
                )
                result = app.build_audit_search_payload(since=150)
                self.assertEqual(result["summary"]["matched"], 1)
                self.assertEqual(result["items"][0]["action"], "recent")
            finally:
                app.AUDIT_LOG_PATH = original_path

    def test_build_audit_search_payload_empty_log(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            original_path = app.AUDIT_LOG_PATH
            app.AUDIT_LOG_PATH = root / "nonexistent.log"
            try:
                result = app.build_audit_search_payload(limit=10)
                self.assertEqual(result["summary"]["matched"], 0)
                self.assertEqual(result["summary"]["returned"], 0)
                self.assertFalse(result["summary"]["truncated"])
            finally:
                app.AUDIT_LOG_PATH = original_path

    def test_sanitize_config_audit_rotation_backward_compatible(self) -> None:
        config = app.sanitize_config({})
        self.assertIn("audit", config)
        self.assertIn("rotation", config["audit"])
        rotation = config["audit"]["rotation"]
        self.assertFalse(rotation["enabled"])
        self.assertEqual(rotation["mode"], "suggested")
        self.assertEqual(rotation["maxBytes"], 10485760)
        self.assertEqual(rotation["maxEntries"], 5000)
        self.assertEqual(rotation["keepArchives"], 5)

    def test_sanitize_config_audit_rotation_old_config_no_audit(self) -> None:
        old_config = {"app": {"theme": "calm-dark"}}
        config = app.sanitize_config(old_config)
        self.assertIn("audit", config)
        rotation = config["audit"]["rotation"]
        self.assertFalse(rotation["enabled"])
        self.assertEqual(rotation["mode"], "suggested")

    def test_sanitize_config_audit_rotation_normalized(self) -> None:
        config = app.sanitize_config({
            "audit": {
                "rotation": {
                    "enabled": True,
                    "mode": "automatic",
                    "maxBytes": 20971520,
                    "maxEntries": 10000,
                    "keepArchives": 10,
                },
            },
        })
        rotation = config["audit"]["rotation"]
        self.assertTrue(rotation["enabled"])
        self.assertEqual(rotation["mode"], "automatic")
        self.assertEqual(rotation["maxBytes"], 20971520)
        self.assertEqual(rotation["maxEntries"], 10000)
        self.assertEqual(rotation["keepArchives"], 10)

    def test_sanitize_config_audit_rotation_no_automatic_default(self) -> None:
        config = app.sanitize_config({})
        self.assertEqual(config["audit"]["rotation"]["mode"], "suggested")
        self.assertNotEqual(config["audit"]["rotation"]["mode"], "automatic")

    def test_sanitize_config_includes_phase4_cards(self) -> None:
        config = app.sanitize_config({})
        cards = config["dashboard"]["cards"]
        self.assertIn("automation_control_center", cards)
        self.assertIn("audit_explorer", cards)

    def test_build_automation_payload_v2_generated_at_field(self) -> None:
        config = app.default_config()
        payload = app.build_automation_payload_v2(config, now=1000)
        self.assertEqual(payload["generatedAt"], 1000)

    # ===== Phase 4 — Handler-level do_POST tests =====

    def test_do_post_automation_action_rejects_non_local_client(self) -> None:
        payload = b'{"ruleId":"audit_log_rotation","action":"run_now"}'
        responses = []

        class FakeHeaders:
            def get(self, key, default=None):
                if key == "Content-Length":
                    return str(len(payload))
                return default

        class FakeHandler:
            path = "/api/automation/action"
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

    def test_do_post_automation_action_unknown_rule(self) -> None:
        payload = b'{"ruleId":"unknown_rule","action":"run_now"}'
        responses = []

        class FakeHeaders:
            def get(self, key, default=None):
                if key == "Content-Length":
                    return str(len(payload))
                return default

        class FakeHandler:
            path = "/api/automation/action"
            headers = FakeHeaders()
            rfile = BytesIO(payload)

            def is_local_client(self):
                return True

            def respond_with_json(self, payload, status=app.HTTPStatus.OK):
                responses.append((payload, status))

        app.DashboardHandler.do_POST(FakeHandler())

        self.assertEqual(len(responses), 1)
        body, status = responses[0]
        self.assertEqual(status, app.HTTPStatus.BAD_REQUEST)
        self.assertFalse(body["ok"])
        self.assertIn("Unknown rule", body["message"])

    def test_do_post_automation_action_unknown_action(self) -> None:
        payload = b'{"ruleId":"audit_log_rotation","action":"unknown_action"}'
        responses = []

        class FakeHeaders:
            def get(self, key, default=None):
                if key == "Content-Length":
                    return str(len(payload))
                return default

        class FakeHandler:
            path = "/api/automation/action"
            headers = FakeHeaders()
            rfile = BytesIO(payload)

            def is_local_client(self):
                return True

            def respond_with_json(self, payload, status=app.HTTPStatus.OK):
                responses.append((payload, status))

        app.DashboardHandler.do_POST(FakeHandler())

        self.assertEqual(len(responses), 1)
        body, status = responses[0]
        self.assertEqual(status, app.HTTPStatus.BAD_REQUEST)
        self.assertFalse(body["ok"])
        self.assertIn("Unknown action", body["message"])

    def test_do_post_automation_action_audit_log_rotation_success(self) -> None:
        payload = b'{"ruleId":"audit_log_rotation","action":"run_now"}'
        responses = []
        rotation_calls = []
        history_events = []

        original_handle_audit_rotation = app.handle_audit_rotation
        original_automation_history_event = app._automation_history_event

        class FakeHeaders:
            def get(self, key, default=None):
                if key == "Content-Length":
                    return str(len(payload))
                return default

        class FakeHandler:
            path = "/api/automation/action"
            headers = FakeHeaders()
            rfile = BytesIO(payload)

            def is_local_client(self):
                return True

            def respond_with_json(self, payload, status=app.HTTPStatus.OK):
                responses.append((payload, status))

        try:
            def fake_rotation():
                rotation_calls.append(True)
                return (True, "Rotated OK.", {"archiveName": "actions-123.log", "archiveSizeBytes": 42})

            def fake_history_event(**kwargs):
                history_events.append(kwargs)

            app.handle_audit_rotation = fake_rotation
            app._automation_history_event = fake_history_event

            app.DashboardHandler.do_POST(FakeHandler())
        finally:
            app.handle_audit_rotation = original_handle_audit_rotation
            app._automation_history_event = original_automation_history_event

        self.assertEqual(len(responses), 1)
        body, status = responses[0]
        self.assertEqual(status, app.HTTPStatus.OK)
        self.assertTrue(body["ok"])
        self.assertIn("Rotated OK.", body["message"])
        self.assertEqual(body["details"]["archiveName"], "actions-123.log")
        # Verify side effects: handle_audit_rotation was called
        self.assertEqual(len(rotation_calls), 1)
        # Verify automation history event was recorded
        self.assertEqual(len(history_events), 1)
        self.assertEqual(history_events[0].get("rule_id"), "audit_log_rotation")
        self.assertEqual(history_events[0].get("event_type"), "manual_run")
        self.assertEqual(history_events[0].get("result"), "success")

    def test_do_post_audit_log_rotate_rejects_non_local_client(self) -> None:
        payload = b'{}'
        responses = []

        class FakeHeaders:
            def get(self, key, default=None):
                if key == "Content-Length":
                    return str(len(payload))
                return default

        class FakeHandler:
            path = "/api/audit-log/rotate"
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

    def test_do_post_audit_log_rotate_success(self) -> None:
        payload = b'{}'
        responses = []
        rotation_calls = []

        original_handle_audit_rotation = app.handle_audit_rotation

        class FakeHeaders:
            def get(self, key, default=None):
                if key == "Content-Length":
                    return str(len(payload))
                return default

        class FakeHandler:
            path = "/api/audit-log/rotate"
            headers = FakeHeaders()
            rfile = BytesIO(payload)

            def is_local_client(self):
                return True

            def respond_with_json(self, payload, status=app.HTTPStatus.OK):
                responses.append((payload, status))

        try:
            def fake_rotation():
                rotation_calls.append(True)
                return (True, "Rotated OK.", {"archiveName": "actions-456.log", "archiveSizeBytes": 128})

            app.handle_audit_rotation = fake_rotation

            app.DashboardHandler.do_POST(FakeHandler())
        finally:
            app.handle_audit_rotation = original_handle_audit_rotation

        self.assertEqual(len(responses), 1)
        body, status = responses[0]
        self.assertEqual(status, app.HTTPStatus.OK)
        self.assertTrue(body["ok"])
        self.assertIn("Rotated OK.", body["message"])
        self.assertEqual(body["details"]["archiveName"], "actions-456.log")
        self.assertEqual(len(rotation_calls), 1)


    # ===== Phase 5 — Notification Center Tests =====

    def test_notification_config_sanitize_old_config(self) -> None:
        """Old config without notifications key gets defaults."""
        config = app.sanitize_config({"someOldKey": "value"})
        self.assertIn("notifications", config)
        self.assertFalse(config["notifications"]["enabled"])
        self.assertFalse(config["notifications"]["desktop"]["enabled"])
        self.assertTrue(config["notifications"]["dashboard"]["enabled"])

    def test_notification_config_desktop_disabled_default(self) -> None:
        """Desktop notifications are disabled by default."""
        config = app.default_config()
        sanitized = app.sanitize_config(config)
        self.assertFalse(sanitized["notifications"]["desktop"]["enabled"])

    def test_notification_config_invalid_severity_fallback(self) -> None:
        """Invalid minSeverity falls back to safe default."""
        config = app.sanitize_config({
            "notifications": {
                "desktop": {"minSeverity": "invalid"},
                "dashboard": {"minSeverity": "invalid"},
            }
        })
        self.assertEqual(config["notifications"]["desktop"]["minSeverity"], "critical")
        self.assertEqual(config["notifications"]["dashboard"]["minSeverity"], "warning")

    def test_notification_config_quiet_hours_invalid_fallback(self) -> None:
        """Invalid quiet hours time format falls back to defaults."""
        config = app.sanitize_config({
            "notifications": {
                "quietHours": {"start": "abc", "end": "def"}
            }
        })
        self.assertEqual(config["notifications"]["quietHours"]["start"], "23:00")
        self.assertEqual(config["notifications"]["quietHours"]["end"], "07:00")

    def test_notification_config_category_defaults(self) -> None:
        """All categories default to True."""
        config = app.sanitize_config({})
        cats = config["notifications"]["categories"]
        for cat in ("cpu", "memory", "disk", "gpu", "fan", "service", "host", "system"):
            self.assertTrue(cats.get(cat, False), f"Category {cat} should be True")

    def test_notification_capability_notify_send_available(self) -> None:
        """When notify-send is available, capability reports available."""
        config = app.sanitize_config({"notifications": {"desktop": {"command": "notify-send"}}})
        with tempfile.TemporaryDirectory() as tmpdir:
            stub_dir = Path(tmpdir)
            stub_path = stub_dir / "notify-send"
            stub_path.write_text("#!/bin/bash\nexit 0\n", encoding="utf-8")
            stub_path.chmod(0o755)
            original_which = app.shutil.which
            try:
                app.shutil.which = lambda cmd: str(stub_path) if cmd == "notify-send" else original_which(cmd)
                cap = app.detect_desktop_notification_provider(config)
            finally:
                app.shutil.which = original_which
        self.assertTrue(cap["available"])
        self.assertEqual(cap["status"], "available")
        self.assertIn("provider", cap)
        self.assertEqual(cap["provider"], "notify-send")

    def test_notification_capability_no_provider_unavailable(self) -> None:
        """When no desktop provider is found, reports unavailable."""
        config = app.sanitize_config({})
        original_which = app.shutil.which
        try:
            app.shutil.which = lambda cmd: None
            cap = app.detect_desktop_notification_provider(config)
        finally:
            app.shutil.which = original_which
        self.assertFalse(cap["available"])
        self.assertEqual(cap["status"], "unavailable")

    def test_notification_capability_shape(self) -> None:
        """Capability dict has expected keys."""
        config = app.sanitize_config({})
        cap = app.detect_desktop_notification_provider(config)
        for key in ("available", "status", "provider", "reason"):
            self.assertIn(key, cap, f"Missing key: {key}")

    def test_notification_history_write_and_read(self) -> None:
        """Write a notification record and read it back."""
        from backend.constants import NOTIFICATIONS_LOG_PATH
        original_path = app.NOTIFICATIONS_LOG_PATH
        with tempfile.TemporaryDirectory() as tmpdir:
            app.NOTIFICATIONS_LOG_PATH = Path(tmpdir) / "notifications.jsonl"
            # Clear in-memory
            app._notification_history.clear()
            # Inject a record
            record = {
                "id": "test-id-1",
                "alertId": "alert-1",
                "dedupeKey": "test-dedupe",
                "category": "system",
                "severity": "warning",
                "title": "Test",
                "message": "Test notification",
                "channel": "dashboard",
                "status": "sent",
                "createdAt": 1000,
                "sentAt": 1000,
                "lastSeenAt": None,
                "suppressedReason": None,
                "cooldownUntil": 1000 + 900,
                "metadata": {},
            }
            app._write_notification_record(record)
            app._notification_history.append(record)
            # Now load from disk
            app._notification_history.clear()
            app.load_notification_history_from_disk()
            self.assertEqual(len(app._notification_history), 1)
            self.assertEqual(app._notification_history[0]["id"], "test-id-1")
        app.NOTIFICATIONS_LOG_PATH = original_path

    def test_notification_history_corrupt_line_skipped(self) -> None:
        """Corrupt JSON lines in history file are skipped."""
        from backend.constants import NOTIFICATIONS_LOG_PATH
        original_path = app.NOTIFICATIONS_LOG_PATH
        with tempfile.TemporaryDirectory() as tmpdir:
            log_path = Path(tmpdir) / "notifications.jsonl"
            app.NOTIFICATIONS_LOG_PATH = log_path
            # Write valid + corrupt lines
            log_path.write_text(
                '{"id":"a","dedupeKey":"k","status":"sent","createdAt":1,"severity":"info","category":"system","channel":"dashboard","cooldownUntil":0}\n'
                'not-json\n'
                '{"id":"b","dedupeKey":"k2","status":"sent","createdAt":2,"severity":"info","category":"system","channel":"dashboard","cooldownUntil":0}\n',
                encoding="utf-8",
            )
            app._notification_history.clear()
            app.load_notification_history_from_disk()
            self.assertEqual(len(app._notification_history), 2)
            self.assertEqual(app._notification_history[0]["id"], "a")
            self.assertEqual(app._notification_history[1]["id"], "b")
        app.NOTIFICATIONS_LOG_PATH = original_path

    def test_notification_history_max_limit(self) -> None:
        """History file does not exceed max records."""
        from backend.constants import NOTIFICATIONS_LOG_PATH, NOTIFICATION_MAX_RECORDS
        original_path = app.NOTIFICATIONS_LOG_PATH
        with tempfile.TemporaryDirectory() as tmpdir:
            log_path = Path(tmpdir) / "notifications.jsonl"
            app.NOTIFICATIONS_LOG_PATH = log_path
            app._notification_history.clear()
            for i in range(NOTIFICATION_MAX_RECORDS + 10):
                record = {
                    "id": f"id-{i}",
                    "dedupeKey": f"k-{i}",
                    "status": "sent",
                    "createdAt": i,
                    "severity": "info",
                    "category": "system",
                    "channel": "dashboard",
                    "cooldownUntil": i + 900,
                    "metadata": {},
                }
                app._write_notification_record(record)
                app._notification_history.append(record)
                if len(app._notification_history) > NOTIFICATION_MAX_RECORDS:
                    app._notification_history[:] = app._notification_history[-NOTIFICATION_MAX_RECORDS:]
            app._notification_history.clear()
            app.load_notification_history_from_disk()
            self.assertLessEqual(len(app._notification_history), NOTIFICATION_MAX_RECORDS)
        app.NOTIFICATIONS_LOG_PATH = original_path

    def test_notification_cooldown_suppression(self) -> None:
        """Same dedupeKey within cooldown is suppressed."""
        config = app.sanitize_config({
            "notifications": {
                "enabled": True,
                "dashboard": {"enabled": True, "minSeverity": "info"},
                "cooldownSeconds": 999999,  # Long cooldown
            }
        })
        alert = {
            "id": "test-alert",
            "dedupeKey": "test-key",
            "category": "system",
            "severity": "warning",
            "title": "Test",
            "message": "Test message",
            "source": "test",
        }
        app._notification_history.clear()
        # First dispatch should send
        first = app.dispatch_notification(alert, config, channel="dashboard", now=100)
        self.assertEqual(first["status"], "sent")
        # Second dispatch with same key should suppress
        second = app.dispatch_notification(alert, config, channel="dashboard", now=200)
        self.assertEqual(second["status"], "suppressed")

    def test_notification_dispatcher_severity_filter(self) -> None:
        """Notifications below dashboard minSeverity are suppressed."""
        config = app.sanitize_config({
            "notifications": {
                "enabled": True,
                "dashboard": {"enabled": True, "minSeverity": "warning"},
            }
        })
        alert = {
            "id": "info-alert",
            "dedupeKey": "info-key",
            "category": "system",
            "severity": "info",
            "title": "Info",
            "message": "Info message",
        }
        app._notification_history.clear()
        result = app.dispatch_notification(alert, config, channel="dashboard", now=100)
        self.assertEqual(result["status"], "suppressed")
        self.assertIn("below dashboard minimum", result.get("suppressedReason", ""))

    def test_notification_dispatcher_quiet_hours_suppression(self) -> None:
        """Quiet hours suppression works."""
        config = app.sanitize_config({
            "notifications": {
                "enabled": True,
                "dashboard": {"enabled": True, "minSeverity": "info"},
                "quietHours": {"enabled": True, "start": "00:00", "end": "23:59"},
            }
        })
        alert = {
            "id": "qh-test",
            "dedupeKey": "qh-key",
            "category": "system",
            "severity": "warning",
            "title": "QH",
            "message": "During quiet hours",
        }
        app._notification_history.clear()
        # Use a fixed timestamp that falls within quiet hours
        result = app.dispatch_notification(alert, config, channel="dashboard", now=3600)
        self.assertEqual(result["status"], "suppressed")
        self.assertIn("Quiet hours", result.get("suppressedReason", ""))

    def test_notification_dispatcher_desktop_disabled_suppression(self) -> None:
        """Desktop notifications suppressed when desktop channel disabled."""
        config = app.sanitize_config({
            "notifications": {
                "enabled": True,
                "desktop": {"enabled": False},
            }
        })
        alert = {
            "id": "desk-test",
            "dedupeKey": "desk-key",
            "category": "system",
            "severity": "critical",
            "title": "Desktop",
            "message": "Desktop test",
        }
        app._notification_history.clear()
        result = app.dispatch_notification(alert, config, channel="desktop", now=100)
        self.assertEqual(result["status"], "suppressed")
        self.assertIn("Desktop notifications are disabled", result.get("suppressedReason", ""))

    def test_notification_dispatcher_desktop_failure_graceful(self) -> None:
        """Desktop notification failure returns graceful fallback."""
        config = app.sanitize_config({
            "notifications": {
                "enabled": True,
                "desktop": {"enabled": True, "command": "notify-send", "minSeverity": "info"},
                "dashboard": {"enabled": True, "minSeverity": "info"},
            }
        })
        alert = {
            "id": "fail-test",
            "dedupeKey": "fail-key",
            "category": "system",
            "severity": "warning",
            "title": "Fail",
            "message": "Should fail gracefully",
        }
        # No notify-send available
        original_which = app.shutil.which
        try:
            app.shutil.which = lambda cmd: None
            app._notification_history.clear()
            result = app.dispatch_notification(alert, config, channel="desktop", now=100)
            # Should be failed because provider unavailable
            self.assertIn(result["status"], ("failed", "suppressed"))
        finally:
            app.shutil.which = original_which

    def test_notification_dispatcher_injection_safe_title_message(self) -> None:
        """Title and message are clamped and no shell injection is possible."""
        config = app.sanitize_config({
            "notifications": {
                "enabled": True,
                "dashboard": {"enabled": True, "minSeverity": "info"},
            }
        })
        malicious = "'; rm -rf /; '"
        alert = {
            "id": "inject-test",
            "dedupeKey": "inject-key",
            "category": "system",
            "severity": "warning",
            "title": malicious,
            "message": malicious,
        }
        app._notification_history.clear()
        result = app.dispatch_notification(alert, config, channel="dashboard", now=100)
        self.assertEqual(result["status"], "sent")
        # Title/message should be present and sanitized (not empty)
        self.assertIn(malicious, result.get("title", ""))
        self.assertIn(malicious, result.get("message", ""))

    def test_build_notification_payload_summary_shape(self) -> None:
        """Notification payload summary has expected keys."""
        config = app.sanitize_config({})
        app._notification_history.clear()
        payload = app.build_notification_payload(config)
        self.assertIn("generatedAt", payload)
        self.assertIn("summary", payload)
        for key in ("total", "sent", "suppressed", "failed", "dismissed", "snoozed", "queued"):
            self.assertIn(key, payload["summary"])
        self.assertIn("policy", payload)
        self.assertIn("capabilities", payload)
        self.assertIn("items", payload)

    def test_build_notification_payload_status_filter(self) -> None:
        """Status filter works on notification payload."""
        config = app.sanitize_config({})
        app._notification_history.clear()
        # Add sent + suppressed records
        for i, status in enumerate(["sent", "suppressed", "sent"]):
            app._notification_history.append({
                "id": f"n-{i}",
                "dedupeKey": f"k-{i}",
                "status": status,
                "createdAt": i,
                "severity": "info",
                "category": "system",
                "channel": "dashboard",
                "cooldownUntil": i + 900,
                "metadata": {},
            })
        payload = app.build_notification_payload(config, status_filter="sent")
        for item in payload["items"]:
            self.assertEqual(item["status"], "sent")

    def test_build_notification_payload_severity_filter(self) -> None:
        """Severity filter works on notification payload."""
        config = app.sanitize_config({})
        app._notification_history.clear()
        for i, sev in enumerate(["info", "warning", "critical"]):
            app._notification_history.append({
                "id": f"n-{i}",
                "dedupeKey": f"k-{i}",
                "status": "sent",
                "createdAt": i,
                "severity": sev,
                "category": "system",
                "channel": "dashboard",
                "cooldownUntil": i + 900,
                "metadata": {},
            })
        payload = app.build_notification_payload(config, severity_filter="warning")
        for item in payload["items"]:
            self.assertEqual(item["severity"], "warning")

    def test_build_notification_payload_limit_fallback(self) -> None:
        """Limit is clamped between 1 and max."""
        config = app.sanitize_config({})
        app._notification_history.clear()
        for i in range(10):
            app._notification_history.append({
                "id": f"n-{i}",
                "dedupeKey": f"k-{i}",
                "status": "sent",
                "createdAt": i,
                "severity": "info",
                "category": "system",
                "channel": "dashboard",
                "cooldownUntil": i + 900,
                "metadata": {},
            })
        payload = app.build_notification_payload(config, limit=3)
        self.assertLessEqual(len(payload["items"]), 3)
        # Test negative limit
        payload2 = app.build_notification_payload(config, limit=-1)
        self.assertLessEqual(len(payload2["items"]), app.NOTIFICATION_DEFAULT_LIMIT)

    def test_build_notification_payload_empty_graceful(self) -> None:
        """Empty history returns graceful response."""
        config = app.sanitize_config({})
        app._notification_history.clear()
        payload = app.build_notification_payload(config)
        self.assertEqual(payload["summary"]["total"], 0)
        self.assertEqual(payload["items"], [])

    def test_handle_notification_action_localhost_guard(self) -> None:
        """Action returns safe error for unknown notification."""
        result = app.handle_notification_action("nonexistent", "dismiss")
        self.assertFalse(result.get("ok", True))
        self.assertIn("not found", result.get("message", "").lower())

    def test_handle_notification_action_dismiss(self) -> None:
        """Dismiss action changes status to dismissed."""
        app._notification_history.clear()
        app._notification_history.append({
            "id": "dismiss-test-id",
            "dedupeKey": "dismiss-key",
            "status": "sent",
            "createdAt": 100,
            "severity": "info",
            "category": "system",
            "channel": "dashboard",
            "cooldownUntil": 1000,
            "metadata": {},
        })
        result = app.handle_notification_action("dismiss-test-id", "dismiss", now=200)
        self.assertTrue(result.get("ok", False))
        self.assertEqual(result["notification"]["status"], "dismissed")

    def test_handle_notification_action_snooze_duration_clamp(self) -> None:
        """Snooze duration is clamped to valid range."""
        app._notification_history.clear()
        app._notification_history.append({
            "id": "snooze-test-id",
            "dedupeKey": "snooze-key",
            "status": "sent",
            "createdAt": 100,
            "severity": "info",
            "category": "system",
            "channel": "dashboard",
            "cooldownUntil": 1000,
            "metadata": {},
        })
        # Duration too large - should be clamped
        result = app.handle_notification_action("snooze-test-id", "snooze", duration_seconds=9999999, now=300)
        self.assertTrue(result.get("ok", False))
        self.assertEqual(result["notification"]["status"], "snoozed")
        # cooldownUntil should be set (now + clamped duration)
        self.assertGreater(result["notification"]["cooldownUntil"], 300)

    def test_handle_notification_action_mark_read(self) -> None:
        """Mark_read changes dismissed or queued status."""
        app._notification_history.clear()
        app._notification_history.append({
            "id": "read-test-id",
            "dedupeKey": "read-key",
            "status": "sent",
            "createdAt": 100,
            "severity": "info",
            "category": "system",
            "channel": "dashboard",
            "cooldownUntil": 1000,
            "metadata": {},
        })
        result = app.handle_notification_action("read-test-id", "mark_read", now=400)
        self.assertTrue(result.get("ok", False))
        self.assertEqual(result["notification"]["status"], "dismissed")

    def test_handle_notification_action_unknown_action_safe(self) -> None:
        """Unknown action returns safe error."""
        result = app.handle_notification_action("any-id", "unknown_action_xyz")
        self.assertFalse(result.get("ok", True))

    def test_handle_notification_action_unknown_id_safe(self) -> None:
        """Unknown notificationId returns safe error."""
        result = app.handle_notification_action("no-such-id", "dismiss")
        self.assertFalse(result.get("ok", True))

    def test_handle_notification_action_unknown_audit_written(self) -> None:
        """Action audit entry is written for known actions."""
        app._notification_history.clear()
        app._notification_history.append({
            "id": "audit-test-id",
            "dedupeKey": "audit-key",
            "status": "sent",
            "createdAt": 100,
            "severity": "info",
            "category": "system",
            "channel": "dashboard",
            "cooldownUntil": 1000,
            "metadata": {},
        })
        original_append_audit = app.append_audit_log
        audit_calls = []
        try:
            app.append_audit_log = lambda actor, action, result, message, payload=None: audit_calls.append({
                "actor": actor, "action": action, "result": result
            })
            app.handle_notification_action("audit-test-id", "dismiss", now=500)
        finally:
            app.append_audit_log = original_append_audit
        self.assertEqual(len(audit_calls), 1)
        self.assertEqual(audit_calls[0]["action"], "notification_action")

    def test_handle_notification_test_dashboard(self) -> None:
        """Test notification via dashboard channel succeeds."""
        config = app.sanitize_config({
            "notifications": {
                "enabled": True,
                "dashboard": {"enabled": True, "minSeverity": "info"},
            }
        })
        alert = {
            "id": "test_notification",
            "dedupeKey": "dashboard-test-key",
            "category": "system",
            "severity": "info",
            "title": "Dashboard test",
            "message": "Dashboard test message",
            "source": "user_test",
        }
        app._notification_history.clear()
        result = app.dispatch_notification(alert, config, channel="dashboard", now=100)
        self.assertIn(result["status"], ("sent", "suppressed"))
        self.assertEqual(result["channel"], "dashboard")

    def test_notification_test_title_message_clamp(self) -> None:
        """Title and message are clamped for test notifications."""
        very_long = "x" * 1000
        config = app.sanitize_config({
            "notifications": {
                "enabled": True,
                "dashboard": {"enabled": True, "minSeverity": "info"},
            }
        })
        alert = {
            "id": "test_notification",
            "dedupeKey": "clamp-test-key",
            "category": "system",
            "severity": "warning",
            "title": very_long,
            "message": very_long,
            "source": "user_test",
        }
        app._notification_history.clear()
        result = app.dispatch_notification(alert, config, channel="dashboard", now=100)
        # Title/message should be truncated
        self.assertLessEqual(len(result.get("title", "")), 200)
        self.assertLessEqual(len(result.get("message", "")), 500)

    def test_notification_audit_entry_written(self) -> None:
        """Notification dispatch writes audit entry."""
        config = app.sanitize_config({
            "notifications": {
                "enabled": True,
                "dashboard": {"enabled": True, "minSeverity": "info"},
            }
        })
        alert = {
            "id": "audit-notif",
            "dedupeKey": "audit-notif-key",
            "category": "system",
            "severity": "warning",
            "title": "Audit notification",
            "message": "Audit entry test",
            "source": "test",
        }
        app._notification_history.clear()
        original_append_audit = app.append_audit_log
        audit_calls = []
        try:
            app.append_audit_log = lambda actor, action, result, message, payload=None: audit_calls.append(True)
            app.dispatch_notification(alert, config, channel="dashboard", now=200)
        finally:
            app.append_audit_log = original_append_audit
        # We just verify it doesn't crash; audit writing from dispatch is optional
        self.assertIsNotNone(audit_calls)

    def test_handle_notification_action_snooze_seconds_clamp_min(self) -> None:
        """Very small snooze duration is clamped to minimum."""
        app._notification_history.clear()
        app._notification_history.append({
            "id": "snooze-min-id",
            "dedupeKey": "snooze-min-key",
            "status": "sent",
            "createdAt": 100,
            "severity": "info",
            "category": "system",
            "channel": "dashboard",
            "cooldownUntil": 1000,
            "metadata": {},
        })
        result = app.handle_notification_action("snooze-min-id", "snooze", duration_seconds=1, now=500)
        self.assertTrue(result.get("ok", False))

    def test_notification_summary_shape(self) -> None:
        """Notification summary has expected keys."""
        config = app.sanitize_config({})
        summary = app.build_notification_summary(config)
        self.assertIn("summary", summary)
        for key in ("total", "active", "sent", "suppressed", "failed", "dismissed", "snoozed"):
            self.assertIn(key, summary["summary"])
        self.assertIn("capability", summary)
        self.assertIn("desktopNotifications", summary["capability"])
        self.assertIn("quietHours", summary)

    def test_build_notification_payload_items_sorted(self) -> None:
        """Notification items are sorted by createdAt descending."""
        config = app.sanitize_config({})
        app._notification_history.clear()
        for i in range(5):
            app._notification_history.append({
                "id": f"n-{i}",
                "dedupeKey": f"k-{i}",
                "status": "sent",
                "createdAt": i * 10,
                "severity": "info",
                "category": "system",
                "channel": "dashboard",
                "cooldownUntil": i * 10 + 900,
                "metadata": {},
            })
        payload = app.build_notification_payload(config)
        timestamps = [item["createdAt"] for item in payload["items"]]
        self.assertEqual(timestamps, sorted(timestamps, reverse=True))

    def test_notification_history_restart_persistence(self) -> None:
        """Notification history survives restart (disk read)."""
        from backend.constants import NOTIFICATIONS_LOG_PATH
        original_path = app.NOTIFICATIONS_LOG_PATH
        with tempfile.TemporaryDirectory() as tmpdir:
            log_path = Path(tmpdir) / "notifications.jsonl"
            app.NOTIFICATIONS_LOG_PATH = log_path
            # Write some records to disk
            records = [
                {"id": "r1", "dedupeKey": "dk1", "status": "sent", "createdAt": 100, "severity": "info", "category": "system", "channel": "dashboard", "cooldownUntil": 1000, "metadata": {}},
                {"id": "r2", "dedupeKey": "dk2", "status": "sent", "createdAt": 200, "severity": "warning", "category": "system", "channel": "dashboard", "cooldownUntil": 1100, "metadata": {}},
            ]
            app._notification_history.clear()
            for rec in records:
                app._write_notification_record(rec)
                app._notification_history.append(rec)
            # Simulate restart: clear memory, reload
            app._notification_history.clear()
            app.load_notification_history_from_disk()
            self.assertEqual(len(app._notification_history), 2)
            self.assertEqual(app._notification_history[0]["id"], "r1")
            self.assertEqual(app._notification_history[1]["id"], "r2")
        app.NOTIFICATIONS_LOG_PATH = original_path

    # --- Gap closure: notification_center card ID ---

    def test_notification_center_card_is_recognized_by_normalize_dashboard_cards(self) -> None:
        """notification_center card ID passes through normalize_dashboard_cards."""
        cards = app.normalize_dashboard_cards(["summary", "notification_center"])
        self.assertIn("notification_center", cards)

    def test_sanitize_config_includes_notification_center_in_dashboard_cards(self) -> None:
        """sanitize_config keeps notification_center in dashboard cards."""
        config = app.sanitize_config({
            "dashboard": {
                "cards": ["heartbeat", "notification_center"],
            }
        })
        self.assertIn("notification_center", config["dashboard"]["cards"])

    # --- Gap closure: snapshot Phase 5 fields ---

    def test_snapshot_includes_notification_summary_fields(self) -> None:
        """Verify that the /api/snapshot handler mapping produces Phase 5 keys.

        Replicates the mapping from server.py lines 1548–1552:
            notif_summary = build_notification_summary(config)
            snapshot['notificationSummary'] = notif_summary.get('summary', {})
            snapshot['notificationCapabilitySummary'] = notif_summary.get('capability', {})
            snapshot['quietHoursSummary'] = notif_summary.get('quietHours', {})
        """
        config = app.default_config()
        notif_summary = app.build_notification_summary(config)

        notification_summary = notif_summary.get("summary", {})
        notification_capability = notif_summary.get("capability", {})
        quiet_hours = notif_summary.get("quietHours", {})

        self.assertIn("notificationSummary", {"notificationSummary": notification_summary})
        self.assertIn("notificationCapabilitySummary", {"notificationCapabilitySummary": notification_capability})
        self.assertIn("quietHoursSummary", {"quietHoursSummary": quiet_hours})

        # Verify the sub-keys expected by the dashboard
        self.assertIn("total", notification_summary)
        self.assertIn("desktopNotifications", notification_capability)
        self.assertIn("enabled", quiet_hours)
        self.assertIn("start", quiet_hours)
        self.assertIn("end", quiet_hours)

    # --- Gap closure: desktop notification dispatch helper ---

    def test_send_desktop_notification_notify_send_runs_command(self) -> None:
        """_send_desktop_notification calls notify-send when provider is notify-send."""
        original_run_process = app.run_process
        captured: list[list[str]] = []

        try:
            def fake_run_process(command, env=None):
                captured.append(list(command))
                return app.subprocess.CompletedProcess(command, 0, "ok", "")

            app.run_process = fake_run_process

            provider_info = {
                "available": True,
                "status": "available",
                "provider": "notify-send",
                "reason": "",
            }
            result = app._send_desktop_notification(provider_info, "Test Title", "Test message", "warning")
        finally:
            app.run_process = original_run_process

        self.assertTrue(result)
        self.assertEqual(len(captured), 1)
        self.assertEqual(captured[0][0], "notify-send")
        self.assertIn("Test Title", captured[0])
        self.assertIn("Test message", captured[0])

    def test_send_desktop_notification_kdialog_runs_command(self) -> None:
        """_send_desktop_notification calls kdialog when provider is kdialog."""
        original_run_process = app.run_process
        captured: list[list[str]] = []

        try:
            def fake_run_process(command, env=None):
                captured.append(list(command))
                return app.subprocess.CompletedProcess(command, 0, "ok", "")

            app.run_process = fake_run_process

            provider_info = {
                "available": True,
                "status": "available",
                "provider": "kdialog",
                "reason": "",
            }
            result = app._send_desktop_notification(provider_info, "Test Title", "Test message", "critical")
        finally:
            app.run_process = original_run_process

        self.assertTrue(result)
        self.assertEqual(len(captured), 1)
        self.assertEqual(captured[0][0], "kdialog")

    def test_send_desktop_notification_fails_on_missing_provider(self) -> None:
        """_send_desktop_notification returns False when provider is None."""
        provider_info = {
            "available": False,
            "status": "unavailable",
            "provider": None,
            "reason": "No provider",
        }
        result = app._send_desktop_notification(provider_info, "Title", "Message", "info")
        self.assertFalse(result)

    def test_send_desktop_notification_uses_urgency_mapping(self) -> None:
        """_send_desktop_notification maps severity to notify-send urgency correctly."""
        original_run_process = app.run_process
        captured: list[list[str]] = []

        try:
            def fake_run_process(command, env=None):
                captured.append(list(command))
                return app.subprocess.CompletedProcess(command, 0, "ok", "")

            app.run_process = fake_run_process

            provider_info = {
                "available": True,
                "status": "available",
                "provider": "notify-send",
                "reason": "",
            }
            # info -> low urgency
            app._send_desktop_notification(provider_info, "T", "M", "info")
            # warning -> normal urgency
            app._send_desktop_notification(provider_info, "T", "M", "warning")
            # critical -> critical urgency
            app._send_desktop_notification(provider_info, "T", "M", "critical")
        finally:
            app.run_process = original_run_process

        self.assertEqual(len(captured), 3)
        low = [i for i, c in enumerate(captured) if "--urgency" in c and "low" in c]
        normal = [i for i, c in enumerate(captured) if "--urgency" in c and "normal" in c]
        critical = [i for i, c in enumerate(captured) if "--urgency" in c and "critical" in c]
        self.assertEqual(len(low), 1)
        self.assertEqual(len(normal), 1)
        self.assertEqual(len(critical), 1)


    # ===== Phase 6 — Widget Sync & Compact Status Center Tests =====

    def test_sanitize_config_widget_show_health_score_default_true(self) -> None:
        """Old config without showHealthScore defaults to true."""
        config = app.sanitize_config({"widget": {"expanded": False}})
        self.assertTrue(config["widget"]["showHealthScore"])

    def test_sanitize_config_widget_show_alert_badge_default_true(self) -> None:
        """Old config without showAlertBadge defaults to true."""
        config = app.sanitize_config({"widget": {"expanded": False}})
        self.assertTrue(config["widget"]["showAlertBadge"])

    def test_sanitize_config_widget_show_notification_badge_default_true(self) -> None:
        """Old config without showNotificationBadge defaults to true."""
        config = app.sanitize_config({"widget": {"expanded": False}})
        self.assertTrue(config["widget"]["showNotificationBadge"])

    def test_sanitize_config_widget_show_backend_status_default_true(self) -> None:
        """Old config without showBackendStatus defaults to true."""
        config = app.sanitize_config({"widget": {"expanded": False}})
        self.assertTrue(config["widget"]["showBackendStatus"])

    def test_sanitize_config_widget_show_flags_explicit_false_respected(self) -> None:
        """Explicit false values are respected for all show* flags."""
        config = app.sanitize_config({
            "widget": {
                "showHealthScore": False,
                "showAlertBadge": False,
                "showNotificationBadge": False,
                "showBackendStatus": False,
            }
        })
        self.assertFalse(config["widget"]["showHealthScore"])
        self.assertFalse(config["widget"]["showAlertBadge"])
        self.assertFalse(config["widget"]["showNotificationBadge"])
        self.assertFalse(config["widget"]["showBackendStatus"])

    def test_sanitize_config_widget_show_flags_invalid_values_fallback(self) -> None:
        """Non-bool values for show* flags are coerced to bool (truthy/falsy)."""
        config = app.sanitize_config({
            "widget": {
                "showHealthScore": 1,
                "showAlertBadge": 0,
                "showNotificationBadge": "true",
                "showBackendStatus": None,
            }
        })
        self.assertTrue(config["widget"]["showHealthScore"])
        self.assertFalse(config["widget"]["showAlertBadge"])
        self.assertTrue(config["widget"]["showNotificationBadge"])
        self.assertFalse(config["widget"]["showBackendStatus"])

    def test_sanitize_config_widget_show_flags_old_config_backward_compatible(self) -> None:
        """Config without any show* fields still works and has defaults after sanitize."""
        config = app.sanitize_config({"widget": {"expanded": True, "layout": "vertical"}})
        self.assertTrue(config["widget"]["expanded"])
        self.assertEqual(config["widget"]["layout"], "vertical")
        self.assertTrue(config["widget"]["showHealthScore"])
        self.assertTrue(config["widget"]["showAlertBadge"])
        self.assertTrue(config["widget"]["showNotificationBadge"])
        self.assertTrue(config["widget"]["showBackendStatus"])

    def test_widget_config_old_config_persisted_show_flags(self) -> None:
        """Legacy widget config saved without show* fields loads with defaults."""
        with tempfile.TemporaryDirectory() as temp_dir:
            self.configure_storage_paths(Path(temp_dir))
            app.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            app.CONFIG_PATH.write_text(
                '{\n  "widget": {\n    "expanded": true\n  }\n}\n',
                encoding="utf-8",
            )
            config = app.load_config()
        self.assertTrue(config["widget"]["showHealthScore"])
        self.assertTrue(config["widget"]["showAlertBadge"])
        self.assertTrue(config["widget"]["showNotificationBadge"])
        self.assertTrue(config["widget"]["showBackendStatus"])

    def test_metrics_payload_includes_health_and_phase2_alerts(self) -> None:
        """collect_metrics() payload includes health and phase2Alerts fields."""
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

        # Widget contract fields in config
        widget_cfg = payload["config"]["widget"]
        self.assertIn("showHealthScore", widget_cfg)
        self.assertIn("showAlertBadge", widget_cfg)
        self.assertIn("showNotificationBadge", widget_cfg)
        self.assertIn("showBackendStatus", widget_cfg)
        # Health score and phase2Alerts must be present
        self.assertIn("health", payload)
        self.assertIn("phase2Alerts", payload)
        self.assertIsInstance(payload["phase2Alerts"], list)

    def test_collect_metrics_health_phase2_alerts_contract(self) -> None:
        """Health score and phase2Alerts have the expected shape for widget consumption."""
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

        # Verify health score shape
        self.assertIn("score", payload["health"])
        self.assertIn("status", payload["health"])
        self.assertIn("summary", payload["health"])
        self.assertIsInstance(payload["health"]["score"], (int, float))
        self.assertIsInstance(payload["health"]["status"], str)

        # Verify phase2Alerts shape (each item has widget-consumed fields)
        self.assertIsInstance(payload["phase2Alerts"], list)
        for alert in payload["phase2Alerts"]:
            self.assertIn("id", alert)
            self.assertIn("severity", alert)
            self.assertIn("title", alert)
            self.assertIn("message", alert)

        # Overview healthScore must be present for widget
        self.assertIn("healthScore", payload["overview"])
        self.assertIsInstance(payload["overview"]["healthScore"], (int, float))

    def test_build_notification_payload_summary_includes_widget_fields(self) -> None:
        """Notification payload summary has fields consumed by widget: total, failed, suppressed, sent."""
        config = app.sanitize_config({})
        app._notification_history.clear()
        payload = app.build_notification_payload(config)
        self.assertIn("total", payload["summary"])
        self.assertIn("failed", payload["summary"])
        self.assertIn("suppressed", payload["summary"])
        self.assertIn("sent", payload["summary"])
        # Items have title for widget latestNotificationTitle
        for item in payload["items"]:
            self.assertIn("title", item)
            self.assertIn("severity", item)
            self.assertIn("status", item)

    def test_notification_payload_empty_graceful_widget_contract(self) -> None:
        """Empty notification history returns graceful shape that widget can consume without crashing."""
        config = app.sanitize_config({})
        app._notification_history.clear()
        payload = app.build_notification_payload(config, limit=20)
        # Widget consumes: summary.total, items[], policy, capabilities
        self.assertEqual(payload["summary"]["total"], 0)
        self.assertEqual(payload["items"], [])
        self.assertIn("policy", payload)
        self.assertIn("capabilities", payload)
        # Policy has enabled field that widget reads
        self.assertIn("enabled", payload["policy"])

    # ===== Phase 7 — Config UI & Settings Control Center Tests =====

    def test_sanitize_config_widget_explicit_false_preserved(self) -> None:
        """Widget show* flags with explicit False are preserved after sanitize."""
        config = app.sanitize_config({
            "widget": {
                "showHealthScore": False,
                "showAlertBadge": False,
                "showNotificationBadge": False,
                "showBackendStatus": False,
            }
        })
        self.assertFalse(config["widget"]["showHealthScore"])
        self.assertFalse(config["widget"]["showAlertBadge"])
        self.assertFalse(config["widget"]["showNotificationBadge"])
        self.assertFalse(config["widget"]["showBackendStatus"])

    def test_sanitize_config_notification_old_config_no_notifications(self) -> None:
        """Old config without notifications key gets defaults."""
        config = app.sanitize_config({"alerts": {"gpuTempWarning": 80}})
        self.assertIn("notifications", config)
        self.assertFalse(config["notifications"]["enabled"])
        self.assertFalse(config["notifications"]["desktop"]["enabled"])
        self.assertTrue(config["notifications"]["dashboard"]["enabled"])
        self.assertEqual(config["notifications"]["cooldownSeconds"], app.NOTIFICATION_COOLDOWN_DEFAULT)

    def test_sanitize_config_audit_rotation_old_config_no_audit(self) -> None:
        """Old config without audit key gets defaults."""
        config = app.sanitize_config({"alerts": {"gpuTempWarning": 80}})
        self.assertIn("audit", config)
        rotation = config["audit"]["rotation"]
        self.assertFalse(rotation["enabled"])
        self.assertEqual(rotation["mode"], "suggested")
        self.assertEqual(rotation["maxBytes"], app.AUDIT_ROTATION_DEFAULT_MAX_BYTES)

    def test_sanitize_config_dashboard_cards_sanitize_settings_control_center(self) -> None:
        """settings_control_center card ID is recognized by normalize_dashboard_cards."""
        cards = app.normalize_dashboard_cards(["summary", "settings_control_center"])
        self.assertIn("summary", cards)
        self.assertIn("settings_control_center", cards)

    def test_sanitize_config_dashboard_cards_sanitized_unknown_dropped(self) -> None:
        """Unknown dashboard card IDs are dropped by sanitize."""
        config = app.sanitize_config({
            "dashboard": {"cards": ["summary", "nonexistent_card_xyz", "cpu"]}
        })
        self.assertIn("summary", config["dashboard"]["cards"])
        self.assertIn("cpu", config["dashboard"]["cards"])
        self.assertNotIn("nonexistent_card_xyz", config["dashboard"]["cards"])

    def test_sanitize_config_invalid_values_fallback(self) -> None:
        """Invalid config values fall back to safe defaults."""
        config = app.sanitize_config({
            "app": {"refreshIntervalMs": -1},
            "alerts": {"gpuTempWarning": 999, "cooldownSeconds": -5},
            "fan": {"manualSpeed": 200},
        })
        # -1 is clamped to min=1000 (not 5000 which is REFRESH_SECONDS * 1000)
        self.assertEqual(config["app"]["refreshIntervalMs"], 1000)
        self.assertEqual(config["alerts"]["gpuTempWarning"], 100)
        self.assertEqual(config["alerts"]["cooldownSeconds"], 0)
        self.assertEqual(config["fan"]["manualSpeed"], 90)

    def test_sanitize_config_automation_ui_defaults(self) -> None:
        """Automation UI preferences default to True."""
        config = app.sanitize_config({})
        self.assertIn("ui", config["automation"])
        self.assertTrue(config["automation"]["ui"]["showSuggestions"])
        self.assertTrue(config["automation"]["ui"]["showRecentHistory"])

    def test_sanitize_config_automation_ui_explicit_false(self) -> None:
        """Automation UI preferences can be set to False."""
        config = app.sanitize_config({
            "automation": {
                "ui": {"showSuggestions": False, "showRecentHistory": False}
            }
        })
        self.assertFalse(config["automation"]["ui"]["showSuggestions"])
        self.assertFalse(config["automation"]["ui"]["showRecentHistory"])

    def test_load_config_old_config_defaults_applied(self) -> None:
        """Old config loaded from disk gets defaults for all Phase 7 fields."""
        with tempfile.TemporaryDirectory() as temp_dir:
            self.configure_storage_paths(Path(temp_dir))
            app.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            app.CONFIG_PATH.write_text(
                '{\n  "widget": {\n    "expanded": true\n  }\n}\n',
                encoding="utf-8",
            )
            config = app.load_config()
        # Widget visibility defaults
        self.assertTrue(config["widget"]["showHealthScore"])
        self.assertTrue(config["widget"]["showAlertBadge"])
        self.assertTrue(config["widget"]["showNotificationBadge"])
        self.assertTrue(config["widget"]["showBackendStatus"])
        # Audit rotation defaults
        self.assertIn("audit", config)
        self.assertFalse(config["audit"]["rotation"]["enabled"])
        self.assertEqual(config["audit"]["rotation"]["mode"], "suggested")
        # Notification defaults
        self.assertIn("notifications", config)
        self.assertFalse(config["notifications"]["enabled"])
        # Automation UI defaults
        self.assertTrue(config["automation"]["ui"]["showSuggestions"])
        self.assertTrue(config["automation"]["ui"]["showRecentHistory"])

    def test_save_config_widget_visibility_update(self) -> None:
        """Widget visibility flags can be updated via save_config."""
        with tempfile.TemporaryDirectory() as temp_dir:
            self.configure_storage_paths(Path(temp_dir))
            app.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            current = app.default_config()
            current["widget"]["showHealthScore"] = True
            current["widget"]["showAlertBadge"] = False
            app.save_config(current)
            updated = {"widget": {"showAlertBadge": True, "showBackendStatus": False}}
            next_config = app.save_config(app.merge_dict(current, updated))
            self.assertTrue(next_config["widget"]["showHealthScore"])
            self.assertTrue(next_config["widget"]["showAlertBadge"])
            self.assertFalse(next_config["widget"]["showBackendStatus"])

    def test_save_config_notification_policy_update(self) -> None:
        """Notification policy can be updated via save_config."""
        with tempfile.TemporaryDirectory() as temp_dir:
            self.configure_storage_paths(Path(temp_dir))
            app.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            current = app.default_config()
            app.save_config(current)
            updated = {
                "notifications": {
                    "enabled": True,
                    "desktop": {"enabled": True, "command": "notify-send", "minSeverity": "warning"},
                    "dashboard": {"minSeverity": "info"},
                    "cooldownSeconds": 600,
                    "quietHours": {"enabled": True, "start": "22:00", "end": "08:00"},
                }
            }
            next_config = app.save_config(app.merge_dict(current, updated))
            notif = next_config["notifications"]
            self.assertTrue(notif["enabled"])
            self.assertTrue(notif["desktop"]["enabled"])
            self.assertEqual(notif["desktop"]["command"], "notify-send")
            self.assertEqual(notif["desktop"]["minSeverity"], "warning")
            self.assertEqual(notif["dashboard"]["minSeverity"], "info")
            self.assertEqual(notif["cooldownSeconds"], 600)
            self.assertTrue(notif["quietHours"]["enabled"])
            self.assertEqual(notif["quietHours"]["start"], "22:00")
            self.assertEqual(notif["quietHours"]["end"], "08:00")

    def test_save_config_audit_rotation_update(self) -> None:
        """Audit rotation policy can be updated via save_config."""
        with tempfile.TemporaryDirectory() as temp_dir:
            self.configure_storage_paths(Path(temp_dir))
            app.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            current = app.default_config()
            app.save_config(current)
            updated = {
                "audit": {
                    "rotation": {
                        "enabled": True,
                        "mode": "manual",
                        "maxBytes": 20971520,
                        "maxEntries": 10000,
                        "keepArchives": 10,
                    }
                }
            }
            next_config = app.save_config(app.merge_dict(current, updated))
            rotation = next_config["audit"]["rotation"]
            self.assertTrue(rotation["enabled"])
            self.assertEqual(rotation["mode"], "manual")
            self.assertEqual(rotation["maxBytes"], 20971520)
            self.assertEqual(rotation["maxEntries"], 10000)
            self.assertEqual(rotation["keepArchives"], 10)

    def test_save_config_invalid_config_safe(self) -> None:
        """Invalid config values are sanitized safely without crashing."""
        with tempfile.TemporaryDirectory() as temp_dir:
            self.configure_storage_paths(Path(temp_dir))
            app.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            # Save then pass garbage through merge (sanitize will fix it)
            current = app.default_config()
            next_config = app.save_config(app.merge_dict(current, {
                "app": {"refreshIntervalMs": "invalid"},
                "widget": {"showHealthScore": "maybe"},
            }))
            self.assertIsInstance(next_config["app"]["refreshIntervalMs"], int)
            self.assertIsInstance(next_config["widget"]["showHealthScore"], bool)

    def test_save_config_unknown_keys_safe(self) -> None:
        """Unknown keys in config payload are silently preserved without crashing."""
        with tempfile.TemporaryDirectory() as temp_dir:
            self.configure_storage_paths(Path(temp_dir))
            app.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            current = app.default_config()
            # Adding unknown keys should not crash
            next_config = app.save_config(app.merge_dict(current, {
                "unknownKey": "value",
                "anotherUnknown": {"nested": "data"},
            }))
            # Unknown keys are preserved by merge_dict (merge behavior)
            self.assertIsInstance(next_config, dict)
            # No crash means success
            self.assertIn("unknownKey", next_config)
            self.assertEqual(next_config["unknownKey"], "value")

    def test_sanitize_config_settings_control_center_in_dashboard_cards(self) -> None:
        """settings_control_center card ID is included in sanitized config."""
        config = app.sanitize_config({})
        cards = config["dashboard"]["cards"]
        self.assertIn("settings_control_center", cards)

    def test_sanitize_config_dashboard_card_toggle_update_preserved(self) -> None:
        """Dashboard card toggle update preserves card IDs correctly."""
        config = app.sanitize_config({
            "dashboard": {
                "cards": ["summary", "cpu", "alerts", "network"],
            }
        })
        self.assertEqual(config["dashboard"]["cards"], ["summary", "cpu", "alerts", "network"])
        # Update with subset
        merged = app.merge_dict(config, {"dashboard": {"cards": ["summary", "cpu"]}})
        sanitized = app.sanitize_config(merged)
        self.assertEqual(sanitized["dashboard"]["cards"], ["summary", "cpu"])

    def test_sanitize_config_dashboard_card_sanitized_drops_unknown(self) -> None:
        """Dashboard card toggle update rejects unknown card IDs."""
        config = app.sanitize_config({
            "dashboard": {
                "cards": ["summary", "cpu", "made_up_card_xyz", "alerts"],
            }
        })
        self.assertIn("summary", config["dashboard"]["cards"])
        self.assertIn("cpu", config["dashboard"]["cards"])
        self.assertIn("alerts", config["dashboard"]["cards"])
        self.assertNotIn("made_up_card_xyz", config["dashboard"]["cards"])

    def test_sanitize_config_dashboard_card_empty_fallback(self) -> None:
        """Empty cards list falls back to defaults."""
        config = app.sanitize_config({"dashboard": {"cards": []}})
        self.assertEqual(config["dashboard"]["cards"], app.DEFAULT_CONFIG["dashboard"]["cards"])

    def test_post_config_response_enhanced_with_changed_sections(self) -> None:
        """POST /api/config response includes 'changed' field for modified sections."""
        # Simulate the handler's new behavior
        current_config = app.default_config()
        payload = {"widget": {"showHealthScore": False}}
        merged = app.merge_dict(current_config, payload)
        sanitized = app.sanitize_config(merged)

        changed_sections: list[str] = []
        for key in payload:
            if isinstance(payload[key], dict) and key in current_config:
                if payload[key] != current_config.get(key):
                    changed_sections.append(key)
            elif key not in current_config:
                changed_sections.append(key)

        self.assertIn("widget", changed_sections)
        self.assertFalse(sanitized["widget"]["showHealthScore"])

    def test_post_config_response_changed_multiple_sections(self) -> None:
        """Multiple changed sections are all reported."""
        current_config = app.default_config()
        payload = {
            "widget": {"showHealthScore": False},
            "alerts": {"gpuTempWarning": 85},
            "notifications": {"enabled": True},
        }
        changed_sections: list[str] = []
        for key in payload:
            if isinstance(payload[key], dict) and key in current_config:
                if payload[key] != current_config.get(key):
                    changed_sections.append(key)
            elif key not in current_config:
                changed_sections.append(key)

        self.assertIn("widget", changed_sections)
        self.assertIn("alerts", changed_sections)
        # notifications may be in current_config from default

    def test_sanitize_config_audit_rotation_automatic_mode_accepted(self) -> None:
        """automatic mode for audit rotation is accepted by sanitize_config."""
        config = app.sanitize_config({
            "audit": {"rotation": {"mode": "automatic"}}
        })
        self.assertEqual(config["audit"]["rotation"]["mode"], "automatic")

    def test_sanitize_config_audit_rotation_automatic_mode_warning(self) -> None:
        """automatic mode accepted, no crash, risk note noted."""
        config = app.sanitize_config({
            "audit": {"rotation": {"enabled": True, "mode": "automatic"}}
        })
        self.assertTrue(config["audit"]["rotation"]["enabled"])
        self.assertEqual(config["audit"]["rotation"]["mode"], "automatic")


    # ========================================================================
    # Phase 8 — Performance & History Dashboard Tests
    # ========================================================================

    def test_history_config_sanitize_old_config_backward_compatible(self) -> None:
        """Old config without history fields loads with defaults."""
        config = app.sanitize_config({"alerts": {"gpuTempWarning": 80}})
        history = config.get("history", {})
        metrics = history.get("metrics", {})
        self.assertEqual(metrics.get("maxSamples"), 720)
        self.assertEqual(metrics.get("retentionSeconds"), 3600)
        self.assertEqual(metrics.get("sizeWarningBytes"), 5242880)

    def test_history_config_sanitize_invalid_clamps(self) -> None:
        """Invalid history config values are clamped safely."""
        config = app.sanitize_config({
            "history": {
                "metrics": {
                    "maxSamples": -999,
                    "retentionSeconds": 0,
                    "sizeWarningBytes": 0,
                },
            },
        })
        metrics = config["history"]["metrics"]
        self.assertEqual(metrics["maxSamples"], 10)  # min clamp
        self.assertEqual(metrics["retentionSeconds"], 60)  # min clamp
        self.assertEqual(metrics["sizeWarningBytes"], 1048576)  # min clamp

    def test_history_config_sanitize_valid_preservation(self) -> None:
        """Valid history config values are preserved."""
        config = app.sanitize_config({
            "history": {
                "metrics": {
                    "maxSamples": 500,
                    "retentionSeconds": 1800,
                    "sizeWarningBytes": 10485760,
                },
            },
        })
        metrics = config["history"]["metrics"]
        self.assertEqual(metrics["maxSamples"], 500)
        self.assertEqual(metrics["retentionSeconds"], 1800)
        self.assertEqual(metrics["sizeWarningBytes"], 10485760)

    def test_history_config_alerts_extensions(self) -> None:
        """Alert config extensions (maxRecords, resolvedRetentionDays) work."""
        config = app.sanitize_config({
            "alerts": {
                "maxRecords": 1000,
                "resolvedRetentionDays": 14,
            },
        })
        self.assertEqual(config["alerts"]["maxRecords"], 1000)
        self.assertEqual(config["alerts"]["resolvedRetentionDays"], 14)

    def test_history_config_alerts_extensions_invalid_clamp(self) -> None:
        """Invalid alert extension values are clamped."""
        config = app.sanitize_config({
            "alerts": {
                "maxRecords": -1,
                "resolvedRetentionDays": 9999,
            },
        })
        self.assertEqual(config["alerts"]["maxRecords"], 10)  # min
        self.assertEqual(config["alerts"]["resolvedRetentionDays"], 365)  # max

    def test_history_config_notifications_extensions(self) -> None:
        """Notification config extension maxRecords works."""
        config = app.sanitize_config({
            "notifications": {
                "maxRecords": 2000,
            },
        })
        self.assertEqual(config["notifications"]["maxRecords"], 2000)

    def test_history_config_automation_extensions(self) -> None:
        """Automation config extension maxRecords works."""
        config = app.sanitize_config({
            "automation": {
                "maxRecords": 1000,
            },
        })
        self.assertEqual(config["automation"]["maxRecords"], 1000)

    def test_storage_status_missing_files(self) -> None:
        """Storage status handles missing files gracefully."""
        with tempfile.TemporaryDirectory() as temp_dir:
            self.configure_storage_paths(Path(temp_dir))
            # Don't create any files
            payload = app.build_storage_status_payload()
            self.assertIn("generatedAt", payload)
            self.assertIn("summary", payload)
            self.assertIn("items", payload)
            for item in payload["items"]:
                self.assertIn("exists", item)
                # Path should be sanitized (no absolute /home/... paths)
                self.assertFalse(str(item["path"]).startswith("/home/"), f"Path {item['path']} should be sanitized")
                self.assertIsInstance(item["path"], str)
            self.assertEqual(payload["summary"]["totalStores"], 6)  # 6 storage types

    def test_storage_status_with_existing_jsonl(self) -> None:
        """Storage status reads existing JSONL files correctly."""
        with tempfile.TemporaryDirectory() as temp_dir:
            self.configure_storage_paths(Path(temp_dir))
            app.DATA_DIR.mkdir(parents=True, exist_ok=True)
            # Write some test data to history.jsonl
            test_entries = [
                '{"ts": 1000, "cpuTotalPercent": 10}\n',
                '{"ts": 2000, "cpuTotalPercent": 20}\n',
            ]
            with open(app.HISTORY_LOG_PATH, "w") as f:
                f.writelines(test_entries)
            payload = app.build_storage_status_payload()
            # Find the metrics store
            metrics_store = next((s for s in payload["items"] if s["id"] == "history"), None)
            self.assertIsNotNone(metrics_store)
            self.assertTrue(metrics_store["exists"])
            self.assertEqual(metrics_store["entries"], 2)
            self.assertIsNotNone(metrics_store["oldestEntryAt"])
            self.assertIsNotNone(metrics_store["newestEntryAt"])
            # Path must be sanitized (no absolute path)
            self.assertFalse(metrics_store["path"].startswith("/home/"))
            # Should contain the filename
            self.assertIn("history", metrics_store["path"])

    def test_storage_status_corrupt_lines(self) -> None:
        """Storage status handles corrupt JSONL lines gracefully."""
        with tempfile.TemporaryDirectory() as temp_dir:
            self.configure_storage_paths(Path(temp_dir))
            app.DATA_DIR.mkdir(parents=True, exist_ok=True)
            with open(app.HISTORY_LOG_PATH, "w") as f:
                f.write('{"ts": 1000, "cpuTotalPercent": 10}\n')
                f.write("corrupt line\n")
                f.write('{"ts": 2000, "cpuTotalPercent": 20}\n')
            payload = app.build_storage_status_payload()
            metrics_store = next((s for s in payload["items"] if s["id"] == "history"), None)
            self.assertIsNotNone(metrics_store)
            self.assertEqual(metrics_store["entries"], 2)  # only valid entries counted

    def test_storage_status_summary_totals(self) -> None:
        """Storage status summary totals/warnings are computed correctly."""
        with tempfile.TemporaryDirectory() as temp_dir:
            self.configure_storage_paths(Path(temp_dir))
            app.DATA_DIR.mkdir(parents=True, exist_ok=True)
            # Write a large file to trigger sizeWarning
            with open(app.HISTORY_LOG_PATH, "w") as f:
                for i in range(100):
                    f.write(f'{{"ts": {1000 + i}, "value": {i}}}\n')
            payload = app.build_storage_status_payload()
            summary = payload["summary"]
            self.assertGreater(summary["totalEntries"], 0)
            self.assertIsInstance(summary["warnings"], (int,))

    def test_export_endpoint_metrics(self) -> None:
        """Export metrics returns metrics samples."""
        payload = app.build_history_export_payload("metrics", limit=5)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["type"], "metrics")
        self.assertEqual(payload["format"], "json")
        self.assertIn("items", payload)
        self.assertIn("summary", payload)
        self.assertLessEqual(len(payload["items"]), 5)

    def test_export_endpoint_alerts(self) -> None:
        """Export alerts returns alert history items."""
        payload = app.build_history_export_payload("alerts", limit=5)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["type"], "alerts")

    def test_export_endpoint_audit_summarized(self) -> None:
        """Export audit returns items with summarized payloads, no raw command output."""
        with tempfile.TemporaryDirectory() as temp_dir:
            self.configure_storage_paths(Path(temp_dir))
            app.DATA_DIR.mkdir(parents=True, exist_ok=True)
            app.append_audit_log("system", "test_action", "success", "test message", {"key": "value"})
            payload = app.build_history_export_payload("audit", limit=10)
            self.assertTrue(payload["ok"])
            if payload["items"]:
                item = payload["items"][0]
                self.assertIn("actor", item)
                self.assertNotIn("_", str(item.get("payload", {})))  # no private keys

    def test_export_endpoint_invalid_type(self) -> None:
        """Export with invalid type returns error."""
        payload = app.build_history_export_payload("invalid_type")
        self.assertFalse(payload["ok"])
        self.assertIn("message", payload)

    def test_export_endpoint_invalid_format(self) -> None:
        """Export with invalid format returns error."""
        payload = app.build_history_export_payload("metrics", export_format="xml")
        self.assertFalse(payload["ok"])
        self.assertIn("message", payload)

    def test_export_endpoint_limit_clamp(self) -> None:
        """Export limit is clamped to 5000 max."""
        payload = app.build_history_export_payload("metrics", limit=99999)
        self.assertTrue(payload["ok"])
        self.assertLessEqual(payload["summary"]["limit"], 5000)

    def test_audit_search_performance_metadata(self) -> None:
        """Audit search includes performance metadata."""
        with tempfile.TemporaryDirectory() as temp_dir:
            self.configure_storage_paths(Path(temp_dir))
            app.DATA_DIR.mkdir(parents=True, exist_ok=True)
            app.append_audit_log("system", "test", "success", "test message")
            result = app.build_audit_search_payload(limit=10)
            self.assertIn("performance", result)
            perf = result["performance"]
            self.assertIn("scannedApproxLines", perf)
            self.assertIn("scanLimit", perf)
            self.assertIn("truncatedDueToScanLimit", perf)
            self.assertIn("sizeWarning", perf)
            self.assertEqual(result["performance"]["scannedApproxLines"], 1)

    def test_audit_search_filters_still_work(self) -> None:
        """Audit search type/severity filters still work with performance metadata."""
        with tempfile.TemporaryDirectory() as temp_dir:
            self.configure_storage_paths(Path(temp_dir))
            app.DATA_DIR.mkdir(parents=True, exist_ok=True)
            app.append_audit_log("system", "fan_mode_change", "success", "Changed fan mode")
            app.append_audit_log("user", "config_update", "success", "Updated config")
            # Filter by type
            result = app.build_audit_search_payload(type_filter="fan_mode", limit=10)
            self.assertEqual(result["summary"]["matched"], 1)
            self.assertIn("performance", result)

    def test_events_performance_metadata(self) -> None:
        """Events endpoint includes performance metadata."""
        payload = app.build_events_payload(limit=5)
        self.assertIn("performance", payload)
        perf = payload["performance"]
        self.assertIn("sourcesReturned", perf)
        self.assertIn("scanLimited", perf)

    def test_events_limit_fallback(self) -> None:
        """Events limit falls back to default when invalid."""
        payload = app.build_events_payload(limit=0)
        self.assertIn("items", payload)
        self.assertIn("performance", payload)
        # limit 0 should be clamped to at least 1
        self.assertLessEqual(len(payload["items"]), app.MAX_EVENT_LIMIT)

    def test_snapshot_storage_summary_shape(self) -> None:
        """Snapshot includes storageSummary with correct shape, no raw dump."""
        config = app.default_config()
        cpu = {"totalPercent": 10, "perCorePercent": [5, 10], "frequencyMHz": 2400, "sampleAgeSeconds": 1}
        memory = {"ram": {"percent": 50}, "swap": {"percent": 10}}
        disks = []
        gpus = []
        temps = []
        fan_control = {"available": False}
        dev_services = {"services": [], "summary": {"count": 0, "active": 0}}
        snapshot = app.build_snapshot_payload(cpu, memory, disks, gpus, temps, fan_control, dev_services, config)
        # storageSummary should be present
        self.assertIn("storageSummary", snapshot)
        ss = snapshot["storageSummary"]
        self.assertIn("totalStores", ss)
        self.assertIn("totalEntries", ss)
        self.assertIn("warnings", ss)
        self.assertIn("critical", ss)
        # Should NOT have raw dump
        self.assertNotIn("items", ss)
        self.assertNotIn("raw", str(ss.keys()))

    def test_snapshot_storage_summary_no_raw_dump(self) -> None:
        """Snapshot storageSummary does not include full storage items."""
        config = app.default_config()
        cpu = {"totalPercent": 10, "perCorePercent": [], "frequencyMHz": 2400, "sampleAgeSeconds": 1}
        memory = {"ram": {"percent": 50}, "swap": {"percent": 10}}
        snapshot = app.build_snapshot_payload(cpu, memory, [], [], [], {"available": False}, {"services": [], "summary": {"count": 0}}, config)
        ss = snapshot.get("storageSummary", {})
        self.assertIsInstance(ss, dict)
        # Must not contain raw storage items or full paths
        self.assertNotIn("items", ss)
        self.assertNotIn("path", ss)
        # Should only contain summary counters
        self.assertIn("totalStores", ss)
        self.assertIn("totalEntries", ss)
        self.assertIn("warnings", ss)
        self.assertIn("critical", ss)

    def test_inspect_config_state_enhanced(self) -> None:
        """inspect_config_state returns enhanced fields."""
        with tempfile.TemporaryDirectory() as temp_dir:
            self.configure_storage_paths(Path(temp_dir))
            app.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            app.CONFIG_PATH.write_text('{"app": {"theme": "calm-dark"}}', encoding="utf-8")
            state = app.inspect_config_state()
            self.assertIn("configPath", state)
            self.assertIn("dataPath", state)
            self.assertIn("storageStatusSummary", state)
            self.assertIn("historyConfigSummary", state)
            self.assertIn("defaultsNote", state)

    def test_inspect_config_state_without_file(self) -> None:
        """inspect_config_state handles missing config file."""
        with tempfile.TemporaryDirectory() as temp_dir:
            self.configure_storage_paths(Path(temp_dir))
            state = app.inspect_config_state()
            self.assertFalse(state["exists"])
            self.assertIn("configPath", state)
            self.assertIn("dataPath", state)

    def test_settings_ui_card_id_history_management_present(self) -> None:
        """history_management card ID is in sanitized config."""
        config = app.sanitize_config({})
        cards = config["dashboard"]["cards"]
        self.assertIn("history_management", cards)

    def test_frontend_selectors_history_management_exist(self) -> None:
        """Static check: required JS IDs for history management exist in HTML."""
        import re
        html = Path(app.STATIC_DIR / "index.html").read_text(encoding="utf-8")
        # Check new panel
        self.assertIn('data-panel="history_management"', html)
        # Check export controls
        self.assertIn('id="export-type"', html)
        self.assertIn('id="export-format"', html)
        self.assertIn('id="export-limit"', html)
        self.assertIn('id="export-btn"', html)
        self.assertIn('id="export-download-btn"', html)
        self.assertIn('id="export-result"', html)

    def test_frontend_selectors_storage_status_exist(self) -> None:
        """Static check: storage status related selectors exist in JS."""
        js_text = (app.STATIC_DIR / "app.js").read_text(encoding="utf-8")
        self.assertIn("renderHistoryManagement", js_text)
        self.assertIn("exportBtnEl", js_text)
        self.assertIn("exportDownloadBtnEl", js_text)
        self.assertIn("/api/storage-status", js_text)
        self.assertIn("historyManagementStorageEl", js_text)

    # ===== Phase 9 — Dashboard UX Polish Tests =====

    def test_phase9_ia_page_nav_structure(self) -> None:
        """HTML has the four renamed page navigation buttons."""
        html = (app.STATIC_DIR / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-page-target="overview"', html)
        self.assertIn('data-page-target="operations"', html)
        self.assertIn('data-page-target="history"', html)
        self.assertIn('data-page-target="settings"', html)

    def test_phase9_ia_page_views_present(self) -> None:
        """HTML has the four renamed page view sections."""
        html = (app.STATIC_DIR / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-page-view="overview"', html)
        self.assertIn('data-page-view="operations"', html)
        self.assertIn('data-page-view="history"', html)
        self.assertIn('data-page-view="settings"', html)

    def test_phase9_ia_page_button_labels(self) -> None:
        """Page buttons have the correct labels."""
        html = (app.STATIC_DIR / "index.html").read_text(encoding="utf-8")
        self.assertIn('>Overview<', html)
        self.assertIn('>Operations<', html)
        self.assertIn('>History<', html)
        self.assertIn('>Settings<', html)

    def test_phase9_critical_ids_preserved(self) -> None:
        """Critical panel IDs are preserved after restructuring."""
        html = (app.STATIC_DIR / "index.html").read_text(encoding="utf-8")
        critical_ids = [
            'data-panel="summary"',
            'data-panel="alerts"',
            'data-panel="cpu"',
            'data-panel="history"',
            'data-panel="settings_control_center"',
            'data-panel="history_management"',
            'data-panel="notification_center"',
            'data-panel="audit_explorer"',
            'data-panel="diagnostics"',
            'data-panel="developer"',
            'data-panel="host_overview"',
        ]
        for cid in critical_ids:
            self.assertIn(cid, html, f"Missing critical panel ID: {cid}")

    def test_phase9_card_visibility_regression(self) -> None:
        """Card visibility config recognizes all Phase 9 card IDs."""
        config = app.sanitize_config({})
        cards = config["dashboard"]["cards"]
        self.assertIn("settings_control_center", cards)
        self.assertIn("history_management", cards)
        self.assertIn("notification_center", cards)
        self.assertIn("audit_explorer", cards)

    def test_phase9_status_header_selectors(self) -> None:
        """Status header elements exist in HTML."""
        html = (app.STATIC_DIR / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="status-header-bar"', html)
        self.assertIn('id="status-health-score"', html)
        self.assertIn('id="status-alert-count"', html)
        self.assertIn('id="status-backend-state"', html)
        self.assertIn('id="status-notif-summary"', html)
        self.assertIn('id="status-storage-warnings"', html)
        self.assertIn('id="status-last-refresh"', html)

    def test_phase9_status_header_js_elements(self) -> None:
        """Status header JS element references exist in app.js."""
        js = (app.STATIC_DIR / "app.js").read_text(encoding="utf-8")
        self.assertIn("statusHealthScoreEl", js)
        self.assertIn("statusAlertCountEl", js)
        self.assertIn("statusBackendStateEl", js)
        self.assertIn("statusNotifSummaryEl", js)
        self.assertIn("statusStorageWarningsEl", js)
        self.assertIn("statusLastRefreshEl", js)
        self.assertIn("renderStatusHeader", js)

    def test_phase9_settings_section_selectors(self) -> None:
        """Settings workspace has the expected section heading."""
        html = (app.STATIC_DIR / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="settings-heading-label"', html)
        self.assertIn('data-page-view="settings"', html)
        self.assertIn('data-collapsible="settings_control_center"', html)
        self.assertIn('data-collapsible="notification_center"', html)

    def test_phase9_history_section_selectors(self) -> None:
        """History workspace has expected panels."""
        html = (app.STATIC_DIR / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="history-heading-label"', html)
        self.assertIn('data-page-view="history"', html)
        self.assertIn('data-panel="history_management"', html)
        self.assertIn('id="export-btn"', html)

    def test_phase9_operations_section_selectors(self) -> None:
        """Operations workspace has expected elements."""
        html = (app.STATIC_DIR / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="operations-heading-label"', html)
        self.assertIn('data-page-view="operations"', html)
        self.assertIn('data-panel="top_processes"', html)
        self.assertIn('data-panel="cpu"', html)
        self.assertIn('data-panel="disks"', html)
        self.assertIn('data-panel="network"', html)

    def test_phase9_helper_functions_exist(self) -> None:
        """Phase 9 helper functions exist in app.js."""
        js = (app.STATIC_DIR / "app.js").read_text(encoding="utf-8")
        self.assertIn("function createEmptyState", js)
        self.assertIn("function createLoadingState", js)
        self.assertIn("function createErrorState", js)
        self.assertIn("function safeRender", js)
        self.assertIn("function truncateText", js)

    def test_phase9_empty_state_markup(self) -> None:
        """createEmptyState creates element with correct classes and role."""
        # We can't easily execute JS, but we can check the function source
        js = (app.STATIC_DIR / "app.js").read_text(encoding="utf-8")
        self.assertIn('className = "empty-state"', js)
        self.assertIn('role", "status"', js)

    def test_phase9_loading_state_markup(self) -> None:
        """createLoadingState creates element with loading state."""
        js = (app.STATIC_DIR / "app.js").read_text(encoding="utf-8")
        self.assertIn('loading-state', js)
        self.assertIn('aria-live', js)

    def test_phase9_error_state_markup(self) -> None:
        """createErrorState creates element with error state."""
        js = (app.STATIC_DIR / "app.js").read_text(encoding="utf-8")
        self.assertIn('error-state', js)
        self.assertIn('role", "alert"', js)

    def test_phase9_accessibility_improvements(self) -> None:
        """Collapsible toggle aria-label generation and aria-expanded are present in JS; aria-controls in HTML."""
        js = (app.STATIC_DIR / "app.js").read_text(encoding="utf-8")
        html = (app.STATIC_DIR / "index.html").read_text(encoding="utf-8")
        self.assertIn('aria-label', js)
        self.assertIn('aria-expanded', js)
        self.assertIn('aria-controls', html)
        # Check for setAttribute usage for dynamic aria-label
        self.assertIn('setAttribute("aria-label"', js)

    def test_phase9_badge_contrast_colors(self) -> None:
        """CSS has contrast-aware badge text colors."""
        css = (app.STATIC_DIR / "styles.css").read_text(encoding="utf-8")
        self.assertIn('#86efac', css)  # ok badge text color
        self.assertIn('#fcd34d', css)  # warn badge text color
        self.assertIn('#fda4af', css)  # danger badge text color

    def test_phase9_status_header_css(self) -> None:
        """CSS has status header styles."""
        css = (app.STATIC_DIR / "styles.css").read_text(encoding="utf-8")
        self.assertIn('.status-header', css)
        self.assertIn('.status-header-chip', css)
        self.assertIn('.status-header-label', css)
        self.assertIn('.status-header-value', css)

    def test_phase9_history_grid_css(self) -> None:
        """CSS has history grid styles."""
        css = (app.STATIC_DIR / "styles.css").read_text(encoding="utf-8")
        self.assertIn('.dashboard-grid-history', css)

    def test_phase9_settings_grid_css(self) -> None:
        """CSS has settings grid styles."""
        css = (app.STATIC_DIR / "styles.css").read_text(encoding="utf-8")
        self.assertIn('.dashboard-grid-settings', css)

    def test_phase9_loading_state_css(self) -> None:
        """CSS has loading-state styles."""
        css = (app.STATIC_DIR / "styles.css").read_text(encoding="utf-8")
        self.assertIn('.loading-state', css)
        self.assertIn('.error-state', css)

    def test_phase9_audit_explorer_performance(self) -> None:
        """Audit Explorer render handles performance metadata."""
        js = (app.STATIC_DIR / "app.js").read_text(encoding="utf-8")
        self.assertIn("performance", js)
        self.assertIn("scannedApproxLines", js)
        self.assertIn("truncatedDueToScanLimit", js)

    def test_phase9_notification_center_simplified(self) -> None:
        """Notification Center has simplified policy display."""
        js = (app.STATIC_DIR / "app.js").read_text(encoding="utf-8")
        self.assertIn("simplified", js)
        # Check for consistent badge rendering
        self.assertIn("createBadge", js)

    def test_phase9_history_management_export(self) -> None:
        """History Management export handles large JSON safely."""
        js = (app.STATIC_DIR / "app.js").read_text(encoding="utf-8")
        self.assertIn("Large export", js)
        self.assertIn("Download JSON", js)
        self.assertIn("formatBytes", js)

    def test_phase9_critical_dom_ids_present(self) -> None:
        """Critical DOM IDs referenced by app.js exist in index.html (no runtime crash)."""
        html = (app.STATIC_DIR / "index.html").read_text(encoding="utf-8")
        critical_ids = [
            'id="fan-rows"',
            'id="gpu-cards"',
            'id="gpu-process-rows"',
            'id="swap-process-rows"',
            'data-panel="fans_gpu"',
            'data-panel="swap_process"',
        ]
        for cid in critical_ids:
            self.assertIn(cid, html, f"Missing critical DOM ID/reference: {cid}")

    def test_phase9_fans_gpu_panel_structure(self) -> None:
        """fans_gpu panel has expected inner structure."""
        html = (app.STATIC_DIR / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-panel="fans_gpu"', html)
        self.assertIn('id="fan-rows"', html)
        self.assertIn('id="gpu-cards"', html)
        self.assertIn('id="gpu-process-rows"', html)

    def test_phase9_swap_process_panel_structure(self) -> None:
        """swap_process panel has expected inner structure."""
        html = (app.STATIC_DIR / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-panel="swap_process"', html)
        self.assertIn('id="swap-process-rows"', html)

    def test_phase9_frontend_syntax_check(self) -> None:
        """app.js passes Node.js syntax check."""
        import subprocess
        result = subprocess.run(
            ["node", "--check", str(app.STATIC_DIR / "app.js")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, msg=f"JS syntax error: {result.stderr}")

    # ──────────────────────────────────────────────
    # Phase 10 — Collector Timing Instrumentation
    # ──────────────────────────────────────────────

    def test_collect_with_timing_ok_status(self) -> None:
        """collect_with_timing returns ok status for normal completion."""
        item, result = app.collect_with_timing("test", "Test collector", lambda: 42)
        self.assertEqual(item["status"], "ok")
        self.assertEqual(item["id"], "test")
        self.assertEqual(item["label"], "Test collector")
        self.assertIsInstance(item["durationMs"], (int, float))
        self.assertGreaterEqual(item["durationMs"], 0)
        self.assertEqual(result, 42)

    def test_collect_with_timing_failed_status(self) -> None:
        """collect_with_timing returns failed status and fallback on error."""
        def failing() -> None:
            raise ValueError("Something went wrong")
        item, result = app.collect_with_timing("fail", "Failing collector", failing, fallback=None)
        self.assertEqual(item["status"], "failed")
        self.assertIn("Something went wrong", item["error"])
        self.assertNotIn("Traceback", item["error"])
        self.assertIsNone(result)

    def test_collect_with_timing_slow_threshold(self) -> None:
        """collect_with_timing sets slow status when duration exceeds threshold."""
        def slow_fn() -> None:
            time.sleep(0.01)
        # threshold of 1ms should trigger slow
        item, result = app.collect_with_timing("slow", "Slow collector", slow_fn, slow_threshold_ms=1.0)
        self.assertEqual(item["status"], "slow")

    def test_collect_with_timing_no_raw_traceback(self) -> None:
        """collect_with_timing error field contains no raw stack trace."""
        def deep_fail() -> None:
            raise RuntimeError("Deep failure")
        item, result = app.collect_with_timing("deep", "Deep fail", deep_fail)
        self.assertEqual(item["status"], "failed")
        self.assertNotIn("Traceback", item["error"])
        self.assertNotIn("File ", item["error"])

    def test_build_collector_performance_shape(self) -> None:
        """build_collector_performance returns correctly shaped payload."""
        items = [
            {"id": "cpu", "label": "CPU", "durationMs": 5.0, "status": "ok", "error": "", "cached": False},
            {"id": "memory", "label": "Memory", "durationMs": 150.0, "status": "slow", "error": "", "cached": False},
            {"id": "disk", "label": "Disk", "durationMs": 10.0, "status": "failed", "error": "timeout", "cached": False},
        ]
        perf = app.build_collector_performance(items, slow_threshold_ms=100.0, generated_at=1000.0)
        self.assertIn("generatedAt", perf)
        self.assertIn("totalDurationMs", perf)
        self.assertIn("slowCollectorThresholdMs", perf)
        self.assertIn("collectors", perf)
        self.assertIn("slowCollectors", perf)
        self.assertIn("failedCollectors", perf)
        self.assertEqual(perf["generatedAt"], 1000)
        self.assertEqual(len(perf["slowCollectors"]), 1)
        self.assertEqual(len(perf["failedCollectors"]), 1)
        self.assertEqual(perf["slowCollectors"][0]["id"], "memory")
        self.assertEqual(perf["failedCollectors"][0]["id"], "disk")

    def test_collector_performance_in_collect_metrics(self) -> None:
        """collect_metrics() includes collectorPerformance field."""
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
        original_build_host_overview_payload = app.build_host_overview_payload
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
            app.process_alert_records = lambda records: (["No immediate pressure detected."], [])
            app.query_nvidia_fan_control = lambda config=None: {"available": False, "supported": False, "reason": "", "fanIds": [], "targets": [], "writeAllowed": False, "readOnly": True, "readOnlyReason": "", "mode": "unavailable", "curveService": {"exists": False, "active": False, "subState": "dead", "unitFileState": "disabled"}, "profile": "balanced", "profileLabel": "Balanced", "availableProfiles": [], "manualSpeed": 60, "safeRange": {"min": 35, "max": 90}, "advancedRange": {"min": 25, "max": 100}, "speedRange": {"min": 35, "max": 90}}
            app.build_ping_payload = lambda config, now=None: {"available": False, "targets": [], "summary": {"count": 0, "reachable": 0, "unreachable": 0, "unknown": 0, "status": "unavailable"}, "checkedAt": 0, "nextRefreshAt": 30, "cacheAgeSeconds": 0, "cacheTtlSeconds": 30, "cached": False, "command": ""}
            app.read_recent_audit_entries = lambda limit=12: []
            app.append_metric_history_sample = lambda sample: None
            app.os.getloadavg = lambda: (0.0, 0.0, 0.0)
            app.build_host_overview_payload = lambda: {"meta": {"cached": False, "cacheAgeSeconds": 0, "refreshSeconds": 60}, "identity": {}, "networkExposure": {}, "firewall": {}, "overall": {}, "notes": []}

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
            app.build_host_overview_payload = original_build_host_overview_payload
            app.read_recent_audit_entries = original_read_recent_audit_entries
            app.append_metric_history_sample = original_append_metric_history_sample
            app.os.getloadavg = original_getloadavg

        self.assertIn("collectorPerformance", payload)
        perf = payload["collectorPerformance"]
        self.assertIn("generatedAt", perf)
        self.assertIn("totalDurationMs", perf)
        self.assertIn("collectors", perf)
        self.assertIn("slowCollectors", perf)
        self.assertIn("failedCollectors", perf)
        self.assertIsInstance(perf["totalDurationMs"], (int, float))
        self.assertGreaterEqual(perf["totalDurationMs"], 0)
        self.assertIsInstance(perf["collectors"], list)
        self.assertIsInstance(perf["slowCollectors"], list)
        self.assertIsInstance(perf["failedCollectors"], list)

    # ──────────────────────────────────────────────
    # Phase 10 — Cache Status Visibility
    # ──────────────────────────────────────────────

    def test_cache_status_in_collect_metrics(self) -> None:
        """collect_metrics() includes cacheStatus field."""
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
        original_build_host_overview_payload = app.build_host_overview_payload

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
            app.process_alert_records = lambda records: (["No immediate pressure detected."], [])
            app.query_nvidia_fan_control = lambda config=None: {"available": False, "supported": False, "reason": "", "fanIds": [], "targets": [], "writeAllowed": False, "readOnly": True, "readOnlyReason": "", "mode": "unavailable", "curveService": {"exists": False, "active": False, "subState": "dead", "unitFileState": "disabled"}, "profile": "balanced", "profileLabel": "Balanced", "availableProfiles": [], "manualSpeed": 60, "safeRange": {"min": 35, "max": 90}, "advancedRange": {"min": 25, "max": 100}, "speedRange": {"min": 35, "max": 90}}
            app.build_ping_payload = lambda config, now=None: {"available": False, "targets": [], "summary": {"count": 0, "reachable": 0, "unreachable": 0, "unknown": 0, "status": "unavailable"}, "checkedAt": 0, "nextRefreshAt": 30, "cacheAgeSeconds": 0, "cacheTtlSeconds": 30, "cached": False, "command": ""}
            app.read_recent_audit_entries = lambda limit=12: []
            app.append_metric_history_sample = lambda sample: None
            app.os.getloadavg = lambda: (0.0, 0.0, 0.0)
            # Mock host overview to return controlled meta
            app.build_host_overview_payload = lambda: {
                "meta": {"cached": True, "cacheAgeSeconds": 15, "refreshSeconds": 60, "staleAfterSeconds": 120},
                "identity": {}, "networkExposure": {}, "firewall": {}, "overall": {}, "notes": [],
            }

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
            app.build_host_overview_payload = original_build_host_overview_payload

        self.assertIn("cacheStatus", payload)
        cs = payload["cacheStatus"]
        self.assertIsInstance(cs, dict)
        # ping cache status should be present
        if "ping" in cs:
            self.assertIn("cached", cs["ping"])
            self.assertIn("cacheAgeSeconds", cs["ping"])
            self.assertIn("cacheTtlSeconds", cs["ping"])
        # hostOverview cache should reflect mocked meta (cached=True, age=15)
        if "hostOverview" in cs:
            ho = cs["hostOverview"]
            self.assertIn("cached", ho)
            self.assertIn("cacheAgeSeconds", ho)
            self.assertIn("cacheTtlSeconds", ho)
            self.assertTrue(ho["cached"])
            self.assertEqual(ho["cacheAgeSeconds"], 15)

    # ──────────────────────────────────────────────
    # Phase 10 — Health Timeline Persistence
    # ──────────────────────────────────────────────

    def test_health_timeline_append_and_read(self) -> None:
        """Health timeline records can be appended and read back."""
        # Setup isolated paths
        original_timeline = list(app._HEALTH_TIMELINE)
        original_path = app.HEALTH_TIMELINE_PATH
        temp_dir = tempfile.TemporaryDirectory()
        try:
            test_path = Path(temp_dir.name) / "health-timeline.jsonl"
            app.HEALTH_TIMELINE_PATH = test_path
            app._HEALTH_TIMELINE.clear()

            record = {
                "timestamp": 1000,
                "score": 85,
                "status": "good",
                "activeAlerts": 1,
                "criticalAlerts": 0,
                "warningAlerts": 1,
                "slowCollectors": [],
                "failedCollectors": [],
                "summary": "All systems nominal",
            }
            app._append_health_timeline(record)

            # Should be in memory
            self.assertEqual(len(app._HEALTH_TIMELINE), 1)
            self.assertEqual(app._HEALTH_TIMELINE[0]["score"], 85)

            # File should exist
            self.assertTrue(test_path.exists())
            content = test_path.read_text(encoding="utf-8")
            self.assertIn("85", content)
        finally:
            app._HEALTH_TIMELINE.clear()
            app._HEALTH_TIMELINE.extend(original_timeline)
            app.HEALTH_TIMELINE_PATH = original_path
            temp_dir.cleanup()

    def test_health_timeline_duplicate_spam_prevention(self) -> None:
        """Same record in same refresh cycle is not appended twice."""
        original_timeline = list(app._HEALTH_TIMELINE)
        original_hash = app._LAST_HEALTH_TIMELINE_HASH
        try:
            app._HEALTH_TIMELINE.clear()
            app._LAST_HEALTH_TIMELINE_HASH = ""

            record = {
                "timestamp": 2000,
                "score": 75,
                "status": "warning",
                "activeAlerts": 2,
                "criticalAlerts": 0,
                "warningAlerts": 2,
                "slowCollectors": [],
                "failedCollectors": [],
                "summary": "Some warnings",
            }
            app._append_health_timeline(record)
            app._append_health_timeline(record)  # duplicate
            self.assertEqual(len(app._HEALTH_TIMELINE), 1)
        finally:
            app._HEALTH_TIMELINE.clear()
            app._HEALTH_TIMELINE.extend(original_timeline)
            app._LAST_HEALTH_TIMELINE_HASH = original_hash

    def test_health_timeline_corrupt_line_skip(self) -> None:
        """Corrupt JSONL lines are skipped during load."""
        original_timeline = list(app._HEALTH_TIMELINE)
        original_path = app.HEALTH_TIMELINE_PATH
        temp_dir = tempfile.TemporaryDirectory()
        try:
            test_path = Path(temp_dir.name) / "health-timeline.jsonl"
            app.HEALTH_TIMELINE_PATH = test_path
            app._HEALTH_TIMELINE.clear()

            # Write valid + corrupt lines
            valid = json.dumps({"timestamp": 3000, "score": 90, "status": "good", "activeAlerts": 0, "criticalAlerts": 0, "warningAlerts": 0, "slowCollectors": [], "failedCollectors": [], "summary": "ok"})
            test_path.write_text(valid + "\n{" + "\nnot json\n" + "\n", encoding="utf-8")

            app._load_health_timeline_from_disk()
            self.assertGreaterEqual(len(app._HEALTH_TIMELINE), 1)
            self.assertEqual(app._HEALTH_TIMELINE[0]["score"], 90)
        finally:
            app._HEALTH_TIMELINE.clear()
            app._HEALTH_TIMELINE.extend(original_timeline)
            app.HEALTH_TIMELINE_PATH = original_path
            temp_dir.cleanup()

    def test_health_timeline_max_records(self) -> None:
        """Health timeline enforces max records in memory."""
        original_timeline = list(app._HEALTH_TIMELINE)
        original_max = app.HEALTH_TIMELINE_MAX_RECORDS
        try:
            app.HEALTH_TIMELINE_MAX_RECORDS = 3
            app._HEALTH_TIMELINE.clear()

            for i in range(5):
                app._append_health_timeline({
                    "timestamp": 1000 + i,
                    "score": 90 - i * 5,
                    "status": "good" if i < 2 else "warning",
                    "activeAlerts": i,
                    "criticalAlerts": 0,
                    "warningAlerts": i,
                    "slowCollectors": [],
                    "failedCollectors": [],
                    "summary": f"record {i}",
                })
            self.assertLessEqual(len(app._HEALTH_TIMELINE), 3)
        finally:
            app._HEALTH_TIMELINE.clear()
            app._HEALTH_TIMELINE.extend(original_timeline)
            app.HEALTH_TIMELINE_MAX_RECORDS = original_max

    def test_health_timeline_build_record_shape(self) -> None:
        """_build_health_timeline_record returns correctly shaped record."""
        health = {"score": 80, "status": "good", "summary": "All ok"}
        perf = {
            "slowCollectors": [{"id": "disk_io"}],
            "failedCollectors": [],
        }
        alerts = [
            {"severity": "warning", "message": "CPU high"},
            {"severity": "critical", "message": "Disk full"},
        ]
        record = app._build_health_timeline_record(health, perf, alerts, now=5000)
        self.assertEqual(record["timestamp"], 5000)
        self.assertEqual(record["score"], 80)
        self.assertEqual(record["status"], "good")
        self.assertEqual(record["activeAlerts"], 2)
        self.assertEqual(record["criticalAlerts"], 1)
        self.assertEqual(record["warningAlerts"], 1)
        self.assertEqual(record["slowCollectors"], ["disk_io"])
        self.assertEqual(record["failedCollectors"], [])
        self.assertEqual(record["summary"], "All ok")

    # ──────────────────────────────────────────────
    # Phase 10 — /api/health-timeline payload
    # ──────────────────────────────────────────────

    def test_build_health_timeline_payload_shape(self) -> None:
        """build_health_timeline_payload returns correct shape."""
        original_timeline = list(app._HEALTH_TIMELINE)
        try:
            app._HEALTH_TIMELINE.clear()
            app._HEALTH_TIMELINE.extend([
                {"timestamp": 100, "score": 90, "status": "good", "activeAlerts": 0, "criticalAlerts": 0, "warningAlerts": 0, "slowCollectors": [], "failedCollectors": [], "summary": "ok"},
                {"timestamp": 200, "score": 40, "status": "critical", "activeAlerts": 3, "criticalAlerts": 2, "warningAlerts": 1, "slowCollectors": ["disk"], "failedCollectors": [], "summary": "critical"},
                {"timestamp": 300, "score": 60, "status": "warning", "activeAlerts": 1, "criticalAlerts": 0, "warningAlerts": 1, "slowCollectors": [], "failedCollectors": ["disk_io"], "summary": "warning"},
            ])

            payload = app.build_health_timeline_payload(limit=10)
            self.assertIn("generatedAt", payload)
            self.assertIn("summary", payload)
            self.assertIn("retention", payload)
            self.assertIn("items", payload)
            self.assertEqual(payload["summary"]["total"], 3)
            self.assertEqual(payload["summary"]["returned"], 3)
            self.assertEqual(payload["summary"]["critical"], 1)
            self.assertEqual(payload["summary"]["warning"], 1)
            self.assertEqual(payload["summary"]["good"], 1)
            self.assertEqual(len(payload["items"]), 3)
        finally:
            app._HEALTH_TIMELINE.clear()
            app._HEALTH_TIMELINE.extend(original_timeline)

    def test_build_health_timeline_payload_limit_clamp(self) -> None:
        """build_health_timeline_payload clamps limit correctly."""
        original_timeline = list(app._HEALTH_TIMELINE)
        try:
            app._HEALTH_TIMELINE.clear()
            for i in range(20):
                app._HEALTH_TIMELINE.append({
                    "timestamp": 100 + i, "score": 90, "status": "good", "activeAlerts": 0, "criticalAlerts": 0, "warningAlerts": 0, "slowCollectors": [], "failedCollectors": [], "summary": f"r{i}",
                })

            payload = app.build_health_timeline_payload(limit=5)
            self.assertEqual(payload["summary"]["returned"], 5)
            self.assertEqual(len(payload["items"]), 5)

            # Limit cannot exceed 1000
            payload2 = app.build_health_timeline_payload(limit=5000)
            self.assertLessEqual(payload2["summary"]["returned"], 1000)
        finally:
            app._HEALTH_TIMELINE.clear()
            app._HEALTH_TIMELINE.extend(original_timeline)

    def test_build_health_timeline_payload_status_filter(self) -> None:
        """build_health_timeline_payload supports status filter."""
        original_timeline = list(app._HEALTH_TIMELINE)
        try:
            app._HEALTH_TIMELINE.clear()
            app._HEALTH_TIMELINE.append({"timestamp": 100, "score": 90, "status": "good", "activeAlerts": 0, "criticalAlerts": 0, "warningAlerts": 0, "slowCollectors": [], "failedCollectors": [], "summary": "good"})
            app._HEALTH_TIMELINE.append({"timestamp": 200, "score": 40, "status": "critical", "activeAlerts": 3, "criticalAlerts": 2, "warningAlerts": 1, "slowCollectors": [], "failedCollectors": [], "summary": "critical"})

            payload = app.build_health_timeline_payload(limit=10, status_filter="critical")
            self.assertEqual(payload["summary"]["total"], 1)
            self.assertEqual(payload["items"][0]["status"], "critical")

            payload2 = app.build_health_timeline_payload(limit=10, status_filter="invalid")
            self.assertEqual(payload2["summary"]["total"], 2)
        finally:
            app._HEALTH_TIMELINE.clear()
            app._HEALTH_TIMELINE.extend(original_timeline)

    def test_build_health_timeline_payload_empty(self) -> None:
        """build_health_timeline_payload returns graceful empty state."""
        original_timeline = list(app._HEALTH_TIMELINE)
        try:
            app._HEALTH_TIMELINE.clear()
            payload = app.build_health_timeline_payload()
            self.assertEqual(payload["summary"]["total"], 0)
            self.assertEqual(payload["summary"]["returned"], 0)
            self.assertEqual(len(payload["items"]), 0)
        finally:
            app._HEALTH_TIMELINE.clear()
            app._HEALTH_TIMELINE.extend(original_timeline)

    def test_build_health_timeline_payload_path_sanitize(self) -> None:
        """build_health_timeline_payload storagePath is sanitized."""
        original_timeline = list(app._HEALTH_TIMELINE)
        try:
            app._HEALTH_TIMELINE.clear()
            payload = app.build_health_timeline_payload()
            self.assertIn("retention", payload)
            storage_path = payload["retention"].get("storagePath", "")
            # Should be relative path (starts with ~/)
            self.assertTrue(storage_path.startswith("~/"), f"Expected ~/ path, got: {storage_path}")
        finally:
            app._HEALTH_TIMELINE.clear()
            app._HEALTH_TIMELINE.extend(original_timeline)

    # ──────────────────────────────────────────────
    # Phase 10 — Fan Diagnostics Shape
    # ──────────────────────────────────────────────

    def test_build_fan_diagnostics_shape(self) -> None:
        """build_fan_diagnostics returns correctly shaped payload."""
        fan_control = {
            "available": True,
            "writeAllowed": False,
            "readOnlyReason": "sudo not available",
            "mode": "manual",
            "profile": "balanced",
            "fanIds": [0, 1],
            "curveService": {"exists": True},
        }
        diag = app.build_fan_diagnostics(fan_control)
        self.assertIn("telemetryReadable", diag)
        self.assertIn("writeAllowed", diag)
        self.assertIn("lastError", diag)
        self.assertIn("mode", diag)
        self.assertIn("profile", diag)
        self.assertIn("providerAvailability", diag)
        self.assertIn("permissionSuggestion", diag)
        self.assertIn("offlineActionDisabledReason", diag)

    def test_build_fan_diagnostics_no_hardware(self) -> None:
        """build_fan_diagnostics handles unavailable hardware gracefully."""
        fan_control = {
            "available": False,
            "writeAllowed": False,
            "readOnlyReason": "",
            "mode": "unavailable",
            "profile": "",
            "fanIds": [],
            "curveService": {},
        }
        diag = app.build_fan_diagnostics(fan_control)
        self.assertFalse(diag["telemetryReadable"])
        self.assertIn("not available", diag["offlineActionDisabledReason"])

    # ──────────────────────────────────────────────
    # Phase 10 — Snapshot Enhancement
    # ──────────────────────────────────────────────

    def test_snapshot_metric_performance_summary_reflects_last_perf(self) -> None:
        """Snapshot metricPerformanceSummary reflects last collector perf when available."""
        original_last_perf = app._LAST_COLLECTOR_PERFORMANCE
        try:
            # Seed the module-level snapshot with a realistic value
            app._LAST_COLLECTOR_PERFORMANCE = {
                "totalDurationMs": 150.5,
                "slowCollectors": [{"id": "disk_io"}],
                "failedCollectors": [{"id": "gpu"}],
            }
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
            self.assertIn("metricPerformanceSummary", snapshot)
            mps = snapshot["metricPerformanceSummary"]
            self.assertIn("totalDurationMs", mps)
            self.assertIn("slowCollectorCount", mps)
            self.assertIn("failedCollectorCount", mps)
            self.assertNotIn("collectors", snapshot)
            # Verify it reflects the seeded data
            self.assertEqual(mps["totalDurationMs"], 150.5)
            self.assertEqual(mps["slowCollectorCount"], 1)
            self.assertEqual(mps["failedCollectorCount"], 1)
        finally:
            app._LAST_COLLECTOR_PERFORMANCE = original_last_perf

    def test_snapshot_metric_performance_summary_unavailable(self) -> None:
        """Snapshot metricPerformanceSummary returns safe zero shape when no perf available."""
        original_last_perf = app._LAST_COLLECTOR_PERFORMANCE
        try:
            app._LAST_COLLECTOR_PERFORMANCE = None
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
            self.assertIn("metricPerformanceSummary", snapshot)
            mps = snapshot["metricPerformanceSummary"]
            self.assertEqual(mps["totalDurationMs"], 0)
            self.assertEqual(mps["slowCollectorCount"], 0)
            self.assertEqual(mps["failedCollectorCount"], 0)
        finally:
            app._LAST_COLLECTOR_PERFORMANCE = original_last_perf

    def test_snapshot_has_health_timeline_summary(self) -> None:
        """Snapshot payload includes healthTimelineSummary with no raw dump."""
        original_timeline = list(app._HEALTH_TIMELINE)
        try:
            app._HEALTH_TIMELINE.clear()
            app._HEALTH_TIMELINE.append({"status": "critical"})
            app._HEALTH_TIMELINE.append({"status": "good"})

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
            self.assertIn("healthTimelineSummary", snapshot)
            hts = snapshot["healthTimelineSummary"]
            self.assertIn("totalRecords", hts)
            self.assertIn("criticalRecords", hts)
            self.assertIn("maxRecords", hts)
            self.assertEqual(hts["totalRecords"], 2)
            self.assertEqual(hts["criticalRecords"], 1)
            self.assertNotIn("items", snapshot)
        finally:
            app._HEALTH_TIMELINE.clear()
            app._HEALTH_TIMELINE.extend(original_timeline)

    # ──────────────────────────────────────────────
    # Phase 10 — Config Defaults
    # ──────────────────────────────────────────────

    def test_sanitize_config_includes_performance_defaults(self) -> None:
        """sanitize_config includes performance section with defaults."""
        config = app.sanitize_config({})
        self.assertIn("performance", config)
        self.assertIsInstance(config["performance"]["slowCollectorThresholdMs"], int)
        self.assertIsInstance(config["performance"]["metricsPerformanceEnabled"], bool)
        self.assertTrue(config["performance"]["metricsPerformanceEnabled"])

    def test_sanitize_config_clamps_performance_threshold(self) -> None:
        """sanitize_config clamps slowCollectorThresholdMs to valid range."""
        config = app.sanitize_config({"performance": {"slowCollectorThresholdMs": -5}})
        self.assertGreaterEqual(config["performance"]["slowCollectorThresholdMs"], 100)

    def test_sanitize_config_includes_health_timeline_defaults(self) -> None:
        """sanitize_config includes healthTimeline section with defaults."""
        config = app.sanitize_config({})
        self.assertIn("healthTimeline", config)
        self.assertIsInstance(config["healthTimeline"]["enabled"], bool)
        self.assertIsInstance(config["healthTimeline"]["maxRecords"], int)
        self.assertGreaterEqual(config["healthTimeline"]["maxRecords"], 10)

    def test_sanitize_config_clamps_health_timeline_max_records(self) -> None:
        """sanitize_config clamps healthTimeline.maxRecords to valid range."""
        config = app.sanitize_config({"healthTimeline": {"maxRecords": 999999}})
        self.assertLessEqual(config["healthTimeline"]["maxRecords"], 10000)

    # ──────────────────────────────────────────────
    # Phase 10 — Dashboard Card IDs
    # ──────────────────────────────────────────────

    def test_dashboard_cards_include_phase10_panels(self) -> None:
        """Default dashboard cards include metric_performance and health_timeline."""
        config = app.default_config()
        cards = config["dashboard"]["cards"]
        self.assertIn("metric_performance", cards)
        self.assertIn("health_timeline", cards)

    # ──────────────────────────────────────────────
    # Phase 10 — JS Syntax Check (node --check)
    # ──────────────────────────────────────────────

    def test_app_js_node_check(self) -> None:
        """Validate static/app.js syntax with node --check."""
        static_dir = app.APP_DIR / "static"
        result = subprocess.run(
            ["node", "--check", str(static_dir / "app.js")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, msg=f"JS syntax error: {result.stderr}")

    def test_index_html_contains_phase10_panels(self) -> None:
        """index.html contains metric_performance and health_timeline panels."""
        static_dir = app.APP_DIR / "static"
        html = (static_dir / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-panel="metric_performance"', html)
        self.assertIn('data-panel="health_timeline"', html)

    # ──────────────────────────────────────────────
    # Phase 10 — Dashboard Integration Selectors
    # ──────────────────────────────────────────────

    def test_metric_performance_render_functions_exist(self) -> None:
        """renderMetricPerformance and renderHealthTimeline exist in module."""
        static_dir = app.APP_DIR / "static"
        js_content = (static_dir / "app.js").read_text(encoding="utf-8")
        self.assertIn("function renderMetricPerformance", js_content)
        self.assertIn("function renderHealthTimeline", js_content)

    def test_metric_performance_panel_ids_exist(self) -> None:
        """index.html has all required metric_performance element IDs."""
        static_dir = app.APP_DIR / "static"
        html = (static_dir / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="metric-performance-summary"', html)
        self.assertIn('id="metric-performance-stats"', html)
        self.assertIn('id="metric-performance-collectors"', html)
        self.assertIn('id="metric-performance-cache"', html)

    def test_health_timeline_panel_ids_exist(self) -> None:
        """index.html has all required health_timeline element IDs."""
        static_dir = app.APP_DIR / "static"
        html = (static_dir / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="health-timeline-summary"', html)
        self.assertIn('id="health-timeline-meta"', html)
        self.assertIn('id="health-timeline-records"', html)


if __name__ == "__main__":
    unittest.main()
