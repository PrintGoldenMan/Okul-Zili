"""Linux uyumluluğu: otomatik başlatma dosyası, ses düzeyi okuma, tepsi başlığı."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from okul_zili import autostart, system
from okul_zili.tray import _safe_title


class DesktopExecTests(unittest.TestCase):
    def test_quoting(self):
        self.assertEqual(autostart.desktop_exec(["/home/a/.local/bin/okulzili"]), "/home/a/.local/bin/okulzili")
        self.assertEqual(autostart.desktop_exec(["/usr/bin/python3", "/home/a b/main.py"]),
                         '/usr/bin/python3 "/home/a b/main.py"')
        # « " » ve « $ » tırnak içinde kaçırılır; ters eğik çizgiler dize değeri için bir kez daha kaçırılır.
        self.assertEqual(autostart.desktop_exec(['/p/a"b$c%d']), '"/p/a\\\\"b\\\\$c%%d"')

    @unittest.skipUnless(sys.platform.startswith("linux"), "yalnızca Linux")
    def test_installer_reads_back_exec_path(self):
        # kur.sh exec_yolu, programın yazdığı Exec değerinden yolu doğru çıkarmalı (boşluk, tırnak, kaçış).
        script = os.path.join(os.path.dirname(__file__), "..", "installer", "linux", "kur.sh")
        for path in ("/home/a/.local/bin/okulzili", "/home/a b/.local/bin/okulzili", '/p/a"b$c%d`e\\f g'):
            value = autostart.desktop_exec([path, autostart.BACKGROUND_FLAG])
            out = subprocess.run(["bash", "-c", 'eval "$(sed -n "/^exec_yolu() {/,/^}/p" "$1")"; exec_yolu "$2"',
                                  "_", script, value], capture_output=True, text=True, check=True).stdout
            self.assertEqual(out, path)

    def test_installed_version_note(self):
        from okul_zili import __version__, updater
        with tempfile.TemporaryDirectory() as tmp:
            exe = os.path.join(tmp, "okulzili")
            note = os.path.join(tmp, ".okulzili.surum")
            with mock.patch.object(updater, "install_kind", return_value="linux"), \
                    mock.patch.object(updater.sys, "executable", exe):
                updater.note_installed_version()             # kur.sh ile kurulmamış: dosya açılmaz
                self.assertFalse(os.path.exists(note))
                with open(note, "w", encoding="utf-8") as f:
                    f.write("1.4.0\n")
                updater.note_installed_version()             # program kendini güncelledi
            with open(note, encoding="utf-8") as f:
                self.assertEqual(f.read(), __version__ + "\n")


class LinuxUpdateTests(unittest.TestCase):
    """Linux'ta kendini güncelleme: paketteki SHA256SUMS denetlenir, indirilen paket silinir."""

    def _run(self, tmp, corrupt, tools=False):
        import hashlib
        import io
        import shutil
        import tarfile
        from okul_zili import updater
        exe = os.path.join(tmp, "kurulu", "okulzili")
        os.makedirs(os.path.dirname(exe))
        with open(exe, "wb") as f:
            f.write(b"eski")
        if tools:   # kur.sh ile kurulmuş: sürüm dosyası ve eski yönetim aracı var
            for name in (".okulzili.surum", "okulzili-yonet"):
                with open(os.path.join(tmp, "kurulu", name), "w") as f:
                    f.write("eski")
        data = os.urandom(1_100_000)
        package = os.path.join(tmp, "paket.tar.gz")
        with tarfile.open(package, "w:gz") as tar:
            digest = hashlib.sha256(b"baska" if corrupt else data).hexdigest()
            yonet = b"#!/usr/bin/env bash\necho yeni\n"
            entries = [("OkulZili-Linux-9.9/okulzili", data),
                       ("OkulZili-Linux-9.9/okulzili-yonet.sh", yonet),
                       ("OkulZili-Linux-9.9/kur.sh", b"bozuk"),          # SHA256 tutmuyor: yazılmamalı
                       ("OkulZili-Linux-9.9/SHA256SUMS",
                        f"{digest}  okulzili\n{hashlib.sha256(yonet).hexdigest()}  okulzili-yonet.sh\n"
                        f"{'0' * 64}  kur.sh\n".encode())]
            for name, content in entries:
                info = tarfile.TarInfo(name)
                info.size = len(content)
                tar.addfile(info, io.BytesIO(content))

        def wait_ready():       # zil çalarken beklenir: bu sırada çalışan programın dosyası hâlâ eskisi olmalı
            with open(exe, "rb") as f:
                self.assertEqual(f.read(), b"eski")
        made = []
        real_mkdtemp = tempfile.mkdtemp

        def mkdtemp(**kw):
            made.append(real_mkdtemp(dir=tmp, **kw))
            return made[-1]
        with mock.patch.object(updater.sys, "executable", exe), \
                mock.patch.object(updater, "_download", lambda url, target, progress=None, sha256=None: shutil.copy(package, target)), \
                mock.patch.object(updater.tempfile, "mkdtemp", mkdtemp), \
                mock.patch.object(updater, "mark_updating"), mock.patch.object(updater.subprocess, "Popen") as popen:
            try:
                return updater._prepare_linux({"linux": "https://ornek/paket.tar.gz", "version": "9.9"},
                                              wait_ready=wait_ready), popen
            finally:
                self.assertFalse(os.path.exists(made[0]))            # indirilen paket silindi
                self.assertFalse(os.path.exists(exe + ".yeni"))
                with open(exe, "rb") as f:
                    self.assertEqual(f.read() == data, not corrupt)

    def test_valid_package_installed(self):
        with tempfile.TemporaryDirectory() as tmp:
            launched, popen = self._run(tmp, corrupt=False)
            self.assertTrue(launched)
            popen.assert_called_once()

    def test_management_tool_refreshed_with_program(self):
        with tempfile.TemporaryDirectory() as tmp:
            launched, _popen = self._run(tmp, corrupt=False, tools=True)
            self.assertTrue(launched)
            folder = os.path.join(tmp, "kurulu")
            with open(os.path.join(folder, "okulzili-yonet")) as f:
                self.assertIn("echo yeni", f.read())
            self.assertTrue(os.access(os.path.join(folder, "okulzili-yonet"), os.X_OK))
            self.assertFalse(os.path.exists(os.path.join(folder, ".okulzili-kur.sh")))   # bozuk kur.sh yazılmadı

    def test_checksum_mismatch_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(OSError, "SHA256"):
                self._run(tmp, corrupt=True)


