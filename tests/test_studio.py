"""UI regression checks; full app dependencies are needed for this module."""
from pathlib import Path

import pytest

pytest.importorskip('gradio')
pytest.importorskip('mediapipe')
import app


def test_demo_restores_matching_input_and_result():
    # One response replaces every prior uploaded input and its result together.
    result = app.open_demo()
    assert len(result) == 23
    assert result[0] == result[10] == result[19]
    assert result[11] == result[20]
    assert Path(result[0]).is_file()
    assert Path(result[11]).is_file()
    assert result[1:4] == ('golf', 'right', 'side')
    assert result[15]['sampled_frames'] == 240
    assert '预计算' in result[-1]
    assert '240 / 240' in result[-2]


def test_new_upload_clears_both_comparison_panels():
    result = app.reset_clip('/tmp/own-video.mp4')
    assert result[0] == '/tmp/own-video.mp4'
    assert result[1:4] == (None, None, [])
    assert result[5:8] == (None, None, None)
    assert result[9:11] == (None, None)
    assert '尚未分析' in result[-1]
    assert '100%' not in result[-2]


def test_sample_reload_clears_old_analysis():
    result = app.reload_sample()
    assert result[0] == result[10]
    assert result[11] is None
    assert result[19] is None and result[20] is None


def test_fresh_analysis_uses_its_actual_video_and_metrics(monkeypatch):
    report = {'processed_seconds': 4, 'usable_frames': 8, 'sampled_frames': 20,
              'coverage': .4, 'keyframes': []}
    monkeypatch.setattr(app, 'run', lambda *a, **kw: ('own-skeleton.mp4', 'chart.png', [], 'summary', report, []))
    result = app.run_studio('own-input.mp4')
    assert result[7:9] == ('own-input.mp4', 'own-skeleton.mp4')
    assert '40%' in result[9] and '8 / 20' in result[9]
    assert '本次分析' in result[10]
