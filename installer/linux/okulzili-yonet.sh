#!/usr/bin/env bash
# Okul Zili – Linux yönetim aracı (uçbirim). Kurulu sürümü ve GitHub'daki en yeni sürümü gösterir; kurar,
# günceller, kaldırır, yedekler, sıfırlar, programı başlatır/durdurur. Yönetici (sudo) izni gerekmez.
#
# Paketi indirip açmadan, tek komutla kurmak ve otomatik güncellemeyi açmak için:
#   curl -fsSL https://raw.githubusercontent.com/PrintGoldenMan/okul-zili/HEAD/installer/linux/okulzili-yonet.sh | bash
#
#   okulzili-yonet                    Menü (program kurulu değilse kurulum)
#   okulzili-yonet kurulum            Kur ya da güncelle, sonra otomatik güncellemeyi aç (sorarak)
#   okulzili-yonet durum              Kurulu sürüm, en yeni sürüm, program açık mı, veriler
#   okulzili-yonet denetle            Yeni sürüm var mı?
#   okulzili-yonet guncelle           En yeni sürüme güncelle (ayarlar ve sesler korunur)
#   okulzili-yonet kur [SÜRÜM]        Kur / yeniden kur / belirli bir sürümü kur (ör. 1.5.0)
#   okulzili-yonet kaldir             Kaldır (verilerin silinip silinmeyeceği sorulur)
#   okulzili-yonet surumler           Yayınlanmış Linux sürümleri
#   okulzili-yonet notlar [SÜRÜM]     Sürüm notları
#   okulzili-yonet yedekle [DOSYA]    Ayarlar + sesler → .tar.gz
#   okulzili-yonet geri-yukle DOSYA   Yedekten geri yükle (şimdiki veriler önce yedeklenir)
#   okulzili-yonet sifirla            Ayarları ya da her şeyi sıfırla (eskisi yedeklenir)
#   okulzili-yonet baslat | durdur | yeniden-baslat
#   okulzili-yonet otomatik ac|kapat  Bilgisayar açılınca başlasın mı?
#   okulzili-yonet otomatik-guncelleme ac|kapat
#                                     Yeni sürümler kendiliğinden kurulsun mu? (açılıştan 15 dk sonra ve
#                                     6 saatte bir bakılır; zil ya da tören çalarken program yeniden açılmaz)
#   okulzili-yonet gunluk [SATIR]     Programın kayıt dosyası (son satırlar)
#   okulzili-yonet sistem             Sistem denetimi (ses, tepsi, uyku engeli…)
#   okulzili-yonet temizle            Eski yedekleri, indirilmiş paketleri ve önbellekleri temizle
#   okulzili-yonet kendini-guncelle   Bu aracı en yeni sürümle değiştir
#   Seçenekler: --evet (hiçbir şey sorma, önerileni yap)   --yardim
#
# Ortam: OKULZILI_DEPO (varsayılan PrintGoldenMan/okul-zili), OKULZILI_API (GitHub API adresi),
#        OKULZILI_HAM (bu betiğin en yeni kopyasının indirileceği adres).

if [ -z "${BASH_VERSION:-}" ]; then exec bash "$0" "$@"; fi
set -u

# Bu aracın sürümü: kurulu kopya daha eskiyse (ör. eski bir paketten geldiyse) yenisiyle değiştirilir.
YONET_SURUMU=3
DEPO="${OKULZILI_DEPO:-PrintGoldenMan/okul-zili}"
API="${OKULZILI_API:-https://api.github.com}"
HAM="${OKULZILI_HAM:-https://raw.githubusercontent.com/$DEPO/HEAD/installer/linux/okulzili-yonet.sh}"
VERI_KOK="${XDG_DATA_HOME:-$HOME/.local/share}"
AYAR_KOK="${XDG_CONFIG_HOME:-$HOME/.config}"
ONBELLEK="${XDG_CACHE_HOME:-$HOME/.cache}/okulzili"
BIN="$HOME/.local/bin"
PROGRAM="$BIN/okulzili"
SURUM_DOSYASI="$BIN/.okulzili.surum"
KUR_KOPYASI="$BIN/.okulzili-kur.sh"        # kur.sh'nin kurulu kopyası (internetsiz kaldırma için)
OTOMATIK="$AYAR_KOK/autostart/okulzili.desktop"
BEKCI="okulzili-bekci"
SYSTEMD="$AYAR_KOK/systemd/user"
OTO_BIRIM="okulzili-guncelleme"            # otomatik güncelleme zamanlayıcısı (systemd kullanıcı birimi)
OTO_ISARET="# okulzili-guncelleme"         # systemd yoksa crontab satırlarının işareti
YONET="$BIN/okulzili-yonet"
ESKI_VERI="$HOME/.okul_zili"
if [ -d "$ESKI_VERI" ]; then VERI="$ESKI_VERI"; else VERI="$VERI_KOK/OkulZili"; fi
AYARLAR="$VERI/ayarlar.json"
MIMARI="x86_64"

EVET=0; OTO=0; YARDIM=0; ARGS=()
for arg in "$@"; do
    case "$arg" in
        --evet|-y) EVET=1 ;;
        --otomatik) OTO=1; EVET=1 ;;   # zamanlayıcının çalıştırdığı sessiz güncelleme (guncelle --otomatik)
        --yardim|-h|--help) YARDIM=1 ;;
        *) ARGS+=("$arg") ;;
    esac
done
set -- "${ARGS[@]+"${ARGS[@]}"}"
# Sorular 3 numaralı girdiden okunur: uçbirimde çalışınca klavye; «curl … | bash» ile çalışınca standart
# girdi betiğin kendisi olduğundan /dev/tty; uçbirim yoksa (zamanlayıcı, boru) hiçbir şey sorulmaz.
ETKILESIMLI=0
if [ "$OTO" = 0 ] && [ -t 0 ]; then exec 3<&0; ETKILESIMLI=1
elif [ "$OTO" = 0 ] && [ -r /dev/tty ] && (: < /dev/tty) 2>/dev/null; then exec 3</dev/tty; ETKILESIMLI=1
else EVET=1; fi

if [ -t 1 ]; then
    K=$'\e[1;31m'; S=$'\e[1;33m'; Y=$'\e[1;32m'; M=$'\e[1;34m'; D=$'\e[2m'; N=$'\e[0m'
else
    K=""; S=""; Y=""; M=""; D=""; N=""
fi
baslik() { printf '\n%s== %s ==%s\n' "$M" "$1" "$N"; }
iyi()    { printf '  %s✓%s %s\n' "$Y" "$N" "$1"; }
uyari()  { printf '  %s!%s %s\n' "$S" "$N" "$1"; }
hata()   { printf '  %s✗%s %s\n' "$K" "$N" "$1"; }
bilgi()  { printf '    %s\n' "$1"; }
olumcul() { printf '\n%sHata:%s %s\n' "$K" "$N" "$1" >&2; exit 1; }
var() { command -v "$1" >/dev/null 2>&1; }

