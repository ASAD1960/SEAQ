"""Tests for DNS-pinned crawler transport."""
import httpcore
import pytest

from app.crawler.transport import PinnedDNSBackend, PinnedHTTPTransport
from httpcore._backends.sync import SyncBackend


def test_dns_backend_rejects_mixed_public_and_private_answers(monkeypatch):
    import socket

    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 0)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 0)),
        ],
    )

    with pytest.raises(httpcore.ConnectError, match="non-public"):
        PinnedDNSBackend.resolve_public_addresses("example.test", 443)


def test_dns_backend_returns_only_public_addresses(monkeypatch):
    import socket

    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 0)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 0)),
        ],
    )

    assert PinnedDNSBackend.resolve_public_addresses("example.test", 443) == [
        "93.184.216.34"
    ]


def test_backend_connects_to_resolved_ip(monkeypatch):
    import socket

    connected = []

    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 0))
        ],
    )
    monkeypatch.setattr(
        SyncBackend,
        "connect_tcp",
        lambda self, host, port, *args, **kwargs: connected.append((host, port)) or "stream",
    )

    result = PinnedDNSBackend().connect_tcp("example.test", 443)

    assert result == "stream"
    assert connected == [("93.184.216.34", 443)]


def test_transport_installs_pinned_backend():
    transport = PinnedHTTPTransport()
    try:
        assert isinstance(transport._pool._network_backend, PinnedDNSBackend)
    finally:
        transport.close()


def test_backend_rejects_private_ip_literal():
    with pytest.raises(httpcore.ConnectError, match="non-public"):
        PinnedDNSBackend.resolve_public_addresses("127.0.0.1", 80)
