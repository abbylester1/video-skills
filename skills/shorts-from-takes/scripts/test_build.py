import json
import sys
import subprocess
from pathlib import Path
from unittest.mock import ANY, MagicMock, patch

import pytest

import build


# ---- Prerequisite checks ----------------------------------------------------

def test_check_prerequisites_ffmpeg_missing():
    with patch("build.shutil.which", return_value=None) as mock_which:
        with pytest.raises(SystemExit) as exc:
            build.check_prerequisites()
    assert "ffmpeg not found" in str(exc.value)


def test_check_prerequisites_ffprobe_missing():
    def which_side(name):
        return None if name == "ffprobe" else "/usr/bin/ffmpeg"
    with patch("build.shutil.which", side_effect=which_side):
        with pytest.raises(SystemExit) as exc:
            build.check_prerequisites()
    assert "ffprobe not found" in str(exc.value)


def test_check_prerequisites_pillow_missing():
    orig = sys.modules.get("PIL")
    sys.modules["PIL"] = None
    with patch("build.shutil.which", return_value="/usr/bin/ffmpeg"):
        try:
            with pytest.raises(SystemExit) as exc:
                build.check_prerequisites()
            assert "pillow not found" in str(exc.value)
        finally:
            if orig is not None:
                sys.modules["PIL"] = orig
            else:
                del sys.modules["PIL"]


def test_check_prerequisites_pass():
    with patch("build.shutil.which", return_value="/usr/bin/ffmpeg"):
        with patch.dict("sys.modules", {"PIL": MagicMock()}):
            build.check_prerequisites()


# ---- Spec validator ---------------------------------------------------------

def make_spec_path(tmp_path, **overrides):
    spec = {
        "version": "v1",
        "title": "My Short",
        "segments": [
            {"src": str(tmp_path / "clip_a.mp4"), "start": 0.0, "end": 5.0, "kind": "portrait"}
        ],
        "blocks": [[0]],
    }
    spec.update(overrides)
    sp = tmp_path / "spec.json"
    sp.write_text(json.dumps(spec), encoding="utf-8")
    # Create the referenced source file so it exists
    (tmp_path / "clip_a.mp4").touch()
    return sp


def test_validate_spec_valid(tmp_path, capsys):
    sp = make_spec_path(tmp_path)
    assert build.validate_spec(sp) is True
    captured = capsys.readouterr()
    assert "[VALID]" in captured.out


def test_validate_spec_missing_segments(tmp_path, capsys):
    sp = make_spec_path(tmp_path)
    spec = json.loads(sp.read_text(encoding="utf-8"))
    del spec["segments"]
    sp.write_text(json.dumps(spec), encoding="utf-8")
    assert build.validate_spec(sp) is False
    captured = capsys.readouterr()
    assert "Missing required field: 'segments'" in captured.out
    assert "spec is INVALID" in captured.out


def test_validate_spec_empty_segments(tmp_path, capsys):
    sp = make_spec_path(tmp_path, segments=[])
    assert build.validate_spec(sp) is False
    captured = capsys.readouterr()
    assert "'segments' must be a non-empty array" in captured.out


def test_validate_spec_segment_file_not_found(tmp_path, capsys):
    sp = make_spec_path(tmp_path, segments=[
        {"src": "/nonexistent/file.mp4", "start": 0.0, "end": 5.0, "kind": "portrait"}
    ])
    assert build.validate_spec(sp) is False
    captured = capsys.readouterr()
    assert "src' file not found" in captured.out


def test_validate_spec_invalid_time(tmp_path, capsys):
    sp = make_spec_path(tmp_path, segments=[
        {"src": str(tmp_path / "clip_a.mp4"), "start": 5.0, "end": 2.0, "kind": "portrait"}
    ])
    assert build.validate_spec(sp) is False
    captured = capsys.readouterr()
    assert "must be > 'start'" in captured.out


def test_validate_spec_too_short(tmp_path, capsys):
    sp = make_spec_path(tmp_path, segments=[
        {"src": str(tmp_path / "clip_a.mp4"), "start": 0.0, "end": 0.3, "kind": "portrait"}
    ])
    assert build.validate_spec(sp) is False
    captured = capsys.readouterr()
    assert "duration" in captured.out
    assert "must be > 0.5s" in captured.out


