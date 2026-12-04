#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_diagnostics.py
@时间    :2026/11/29 16:09:39
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :无网络诊断回归：保留可诊断字段和重试行为，禁止回显虚构秘密。
'''

import io
import urllib.error
import urllib.request
from unittest.mock import Mock

import pytest
from builder import net
from builder.diagnostics import redact

URL = 'https://AUDIT_USER:AUDIT_PASS@example.invalid/input?token=AUDIT_TOKEN&api_key=AUDIT_KEY&page=2'


def test_redact_urls_and_command_options():
    text = redact('failure ' + URL + ' --password AUDIT_PASSWORD --egg-key=AUDIT_EGG')
    assert 'AUDIT_' not in text
    assert 'example.invalid/input?token=***&api_key=***&page=2' in text
    assert '--password *** --egg-key=***' in text


@pytest.mark.parametrize('http', [False, True])
@pytest.mark.parametrize('success', [False, True])
def test_retry_diagnostics_preserve_behavior(monkeypatch, capsys, http, success):
    error = urllib.error.HTTPError(URL, 503, 'failure ' + URL, {}, None) if http else urllib.error.URLError('failure ' + URL)
    open_mock = Mock(side_effect=[error, io.BytesIO(b'ok') if success else error])
    sleep = Mock()
    monkeypatch.setattr(net.urllib.request, 'urlopen', open_mock)
    monkeypatch.setattr(net.time, 'sleep', sleep)
    monkeypatch.setenv('BUILDER_HTTP_RETRIES', '1')
    if success:
        assert net.open_url(urllib.request.Request(URL)).read() == b'ok'
    else:
        with pytest.raises(type(error)) as caught:
            net.open_url(urllib.request.Request(URL))
        assert caught.value is error
        assert 'AUDIT_' not in redact(caught.value)
    assert open_mock.call_count == 2
    sleep.assert_called_once_with(1.0)
    output = capsys.readouterr().out
    assert 'AUDIT_' not in output
    assert 'example.invalid/input?token=***&api_key=***&page=2' in output
    assert 'retrying' in output



@pytest.mark.parametrize('value', ['bad', '-1', 'nan', 'inf'])
def test_invalid_http_options_fail_explicitly(monkeypatch, value):
    """错误超时不会静默变为无限等待。"""
    from builder.net import _env_float
    monkeypatch.setenv('BUILDER_HTTP_TIMEOUT', value)
    with pytest.raises(RuntimeError, match='BUILDER_HTTP_TIMEOUT'):
        _env_float('BUILDER_HTTP_TIMEOUT', None)