if [ "${EUID:-$(id -u)}" = 0 ] && [ "${OKULZILI_YONETICI:-0}" != 1 ]; then
    olumcul "okulzili-yonet'i sudo olmadan, kendi kullanıcınızla çalıştırın (program kullanıcıya kurulur)."
fi

evet_mi() {   # evet_mi "Soru" E|H → önerilen yanıt büyük harf; --evet ile önerilen kullanılır
    local cevap
    if [ "$EVET" = 1 ]; then [ "${2:-E}" = E ]; return; fi
    if [ "${2:-E}" = E ]; then printf '%s [E/h] ' "$1"; else printf '%s [e/H] ' "$1"; fi
    read -r cevap <&3 || cevap=""
    case "${cevap,,}" in
        "") [ "${2:-E}" = E ] ;;
        e|evet|y|yes) return 0 ;;
        *) return 1 ;;
    esac
}

sec() {   # sec "Soru" "seçenek1" "seçenek2"… → seçilen numara (1…); --evet ile 1
    local soru="$1" i cevap; shift
    if [ "$EVET" = 1 ]; then echo 1; return; fi
    printf '%s\n' "$soru" >&2
    for i in $(seq 1 $#); do printf '  %d) %s\n' "$i" "${!i}" >&2; done
    printf '  Seçiminiz [1]: ' >&2
    read -r cevap <&3 || cevap=1
    [[ "$cevap" =~ ^[0-9]+$ ]] && [ "$cevap" -ge 1 ] && [ "$cevap" -le $# ] || cevap=1
    echo "$cevap"
}

surum_buyuk() { [ "$1" != "$2" ] && [ "$(printf '%s\n%s\n' "$1" "$2" | sort -V | tail -n1)" = "$1" ]; }
kurulu_surum() {
    if [ -f "$SURUM_DOSYASI" ]; then tr -d '[:space:]' < "$SURUM_DOSYASI"
    elif [ -x "$PROGRAM" ]; then echo "1.5.0-öncesi"
    fi
}
calisan_pidler() { pgrep -x -u "$(id -u)" okulzili 2>/dev/null || true; }
ayar_degeri() {
    [ -f "$AYARLAR" ] || return 0
    grep -o "\"$1\": *\"[^\"]*\"" "$AYARLAR" 2>/dev/null | head -n1 | sed 's/.*: *"//; s/"$//'
}

# -- GitHub sürümleri ---------------------------------------------------------------------------------
SURUMLER_JSON=""
indir() {   # indir URL HEDEF
    if var curl; then curl -fL --retry 3 --connect-timeout 15 -sS -o "$2" "$1"
    elif var wget; then wget -q --tries=3 -O "$2" "$1"
    else olumcul "curl ya da wget gerekli (sudo apt install curl)"; fi
}
oku() {   # oku URL → standart çıktı
    if var curl; then curl -fL --retry 2 --connect-timeout 15 -sS -H "Accept: application/vnd.github+json" "$1"
    elif var wget; then wget -q -O - --header "Accept: application/vnd.github+json" "$1"
    else olumcul "curl ya da wget gerekli (sudo apt install curl)"; fi
}

surumleri_yukle() {   # sürüm listesi bir kez alınır; alt kabukta değil, komutun başında ana kabukta çağrılır
    [ -n "$SURUMLER_JSON" ] && return 0
    var python3 || olumcul "python3 gerekli (Ubuntu/Lubuntu'da yüklüdür)."
    if ! SURUMLER_JSON="$(oku "$API/repos/$DEPO/releases?per_page=50")"; then
        SURUMLER_JSON=""
        [ "$OTO" = 1 ] && { uyari "GitHub'a ulaşılamadı; sonraki denemede yeniden bakılacak."; exit 0; }
        olumcul "GitHub'a ulaşılamadı. İnternet bağlantısını denetleyin."
    fi
}

surumleri_al() {   # yayınlanmış ve Linux paketi olan sürümler: «sürüm<TAB>tarih<TAB>boyut<TAB>adres<TAB>sha256»
    [ -n "$SURUMLER_JSON" ] || olumcul "İç hata: sürüm listesi yüklenmedi."
    printf '%s' "$SURUMLER_JSON" | python3 -c '
import json, sys
arch = sys.argv[1]
for r in json.load(sys.stdin):
    if r.get("draft") or r.get("prerelease"):
        continue
    for a in r.get("assets", []):
        name = a.get("name", "")
        if name.startswith("OkulZili-Linux-" + arch) and name.endswith(".tar.gz"):
            digest = (a.get("digest") or "").replace("sha256:", "")
            print("\t".join([r["tag_name"].lstrip("vV"), (r.get("published_at") or "")[:10],
                             str(a.get("size", 0)), a.get("browser_download_url", ""), digest]))
            break
' "$MIMARI" | sort -t "$(printf '\t')" -k1,1 -V -r
}

en_yeni() { surumleri_al | head -n1; }

surum_satiri() { surumleri_al | awk -F '\t' -v s="$1" '$1 == s'; }

notlari_al() {   # notlari_al SÜRÜM → sürüm notları (markdown)
    printf '%s' "$SURUMLER_JSON" | python3 -c '
import json, sys
for r in json.load(sys.stdin):
    if r["tag_name"].lstrip("vV") == sys.argv[1]:
        print(r.get("body") or "(not yok)")
' "$1"
}

# -- paket indirme ve kur.sh ---------------------------------------------------------------------------
PAKET=""
paketi_indir() {   # paketi_indir SÜRÜM → $PAKET = açılmış paket klasörü
    local satir surum adres ozet arsiv
    satir="$(surum_satiri "$1")"
    [ -n "$satir" ] || olumcul "$1 sürümünün Linux paketi bulunamadı (okulzili-yonet surumler)."
    IFS=$'\t' read -r surum _ _ adres ozet <<< "$satir"
    mkdir -p "$ONBELLEK"
    arsiv="$ONBELLEK/OkulZili-Linux-$MIMARI-$surum.tar.gz"
    if [ -f "$arsiv" ] && [ -n "$ozet" ] && echo "$ozet  $arsiv" | sha256sum -c --quiet 2>/dev/null; then
        iyi "Paket zaten indirilmiş: $arsiv"
    else
        bilgi "İndiriliyor: $adres"
        indir "$adres" "$arsiv.part" || { rm -f "$arsiv.part"; olumcul "Paket indirilemedi."; }
        mv -f "$arsiv.part" "$arsiv"
        if [ -n "$ozet" ]; then
            echo "$ozet  $arsiv" | sha256sum -c --quiet 2>/dev/null \
                || { rm -f "$arsiv"; olumcul "İndirilen paket bozuk (SHA256 tutmuyor); yeniden deneyin."; }
            iyi "Paket doğrulandı (SHA256)"
        elif [ "$OTO" = 1 ]; then
            rm -f "$arsiv"; olumcul "GitHub bu paket için SHA256 özeti vermedi; otomatik kurulmaz."
        else
            uyari "GitHub bu paket için SHA256 özeti vermedi; paket doğrulanamadı."
        fi
    fi
    PAKET="$(mktemp -d "${TMPDIR:-/tmp}/okulzili-paket.XXXXXX")"
    tar -xzf "$arsiv" -C "$PAKET" --strip-components=1 || olumcul "Paket açılamadı."
    [ -f "$PAKET/kur.sh" ] || olumcul "Pakette kur.sh yok."
    # yalnızca son iki paket tutulur
    ls -1t "$ONBELLEK"/OkulZili-Linux-*.tar.gz 2>/dev/null | tail -n +3 | xargs -r rm -f
}
temizle_paket() { [ -n "$PAKET" ] && rm -rf "$PAKET"; PAKET=""; }
trap temizle_paket EXIT

kur_sh() {   # kur_sh BETİK [SEÇENEK…]: kur.sh'yi çalıştırır; --evet ve (root ise) --yonetici-olarak aktarılır
    local betik="$1"; shift
    local ek=()
    [ "$EVET" = 1 ] && ek+=(--evet)
    [ "${EUID:-$(id -u)}" = 0 ] && ek+=(--yonetici-olarak)
    # 3 (uçbirim) ve 9 (güncelleme kilidi) kur.sh'ye ve onun yeniden açtığı programa geçmesin: program
    # kilidi tutarsa sonraki otomatik güncellemeler hep «başka bir güncelleme sürüyor» sanır.
    if [ "$ETKILESIMLI" = 1 ] && [ "$EVET" = 0 ]; then bash "$betik" "${ek[@]+"${ek[@]}"}" "$@" <&3 3<&- 9>&-
    else bash "$betik" "${ek[@]+"${ek[@]}"}" "$@" < /dev/null 3<&- 9>&-; fi
}

# -- bu aracın kendisi ---------------------------------------------------------------------------------
damga() { grep -m1 -o '^YONET_SURUMU=[0-9]*' "$1" 2>/dev/null | cut -d= -f2; }
damga_sayi() { local d; d="$(damga "$1")"; echo "${d:-0}"; }

kilitle() {   # aynı anda iki kurulum / güncelleme (ör. elle güncelleme ve zamanlayıcı) çalışmasın
    var flock || return 0
    mkdir -p "$ONBELLEK"
    exec 9> "$ONBELLEK/guncelleme.kilit"
    flock -n 9
}

ARAC_YEDEGI=""
araci_sakla() {   # kur.sh paketteki aracı kurar; kurulu olan daha yeniyse sonra geri konur
    ARAC_YEDEGI=""
    [ -f "$YONET" ] || return 0
    ARAC_YEDEGI="$(mktemp "${TMPDIR:-/tmp}/okulzili-yonet-yedek.XXXXXX")" && cp -p "$YONET" "$ARAC_YEDEGI"
}
araci_geri_koy() {
    if [ -n "$ARAC_YEDEGI" ] && [ -f "$ARAC_YEDEGI" ]; then
        [ "$(damga_sayi "$ARAC_YEDEGI")" -gt "$(damga_sayi "$YONET")" ] && install -m 755 "$ARAC_YEDEGI" "$YONET"
        rm -f "$ARAC_YEDEGI"
    fi
    ARAC_YEDEGI=""
    [ -x "$PROGRAM" ] && araci_kur >/dev/null
    return 0
}

araci_kur() {   # ~/.local/bin/okulzili-yonet bu kopyadan eskiyse (ya da yoksa) bu sürümle değiştirilir
    local kurulu; kurulu="$(damga "$YONET")"
    [ -n "$kurulu" ] && [ "$kurulu" -ge "$YONET_SURUMU" ] && return 0
    mkdir -p "$BIN"
    local kaynak="${BASH_SOURCE[0]:-}" gecici
    gecici="$(mktemp "${TMPDIR:-/tmp}/okulzili-yonet.XXXXXX")"
    if [ -n "$kaynak" ] && [ -f "$kaynak" ] && [ "$(damga "$kaynak")" = "$YONET_SURUMU" ]; then
        cp "$kaynak" "$gecici"
    elif ! indir "$HAM" "$gecici" 2>/dev/null || [ "$(damga "$gecici")" != "$YONET_SURUMU" ] \
            || ! bash -n "$gecici" 2>/dev/null; then   # «curl … | bash»: betiğin dosyası yok, yeniden indirilir
        rm -f "$gecici"; uyari "okulzili-yonet aracının yeni sürümü kurulamadı."; return 1
    fi
    install -m 755 "$gecici" "$YONET" && rm -f "$gecici" && iyi "okulzili-yonet kuruldu: $YONET"
}

# -- komutlar ------------------------------------------------------------------------------------------
durum() {
    baslik "Okul Zili"
    local kurulu; kurulu="$(kurulu_surum)"
    if [ -n "$kurulu" ]; then iyi "Kurulu sürüm: $kurulu ($PROGRAM)"
    else bilgi "Program kurulu değil."; fi
    local pidler; pidler="$(calisan_pidler)"
    if [ -n "$pidler" ]; then iyi "Program açık (süreç: $(echo $pidler))"
    elif [ -n "$kurulu" ]; then uyari "Program şu an kapalı: ziller çalmaz (okulzili-yonet baslat)"; fi
    if [ -f "$OTOMATIK" ]; then iyi "Bilgisayar açılınca başlar"; elif [ -n "$kurulu" ]; then
        uyari "Otomatik başlatma kapalı (okulzili-yonet otomatik ac)"; fi
    if var systemctl && systemctl --user is-enabled --quiet "$BEKCI.timer" 2>/dev/null; then
        iyi "Kapanırsa 5 dakika içinde yeniden açılır (bekçi)"; fi
    if [ -n "$(oto_durumu)" ]; then iyi "Otomatik güncelleme açık (son denetim: $(oto_son_kayit))"
    elif [ -n "$kurulu" ]; then uyari "Otomatik güncelleme kapalı (okulzili-yonet otomatik-guncelleme ac)"; fi
    if [ -f "$AYARLAR" ]; then
        local okul n=0
        okul="$(ayar_degeri school_name)"
        [ -d "$VERI/kutuphane" ] && n="$(find "$VERI/kutuphane" -maxdepth 1 -name '*.opus' 2>/dev/null | wc -l)"
        iyi "Veriler: $VERI (${okul:-okul adı yok} · $n ses · $(du -sh "$VERI" 2>/dev/null | cut -f1))"
    fi
}

denetle() {
    surumleri_yukle
    local kurulu son surum tarih
    kurulu="$(kurulu_surum)"
    son="$(en_yeni)"
    [ -n "$son" ] || olumcul "Yayınlanmış Linux sürümü bulunamadı."
    IFS=$'\t' read -r surum tarih _ <<< "$son"
    baslik "Sürüm denetimi"
    bilgi "En yeni Linux sürümü: $surum ($tarih)"
    if [ -z "$kurulu" ]; then
        uyari "Program kurulu değil (okulzili-yonet kur)"; return 2
    elif [ "$kurulu" = "1.5.0-öncesi" ] || surum_buyuk "$surum" "$kurulu"; then
        uyari "Güncelleme var: $kurulu → $surum (okulzili-yonet guncelle)"; return 1
    else
        iyi "Güncel ($kurulu)"; return 0
    fi
}

guncelle() {
    surumleri_yukle
    local kurulu son surum
    kurulu="$(kurulu_surum)"
    son="$(en_yeni)"; [ -n "$son" ] || olumcul "Yayınlanmış Linux sürümü bulunamadı."
    surum="${son%%$'\t'*}"
    if [ -n "$kurulu" ] && [ "$kurulu" != "1.5.0-öncesi" ] && ! surum_buyuk "$surum" "$kurulu"; then
        iyi "Zaten en yeni sürüm kurulu ($kurulu)."
        evet_mi "  Yine de yeniden kurulsun mu?" H || return 0
    fi
    kur "$surum"
}

kur() {   # kur [SÜRÜM]
    surumleri_yukle
    local surum="${1:-}" kurulu
    [ -n "$surum" ] || surum="$(en_yeni | cut -f1)"
    [ -n "$surum" ] || olumcul "Yayınlanmış Linux sürümü bulunamadı."
    kurulu="$(kurulu_surum)"
    baslik "Kurulum: ${kurulu:-yok} → $surum"
    if [ -n "$kurulu" ] && [ "$kurulu" != "1.5.0-öncesi" ] && surum_buyuk "$kurulu" "$surum"; then
        uyari "Kurulu sürüm ($kurulu) daha yeni. Eski sürüme dönmek, yeni ayarları tanımayabilir."
        evet_mi "  Yine de $surum kurulsun mu?" H || return 0
    fi
    local veri_secimi=(--koru)
    if [ -f "$AYARLAR" ] && [ "$EVET" = 0 ]; then
        case "$(sec "Ayarlar ve sesler ne olsun?" "Koru (önerilen)" \
                 "Yalnızca ayarları sıfırla (sesler kalır, eski ayarlar yedeklenir)" \
                 "Her şeyi sıfırla (eski klasör yedek olarak saklanır)")" in
            2) veri_secimi=(--sifirla-ayarlar) ;;
            3) veri_secimi=(--sifirla-hepsi) ;;
        esac
    fi
    kilitle || olumcul "Başka bir kurulum ya da güncelleme sürüyor (otomatik güncelleme olabilir); biraz sonra yeniden deneyin."
    paketi_indir "$surum"
    araci_sakla
    # kur.sh paketteki okulzili-yonet'i ve kendi kopyasını da kurar; daha yeni araç varsa geri konur.
    kur_sh "$PAKET/kur.sh" "${veri_secimi[@]+"${veri_secimi[@]}"}"
    araci_geri_koy
    temizle_paket
}

