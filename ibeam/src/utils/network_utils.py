import logging
import socket
import threading
from pathlib import Path
from typing import Optional

_LOGGER = logging.getLogger('ibeam.' + Path(__file__).stem)

DEFAULT_PREFLIGHT_PORT = 443


def resolve_host(host: str, port: int = DEFAULT_PREFLIGHT_PORT, timeout: float = 5) -> Optional[str]:
    """Resolve a hostname in a bounded time and report why it failed.

    ``socket.getaddrinfo`` takes no timeout argument and can block for as long as the
    system resolver allows, which is exactly the situation this check exists for. The
    lookup therefore runs on a daemon thread, and a lookup still running after
    ``timeout`` seconds is reported as a fault instead of stalling the caller.

    :param host: hostname to resolve
    :param port: port the hostname is resolved for
    :param timeout: how many seconds to wait for the lookup before reporting a fault
    :return: None when ``host`` resolves, otherwise a short description of the fault
    :rtype: Optional[str]
    """
    outcome: dict[str, Optional[str]] = {'fault': f'cannot resolve {host} (lookup did not complete)'}

    def _resolve():
        try:
            socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
            outcome['fault'] = None
        except socket.gaierror as e:
            outcome['fault'] = f'cannot resolve {host} ({e})'
        except Exception as e:
            outcome['fault'] = f'cannot resolve {host} ({type(e).__name__}: {e})'

    thread = threading.Thread(target=_resolve, name='ibeam-resolve-host', daemon=True)
    thread.start()
    thread.join(timeout)

    if thread.is_alive():
        _LOGGER.warning(f'Timed out after {timeout} seconds while resolving {host}')
        return f'cannot resolve {host} (timed out after {timeout} seconds)'

    return outcome['fault']
