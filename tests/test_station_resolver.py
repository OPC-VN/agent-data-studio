"""Kiểm bộ cài và doctor qua bộ phân giải trạm giả, không dùng cấu hình OpcOS của máy."""

import json
import os
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from test_doctor_probe import doctor_checkout as doctor_source  # noqa: F401
from test_installer import source_fixture as installer_source  # noqa: F401


REPO = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((REPO / "workspace.station.json").read_text(encoding="utf-8-sig"))
DEFAULT_STATION = Path("_STUDIOS") / "agent-data-studio"
pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="điểm vào dùng Windows PowerShell")


def fake_opcos_station(base: Path, source: Path) -> Path:
    """Dựng bộ phân giải và bản đồ độc lập cạnh bản sao repo dùng để test."""
    resolver = base / "system" / "operations" / "lib" / "ws_resolve.py"
    resolver.parent.mkdir(parents=True)
    resolver.write_text(textwrap.dedent('''
        import argparse
        import json
        import sys
        from pathlib import Path

        parser = argparse.ArgumentParser()
        parser.add_argument("command", choices=["station"])
        parser.add_argument("repo_key", choices=["agent-data-studio"])
        parser.add_argument("--manifest", required=True, type=Path)
        args = parser.parse_args()
        expected = {
            "version": 2,
            "repo_key": "agent-data-studio",
            "station_env": "WS_AGENT_DATA_STUDIO",
            "area_id": "data",
        }
        try:
            manifest = json.loads(args.manifest.read_text(encoding="utf-8-sig"))
            if any(manifest.get(key) != value for key, value in expected.items()):
                raise ValueError("invalid station manifest")
        except (OSError, ValueError):
            print("WS_BAD_MANIFEST: invalid station manifest", file=sys.stderr)
            sys.exit(2)
        station_map = Path(__file__).parents[3] / "station-map.json"
        print(json.loads(station_map.read_text(encoding="utf-8"))[args.repo_key])
    '''), encoding="utf-8")
    shutil.copyfile(REPO / "scripts/station_resolve.py", source / "scripts/station_resolve.py")
    _write_json(source / "workspace.station.json", MANIFEST)
    return _set_station(base, DEFAULT_STATION)