kaldir() {
    baslik "Kaldırma"
    local kurulu; kurulu="$(kurulu_surum)"
    if [ -z "$kurulu" ] && [ ! -d "$VERI" ]; then bilgi "Okul Zili kurulu değil."; return 0; fi
    bilgi "Kurulu sürüm: ${kurulu:-yok} · veriler: $VERI"
    evet_mi "  Okul Zili kaldırılsın mı?" E || { bilgi "Vazgeçildi."; return 0; }
    kilitle || olumcul "Bir kurulum ya da güncelleme sürüyor; bitince yeniden deneyin."
    local sil=()
    if [ -d "$VERI" ]; then
        case "$(sec "Ayarlar, ders saatleri ve sesler ne olsun?" \
                 "Kalsın (yeniden kurulursa kaldığı yerden devam eder) (önerilen)" \
                 "Önce yedek alınsın, sonra silinsin" \
                 "Silinsin (geri alınamaz)")" in
            2) yedekle "" && sil=(--verileri-de-sil) ;;
            3) evet_mi "  Bütün ayarlar ve sesler kalıcı olarak silinecek. Emin misiniz?" H && sil=(--verileri-de-sil) ;;
        esac
    fi
    local betik="$KUR_KOPYASI"
    if [ ! -f "$betik" ]; then
        uyari "Kurulum betiğinin kopyası yok; en yeni paketten alınıyor."
        surumleri_yukle
        paketi_indir "$(en_yeni | cut -f1)"; betik="$PAKET/kur.sh"
    fi
    oto_kapat >/dev/null
    local ek=(--kaldir --evet "${sil[@]+"${sil[@]}"}")
    [ "${EUID:-$(id -u)}" = 0 ] && ek+=(--yonetici-olarak)
    bash "$betik" "${ek[@]}"   # okulzili-yonet de kaldırılır
    temizle_paket
}