def test_validate_spec_bad_block_ref(tmp_path, capsys):
    sp = make_spec_path(tmp_path, blocks=[[99]])
    assert build.validate_spec(sp) is False
    captured = capsys.readouterr()
    assert "segment index 99 out of range" in captured.out


def test_validate_spec_empty_title(tmp_path, capsys):
    sp = make_spec_path(tmp_path, title="")
    assert build.validate_spec(sp) is False
    captured = capsys.readouterr()
    assert "'title' must be a non-empty string" in captured.out


def test_validate_spec_missing_blocks(tmp_path, capsys):
    sp = make_spec_path(tmp_path)
    spec = json.loads(sp.read_text(encoding="utf-8"))
    del spec["blocks"]
    sp.write_text(json.dumps(spec), encoding="utf-8")
    assert build.validate_spec(sp) is False
    captured = capsys.readouterr()
    assert "Missing required field: 'blocks'" in captured.out


def test_validate_spec_invalid_json(tmp_path, capsys):
    sp = tmp_path / "spec.json"
    sp.write_text("not json at all", encoding="utf-8")
    assert build.validate_spec(sp) is False
    captured = capsys.readouterr()
    assert "Invalid JSON" in captured.out


def test_validate_spec_invalid_kind(tmp_path, capsys):
    sp = make_spec_path(tmp_path, segments=[
        {"src": str(tmp_path / "clip_a.mp4"), "start": 0.0, "end": 5.0, "kind": "banana"}
    ])
    assert build.validate_spec(sp) is False
    captured = capsys.readouterr()
    assert "'kind' must be 'portrait' or 'landscape'" in captured.out


@pytest.mark.parametrize("kind", ["portrait", "vertical", "face",
                                   "landscape", "wide", "laptop", "screen",
                                   "PORTRAIT", "Landscape"])
def test_validate_spec_valid_kinds(tmp_path, capsys, kind):
    sp = make_spec_path(tmp_path, segments=[
        {"src": str(tmp_path / "clip_a.mp4"), "start": 0.0, "end": 5.0, "kind": kind}
    ])
    assert build.validate_spec(sp) is True, f"kind={kind!r} should be valid"


# ---- Progress logging -------------------------------------------------------

def test_log_progress(capsys):
    build.log_progress(2, 7, "Validating input")
    captured = capsys.readouterr()
    assert captured.out == "[2/7] Validating input...\n"
    assert captured.err == ""


def test_log_progress_tracks_global_state():
    build.log_progress(5, 10, "Working")
    assert build.progress == 5
    build.log_progress(0, 0, "Reset")
    assert build.progress == 0


# ---- atempo_chain -----------------------------------------------------------

@pytest.mark.parametrize("speed,expected", [
    (1.0, "atempo=1"),
    (2.0, "atempo=2"),
    (0.5, "atempo=0.5"),
    (4.0, "atempo=2,atempo=2"),
    (8.0, "atempo=2,atempo=2,atempo=2"),
    (0.25, "atempo=0.5,atempo=0.5"),
    (1.5, "atempo=1.5"),
    (2.5, "atempo=2,atempo=1.25"),
])
def test_atempo_chain(speed, expected):
    assert build.atempo_chain(speed) == expected


# ---- resolve_helpers --------------------------------------------------------

def test_resolve_helpers_explicit_path(tmp_path):
    helpers_dir = tmp_path / "video-use" / "helpers"
    helpers_dir.mkdir(parents=True)
    assert build.resolve_helpers(str(helpers_dir)) == str(helpers_dir)


def test_resolve_helpers_env_var(tmp_path):
    helpers_dir = tmp_path / "custom_helpers"
    helpers_dir.mkdir(parents=True)
    with patch.dict("os.environ", {"VIDEO_USE_HELPERS": str(helpers_dir)}):
        assert build.resolve_helpers(None) == str(helpers_dir)


