"""Saati izleyip zamanı gelen zilleri çalan arka plan görevi."""

import copy
import datetime as dt
import logging
import threading

from . import clock, schedule, tts

log = logging.getLogger(__name__)

# Program zil saatinden biraz sonra açılırsa/uyanırsa bu süre içinde zil yine çalar
# (Profesyonel düzeyde "grace_seconds" ile değiştirilebilir).
GRACE_SECONDS = 45
# Tören (İstiklal Marşı) sırasında gelen ziller bekletilir; tören bitince bu kadar ara verilip
# yalnızca en son dakikada bekleyen zil(ler) çalar. Zilin saatinin üzerinden HELD_MAX_SECONDS geçtiyse
# artık çalmaz. Bu arada daha yeni bir zil çalarsa bekleyenler geçersiz olur.
HELD_GAP_SECONDS = 3
HELD_MAX_SECONDS = 5 * 60


# Zil çizelgesi hesaplanamazsa sırayla varsayılana döndürülen ayar bölümleri: yalnızca bozuk bölüm
# sıfırlanır; tatiller, okul günleri ve diğer ayarlar korunur.
FALLBACK_SECTIONS = (("holidays",), ("extra_bells",), ("profiles", "profile_dates"), ("short_day",),
                     ("day_overrides",), ("second_shift",), ("disabled_bells", "skip_today"),
                     ("timing", "schedule_mode", "manual_lessons"), ("bells",), ("tts",))


def safe_events(cfg, date):
    """schedule.events_for_date; ayarlardan biri bozuksa o bölüm varsayılana döndürülerek yeniden denenir."""
    try:
        return schedule.events_for_date(cfg, date)
    except Exception:  # noqa: BLE001 - bozuk bir ayar yüzünden bütün gün zil susmasın
        log.exception("Zil çizelgesi hesaplanamadı; bozuk ayar bölümü aranıyor")
    from . import config
    defaults = config.default_config()
    reset = {}
    for single in (True, False):
        # Önce tek tek bölümler, olmazsa birikerek (birden çok bölüm bozuk olabilir) sıfırlanır.
        for keys in FALLBACK_SECTIONS:
            trial_reset = {} if single else reset
            trial_reset.update({k: copy.deepcopy(defaults[k]) for k in keys})
            try:
                events = schedule.events_for_date(dict(cfg, **trial_reset), date)
            except Exception:  # noqa: BLE001
                continue
            log.warning("Zil çizelgesi için şu ayarlar yok sayıldı (varsayılan kullanıldı): %s",
                        ", ".join(trial_reset))
            return events
    log.error("Zil çizelgesi hesaplanamadı; varsayılan ders saatleri kullanılıyor")
    return schedule.events_for_date(defaults, date)


def _grace(cfg) -> int:
    try:
        return max(5, min(600, int(cfg.get("grace_seconds", GRACE_SECONDS))))
    except (TypeError, ValueError):
        return GRACE_SECONDS