surumler() {
    surumleri_yukle
    local kurulu satir surum tarih boyut
    kurulu="$(kurulu_surum)"
    baslik "Yayınlanmış Linux sürümleri"
    while IFS=$'\t' read -r surum tarih boyut _; do
        [ -n "$surum" ] || continue
        satir="  $surum  $D$tarih  $((boyut / 1048576)) MB$N"
        [ "$surum" = "$kurulu" ] && satir="$satir  $Y← kurulu$N"
        printf '%s\n' "$satir"
    done < <(surumleri_al)
}

notlar() {
    surumleri_yukle
    local surum="${1:-}"
    [ -n "$surum" ] || surum="$(en_yeni | cut -f1)"
    [ -n "$(surum_satiri "$surum")" ] || olumcul "$surum sürümü bulunamadı."
    baslik "$surum sürüm notları"
    notlari_al "$surum" | sed -n '/^### Bu sürümde yeni/,/^### [0-9]/p' | sed '$d' | grep -v '^$' \
        || notlari_al "$surum"
}

yedekle() {   # yedekle [DOSYA]
    [ -d "$VERI" ] || { uyari "Yedeklenecek veri yok ($VERI)."; return 1; }
    local hedef="${1:-}"
    [ -n "$hedef" ] || hedef="$HOME/OkulZili-yedek-$(date +%Y%m%d-%H%M%S).tar.gz"
    tar -czf "$hedef" -C "$(dirname "$VERI")" --exclude="$(basename "$VERI")/anons_onbellek" \
        --exclude="$(basename "$VERI")/ses_testi" --exclude="$(basename "$VERI")/gomulu" \
        --exclude="$(basename "$VERI")/araclar" --exclude="$(basename "$VERI")/calisiyor.lock" \
        "$(basename "$VERI")" || { hata "Yedek alınamadı."; return 1; }
    iyi "Yedek: $hedef ($(du -h "$hedef" | cut -f1))"
}