def test_resolve_helpers_not_found(tmp_path):
    assert build.resolve_helpers(str(tmp_path / "nonexistent")) is None
    with patch.dict("os.environ", {}, clear=True):
        assert build.resolve_helpers(None) is None


# ---- _ass_ts ----------------------------------------------------------------

@pytest.mark.parametrize("seconds,expected", [
    (0.0, "0:00:00.00"),
    (1.0, "0:00:01.00"),
    (61.5, "0:01:01.50"),
    (3661.25, "1:01:01.25"),
    (0.123, "0:00:00.12"),
    (0.129, "0:00:00.13"),
])
def test_ass_ts(seconds, expected):
    assert build._ass_ts(seconds) == expected


# ---- ffmpeg_has_filter ------------------------------------------------------

def test_ffmpeg_has_filter_found():
    build.ffmpeg_has_filter.cache_clear()
    fake_output = (
        "Filters\n"
        "=======\n"
        "T.. = Timeline support\n"
        "     .S. = Slice threading\n"
        "     ..C = Command support\n"
        " T..    zscale         V->V       Scale (libzimg)\n"
        " .S.    atempo         A->A       Audio tempo\n"
    )
    mock_run = MagicMock()
    mock_run.stdout = fake_output
    with patch("build.subprocess.run", return_value=mock_run):
        assert build.ffmpeg_has_filter("zscale") is True


def test_ffmpeg_has_filter_not_found():
    build.ffmpeg_has_filter.cache_clear()
    fake_output = "Filters\n=======\n .S.    atempo         A->A       Audio tempo\n"
    mock_run = MagicMock()
    mock_run.stdout = fake_output
    with patch("build.subprocess.run", return_value=mock_run):
        assert build.ffmpeg_has_filter("zscale") is False


def test_ffmpeg_has_filter_calledprocesserror():
    build.ffmpeg_has_filter.cache_clear()
    with patch("build.subprocess.run", side_effect=subprocess.CalledProcessError(1, [])):
        assert build.ffmpeg_has_filter("zscale") is False


# ---- is_hdr_source ----------------------------------------------------------

def test_is_hdr_source_hlg():
    mock_run = MagicMock()
    mock_run.stdout = "arib-std-b67\n"
    with patch("build.subprocess.run", return_value=mock_run):
        assert build.is_hdr_source("video.mp4") is True


def test_is_hdr_source_pq():
    mock_run = MagicMock()
    mock_run.stdout = "smpte2084\n"
    with patch("build.subprocess.run", return_value=mock_run):
        assert build.is_hdr_source("video.mp4") is True


def test_is_hdr_source_sdr():
    mock_run = MagicMock()
    mock_run.stdout = "bt709\n"
    with patch("build.subprocess.run", return_value=mock_run):
        assert build.is_hdr_source("video.mp4") is False


def test_is_hdr_source_none():
    mock_run = MagicMock()
    mock_run.stdout = ""
    with patch("build.subprocess.run", return_value=mock_run):
        assert build.is_hdr_source("video.mp4") is False


def test_is_hdr_source_calledprocesserror():
    with patch("build.subprocess.run", side_effect=subprocess.CalledProcessError(1, [])):
        assert build.is_hdr_source("video.mp4") is False


# ---- get_loudnorm -----------------------------------------------------------

def test_get_loudnorm_uses_local_when_no_helpers():
    with patch("build.resolve_helpers", return_value=None):
        assert build.get_loudnorm("some/path") is build._local_loudnorm


# ---- RenderConfigError ------------------------------------------------------

def test_render_config_error():
    err = build.RenderConfigError("test message")
    assert isinstance(err, RuntimeError)
    assert str(err) == "test message"


# ---- DEFAULTS structure -----------------------------------------------------

def test_defaults_contain_required_keys():
    assert "version" in build.DEFAULTS
    assert "speed" in build.DEFAULTS
    assert "xfade" in build.DEFAULTS
    assert "fps" in build.DEFAULTS
    assert "width" in build.DEFAULTS
    assert "height" in build.DEFAULTS
    assert "captions" in build.DEFAULTS
    assert "font" in build.DEFAULTS["captions"]
    assert "fontsize" in build.DEFAULTS["captions"]