@unittest.skipUnless(sys.platform.startswith("linux"), "yalnızca Linux")
class AutostartTests(unittest.TestCase):
    def setUp(self):
        self._old = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()

    def tearDown(self):
        if self._old is None:
            os.environ.pop("XDG_CONFIG_HOME", None)
        else:
            os.environ["XDG_CONFIG_HOME"] = self._old

    def test_enable_disable(self):
        self.assertTrue(autostart.supported())
        self.assertFalse(autostart.is_enabled())
        autostart.set_enabled(True)
        text = (autostart._desktop_file()).read_text(encoding="utf-8")
        self.assertIn("[Desktop Entry]", text)
        self.assertIn("main.py", text)
        self.assertTrue(autostart.is_enabled())
        autostart.set_enabled(False)
        self.assertFalse(autostart.is_enabled())


def _result(out="", err="", code=0):
    return subprocess.CompletedProcess([], code, stdout=out, stderr=err)


@unittest.skipUnless(sys.platform.startswith("linux"), "yalnızca Linux")
class LinuxVolumeTests(unittest.TestCase):
    def read(self, which, results):
        with mock.patch.object(system.shutil, "which", lambda name: f"/usr/bin/{name}" if name in which else None), \
                mock.patch.object(system, "_run_quiet", side_effect=results):
            return system._read_linux_volume()

    def test_pipewire(self):
        self.assertEqual(self.read({"wpctl"}, [_result("Volume: 0.45\n")]),
                         {"muted": False, "level": 0.45, "device": True})
        self.assertEqual(self.read({"wpctl"}, [_result("Volume: 0.80 [MUTED]\n")])["muted"], True)

    def test_pulseaudio(self):
        state = self.read({"pactl"}, [_result("Mute: no\n"),
                                      _result("Volume: front-left: 32768 /  50% / -18.06 dB,   "
                                              "front-right: 32768 /  50% / -18.06 dB\n")])
        self.assertEqual(state, {"muted": False, "device": True, "level": 0.5})

    def test_no_sound_server_is_unknown(self):
        # Ses sunucusuna bağlanılamıyorsa uyarı gösterilmez (None = bilinmiyor).
        self.assertIsNone(self.read({"wpctl"}, [_result(err="Could not connect to PipeWire", code=1)]))
        self.assertIsNone(self.read(set(), []))


