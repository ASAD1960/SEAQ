"""DNS-pinned HTTP transport to mitigate crawler SSRF and DNS rebinding."""
from __future__ import annotations

import ipaddress
import socket

import httpcore
import httpx
from httpcore._backends.sync import SyncBackend


class PinnedDNSBackend(SyncBackend):
    """Resolve hostnames once, reject unsafe answers, and connect to a validated IP."""

    @staticmethod
    def resolve_public_addresses(host: str, port: int) -> list[str]:
        try:
            literal = ipaddress.ip_address(host)
            addresses = [str(literal)]
        except ValueError:
            try:
                records = socket.getaddrinfo(
                    host, port, type=socket.SOCK_STREAM
                )
            except OSError as exc:
                raise httpcore.ConnectError(f"DNS resolution failed for {host}") from exc
            addresses = list(dict.fromkeys(record[4][0] for record in records))

        if not addresses:
            raise httpcore.ConnectError(f"No addresses resolved for {host}")

        parsed = []
        try:
            parsed = [ipaddress.ip_address(address) for address in addresses]
        except ValueError as exc:
            raise httpcore.ConnectError(f"Invalid DNS address for {host}") from exc

        # Reject the complete answer set if even one address is not globally routable.
        if not all(address.is_global for address in parsed):
            raise httpcore.ConnectError(f"DNS resolved {host} to a non-public address")

        return addresses

    def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,
        local_address: str | None = None,
        socket_options=None,
    ):
        addresses = self.resolve_public_addresses(host, port)
        last_error = None

        for address in addresses:
            try:
                return super().connect_tcp(
                    address, port, timeout, local_address, socket_options
                )
            except (OSError, httpcore.ConnectError) as exc:
                last_error = exc

        raise httpcore.ConnectError(
            f"Could not connect to validated addresses for {host}"
        ) from last_error


class PinnedHTTPTransport(httpx.HTTPTransport):
    """HTTPX transport using validated, pinned DNS resolution."""

    def __init__(self, limits: httpx.Limits | None = None):
        # Disable environment proxies: a proxy would resolve the destination itself
        # and bypass this connection-level DNS validation.
        super().__init__(trust_env=False, limits=limits or httpx.Limits(max_connections=2))

        # HTTPcore 1.x exposes the backend on its connection pool.
        if not hasattr(self._pool, "_network_backend"):
            self.close()
            raise RuntimeError("Unsupported HTTPcore connection-pool implementation")

        self._pool._network_backend = PinnedDNSBackend()