durdur() {
    local pidler; pidler="$(calisan_pidler)"
    [ -n "$pidler" ] || { bilgi "Program zaten kapalı."; return 0; }
    # Bekçi bilerek kapatılan programı yeniden açmasın (programın «Programı kapat» düğmesiyle aynı işaret)
    mkdir -p "$VERI" && date '+%Y-%m-%d %H:%M' > "$VERI/kullanici_kapatti"
    kill -TERM $pidler 2>/dev/null || true
    local _
    for _ in $(seq 1 20); do [ -z "$(calisan_pidler)" ] && break; sleep 0.5; done
    pidler="$(calisan_pidler)"; [ -n "$pidler" ] && kill -KILL $pidler 2>/dev/null
    iyi "Program kapatıldı (ziller çalmaz)."
}

baslat() {
    [ -x "$PROGRAM" ] || olumcul "Program kurulu değil (okulzili-yonet kur)."
    if [ -n "$(calisan_pidler)" ]; then bilgi "Program zaten açık."; return 0; fi
    rm -f "$VERI/kullanici_kapatti"
    nohup "$PROGRAM" "${1:-}" >/dev/null 2>&1 3<&- 9>&- &
    disown 2>/dev/null || true
    iyi "Program açılıyor."
}

geri_yukle() {   # geri_yukle DOSYA
    local dosya="${1:-}"
    [ -f "$dosya" ] || olumcul "Yedek dosyası bulunamadı: ${dosya:-(verilmedi)}"
    tar -tzf "$dosya" 2>/dev/null | grep -q '/ayarlar.json$' || olumcul "Bu dosya bir Okul Zili yedeği değil."
    evet_mi "  Şimdiki ayarlar ve sesler bu yedekle değiştirilsin mi? (önce şimdikiler yedeklenir)" E || return 0
    local acikti=""; [ -n "$(calisan_pidler)" ] && acikti=1
    durdur
    [ -d "$VERI" ] && { yedekle "" || return 1; mv "$VERI" "$VERI.geri-yukleme-oncesi-$(date +%Y%m%d-%H%M%S)"; }
    mkdir -p "$VERI"
    tar -xzf "$dosya" -C "$VERI" --strip-components=1 || olumcul "Yedek açılamadı."
    iyi "Yedek geri yüklendi: $VERI"
    [ -n "$acikti" ] && baslat
}

sifirla() {
    [ -d "$VERI" ] || { bilgi "Sıfırlanacak veri yok."; return 0; }
    local secim; secim="$(sec "Ne sıfırlansın?" "Vazgeç" \
        "Yalnızca ayarlar (ders saatleri, tatiller…; sesler kalır)" "Her şey (ayarlar, sesler, önbellek)")"
    [ "$secim" = 1 ] && { bilgi "Vazgeçildi."; return 0; }
    local acikti=""; [ -n "$(calisan_pidler)" ] && acikti=1
    durdur
    if [ "$secim" = 2 ]; then
        mkdir -p "$VERI/yedekler"
        [ -f "$AYARLAR" ] && cp -p "$AYARLAR" "$VERI/yedekler/ayarlar-sifirlama-$(date +%Y%m%d-%H%M%S).json"
        rm -f "$AYARLAR" "$AYARLAR.bak"
        iyi "Ayarlar sıfırlandı (eskisi $VERI/yedekler içinde); açılışta kurulum sihirbazı başlar."
    else
        local yedek; yedek="$VERI.yedek-$(date +%Y%m%d-%H%M%S)"
        mv "$VERI" "$yedek" && iyi "Her şey sıfırlandı; eskisi saklandı: $yedek"
    fi
    [ -n "$acikti" ] && baslat
}

otomatik() {
    case "${1:-}" in
        ac)
            [ -x "$PROGRAM" ] || olumcul "Program kurulu değil."
            mkdir -p "$(dirname "$OTOMATIK")"
            printf '%s\n' "[Desktop Entry]" "Type=Application" "Name=Okul Zili" \
                "Comment=Okullar için otomatik zil programı" "Exec=\"$PROGRAM\" --oz-arka-plan" "Icon=okulzili" \
                "Terminal=false" "X-GNOME-Autostart-enabled=true" "X-GNOME-Autostart-Delay=5" > "$OTOMATIK"
            iyi "Bilgisayar açılınca başlar (pencere açılmadan, simge olarak)." ;;
        kapat) rm -f "$OTOMATIK"; iyi "Otomatik başlatma kapatıldı." ;;
        *) if [ -f "$OTOMATIK" ]; then iyi "Otomatik başlatma açık"; else bilgi "Otomatik başlatma kapalı"; fi
           bilgi "Değiştirmek için: okulzili-yonet otomatik ac | kapat" ;;
    esac
}

gunluk() {
    local log="$VERI/kayit.log"
    [ -f "$log" ] || { bilgi "Kayıt dosyası yok ($log)."; return 0; }
    tail -n "${1:-40}" "$log"
}

sistem() {
    if [ -f "$KUR_KOPYASI" ]; then EVET=1 kur_sh "$KUR_KOPYASI" --denetle; return; fi
    surumleri_yukle
    paketi_indir "$(en_yeni | cut -f1)"
    EVET=1 kur_sh "$PAKET/kur.sh" --denetle
    temizle_paket
}

temizle() {
    baslik "Temizlik"
    local n
    n="$(ls -1 "$VERI"/yedekler/ayarlar-*.json 2>/dev/null | wc -l)"
    if [ "$n" -gt 3 ] && evet_mi "  $n ayar yedeği var; en yeni 3'ü dışındakiler silinsin mi?" E; then
        ls -1t "$VERI"/yedekler/ayarlar-*.json | tail -n +4 | xargs -r rm -f && iyi "Eski ayar yedekleri silindi."
    fi
    for d in "$VERI".yedek-* "$VERI".geri-yukleme-oncesi-*; do
        [ -d "$d" ] || continue
        evet_mi "  Eski veri klasörü silinsin mi: $d ($(du -sh "$d" | cut -f1))?" H && rm -rf "$d" && iyi "Silindi: $d"
    done
    if [ -d "$ONBELLEK" ] && evet_mi "  İndirilmiş paketler silinsin mi? ($(du -sh "$ONBELLEK" | cut -f1))" E; then
        rm -rf "$ONBELLEK" && iyi "İndirilmiş paketler silindi."
    fi
    if [ -d "$VERI/anons_onbellek" ] && evet_mi "  Anons önbelleği silinsin mi? (gerektiğinde yeniden hazırlanır)" H; then
        rm -rf "$VERI/anons_onbellek" && iyi "Anons önbelleği silindi."
    fi
}