class BellScheduler:
    def __init__(self, get_config, player, on_ring=None, history=None):
        self._get_config = get_config
        self._player = player
        self._on_ring = on_ring or (lambda event: None)
        self._fired = set()        # bugün çalınan ya da zamanı geçmiş sayılan ziller
        self._history = history    # zil geçmişi (history.History) ya da None
        # Gerçekten işlenen ziller (çaldı, bekletildi, kapalı diye atlandı): (tarih, anahtar)
        self._handled = history.handled_keys() if history is not None else set()
        self._last_alive = history.last_alive() if history is not None else None
        self._clock_version = None
        self._date = None
        self._events = []
        self._dirty = True
        self._held = []            # tören sırasında zamanı gelen ziller
        self._release_at = None    # tören bitti: bekleyen zil bu anda çalar
        self._lock = threading.Lock()
        self._thread = threading.Thread(target=self._loop, name="zil-zamanlayici", daemon=True)

    def start(self):
        self._thread.start()

    def reload(self):
        """Ayarlar değiştiğinde çağrılır."""
        with self._lock:
            self._dirty = True

    def today_events(self):
        self._refresh(clock.now())
        return list(self._events)

    def next_event(self, now=None):
        now = now or clock.now()
        self._refresh(now)
        m = now.hour * 60 + now.minute
        for e in self._events:
            if e.off:
                continue
            if e.minute > m or (e.minute == m and e.key not in self._fired):
                return e
        return None

    def was_fired(self, event) -> bool:
        return event.key in self._fired

    def _refresh(self, now):
        with self._lock:
            version = clock.version()
            if not self._dirty and self._date == now.date() and version == self._clock_version:
                return
            new_day = self._date != now.date()
            if new_day:
                self._held.clear()
                # Saat kaynağı tarihi geri alabilir: dünün/yarının işlenen zilleri unutulmasın.
                self._handled = {h for h in self._handled if abs((h[0] - now.date()).days) <= 1}
            cfg = self._get_config()
            self._date = now.date()
            self._dirty = False
            self._clock_version = version
            self._events = safe_events(cfg, self._date)
            # Zamanı çoktan geçmiş zilleri "çalındı" say. Saat sıçradıysa (ör. internet saati geldi) bu
            # yeni saate göre yeniden hesaplanır; gerçekten çalınan ziller yine de bir daha çalmaz.
            sec = now.hour * 3600 + now.minute * 60 + now.second
            self._fired = {key for date, key in self._handled if date == self._date}
            for e in self._events:
                if sec - e.minute * 60 > _grace(cfg):
                    if new_day and e.key not in self._fired:
                        self._note_missed(cfg, e)
                    self._fired.add(e.key)
            if cfg["tts"].get("enabled") and cfg.get("prepare_announcements", True):
                tts.prepare_async([e.text for e in self._events if e.tts and not e.off], cfg["tts"])

    def _note(self, event, status, reason=""):
        if self._history is not None:
            self._history.add_event(self._date, event, status, reason)

    def _note_missed(self, cfg, event):
        """Zil saatinde program kapalıydı ya da bilgisayar uykudaydı: geçmişte «kaçırıldı» görünsün."""
        if event.off or not cfg.get("setup_done", True) or not cfg.get("auto_ring", True) \
                or cfg.get("skip_date") == self._date.isoformat():
            return
        # Programın son çalıştığı andan önceki ziller kaçırılmış sayılmaz (ör. ders saatleri sonradan değişti).
        due = dt.datetime.combine(self._date, dt.time(event.minute // 60, event.minute % 60))
        if self._last_alive is None or due <= self._last_alive:
            return
        self._note(event, "missed", "O saatte program kapalıydı ya da bilgisayar uykudaydı")

    def _claim(self, event, handled):
        """Zil işaretlenir; başka iş parçacığı _fired'ı yeniden hesaplarken kaybolmasın diye kilitli."""
        with self._lock:
            if event.key in self._fired:
                return False
            self._fired.add(event.key)
            if handled:
                self._handled.add((self._date, event.key))
            return True

    def _loop(self):
        stop = threading.Event()
        while not stop.wait(0.5):
            try:
                self._tick(clock.now())
            except Exception:  # noqa: BLE001 - zamanlayıcı asla durmamalı
                log.exception("Zamanlayıcı hatası")

    @property
    def held(self):
        return list(self._held)

    def _change(self, event, status, reason=""):
        if self._history is not None:
            self._history.update_event(self._date, event.key, status, reason)

    def _release_held(self, now, cfg):
        """Tören bitti: bekletilen zillerden yalnızca en son dakikadakiler çalar (öncekiler artık geçersiz).
        Aynı dakikada birden çok zil bekliyorsa (ör. toplanma zili ile ek zil) hepsi çizelgedeki sırayla çalar."""
        held, self._held, self._release_at = self._held, [], None
        last = max(e.minute for e in held)
        latest = list({e.key: e for e in held if e.minute == last}.values())   # aynı zil iki kez çalmasın
        for e in held:
            if e.minute != last:
                log.info("Tören sırasında gelen zil atlandı (yerine daha sonraki çalıyor): %s %s",
                         e.time_str, e.label)
                self._change(e, "off", "Tören sürüyordu; yerine daha sonraki zil çaldı")
        late = now.hour * 3600 + now.minute * 60 + now.second - last * 60
        for i, event in enumerate(latest):
            if late > HELD_MAX_SECONDS or late < 0:
                log.info("Tören uzun sürdü; bekleyen zil artık çalınmadı: %s %s", event.time_str, event.label)
                self._change(event, "off", "Tören uzun sürdü")
            elif not cfg.get("auto_ring", True) or cfg.get("skip_date") == now.date().isoformat():
                log.info("Ziller kapalı; töreni bekleyen zil çalınmadı: %s %s", event.time_str, event.label)
                self._change(event, "off", "Ziller kapalıydı")
            elif self._player.ring_scheduled(event):
                log.info("Tören bitti, bekleyen zil çalıyor: %s %s", event.time_str, event.label)
                self._change(event, "rang", "Tören bitince çaldı")
            else:
                self._held = latest[i:]   # bu arada yeni bir tören başladı: yine beklesin
                break

    def _supersede_held(self, event):
        """Tören bittikten sonraki arada daha yeni bir zil çaldı: bekleyen eski ziller artık geçersiz."""
        stale = [e for e in self._held if e.minute <= event.minute]
        if not stale:
            return
        for e in stale:
            log.info("Tören sırasında gelen zil atlandı (yerine daha yeni zil çaldı): %s %s", e.time_str, e.label)
            self._change(e, "off", "Tören sürüyordu; yerine daha sonraki zil çaldı")
        self._held = [e for e in self._held if e.minute > event.minute]
        self._release_at = None

    def _ring(self, event) -> bool:
        # Kayıt çalmadan önce yazılır: oynatıcı sonucu (susturuldu, ses bulunamadı) hemen bildirebilir.
        if getattr(self._player, "ceremony_active", False):
            self._note(event, "waiting")
            return False
        self._note(event, "rang")
        if self._player.ring_scheduled(event):
            return True
        self._change(event, "waiting")
        return False

    def _tick(self, now):
        self._refresh(now)
        cfg = self._get_config()
        sec = now.hour * 3600 + now.minute * 60 + now.second
        grace = _grace(cfg)
        take = getattr(self._player, "take_preempted", None)
        preempted = take() if take is not None else []
        if preempted:
            # Tören, kuyrukta çalmayı bekleyen zili kesti: zil diğer bekletilenler gibi tören bitince çalar.
            for e in preempted:
                log.info("Tören başladı; sıradaki zil tören bitince çalacak: %s %s", e.time_str, e.label)
                self._change(e, "waiting")
            self._held = sorted(self._held + preempted, key=lambda e: e.minute)
            self._release_at = None
        for e in self._events:
            if e.key in self._fired:
                continue
            delta = sec - e.minute * 60
            if 0 <= delta <= grace:
                if not self._claim(e, handled=True):
                    continue
                if e.off:
                    log.info("Zil kapalı (%s), çalınmadı: %s %s", e.off, e.time_str, e.label)
                    self._note(e, "off", {"Kapalı": "Bu zil ayarlardan kapatılmış",
                                          "Bugün kapalı": "Bu zil bugün için kapatılmış"}.get(e.off, e.off))
                elif not cfg.get("auto_ring", True):
                    log.info("Otomatik zil kapalı, çalınmadı: %s %s", e.time_str, e.label)
                    self._note(e, "off", "Otomatik ziller kapalıydı")
                elif cfg.get("skip_date") == now.date().isoformat():
                    log.info("Bugün ziller kapalı, çalınmadı: %s %s", e.time_str, e.label)
                    self._note(e, "off", "Bugün ziller kapatılmıştı")
                elif self._ring(e):
                    log.info("Zil çalıyor: %s %s", e.time_str, e.label)
                    self._supersede_held(e)
                else:
                    log.info("Tören sürüyor; zil tören bitince çalacak: %s %s", e.time_str, e.label)
                    self._held.append(e)
                    self._release_at = None
                self._on_ring(e)
            elif delta > grace:
                if self._claim(e, handled=False):
                    self._note_missed(cfg, e)
        if self._history is not None and (self._last_alive is None
                                          or abs((now - self._last_alive).total_seconds()) >= 30):
            self._last_alive = now.replace(tzinfo=None)
            self._history.beat(self._last_alive)
        # Bekleyen ziller zamanı gelen yeni zillerden sonra ele alınır: aynı anda daha yeni bir zil
        # çaldıysa bekleyenler zaten geçersiz sayılmıştır.
        if self._held:
            if getattr(self._player, "ceremony_active", False):
                self._release_at = None
            elif self._release_at is None:
                self._release_at = now + dt.timedelta(seconds=HELD_GAP_SECONDS)
            elif now >= self._release_at:
                self._release_held(now, cfg)