def _write_json(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")


def _set_station(base, relative):
    station = base / "workspaces" / relative
    _write_json(base / "station-map.json", {"agent-data-studio": str(station)})
    return station


@pytest.fixture
def station_case(installer_source):
    source = installer_source
    # Dùng dấu cách để kiểm cách truyền đường dẫn resolver và manifest cho tiến trình Python.
    checkout = source.with_name("test checkout")
    source.rename(checkout)
    shutil.copy2(REPO / "doctor.ps1", checkout / "doctor.ps1")
    opcos = checkout.parent / "fake OpcOS"
    default = fake_opcos_station(opcos, checkout)
    env = os.environ.copy()
    for name in ("OPCOS_WORKSPACES", "ADS_DATA", "WS_AGENT_DATA_STUDIO"):
        env.pop(name, None)
    env["OPCOS_ROOT"] = str(opcos)
    env["POWERBI_INSTALL_PYTHON"] = sys.executable
    return checkout, opcos, default, env


def _run(source, env, entrypoint="install"):
    command = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass"]
    if entrypoint == "install":
        command += ["-File", str(source / "install.ps1"), "-SkipVenv", "-SkipHosts"]
    else:
        # Git chỉ là kiểm tra tiên quyết của doctor, độc lập với các ca chọn trạm.
        env = {**env, "ADS_TEST_DOCTOR_SCRIPT": str(source / "doctor.ps1")}
        command += [
            "-Command",
            'function git { if ("$args" -ne "--version") { throw "unexpected Git arguments" }; '
            '"git version 2.40.0 (fixture)" }; & $env:ADS_TEST_DOCTOR_SCRIPT',
        ]
    return subprocess.run(command, cwd=source.parent, env=env, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=90)


def _files(root):
    return {path.relative_to(root) for path in root.rglob("*") if path.is_file()}


@pytest.mark.parametrize("field, value", [
    (None, None), ("version", "2"), ("repo_key", "some-repo"), ("station_env", "WS_OTHER"), ("area_id", "other"),
], ids=["missing", "version", "repo-key", "station-env", "area-id"])
def test_install_rejects_bad_manifest_before_writing(station_case, field, value):
    source, _, default, env = station_case
    manifest_path = source / "workspace.station.json"
    if field is None:
        manifest_path.unlink()
    else:
        _write_json(manifest_path, {**MANIFEST, field: value})
    before = _files(source.parent)

    result = _run(source, env)

    assert result.returncode == 2, result.stdout + result.stderr
    errors = result.stderr.splitlines()
    assert len(errors) == 1 and errors[0].startswith("WS_BAD_MANIFEST:")
    assert _files(source.parent) == before
    assert not (source / "workspaces").exists()
    assert not default.exists()


@pytest.mark.parametrize("root_env", ["OPCOS_ROOT", "OPCOS_WORKSPACES"])
def test_install_uses_changed_map_target(station_case, root_env):
    source, opcos, default, env = station_case
    moved = _set_station(opcos, Path("relocated") / "data studio")
    if root_env == "OPCOS_WORKSPACES":
        env.pop("OPCOS_ROOT")
        env[root_env] = str(opcos / "workspaces")
    else:
        env["OPCOS_WORKSPACES"] = str(source.parent / "other-root" / "workspaces")

    result = _run(source, env)

    assert result.returncode == 0, result.stdout + result.stderr
    # Dòng "[i] Trạm dữ liệu: …" có thể mất dấu tùy bảng mã PowerShell.
    stdout = result.stdout.replace("\\", "/")
    target_suffix = f": {moved.as_posix()}"
    assert any(line.startswith("[i] ") and line.endswith(target_suffix) for line in stdout.splitlines()), result.stdout
    assert default.as_posix() not in stdout, result.stdout
    assert json.loads((source / ".ads-binding.json").read_text(encoding="utf-8")) == {"station_root": str(moved)}
    assert (moved / "config.env").is_file()
    assert not default.exists()
    assert not (source / "workspaces").exists()


@pytest.mark.parametrize("selection", ["ADS_DATA", "binding", "conflict"])
def test_install_preserves_priority_and_binding_conflict(station_case, selection):
    source, _, default, env = station_case
    (source / "workspace.station.json").unlink()
    explicit = source.parent / "explicit station"
    bound = source.parent / "bound station"
    binding = source / ".ads-binding.json"
    if selection != "ADS_DATA":
        _write_json(binding, {"station_root": str(bound)})
    if selection != "binding":
        env["ADS_DATA"] = str(explicit)

    result = _run(source, env)

    if selection == "conflict":
        assert result.returncode == 1, result.stdout + result.stderr
        assert "ADS_DATA" in result.stdout and "binding" in result.stdout
        assert not explicit.exists() and not bound.exists()
        expected = bound
    else:
        assert result.returncode == 0, result.stdout + result.stderr
        expected = explicit if selection == "ADS_DATA" else bound
        assert (expected / "config.env").is_file()
    assert json.loads(binding.read_text(encoding="utf-8")) == {"station_root": str(expected)}
    assert not default.exists()


def test_install_standalone_does_not_need_manifest(station_case):
    source, _, default, env = station_case
    env.pop("OPCOS_ROOT")
    (source / "workspace.station.json").unlink()

    result = _run(source, env)

    assert result.returncode == 0, result.stdout + result.stderr
    assert (source / "workspaces" / "config.env").is_file()
    assert not (source / ".ads-binding.json").exists()
    assert not default.exists()


def test_install_reports_missing_resolver_before_writing(station_case):
    source, _, default, env = station_case
    env["OPCOS_ROOT"] = str(source.parent / "missing OpcOS")
    before = _files(source.parent)

    result = _run(source, env)

    assert result.returncode == 2, result.stdout + result.stderr
    assert "WS_BAD_CONFIG:" in result.stderr
    assert _files(source.parent) == before
    assert not (source / "workspaces").exists()
    assert not default.exists()


def test_doctor_reports_resolved_station_without_binding(station_case):
    source, opcos, default, env = station_case
    (source / "install.ps1").unlink()
    moved = _set_station(opcos, Path("relocated") / "data studio")
    moved.mkdir(parents=True)

    result = _run(source, env, "doctor")

    assert f"[PASS] station: OpcOS station exists: {moved}" in result.stdout, result.stdout + result.stderr
    assert not (source / ".ads-binding.json").exists()
    assert not default.exists()


def test_doctor_reports_station_with_only_station_env(station_case):
    source, _, station, env = station_case
    env.pop("OPCOS_ROOT")
    env["WS_AGENT_DATA_STUDIO"] = str(station)
    station.mkdir(parents=True)
    (source / "workspaces").mkdir()

    result = _run(source, env, "doctor")

    assert f"[PASS] station: OpcOS station exists: {station}" in result.stdout, result.stdout + result.stderr
    assert "Basic workspace exists" not in result.stdout


@pytest.mark.parametrize("entrypoint", ["doctor", "install"])
def test_local_station_link_without_opcos_env(station_case, entrypoint):
    source, _, station, env = station_case
    env.pop("OPCOS_ROOT")
    station.mkdir(parents=True)
    _write_json(source / "studio.local.json", {"station": str(station)})
    (source / "workspaces").mkdir()

    result = _run(source, env, entrypoint)

    if entrypoint == "doctor":
        assert f"[PASS] station: OpcOS station exists: {station}" in result.stdout, result.stdout + result.stderr
        assert "Basic workspace exists" not in result.stdout
    else:
        assert result.returncode == 0, result.stdout + result.stderr
        assert json.loads((source / ".ads-binding.json").read_text(encoding="utf-8")) == {
            "station_root": str(station)
        }
        assert (station / "config.env").is_file()


@pytest.mark.parametrize("missing, expected", [
    ("workspace.station.json", "WS_BAD_MANIFEST:"),
    ("system/operations/lib/ws_resolve.py", "WS_BAD_CONFIG:"),
])
def test_doctor_warns_and_continues_when_resolution_fails(doctor_source, tmp_path, missing, expected):
    source, env = doctor_source
    opcos = tmp_path / "fake OpcOS"
    fake_opcos_station(opcos, source)
    env.pop("ADS_DATA", None)
    env["OPCOS_ROOT"] = str(opcos)
    env["OPCOS_WORKSPACES"] = str(opcos / "workspaces")
    root = source if missing == "workspace.station.json" else opcos
    (root / missing).unlink()
    before = _files(source.parent)

    result = _run(source, env, "doctor")

    assert result.returncode == 0, result.stdout + result.stderr
    warnings = [line for line in result.stdout.splitlines() if line.startswith("[WARN] station:")]
    assert len(warnings) == 1 and expected in warnings[0], result.stdout + result.stderr
    assert expected not in result.stderr
    assert "[PASS] startup:" in result.stdout
    assert "mcp: codex" in result.stdout
    assert _files(source.parent) == before