class TrayTitleTests(unittest.TestCase):
    def test_latin1_safe_for_xorg(self):
        title = _safe_title("Okul Zili – ziller çalışıyor", "pystray._xorg")
        title.encode("latin-1")
        self.assertEqual(title, "Okul Zili - ziller çalisiyor")
        self.assertEqual(_safe_title("ı – ş", "pystray._appindicator"), "ı – ş")


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(sys.platform.startswith("linux") and shutil.which("bash"), "yalnızca Linux")
class YonetimAraciTests(unittest.TestCase):
    """installer/linux/okulzili-yonet.sh: «curl … | bash» ile çalışma ve otomatik güncellemenin zil denetimi."""
    BETIK = os.path.join(os.path.dirname(__file__), "..", "installer", "linux", "okulzili-yonet.sh")

    def _bash(self, args, home, stdin=None):
        env = dict(os.environ, HOME=home, OKULZILI_YONETICI="1", XDG_DATA_HOME=os.path.join(home, "veri"))
        env.pop("XDG_CONFIG_HOME", None)
        return subprocess.run(["bash", *args], input=stdin, capture_output=True, text=True, env=env, timeout=60)

    def test_runs_from_pipe(self):
        with open(self.BETIK, encoding="utf-8") as f:
            text = f.read()
        self.assertRegex(text, r"(?m)^YONET_SURUMU=\d+$")
        self.assertTrue(text.rstrip().endswith('main "$@"; exit $?'))   # yarım inen betik hiçbir şey çalıştırmaz
        with tempfile.TemporaryDirectory() as home:
            r = self._bash(["-s", "--", "--yardim"], home, stdin=text)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("otomatik-guncelleme", r.stdout)

    def test_waits_while_bell_or_ceremony_plays(self):
        import datetime as dt
        with open(self.BETIK, encoding="utf-8") as f:
            text = f.read()
        func = text[text.index("sessiz_mi() {"):]
        func = func[:func.index("\n}\n") + 3]
        now = dt.datetime.now()

        def line(minutes_ago, msg):
            return f"{(now - dt.timedelta(minutes=minutes_ago)):%d.%m.%Y %H:%M:%S}  INFO     {msg}\n"

        cases = [
            ([], True),
            ([line(1, "Zil çalıyor: 08:30 Öğrenci zili")], False),
            ([line(5, "Zil çalıyor: 08:30 Öğrenci zili")], True),
            ([line(5, "Tören başladı: İstiklal Marşı")], False),
            ([line(5, "Tören başladı: İstiklal Marşı"), line(4, "Tören bitti: İstiklal Marşı")], True),
            ([line(40, "Tören başladı: İstiklal Marşı")], True),   # kapanış kaydı yok, çok eski
            ([line(9, "Tören başladı: x"), line(2, "Tören bitti, bekleyen zil çalıyor: 08:30 x")], False),
        ]
        for lines, quiet in cases:
            with self.subTest(lines=lines), tempfile.TemporaryDirectory() as home:
                with open(os.path.join(home, "kayit.log"), "w", encoding="utf-8") as f:
                    f.writelines(lines)
                r = self._bash(["-c", f'VERI="{home}"\n{func}\nsessiz_mi'], home)
                self.assertEqual(r.returncode == 0, quiet, r.stderr)
