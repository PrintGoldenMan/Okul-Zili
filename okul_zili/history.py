"""Zil geçmişi: hangi zil çaldı, hangisi neden çalmadı.

Kayıtlar veri klasöründeki «gecmis.jsonl» dosyasına satır satır eklenir. Aynı dosya, program zil çaldıktan
hemen sonra yeniden açılırsa (güncelleme, bekçi) aynı zilin ikinci kez çalmamasını da sağlar.
"""

import datetime as dt
import json
import logging
import os
import threading
import uuid

from . import clock, paths

log = logging.getLogger(__name__)

KEEP_DAYS = 60

# durum -> (simge, kısa açıklama, iyi mi)
STATUS = {
    "rang": ("✓", "Çaldı", True),
    "manual": ("✓", "Elle çalındı", True),
    "ceremony": ("✓", "Tören çalındı", True),
    "waiting": ("…", "Tören bitince çalacak", True),
    "stopped": ("■", "Susturuldu", True),
    "beep": ("!", "Zil sesi bulunamadı, uyarı sesi çaldı", False),
    "failed": ("!", "Çalınamadı", False),
    "off": ("–", "Çalmadı", True),
    "missed": ("!", "Kaçırıldı", False),
}


def history_file():
    return paths.data_dir() / "gecmis.jsonl"


class History:
    def __init__(self, path=None):
        self._path = path or history_file()
        self._lock = threading.Lock()
        self._items = {}          # kimlik -> kayıt (eklenme sırasıyla)
        self.version = 0          # arayüz, değişince listeyi yeniden çizer
        try:
            self._load()
        except Exception:  # noqa: BLE001 - bozuk geçmiş dosyası programın açılmasını engellemesin
            log.exception("Zil geçmişi okunamadı; boş başlanıyor")
            self._items = {}

    def _load(self):
        lines = 0
        try:
            with open(self._path, encoding="utf-8", errors="replace") as f:
                for line in f:
                    lines += 1
                    try:
                        rec = json.loads(line)
                        rid = rec["id"]
                        if rid in self._items:
                            self._items[rid].update(rec)
                        elif self._valid(rec):
                            self._items[rid] = rec
                    except (ValueError, TypeError, KeyError):
                        continue      # yarım kalmış satır (elektrik kesintisi)
        except OSError:
            return
        for r in self._items.values():
            if r.get("status") == "waiting":     # tören sürerken program kapanmış
                r.update(status="missed", reason="Tören sürerken program kapandı")
        limit = (clock.today() - dt.timedelta(days=KEEP_DAYS)).isoformat()
        kept = {k: r for k, r in self._items.items() if r["date"] >= limit and r.get("status") in STATUS}
        if len(kept) != lines:
            self._items = kept
            self._rewrite()

    @staticmethod
    def _valid(rec):
        dt.date.fromisoformat(rec["date"])
        return all(isinstance(rec.get(k), str) for k in ("id", "date", "time", "label", "kind", "status"))

    def _rewrite(self):
        tmp = self._path.with_suffix(".tmp")
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in self._items.values())
            tmp.replace(self._path)
        except OSError as exc:
            log.warning("Zil geçmişi sadeleştirilemedi: %s", exc)

    def _append(self, rec):
        try:
            # Yarım kalmış son satır yeni kaydı da bozmasın.
            broken = False
            if self._path.exists() and self._path.stat().st_size:
                with open(self._path, "rb") as f:
                    f.seek(-1, os.SEEK_END)
                    broken = f.read(1) != b"\n"
            with open(self._path, "a", encoding="utf-8") as f:
                f.write(("\n" if broken else "") + json.dumps(rec, ensure_ascii=False) + "\n")
        except OSError as exc:
            log.warning("Zil geçmişi yazılamadı: %s", exc)

    def add(self, date, time, label, kind, status, reason="", key="") -> str:
        rec = {"id": uuid.uuid4().hex[:12], "date": date.isoformat(), "time": time, "label": label, "kind": kind,
               "status": status, "reason": reason, "key": key}
        with self._lock:
            self._items[rec["id"]] = rec
            self._append(rec)
            self.version += 1
        return rec["id"]

    def add_event(self, date, event, status, reason="") -> str:
        return self.add(date, event.time_str, event.label, event.kind, status, reason, event.key)

    def update(self, rec_id, status, reason=""):
        with self._lock:
            rec = self._items.get(rec_id)
            if rec is None or (rec["status"], rec.get("reason", "")) == (status, reason):
                return
            rec.update(status=status, reason=reason)
            self._append({"id": rec_id, "status": status, "reason": reason})
            self.version += 1

    def update_event(self, date, key, status, reason=""):
        """O günün bu anahtarlı son kaydını günceller (ör. çalan zil susturuldu)."""
        iso = date.isoformat()
        with self._lock:
            rid = next((r["id"] for r in reversed(list(self._items.values()))
                        if r["date"] == iso and r.get("key") == key), None)
        if rid:
            self.update(rid, status, reason)

    def beat(self, now):
        """Programın çalıştığını yazar (yarım dakikada bir): açılışta, kapalıyken kaçan ziller buradan bulunur."""
        try:
            self._path.with_name("son_calisma").write_text(now.isoformat(timespec="seconds"), encoding="utf-8")
        except OSError:
            pass

    def last_alive(self):
        try:
            text = self._path.with_name("son_calisma").read_text(encoding="utf-8")
            return dt.datetime.fromisoformat(text.strip()).replace(tzinfo=None)
        except (OSError, ValueError):
            return None

    def for_date(self, date) -> list:
        iso = date.isoformat()
        with self._lock:
            out = [dict(r) for r in self._items.values() if r["date"] == iso]
        return sorted(out, key=lambda r: r["time"])

    def handled_keys(self) -> set:
        """{(tarih, anahtar)}: daha önce işlenmiş zamanlanmış ziller (yeniden açılınca bir daha çalmasın).
        Kaçırılanlar sayılmaz: bilgisayarın saati yanlışken «kaçırıldı» yazılan zil, saat düzelince çalmalı."""
        with self._lock:
            return {(dt.date.fromisoformat(r["date"]), r["key"]) for r in self._items.values()
                    if r.get("key") and r["status"] != "missed"}
