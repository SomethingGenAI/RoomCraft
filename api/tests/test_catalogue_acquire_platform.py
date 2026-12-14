"""Portable imports and fail-closed acquisition on systems without POSIX locking."""

import builtins
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from roomcraft_api import catalogue_acquire as module


def test_import_does_not_require_fcntl() -> None:
    script = """
import builtins
original = builtins.__import__
def guarded(name, *args, **kwargs):
    if name == 'fcntl':
        raise ImportError('Windows has no fcntl')
    return original(name, *args, **kwargs)
builtins.__import__ = guarded
import roomcraft_api.catalogue_acquire
"""
    subprocess.run([sys.executable, "-c", script], check=True, capture_output=True, text=True)


@pytest.mark.parametrize("platform", [SimpleNamespace(name="nt"), SimpleNamespace(name="posix")])
def test_unsupported_platform_has_no_side_effects(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, platform: object
) -> None:
    monkeypatch.setattr(module, "os", platform)
    output = tmp_path / "new-output"
    with pytest.raises(module.UnsupportedAcquisitionPlatform):
        module.acquire([], [], output)
    assert not output.exists() and not list(tmp_path.iterdir())


def test_missing_lock_module_never_runs_unlocked(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(module, "os", SimpleNamespace(name="posix", O_NOFOLLOW=1))
    original = builtins.__import__

    def guarded(name: str, *args: object, **kwargs: object) -> object:
        if name == "fcntl":
            raise ImportError("missing lock provider")
        return original(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded)
    with pytest.raises(module.UnsupportedAcquisitionPlatform):
        module.acquire([], [], tmp_path / "output")
    assert not list(tmp_path.iterdir())


def test_cli_explains_unsupported_platform(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(module, "os", SimpleNamespace(name="nt"))
    monkeypatch.setattr(
        sys, "argv", ["acquire", "--input", "missing.json", "--product", "test", "--output", "new"]
    )
    monkeypatch.chdir(tmp_path)
    assert module.main() == 1
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "error" and result["code"] == "UNSUPPORTED_PLATFORM"
    assert "WSL2" in result["detail"]
    assert not list(tmp_path.iterdir())
