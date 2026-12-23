"""Zil geçmişi: kayıtlar, yeniden açılınca ikinci kez çalmama, kaçırılan ziller; ayrıca 1.7.0 düzeltmeleri."""

import datetime as dt
import hashlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from okul_zili import config, schedule, updater  # noqa: E402
from okul_zili.history import History  # noqa: E402
from okul_zili.scheduler import BellScheduler  # noqa: E402
from okul_zili.turkish import at_time, from_time  # noqa: E402

from test_schedule import FakePlayer  # noqa: E402

DAY = dt.date(2026, 10, 26)      # Pazartesi, okul günü


def at(h, m, s=0):
    return dt.datetime(2026, 10, 26, h, m, s)


class HistoryCase(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.path = Path(self._dir.name) / "gecmis.jsonl"
        patcher = mock.patch("okul_zili.clock.today", lambda: DAY)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.cfg = config.default_config()
        self.cfg["setup_done"] = True

    def start(self):
        """Program açıldı: geçmiş dosyadan okunur, yeni zamanlayıcı başlar."""
        history, player = History(self.path), FakePlayer()
        return history, player, BellScheduler(lambda: self.cfg, player, history=history)

    def statuses(self, history):
        return [(r["time"], r["status"]) for r in history.for_date(DAY)]


class HistoryFileTests(HistoryCase):
    def test_update_survives_reload(self):
        h = History(self.path)
        rid = h.add(DAY, "08:30", "Öğretmen Zili", "ogretmen", "rang", key="a")
        h.update(rid, "stopped", "Sustur")
        again = History(self.path).for_date(DAY)
        self.assertEqual([(r["status"], r["reason"]) for r in again], [("stopped", "Sustur")])

    def test_half_written_line_loses_only_itself(self):
        h = History(self.path)
        h.add(DAY, "08:28", "A", "ogrenci", "rang")
        with open(self.path, "a", encoding="utf-8") as f:
            f.write('{"id": "x", "da')          # elektrik kesildi
        History(self.path).add(DAY, "08:30", "B", "ogretmen", "rang")
        self.assertEqual([r["label"] for r in History(self.path).for_date(DAY)], ["A", "B"])

    def test_old_records_are_dropped(self):
        h = History(self.path)
        h.add(DAY - dt.timedelta(days=200), "08:28", "Eski", "ogrenci", "rang")
        h.add(DAY, "08:28", "Yeni", "ogrenci", "rang")
        History(self.path)
        self.assertNotIn("Eski", self.path.read_text(encoding="utf-8"))

    def test_garbage_file_does_not_stop_the_program(self):
        self.path.write_bytes(b'\xff\xfe\x00[]\n[1]\n5\n{"id": 3}\n{"id": "a", "date": "2026-10-26", "time": "1", "label": "", "kind": "", "status": "rang"}\n'
                              b'{"id": "a", "status": []}\n')
        self.assertEqual(History(self.path).for_date(DAY), [])


class RestartTests(HistoryCase):
    def test_bell_does_not_ring_twice_after_quick_restart(self):
        _, player, s = self.start()
        s._tick(at(8, 29, 50))
        s._tick(at(8, 30, 1))
        self.assertEqual(player.rung, ["08:30 ogretmen"])
        history, player, s = self.start()
        s._tick(at(8, 30, 20))                # 45 saniyelik pay içinde yeniden açıldı
        self.assertEqual(player.rung, [])
        self.assertEqual([x for x in self.statuses(history) if x[0] == "08:30"], [("08:30", "rang")])

    def test_bells_missed_while_closed_are_listed(self):
        _, _, s = self.start()
        s._tick(at(8, 31))                    # 08:28 ve 08:30, program ilk kez açılmadan önceydi
        history, player, s = self.start()
        s._tick(at(9, 25))
        self.assertEqual(self.statuses(history), [("09:10", "missed"), ("09:18", "missed"), ("09:20", "missed")])
        self.assertEqual(player.rung, [])

    def test_first_ever_start_lists_nothing_as_missed(self):
        history, _, s = self.start()
        s._tick(at(12, 0))
        self.assertEqual(self.statuses(history), [])

    def test_bell_missed_on_wrong_clock_still_rings(self):
        _, _, s = self.start()
        s._tick(at(8, 0))
        _, _, s = self.start()
        s._tick(at(11, 0))                    # bilgisayarın saati yanlıştı
        _, player, s = self.start()
        s._tick(at(8, 30, 1))
        self.assertEqual(player.rung, ["08:30 ogretmen"])

    def test_ceremony_wait_is_one_record(self):
        history, player, s = self.start()
        s._tick(at(8, 29, 50))
        player.ceremony_active = True
        s._tick(at(8, 30, 0))
        self.assertEqual([x for x in self.statuses(history) if x[0] == "08:30"], [("08:30", "waiting")])
        player.ceremony_active = False
        for sec in range(1, 8):
            s._tick(at(8, 31, sec))
        self.assertEqual([x for x in self.statuses(history) if x[0] == "08:30"], [("08:30", "rang")])
        self.assertEqual(player.rung[-1:], ["08:30 ogretmen"])

    def test_reason_when_bells_are_off_today(self):
        self.cfg["skip_date"] = DAY.isoformat()
        history, player, s = self.start()
        s._tick(at(8, 27))
        s._tick(at(8, 28))
        self.assertEqual(player.rung, [])
        rec = history.for_date(DAY)[0]
        self.assertEqual((rec["status"], rec["reason"]), ("off", "Bugün ziller kapatılmıştı"))


class FixTests(unittest.TestCase):
    def test_time_suffixes(self):
        for text, loc, abl in (("08:30", "08:30'da", "08:30'dan"), ("13:00", "13:00'te", "13:00'ten"),
                               ("09:10", "09:10'da", "09:10'dan"), ("08:45", "08:45'te", "08:45'ten")):
            self.assertEqual((at_time(text), from_time(text)), (loc, abl))

    def test_status_on_half_day_holiday(self):
        cfg = config.default_config()
        cfg["holidays"] = [{"start": DAY.isoformat(), "end": DAY.isoformat(), "from": "13:00", "name": "Yarım gün"}]
        self.assertIn("devam ediyor", schedule.current_status(cfg, at(8, 40))[0])
        self.assertEqual(schedule.current_status(cfg, at(14, 0))[0], "Bugünlük dersler bitti")

    def test_extra_bell_key_survives_reordering(self):
        cfg = config.default_config()
        a = {"time": "10:05", "label": "A", "days": [0], "enabled": True}
        b = {"time": "10:06", "label": "B", "days": [0], "enabled": True}
        cfg["extra_bells"] = [a, b]
        first = {e.label: e.key for e in schedule.extra_events(cfg, 0)}
        cfg["extra_bells"] = [b]               # öndeki silindi: B yeni bir zil sayılıp yeniden çalmamalı
        self.assertEqual(schedule.extra_events(cfg, 0)[0].key, first["B"])

    def test_download_with_wrong_digest_is_refused(self):
        data = b"x" * 1_100_000

        class Resp(io.BytesIO):
            headers = {"Content-Length": str(len(data))}
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(updater.urllib.request, "urlopen", lambda *a, **k: Resp(data)):
            target = Path(d) / "p"
            updater._download("https://x", target, sha256=hashlib.sha256(data).hexdigest())
            with self.assertRaises(OSError):
                updater._download("https://x", target, sha256="0" * 64)

    def test_preview_does_not_delay_a_real_bell(self):
        from okul_zili.audio import Player
        with mock.patch("okul_zili.audio.threading.Thread"):      # kuyruğu işleyen olmasın
            player = Player(config.default_config)
        player.preview_sound("zil", 30)
        event = object()
        player.ring_scheduled(event)
        waiting = []
        while not player._queue.empty():
            waiting.append(player._queue.get())
        self.assertEqual([w[2] for w in waiting if not player._cancelled(w[0])], [event])


if __name__ == "__main__":
    unittest.main()