kendini_guncelle() {
    local gecici; gecici="$(mktemp "${TMPDIR:-/tmp}/okulzili-yonet.XXXXXX")"
    if indir "$HAM" "$gecici" 2>/dev/null && [ -n "$(damga "$gecici")" ] && bash -n "$gecici" 2>/dev/null; then
        mkdir -p "$BIN"
        install -m 755 "$gecici" "$YONET" && rm -f "$gecici" \
            && iyi "okulzili-yonet güncellendi: $YONET (araç sürümü $(damga "$YONET"))"
        return 0
    fi
    rm -f "$gecici"
    surumleri_yukle
    paketi_indir "$(en_yeni | cut -f1)"
    [ -f "$PAKET/okulzili-yonet.sh" ] || olumcul "Pakette okulzili-yonet.sh yok."
    mkdir -p "$BIN"
    install -m 755 "$PAKET/okulzili-yonet.sh" "$BIN/okulzili-yonet" && iyi "okulzili-yonet güncellendi: $BIN/okulzili-yonet"
    temizle_paket
}

# -- otomatik güncelleme ---------------------------------------------------------------------------------
oto_durumu() {   # → «systemd», «cron» ya da boş
    if [ -f "$SYSTEMD/$OTO_BIRIM.timer" ] && var systemctl \
            && systemctl --user is-enabled --quiet "$OTO_BIRIM.timer" 2>/dev/null; then echo systemd
    elif var crontab && crontab -l 2>/dev/null | grep -qF "$OTO_ISARET"; then echo cron; fi
}
OTO_GUNLUK_ADI="otomatik-guncelleme.log"
oto_son_kayit() {
    local f="$VERI/$OTO_GUNLUK_ADI" son
    son="$(grep -o '^\[[^]]*\]' "$f" 2>/dev/null | tail -n1 | tr -d '[]')"
    echo "${son:-henüz yok}"
}

systemd_tirnak() {   # systemd_tirnak DEĞER [exec]: birim dosyası için tırnaklı değer (system.py systemd_quote)
    local v="$1"
    v="${v//\\/\\\\}"; v="${v//\"/\\\"}"; v="${v//%/%%}"
    [ "${2:-}" = exec ] && v="${v//\$/\$\$}"   # «$» yalnızca ExecStart satırında değişkendir
    printf '"%s"' "$v"
}

cron_yaz() {   # cron_yaz [SATIR…]: crontab'daki bu aracın satırları verilenlerle değiştirilir; diğerlerine dokunulmaz
    local eski   # önce tamamı okunur (aynı anda okuyup yazmak tabloyu boşaltabilir)
    if ! eski="$(crontab -l 2>&1)"; then
        case "$eski" in
            *"no crontab"*) eski="" ;;
            *) uyari "crontab okunamadı; diğer satırlar silinmesin diye değiştirilmedi: $eski"; return 1 ;;
        esac
    fi
    eski="$(printf '%s\n' "$eski" | grep -vF "$OTO_ISARET")"
    { [ -n "$eski" ] && printf '%s\n' "$eski"; [ $# -gt 0 ] && printf '%s\n' "$@"; true; } | crontab -
}

oto_birimleri_sil() { rm -f "${SYSTEMD:?}/${OTO_BIRIM:?}.service" "${SYSTEMD:?}/${OTO_BIRIM:?}.timer"; }

oto_ac() {
    [ -x "$PROGRAM" ] || olumcul "Program kurulu değil (okulzili-yonet kurulum)."
    araci_kur >/dev/null
    [ "$(damga_sayi "$YONET")" -ge "$YONET_SURUMU" ] \
        || olumcul "okulzili-yonet'in yeni sürümü kurulamadı (internet?); otomatik güncelleme açılmadı."
    oto_kapat >/dev/null
    local ortam=() d
    for d in OKULZILI_DEPO OKULZILI_API OKULZILI_HAM; do
        [ -n "${!d:-}" ] && ortam+=("Environment=$(systemd_tirnak "$d=${!d}")")   # «$» ikilenmez
    done
    if var systemctl && systemctl --user show-environment >/dev/null 2>&1; then
        mkdir -p "$SYSTEMD"
        printf '%s\n' "[Unit]" "Description=Okul Zili otomatik güncelleme" "" \
            "[Service]" "Type=oneshot" \
            "# Güncellemeden sonra yeniden açılan program hizmetle birlikte kapanmasın" "KillMode=process" \
            "TimeoutStartSec=50min" "${ortam[@]+"${ortam[@]}"}" \
            "ExecStart=$(systemd_tirnak "$YONET" exec) guncelle --otomatik" > "$SYSTEMD/$OTO_BIRIM.service"
        printf '%s\n' "[Unit]" "Description=Okul Zili otomatik güncelleme: açılıştan 15 dakika sonra ve 6 saatte bir" "" \
            "[Timer]" "OnBootSec=15min" "OnUnitActiveSec=6h" "RandomizedDelaySec=10min" "" \
            "[Install]" "WantedBy=timers.target" > "$SYSTEMD/$OTO_BIRIM.timer"
        systemctl --user daemon-reload 2>/dev/null || true
        if systemctl --user enable "$OTO_BIRIM.timer" >/dev/null 2>&1 \
                && systemctl --user start "$OTO_BIRIM.timer" >/dev/null 2>&1; then
            iyi "Otomatik güncelleme açık: açılıştan 15 dakika sonra ve 6 saatte bir yeni sürüme bakılır."
        else
            oto_birimleri_sil
            olumcul "Zamanlayıcı kurulamadı (systemctl --user)."
        fi
    elif var crontab; then
        local komut on=""
        for d in OKULZILI_DEPO OKULZILI_API OKULZILI_HAM; do [ -n "${!d:-}" ] && on="$on $d='${!d}'"; done
        komut="${on# }${on:+ }'$YONET' guncelle --otomatik >/dev/null 2>&1"
        komut="${komut//%/\\%}"   # crontab'da «%» satır sonu demektir
        cron_yaz "@reboot sleep 900; $komut $OTO_ISARET" "$(( RANDOM % 60 )) */6 * * * $komut $OTO_ISARET" \
            || olumcul "crontab'a yazılamadı."
        iyi "Otomatik güncelleme açık (cron): açılıştan 15 dakika sonra ve 6 saatte bir yeni sürüme bakılır."
    else
        olumcul "Bu bilgisayarda zamanlayıcı yok (systemd kullanıcı oturumu ya da cron gerekli)."
    fi
    bilgi "Zil ya da tören çalarken güncelleme beklenir; ayarlar ve sesler korunur."
    bilgi "Kayıtlar: $VERI/$OTO_GUNLUK_ADI"
}

oto_kapat() {
    local vardi=""
    if [ -f "$SYSTEMD/$OTO_BIRIM.timer" ] || [ -f "$SYSTEMD/$OTO_BIRIM.service" ]; then
        vardi=1
        if var systemctl && ! systemctl --user disable --now "$OTO_BIRIM.timer" >/dev/null 2>&1; then
            uyari "Zamanlayıcı durdurulamadı (kullanıcı oturumu yok?); bilgisayar yeniden başlayınca kalkar."
        fi
        rm -f "${SYSTEMD:?}/timers.target.wants/${OTO_BIRIM:?}.timer"
        oto_birimleri_sil
        var systemctl && systemctl --user daemon-reload >/dev/null 2>&1
    fi
    if var crontab && crontab -l 2>/dev/null | grep -qF "$OTO_ISARET"; then
        vardi=1
        cron_yaz
    fi
    if [ -n "$vardi" ]; then iyi "Otomatik güncelleme kapatıldı."; else bilgi "Otomatik güncelleme zaten kapalı."; fi
}

oto_guncelleme() {
    case "${1:-}" in
        ac) oto_ac ;;
        kapat) oto_kapat ;;
        *) case "$(oto_durumu)" in
               systemd) iyi "Otomatik güncelleme açık (systemd zamanlayıcısı $OTO_BIRIM.timer)" ;;
               cron) iyi "Otomatik güncelleme açık (cron)" ;;
               *) bilgi "Otomatik güncelleme kapalı" ;;
           esac
           if [ -f "$VERI/$OTO_GUNLUK_ADI" ]; then
               bilgi "Son kayıtlar ($VERI/$OTO_GUNLUK_ADI):"; tail -n 6 "$VERI/$OTO_GUNLUK_ADI" | sed 's/^/      /'
           fi
           bilgi "Değiştirmek için: okulzili-yonet otomatik-guncelleme ac | kapat" ;;
    esac
}

