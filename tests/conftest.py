"""Cô lập trạm dữ liệu cho pytest — test không bao giờ ghi vào trạm thật của máy.

Engine chọn trạm theo `ADS_DATA` NGAY LÚC IMPORT: `knowledge.ENV_FILE`,
`knowledge.LEGACY_CONFIG_FILE` và `app` nạp `config.env` của trạm. Nếu kế thừa biến của
shell (vd `ADS_DATA=~/.data`), các test policy ghi audit `execute_dax blocked_raw_dump`
vào `audit/<yyyy-mm>.jsonl` của trạm thật. Vì vậy trạm tạm được đặt ở mức module của
conftest — pytest nạp file này TRƯỚC mọi test module — và fixture autouse giữ nguyên nó
cho từng test. Test cần trạm riêng vẫn tự `monkeypatch.setenv(...)` với `tmp_path` như cũ;
tiến trình con kế thừa trạm tạm qua `os.environ.copy()`.
"""

import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]

# Biến đường dẫn có thể kéo engine ra khỏi trạm tạm (chọn trạm, dự án, audit, policy...).
_PATH_OVERRIDES = (
    "POWERBI_PROJECT_DIR",
    "POWERBI_AUDIT_DIR",
    "POWERBI_POLICY_FILE",
    "POWERBI_TEMPLATES_DIR",
    "POWERBI_DISTILL_DIR",
    "ADS_SECRETS_FILE",
)
# Cách ly máy có OpcOS: runtime dùng OPCOS_RUNTIME/OPCOS_ROOT, trạm dùng OPCOS_ROOT/OPCOS_WORKSPACES.
# USERPROFILE/HOME giả còn chặn đường lui qua ~\OpcOS\paths.json. Test cần OpcOS tự dựng cây giả.
_OPCOS_ENV = ("OPCOS_RUNTIME", "OPCOS_ROOT", "OPCOS_WORKSPACES", "WS_AGENT_DATA_STUDIO")
_PROFILE_ENV = ("USERPROFILE", "HOME", "APPDATA", "LOCALAPPDATA")
_SAVED_ENV = {name: os.environ.get(name) for name in ("ADS_DATA", *_PATH_OVERRIDES, *_OPCOS_ENV, *_PROFILE_ENV)}
TEST_STATION = tempfile.mkdtemp(prefix="ads-pytest-station-")
TEST_PROFILE = tempfile.mkdtemp(prefix="ads-pytest-profile-")
os.environ["ADS_DATA"] = TEST_STATION
for _name in (*_PATH_OVERRIDES, *_OPCOS_ENV):
    os.environ.pop(_name, None)


def _profile_value(name):
    # APPDATA/LOCALAPPDATA giả nằm dưới hồ sơ giả cho các công cụ con.
    return {"APPDATA": os.path.join(TEST_PROFILE, "AppData", "Roaming"),
            "LOCALAPPDATA": os.path.join(TEST_PROFILE, "AppData", "Local")}.get(name, TEST_PROFILE)


for _name in _PROFILE_ENV:
    os.environ[_name] = _profile_value(_name)


@pytest.fixture(autouse=True)
def _isolated_station(monkeypatch):
    """Mỗi test bắt đầu ở trạm tạm của phiên, không mang biến đường dẫn của shell."""
    monkeypatch.setenv("ADS_DATA", TEST_STATION)
    for name in (*_PATH_OVERRIDES, *_OPCOS_ENV):
        monkeypatch.delenv(name, raising=False)
    for name in _PROFILE_ENV:
        monkeypatch.setenv(name, _profile_value(name))


@pytest.fixture(scope="session", autouse=True)
def _isolated_powershell_cache(tmp_path_factory):
    # Các env riêng của tiến trình con lấy từ os.environ trong lúc chạy test.
    cache = tmp_path_factory.getbasetemp() / "PSModuleAnalysisCache"
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("PSModuleAnalysisCachePath", str(cache))
        yield


# Fixture dùng chung giữa nhiều tệp test.
@pytest.fixture
def source_fixture(tmp_path):
    """Tạo source tối thiểu, không chép credential/config của máy."""
    source = tmp_path / "source"
    source.mkdir()
    for name in ("install.ps1", "mcp_server_powerbi.py", ".gitignore"):
        shutil.copy2(REPO / name, source / name)
    (source / ".env.example").write_text("POWERBI_AGGREGATE_ONLY=1\n", encoding="utf-8")
    (source / "scripts").mkdir()
    for name in ("ads-venv.ps1", "opcos-station.ps1"):
        shutil.copy2(REPO / "scripts" / name, source / "scripts" / name)
    for skill in (REPO / "skills").iterdir():
        if skill.is_dir() and (skill / "SKILL.md").exists():
            target = source / "skills" / skill.name
            target.mkdir(parents=True)
            (target / "SKILL.md").write_text(
                f"---\nname: {skill.name}\ndescription: Test skill.\n---\n", encoding="utf-8"
            )
    for command in (REPO / "commands").glob("pbi-*.md"):
        target = source / "commands" / command.name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("---\ndescription: Test command.\n---\n", encoding="utf-8")
    return source


NO_INSTANCE_DISCOVERY = (
    '"""Bản giả cho test: máy không có Power BI Desktop nào đang mở."""\n'
    "from pathlib import Path\n\n\n"
    "def find_active_pbi_ports():\n"
    "    Path(__file__).with_name('discovery-called.txt').write_text('1', encoding='utf-8')\n"
    "    return []\n"
)


def _copy_doctor(source):
    shutil.copy2(REPO / "doctor.ps1", source / "doctor.ps1")
    (source / "scripts").mkdir(exist_ok=True)
    for name in ("ads-venv.ps1", "opcos-station.ps1"):
        shutil.copy2(REPO / "scripts" / name, source / "scripts" / name)


@pytest.fixture
def doctor_checkout(tmp_path):
    source = tmp_path / "checkout có dấu"
    source.mkdir()
    _copy_doctor(source)
    (source / "mcp_server_powerbi.py").write_text("pass\n", encoding="utf-8")
    shutil.copytree(REPO / "powerbi_agent", source / "powerbi_agent",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    (source / "powerbi_agent" / "discovery.py").write_text(NO_INSTANCE_DISCOVERY, encoding="utf-8")
    (source / "skills" / "pbi-model").mkdir(parents=True)
    (source / "skills" / "pbi-model" / "SKILL.md").write_text("---\nname: pbi-model\ndescription: d\n---\n", encoding="utf-8")
    profile = tmp_path / "profile"
    profile.mkdir()
    env = os.environ.copy()
    env.pop("ADOMD_LIB_DIR", None)
    env["USERPROFILE"] = str(profile)
    env["POWERBI_INSTALL_PYTHON"] = sys.executable
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return source, env


def pytest_unconfigure(config):
    for name, value in _SAVED_ENV.items():
        if value is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = value
    shutil.rmtree(TEST_STATION, ignore_errors=True)
    shutil.rmtree(TEST_PROFILE, ignore_errors=True)
