"""Client GDB Remote Serial Protocol (RSP) minimal en Python stdlib pour Azahar (`-g 24689`).

Permet la lecture mémoire ciblée des singletons et états PRNG vérifiés de
Yo-kai Watch 3 (`CTR-P-ALZP`, base ARM32 `0x00100000`) sans aucune dépendance externe.

Python 3.10+ stdlib uniquement.
"""

from __future__ import annotations

import socket
import struct

# Adresses .data/.bss vérifiées dans data/addresses.yml (CTR-P-ALZP)
YKW3_LCG_STATE_ADDR = 0x00912D74
YKW3_XS128_GLOBAL_STATE_ADDR = 0x00930CF4
YKW3_SAVE_MGR_PTR_ADDR = 0x009061C4
YKW3_BTL_VAR_MGR_PTR_ADDR = 0x00906510
YKW3_BTL_RNG_ARRAY_BASE = 0x00951D98


def rsp_checksum(payload: bytes) -> str:
    """Calcule la somme de contrôle RSP modulo 256 sur 2 chiffres hexadécimaux."""
    return f"{sum(payload) & 0xFF:02x}"


def encode_packet(payload: str) -> bytes:
    """Encapsule une commande RSP au format `$<payload>#<xx>`."""
    raw = payload.encode("ascii")
    return b"$" + raw + b"#" + rsp_checksum(raw).encode("ascii")


def decode_packet(frame: bytes) -> str:
    """Décode une trame RSP `$<payload>#<xx>` en vérifiant le checksum."""
    start = frame.find(b"$")
    end = frame.find(b"#", start + 1) if start != -1 else -1
    if start == -1 or end == -1 or end + 3 > len(frame):
        raise ValueError(f"Invalid RSP frame: {frame!r}")
    payload = frame[start + 1 : end]
    got = frame[end + 1 : end + 3].decode("ascii").lower()
    exp = rsp_checksum(payload)
    if got != exp:
        raise ValueError(f"RSP checksum mismatch: {got} != {exp}")
    return payload.decode("ascii")


class AzaharGdbClient:
    """Client TCP RSP minimal (context manager) pour lire la RAM d'Azahar."""

    def __init__(self, host: str = "127.0.0.1", port: int = 24689, timeout: float = 3.0) -> None:
        self.host = host
        self.port = port
        self.timeout = timeout
        self._sock: socket.socket | None = None

    def __enter__(self) -> "AzaharGdbClient":
        self.connect()
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def connect(self) -> None:
        self._sock = socket.create_connection((self.host, self.port), timeout=self.timeout)
        self._sock.settimeout(self.timeout)

    def close(self) -> None:
        if self._sock is not None:
            try:
                self._sock.close()
            finally:
                self._sock = None

    def _recv_packet(self) -> str:
        assert self._sock is not None
        buf = bytearray()
        while True:
            chunk = self._sock.recv(4096)
            if not chunk:
                raise ConnectionError("RSP peer closed connection")
            buf.extend(chunk)
            end = buf.find(b"#")
            if end != -1 and len(buf) >= end + 3 and b"$" in buf[:end]:
                return decode_packet(bytes(buf))

    def send_command(self, cmd: str) -> str:
        assert self._sock is not None
        self._sock.sendall(encode_packet(cmd))
        return self._recv_packet()

    def read_memory(self, address: int, size: int) -> bytes:
        """Lit `size` octets à `address` via la commande RSP `m<addr>,<len>`."""
        resp = self.send_command(f"m{address:x},{size:x}")
        if resp.startswith("E"):
            raise RuntimeError(f"GDB memory read error at 0x{address:08X}: {resp}")
        return bytes.fromhex(resp)

    def read_u32(self, address: int) -> int:
        return struct.unpack("<I", self.read_memory(address, 4))[0]

    def read_global_rng(self) -> dict[str, object]:
        lcg = self.read_u32(YKW3_LCG_STATE_ADDR)
        xs = struct.unpack("<4I", self.read_memory(YKW3_XS128_GLOBAL_STATE_ADDR, 16))
        return {"lcg_state": lcg, "xorshift128_state": xs}


def main(argv: list[str] | None = None) -> int:
    import argparse
    import json

    p = argparse.ArgumentParser(description="Client TCP GDB RSP pour Azahar (-g 24689) — Yo-kai Watch 3")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=24689)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("read-prng", help="Lit l'état live LCG (0x00912D74) et Xorshift128 (0x00930CF4)")
    p_mem = sub.add_parser("read-mem", help="Lit une plage mémoire hexadécimale")
    p_mem.add_argument("address", type=lambda s: int(s, 0))
    p_mem.add_argument("size", type=lambda s: int(s, 0))
    args = p.parse_args(argv)

    with AzaharGdbClient(args.host, args.port) as client:
        if args.cmd == "read-prng":
            data = client.read_global_rng()
            print(json.dumps(data, indent=2))
            return 0
        if args.cmd == "read-mem":
            raw = client.read_memory(args.address, args.size)
            print(raw.hex(" "))
            return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