sessiz_mi() {   # program şu an zil / tören / anons çalmıyorsa 0 (programın kayıt dosyasına bakılır)
    [ -f "$VERI/kayit.log" ] || return 0
    # Program kayıt dosyasını 512 KB'de döndürür (kayit.log.1): dönüşten hemen sonra eskisine de bakılır.
    { tail -n 300 "$VERI/kayit.log.1" 2>/dev/null; tail -n 600 "$VERI/kayit.log"; } | python3 -c '
import datetime as dt, re, sys
now = dt.datetime.now()
son_ses = toren_bas = toren_son = None
for line in sys.stdin.buffer.read().decode("utf-8", "replace").splitlines():
    try:
        t = dt.datetime.strptime(line[:19], "%d.%m.%Y %H:%M:%S")
    except ValueError:
        continue
    msg = line[19:]
    if "Tören başla" in msg:
        toren_bas = t
    if re.search(r"Tören (bitti|durduruldu|çalınamadı)", msg):
        toren_son = t
    if re.search(r"[Zz]il çalıyor|Tören başla|Tören bitti|[Aa]nons", msg):
        son_ses = t
# Tören (İstiklal Marşı, saygı duruşu) sürüyor mu?
if toren_bas and (toren_son is None or toren_son < toren_bas) and now - toren_bas < dt.timedelta(minutes=20):
    sys.exit(1)
# Son 3 dakikada ses çaldıysa beklenir: zil hâlâ çalıyor olabilir; program 45 sn içinde yeniden açılırsa
# aynı zili ikinci kez çalabilir.
if son_ses and dt.timedelta(0) <= now - son_ses < dt.timedelta(minutes=3):
    sys.exit(1)
'
}

oturum_ortami() {   # zamanlayıcıdan çalışınca: açık programın ekran/ses oturumu bilgileri alınır (yeniden açılsın)
    local pid kv
    pid="$(calisan_pidler | head -n1)"
    [ -n "$pid" ] && [ -r "/proc/$pid/environ" ] || return 0
    while IFS= read -r -d '' kv; do
        case "$kv" in
            DISPLAY=*|WAYLAND_DISPLAY=*|XAUTHORITY=*|XDG_RUNTIME_DIR=*|DBUS_SESSION_BUS_ADDRESS=*|\
            XDG_CURRENT_DESKTOP=*|XDG_SESSION_TYPE=*|DESKTOP_SESSION=*|PULSE_SERVER=*|LANG=*|LC_ALL=*|\
            PATH=*|XDG_DATA_DIRS=*)
                export "${kv?}" ;;
        esac
    done < "/proc/$pid/environ"
}

otomatik_guncelle() {   # guncelle --otomatik: zamanlayıcı çalıştırır; hiçbir şey sormaz, kayıt dosyasına yazar
    mkdir -p "$VERI" "$ONBELLEK"
    local gunluk="$VERI/$OTO_GUNLUK_ADI"
    if [ -f "$gunluk" ] && [ "$(wc -c < "$gunluk")" -gt 200000 ]; then
        tail -n 300 "$gunluk" > "$gunluk.tmp" && mv -f "$gunluk.tmp" "$gunluk"
    fi
    exec >> "$gunluk" 2>&1
    printf '\n[%s] Otomatik güncelleme denetimi\n' "$(date '+%d.%m.%Y %H:%M:%S')"
    kilitle || { bilgi "Başka bir kurulum ya da güncelleme sürüyor; atlandı."; return 0; }
    [ -x "$PROGRAM" ] || { bilgi "Program kurulu değil; atlandı."; return 0; }
    # pgrep yoksa program açık mı anlaşılamaz (zil çalarken kapatılabilir): güncellenmez
    var pgrep || { uyari "pgrep yok (procps paketi); otomatik güncelleme yapılamıyor."; return 0; }
    surumleri_yukle
    local kurulu son surum
    kurulu="$(kurulu_surum)"
    son="$(en_yeni)"; [ -n "$son" ] || { uyari "Yayınlanmış Linux sürümü bulunamadı."; return 0; }
    surum="${son%%$'\t'*}"
    if [ "$kurulu" != "1.5.0-öncesi" ] && ! surum_buyuk "$surum" "$kurulu"; then
        iyi "Güncel ($kurulu)"; return 0
    fi
    iyi "Yeni sürüm: $kurulu → $surum"
    paketi_indir "$surum"   # program indirme bitene kadar açık kalır
    if [ -n "$(calisan_pidler)" ]; then
        oturum_ortami
        local i
        for i in $(seq 1 90); do   # en çok 30 dakika: zil / tören bitince
            sessiz_mi && break
            [ "$i" = 1 ] && bilgi "Zil ya da tören çalıyor; bitmesi bekleniyor…"
            if [ "$i" = 90 ]; then
                uyari "30 dakikadır ses çalıyor; güncelleme bir sonraki denemeye bırakıldı."; temizle_paket; return 0
            fi
            sleep "${OKULZILI_BEKLEME:-20}"
        done
    fi
    araci_sakla
    kur_sh "$PAKET/kur.sh" --koru
    local sonuc=$?
    araci_geri_koy
    temizle_paket
    if [ "$sonuc" = 0 ] && [ "$(kurulu_surum)" = "$surum" ]; then iyi "Güncellendi: $kurulu → $surum"
    else hata "Güncelleme tamamlanamadı (kur.sh çıkış kodu $sonuc)."; return 1; fi
}

