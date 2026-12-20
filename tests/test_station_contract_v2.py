"""Kiểm hợp đồng khai trạm và các điểm vào chọn trạm bằng dữ liệu giả."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from powerbi_agent import _env

REPO = Path(__file__).resolve().parents[1]
RESOLVER = REPO / "scripts" / "station_resolve.py"
TEMPLATE_SHA256 = "edaa388e7debc5f1cc78cc7bf3f28b84e46032aefb71f1abaf7e471dd5c200fe"
MANIFEST = {
    "version": 2,
    "repo_key": "agent-data-studio",
    "station_env": "WS_AGENT_DATA_STUDIO",
    "area_id": "data",
    "station_kind": "studio",
    "clients": False,
    "standalone_dir": "workspaces",
    "legacy_envs": ["ADS_DATA"],
    "slots": {
        name: name for name in
        ("audit", "files", "kits", "knowledge", "lab", "out", "outputs", "projects", "templates", "state")
    },
    "standalone_scaffold": ["audit", "knowledge", "projects", "templates", "out"],
}


def _run(args, cwd, *, env=None):
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True, encoding="utf-8", timeout=45)


def _root(repo, *args):
    return _run([sys.executable, "-X", "utf8", "-B", str(repo / "scripts/station_resolve.py"), "root", *args], repo)


@pytest.fixture
def checkout(tmp_path, monkeypatch):
    for name in tuple(os.environ):
        if name.startswith(("WS_", "OPCOS_")) or name == "ADS_DATA":
            monkeypatch.delenv(name)
    repo = tmp_path / "test checkout"
    (repo / "scripts").mkdir(parents=True)
    (repo / "skills").mkdir()
    for name in ("install.ps1", "mcp_server_powerbi.py"):
        (repo / name).touch()
    shutil.copyfile(REPO / "workspace.station.json", repo / "workspace.station.json")
    if RESOLVER.is_file():
        shutil.copyfile(RESOLVER, repo / "scripts/station_resolve.py")
    monkeypatch.setattr(_env, "_PKG_PARENT", str(repo))
    monkeypatch.setattr(_env, "_BINDING_FILE", str(repo / ".ads-binding.json"))
    return repo


def test_manifest_matches_contract(checkout, tmp_path):
    assert json.loads((checkout / "workspace.station.json").read_text(encoding="utf-8-sig")) == MANIFEST
    station = tmp_path / "chosen station"
    result = _root(checkout, "--station", str(station))
    assert (result.returncode, result.stdout.splitlines()) == (0, [str(station)]), result.stderr


def test_resolver_matches_template():
    assert hashlib.sha256(RESOLVER.read_bytes()).hexdigest() == TEMPLATE_SHA256


@pytest.mark.parametrize("change", ["missing-slots", "unknown-key", "version", "slot-traversal", "repo-key"])
def test_rejects_invalid_manifest(checkout, tmp_path, change):
    invalid = MANIFEST.copy()
    if change == "missing-slots":
        invalid.pop("slots")
    elif change == "unknown-key":
        invalid["unknown"] = True
    elif change == "version":
        invalid["version"] = 3
    elif change == "slot-traversal":
        invalid["slots"] = {"audit": ".."}
    else:
        invalid["repo_key"] = "Agent Data Studio"
    (checkout / "workspace.station.json").write_text(json.dumps(invalid), encoding="utf-8")
    result = _root(checkout, "--station", str(tmp_path / "chosen station"))
    assert result.returncode == 2
    assert not result.stdout
    assert result.stderr.startswith("WS_BAD_MANIFEST:")


@pytest.mark.parametrize("git_marker", [True, False])
def test_standalone(checkout, git_marker):
    if git_marker:
        (checkout / ".git").mkdir()
    result = _root(checkout)
    if git_marker:
        assert (result.returncode, result.stdout.splitlines()) == (0, [str(checkout / "workspaces")]), result.stderr
    else:
        assert result.returncode == 3
        assert not result.stdout
        assert result.stderr.startswith("WS_STATION_UNSET:")
    assert _env.data_dir() == str(checkout / "workspaces")
    assert not (checkout / "workspaces").exists()


def test_rf5_engine_follows_station_env(checkout, tmp_path, monkeypatch):
    for name in ("station A", "station B"):
        station = tmp_path / name
        monkeypatch.setenv("WS_AGENT_DATA_STUDIO", str(station))
        assert _env.data_dir() == str(station)


def test_engine_reuses_station_resolution_during_startup(checkout, tmp_path, monkeypatch):
    station = tmp_path / "station"
    monkeypatch.setenv("WS_AGENT_DATA_STUDIO", str(station))
    run = _env.subprocess.run
    calls = []

    def count_calls(*args, **kwargs):
        calls.append(args[0])
        return run(*args, **kwargs)

    monkeypatch.setattr(_env.subprocess, "run", count_calls)
    assert _env.env_file() == str(station / "config.env")
    assert _env.data_dir() == str(station)
    assert _env.secrets_file() == str(station / "secrets.env")
    assert len(calls) == 1

    moved = tmp_path / "moved station"
    monkeypatch.setenv("WS_AGENT_DATA_STUDIO", str(moved))
    assert _env.data_dir() == str(moved)
    assert len(calls) == 2


def test_engine_rejects_station_env_pointing_to_plugin_cache(checkout, tmp_path, monkeypatch):
    cache = tmp_path / ".codex/plugins/cache/agent-data-studio/station"
    monkeypatch.setenv("WS_AGENT_DATA_STUDIO", str(cache))
    with pytest.raises(RuntimeError, match="WS_STATION_UNSET:.*bộ nhớ đệm"):
        _env.data_dir()
    assert not cache.exists()
    assert not (checkout / "workspaces").exists()


@pytest.mark.parametrize("shell", ["pwsh", "powershell"])
def test_rf5_powershell_follows_station_env(checkout, tmp_path, monkeypatch, shell):
    executable = shutil.which(shell)
    if not executable:
        pytest.skip(f"{shell} is unavailable")
    monkeypatch.setenv("TK3_WRAPPER", str(REPO / "scripts/opcos-station.ps1"))
    monkeypatch.setenv("TK3_CHECKOUT", str(checkout))
    monkeypatch.setenv("TK3_PYTHON", sys.executable)
    command = (
        '$ErrorActionPreference = "Stop"; . $env:TK3_WRAPPER; '
        '$result = Resolve-OpcosAdsStation $env:TK3_CHECKOUT $env:TK3_PYTHON; '
        'if ($result.ExitCode) { [Console]::Error.Write($result.Stderr); exit $result.ExitCode }; $result.Path'
    )
    for name in ("station A", "station B"):
        station = tmp_path / name
        monkeypatch.setenv("WS_AGENT_DATA_STUDIO", str(station))
        try:
            result = _run([executable, "-NoProfile", "-NonInteractive", "-Command", command], tmp_path)
        except OSError as exc:
            if shell != "pwsh" or getattr(exc, "winerror", None) != 1920:
                raise
            pytest.skip("pwsh app execution alias is inaccessible (WinError 1920)")
        assert (result.returncode, result.stdout.splitlines()) == (0, [str(station)]), result.stderr


def test_engine_uses_shared_resolver(checkout, tmp_path, monkeypatch):
    opcos = tmp_path / "fake OpcOS"
    station = opcos / "workspaces" / "station"
    shared = opcos / "system/operations/lib/ws_resolve.py"
    shared.parent.mkdir(parents=True)
    shared.write_text(
        "import sys\n"
        "assert sys.argv[1:4] == ['station', 'agent-data-studio', '--manifest']\n"
        f"print({str(station)!r})\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("OPCOS_ROOT", str(opcos))
    assert _env.data_dir() == str(station)


def test_engine_preserves_legacy_env_and_binding_priority(checkout, tmp_path, monkeypatch):
    explicit, bound, new = (tmp_path / name for name in ("explicit", "bound", "new"))
    monkeypatch.setenv("WS_AGENT_DATA_STUDIO", str(new))
    monkeypatch.setenv("ADS_DATA", str(explicit))
    assert _env.data_dir() == str(explicit)

    binding = checkout / ".ads-binding.json"
    binding.write_text(json.dumps({"station_root": str(bound)}), encoding="utf-8")
    with pytest.raises(ValueError, match="ADS_DATA khác binding"):
        _env.data_dir()
    monkeypatch.setenv("ADS_DATA", str(bound))
    assert _env.data_dir() == str(bound)
    monkeypatch.delenv("ADS_DATA")
    assert _env.data_dir() == str(bound)


@pytest.mark.parametrize("exit_code, stdout, stderr, error", [
    (3, "", "WS_NO_CLIENTS: unexpected resolver result", "WS_NO_CLIENTS:"),
    (2, "", "WS_BAD_MANIFEST: invalid station manifest", "WS_BAD_MANIFEST:"),
    (0, "relative", "", "đường tuyệt đối"),
    (0, "{station}\n\n", "", "đường tuyệt đối"),
    (0, "{source}", "", "Trạm dữ liệu trỏ vào source"),
])
def test_engine_rejects_invalid_resolver_results(checkout, tmp_path, exit_code, stdout, stderr, error):
    stdout = stdout.format(station=tmp_path / "station", source=checkout / "skills")
    script = checkout / "scripts/station_resolve.py"
    script.write_text(f"import sys\nprint({stdout!r})\nprint({stderr!r}, file=sys.stderr)\nsys.exit({exit_code})\n",
                      encoding="utf-8")
    with pytest.raises((RuntimeError, ValueError), match=error):
        _env.data_dir()


def test_powershell_module_cache_is_isolated(tmp_path, tmp_path_factory):
    powershell = shutil.which("powershell")
    if not powershell:
        pytest.skip("Windows PowerShell is unavailable")
    env = os.environ.copy()
    command = 'Get-Module -ListAvailable | Out-Null; [Console]::WriteLine($env:PSModuleAnalysisCachePath)'
    result = _run([powershell, "-NoProfile", "-NonInteractive", "-Command", command], tmp_path, env=env)
    assert result.returncode == 0, result.stderr
    assert not (tmp_path / "Microsoft").exists()
    lines = result.stdout.splitlines()
    assert len(lines) == 1 and Path(lines[0]).is_relative_to(tmp_path_factory.getbasetemp())
