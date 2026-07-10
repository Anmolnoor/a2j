import unittest
from unittest.mock import patch

from app.service import _is_fetchable_url


def _addrinfo(address: str):
    import socket

    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (address, 0))]


class UrlSafetyTest(unittest.TestCase):
    def test_literal_loopback_ip_is_blocked(self) -> None:
        self.assertFalse(_is_fetchable_url("http://127.0.0.1/x"))

    def test_literal_private_ip_is_blocked(self) -> None:
        self.assertFalse(_is_fetchable_url("http://10.0.0.5/x"))

    def test_literal_link_local_ip_is_blocked(self) -> None:
        self.assertFalse(_is_fetchable_url("http://169.254.1.1/x"))

    def test_localhost_hostname_is_blocked(self) -> None:
        self.assertFalse(_is_fetchable_url("http://localhost/x"))

    def test_dot_local_hostname_is_blocked(self) -> None:
        self.assertFalse(_is_fetchable_url("http://foo.local/x"))

    def test_non_http_scheme_is_blocked(self) -> None:
        self.assertFalse(_is_fetchable_url("ftp://example.com/x"))

    def test_dns_resolution_failure_fails_closed(self) -> None:
        with patch("socket.getaddrinfo", side_effect=OSError("resolution failed")):
            self.assertFalse(_is_fetchable_url("http://does-not-resolve.example.com/x"))

    def test_hostname_resolving_to_loopback_is_blocked(self) -> None:
        with patch("socket.getaddrinfo", return_value=_addrinfo("127.0.0.1")):
            self.assertFalse(_is_fetchable_url("http://evil.example.com/x"))

    def test_hostname_resolving_to_private_range_is_blocked(self) -> None:
        with patch("socket.getaddrinfo", return_value=_addrinfo("10.1.2.3")):
            self.assertFalse(_is_fetchable_url("http://internal.example.com/x"))

    def test_hostname_with_any_non_public_address_is_blocked(self) -> None:
        mixed = _addrinfo("93.184.216.34") + _addrinfo("192.168.1.10")
        with patch("socket.getaddrinfo", return_value=mixed):
            self.assertFalse(_is_fetchable_url("http://rebinding.example.com/x"))

    def test_hostname_resolving_to_public_ip_is_allowed(self) -> None:
        with patch("socket.getaddrinfo", return_value=_addrinfo("93.184.216.34")):
            self.assertTrue(_is_fetchable_url("http://example.com/x"))

    def test_hostname_resolving_to_empty_result_fails_closed(self) -> None:
        with patch("socket.getaddrinfo", return_value=[]):
            self.assertFalse(_is_fetchable_url("http://empty.example.com/x"))


if __name__ == "__main__":
    unittest.main()