kurulum() {   # tek komutla kurulum: kur / güncelle, sonra otomatik güncelleme
    printf '%sOkul Zili – internetten kurulum%s\n' "$M" "$N"
    surumleri_yukle
    local kurulu son
    kurulu="$(kurulu_surum)"
    son="$(en_yeni | cut -f1)"; [ -n "$son" ] || olumcul "Yayınlanmış Linux sürümü bulunamadı."
    if [ -z "$kurulu" ]; then
        bilgi "Kurulacak sürüm: $son (yönetici izni gerekmez; program ~/.local/bin içine kurulur)"
        evet_mi "  Okul Zili kurulsun mu?" E || { bilgi "Vazgeçildi."; return 0; }
        kur "$son"
    elif [ "$kurulu" = "1.5.0-öncesi" ] || surum_buyuk "$son" "$kurulu"; then
        bilgi "Kurulu sürüm: $kurulu · en yeni: $son"
        if evet_mi "  $son sürümüne güncellensin mi? (ayarlar ve sesler korunur)" E; then kur "$son"; fi
    else
        iyi "En yeni sürüm zaten kurulu ($kurulu)."
    fi
    [ -x "$PROGRAM" ] || olumcul "Program kurulamadı."
    araci_kur >/dev/null
    baslik "Otomatik güncelleme"
    if [ -n "$(oto_durumu)" ]; then
        iyi "Otomatik güncelleme zaten açık."
    elif evet_mi "  Yeni sürümler kendiliğinden kurulsun mu? (önerilen; zil çalarken beklenir)" E; then
        oto_ac
    else
        bilgi "Sonra açmak için: okulzili-yonet otomatik-guncelleme ac"
    fi
    durum
    local yonet="okulzili-yonet"
    case ":$PATH:" in *":$BIN:"*) ;; *) yonet="$YONET";; esac
    printf '\n'
    bilgi "Yönetim (güncelleme, yedek, kaldırma): $yonet"
}

yardim() {
    local kaynak="${BASH_SOURCE[0]:-}"
    [ -n "$kaynak" ] && [ -f "$kaynak" ] || kaynak="$YONET"
    if [ -f "$kaynak" ]; then sed -n '2,/^$/p' "$kaynak" | sed 's/^# \{0,1\}//'
    else   # «curl … | bash -s -- --yardim»: betiğin dosyası (ve baştaki açıklamalar) yok
        printf '%s\n' "Kullanım: okulzili-yonet [KOMUT] [--evet]" \
            "  kurulum | durum | denetle | guncelle | kur [SÜRÜM] | kaldir | surumler | notlar [SÜRÜM]" \
            "  yedekle [DOSYA] | geri-yukle DOSYA | sifirla | baslat | durdur | yeniden-baslat" \
            "  otomatik ac|kapat | otomatik-guncelleme ac|kapat | gunluk | sistem | temizle | kendini-guncelle" \
            "Kurulumdan sonra ayrıntılı yardım: okulzili-yonet --yardim"
    fi
}

menu() {
    while true; do
        durum
        local secim
        secim="$(sec $'\nNe yapmak istiyorsunuz?' "Yeni sürüm var mı? (denetle)" "Güncelle" "Kur / yeniden kur / sürüm seç" \
            "Programı başlat" "Programı durdur" "Yedek al" "Yedekten geri yükle" "Ayarları ya da her şeyi sıfırla" \
            "Otomatik başlatmayı aç/kapat" "Kayıtları göster" "Sistem denetimi" "Temizlik" "Kaldır" \
            "Otomatik güncellemeyi aç/kapat" "Çık")"
        case "$secim" in
            1) denetle ;;
            2) guncelle ;;
            3) surumler; printf '  Kurulacak sürüm (boş = en yeni): '; read -r s <&3 || s=""; kur "$s" ;;
            4) baslat ;;
            5) evet_mi "  Program kapatılırsa ziller ÇALMAZ. Kapatılsın mı?" H && durdur ;;
            6) yedekle "" ;;
            7) printf '  Yedek dosyası: '; read -r f <&3 || f=""; geri_yukle "$f" ;;
            8) sifirla ;;
            9) if [ -f "$OTOMATIK" ]; then otomatik kapat; else otomatik ac; fi ;;
            10) gunluk 40 ;;
            11) sistem ;;
            12) temizle ;;
            13) kaldir; return ;;
            14) if [ -n "$(oto_durumu)" ]; then oto_kapat; else oto_ac; fi ;;
            *) return ;;
        esac
        [ "$EVET" = 1 ] && return
        printf '\n%s(devam etmek için Enter)%s' "$D" "$N"; read -r _ <&3 || return
    done
}

main() {
[ "$YARDIM" = 1 ] && { yardim; return 0; }
komut="${1:-}"; [ $# -gt 0 ] && shift
if [ "$OTO" = 1 ]; then
    [ "$komut" = guncelle ] || olumcul "--otomatik yalnızca «guncelle» ile kullanılır."
    otomatik_guncelle; return
fi
case "$komut" in
    "") if [ -z "$(kurulu_surum)" ]; then kurulum
        elif [ "$ETKILESIMLI" = 1 ]; then menu; else durum; fi ;;
    kurulum) kurulum ;;
    otomatik-guncelleme) oto_guncelleme "${1:-}" ;;
    durum) durum ;;
    denetle) denetle ;;
    guncelle) guncelle ;;
    kur) kur "${1:-}" ;;
    kaldir) kaldir ;;
    surumler) surumler ;;
    notlar) notlar "${1:-}" ;;
    yedekle) yedekle "${1:-}" ;;
    geri-yukle) geri_yukle "${1:-}" ;;
    sifirla) sifirla ;;
    baslat) baslat ;;
    durdur) durdur ;;
    yeniden-baslat) durdur; baslat ;;
    otomatik) otomatik "${1:-}" ;;
    gunluk) gunluk "${1:-40}" ;;
    sistem) sistem ;;
    temizle) temizle ;;
    kendini-guncelle) kendini_guncelle ;;
    *) echo "Bilinmeyen komut: $komut (yardım: okulzili-yonet --yardim)" >&2; exit 2 ;;
esac
}

# Aynı satırda «exit»: güncelleme bu dosyayı değiştirirse bash dosyanın devamını okumaya çalışmaz.
main "$@"; exit $?
