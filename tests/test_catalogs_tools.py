"""Tests unitaires pour tools/items_shops.py et tools/azahar_gdb.py (serveur mock RSP)."""

from __future__ import annotations

import os
import socket
import struct
import threading
import unittest
from pathlib import Path

from tools import azahar_gdb, items_shops


def _start_mock_rsp_server(mem_map: dict[int, bytes]) -> tuple[socket.socket, int, threading.Thread]:
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    port = srv.getsockname()[1]

    def serve() -> None:
        conn, _ = srv.accept()
        with conn:
            while True:
                data = conn.recv(4096)
                if not data:
                    break
                cmd = azahar_gdb.decode_packet(data)
                if cmd.startswith("m"):
                    addr_s, sz_s = cmd[1:].split(",", 1)
                    addr, sz = int(addr_s, 16), int(sz_s, 16)
                    blob = mem_map.get(addr, b"\x00" * sz)[:sz]
                    conn.sendall(azahar_gdb.encode_packet(blob.hex()))
                else:
                    conn.sendall(azahar_gdb.encode_packet("E01"))
        srv.close()

    t = threading.Thread(target=serve, daemon=True)
    t.start()
    return srv, port, t


class TestCatalogsAndGdb(unittest.TestCase):
    def test_rsp_codec_and_mock_gdb_read(self) -> None:
        frame = azahar_gdb.encode_packet("m912d74,4")
        self.assertEqual(azahar_gdb.decode_packet(frame), "m912d74,4")
        with self.assertRaises(ValueError):
            azahar_gdb.decode_packet(b"$bad#00")

        mem = {
            azahar_gdb.YKW3_LCG_STATE_ADDR: struct.pack("<I", 0xDEADBEEF),
            azahar_gdb.YKW3_XS128_GLOBAL_STATE_ADDR: struct.pack("<4I", 1, 2, 3, 4),
        }
        _, port, th = _start_mock_rsp_server(mem)
        with azahar_gdb.AzaharGdbClient("127.0.0.1", port, timeout=2.0) as client:
            state = client.read_global_rng()
        th.join(timeout=2.0)
        self.assertEqual(state["lcg_state"], 0xDEADBEEF)
        self.assertEqual(state["xorshift128_state"], (1, 2, 3, 4))

    @unittest.skipUnless(os.environ.get("YKW3_DIR"), "YKW3_DIR not set")
    def test_real_phase6_counts(self) -> None:
        ext = Path(os.environ["YKW3_DIR"])
        s = items_shops.summarize_items_and_shops(
            item_buf=(ext / "data/res/item/item_config_0.03.46.cfg.bin").read_bytes(),
            combine_buf=(ext / "data/res/shop/combine_config_0.03.43.cfg.bin").read_bytes(),
            shoplist_buf=(ext / "data/res/shop/def_shoplist.cfg.bin").read_bytes(),
            another_shop_buf=(ext / "data/res/shop/another_shop.cfg.bin").read_bytes(),
            dictionary_buf=(ext / "data/res/character/dictionary_config_0.03.23.cfg.bin").read_bytes(),
        )
        self.assertEqual(s["shops"], 84)
        self.assertEqual(len(items_shops.list_shop_files(ext)), 84)
        self.assertEqual(s["combines"], 111)
        self.assertEqual(s["dictionary_entries"], 698)
        self.assertEqual(s["dictionary_legends"], 12)
        total_items = (
            s["souls"]
            + s["consume"]
            + s["creatures"]
            + s["important"]
            + s["flag_manage"]
            + s["equipment"]
            + s["bt_battle"]
            + s["bt_equipment"]
            + s["hidden_treasure"]
        )
        self.assertEqual(total_items, 1872)


if __name__ == "__main__":
    unittest.main()
