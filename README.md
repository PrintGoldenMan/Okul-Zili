# Okul Zili

Okul zillerini ders programına göre otomatik çalan, Türkçe arayüzlü, ücretsiz ve açık kaynaklı **Windows ve Linux**
programı (Lubuntu, Ubuntu, Mint…).
İlkokul, ortaokul, lise ve anaokulları için; tekli ve **ikili öğretim** (sabahçı / öğlenci) desteklenir.
MEB çalışma takvimi her yıl kendiliğinden güncellenir.

**İndir:** [Sürümler (Releases)](../../releases/latest) → Windows: `OkulZili-Kurulum-….exe` ·
Linux: `OkulZili-Linux-x86_64-….tar.gz` ·
**Sorun / öneri:** [GitHub Issues](../../issues/new)

![Ana ekran](docs/ana_ekran.png)

| Bugünün Zilleri | Zil Geçmişi |
|---|---|
| ![Bugünün zilleri](docs/bugunun_zilleri.png) | ![Zil geçmişi](docs/zil_gecmisi.png) |

| Yardım | Tam ekran gösterge |
|---|---|
| ![Yardım](docs/yardim.png) | ![Tam ekran](docs/tam_ekran.png) |

## Özellikler

- **Sade arayüz:** Solda yazılı ve simgeli büyük menü düğmeleri vardır; her sayfa tek bir iş yapar. «Sustur» her
  sayfada aynı yerde, sağ altta durur. Bütün sorular Türkçe ve büyük düğmelidir.
- **Bugün ziller nasıl çalsın?** Ana ekranda üç seçenek: **Normal**, **Kısa dersler**, **Bugün çalmasın**. Yarın
  kendiliğinden normale döner.
- **Zil Geçmişi:** Hangi zilin çaldığı, hangisinin neden çalmadığı (susturuldu, tören sürüyordu, bilgisayar
  kapalıydı…) son 60 gün için görülür. Kayıtlar yalnızca bu bilgisayarda durur, hiçbir yere gönderilmez.
- **Yardım:** En sık yapılan işler adım adım anlatılır; her konunun altında ilgili sayfayı açan bir düğme vardır (F1).
- **Tam ekran gösterge (F11):** Koridordaki televizyon ya da ikinci ekran için büyük saat, süren ders ve sıradaki zil.

- **Tören düğmeleri:** Ana ekrandaki **«İstiklal Marşı»** ve **«Saygı Duruşu + İstiklal Marşı»** düğmeleri.
  Sesler programla birlikte gelir (koda gömülü, Opus 160 kb/sn; internet gerekmez); istenirse Ayarlar → Zil Sesleri
  → Tören Sesleri'nden başka bir kayıt seçilebilir ya da internetten indirilebilir. Tören sürerken
  ziller çalmaz; tören sırasında zamanı gelen zil tören bitince 3 saniye sonra çalar (birden fazlaysa yalnızca en
  sonuncusu; 5 dakikadan eskiyse hiç). Başlatmadan önce sorulur; ses kapalıysa uyarılır; çift tıklama töreni
  durdurmaz; elle zil ve anons törenin üstüne binmez.

| Tören çalarken (kalan süre ve «Durdur») | Ayarlar → Zil Sesleri → Tören Sesleri |
|---|---|
| ![Tören](docs/toren.png) | ![Tören sesleri ayarı](docs/toren_ayarlari.png) |

- **Kurulum sihirbazı:** İlk açılışta okulun adı, türü (İlkokul / Ortaokul / Lise / Anaokulu), tekli ya da ikili
  öğretim ve ders saatleri sorulur; ders saatleri okul türüne göre önceden doldurulur.
- **İkili öğretim:** Sabahçı ve öğlenci gruplarının kendi ders saatleri olur; iki grubun zilleri aynı gün art arda
  çalar, ana ekranda hangi grubun hangi dersinin sürdüğü görünür.
- **Kısa dersler:** Ana ekrandaki düğmeyle yalnızca bugün için ders süresi kısaltılır (ör. 30 dk);
  yarın ders saatleri kendiliğinden normale döner.
- **Ders saatlerini paylaşma:** Ders saatleri küçük bir dosyaya kaydedilip başka bir okula verilebilir
  («Şablon dosyası yükle»).
- **Otomatik ziller:** Her ders için üç zil çalar:
  - **Öğrenci Zili:** Teneffüs bitmeden 2 dakika önce (süre ayarlanabilir). Öğrenciler sınıfa girer.
  - **Öğretmen Zili:** Ders başladığında. Öğretmenler sınıfa girer.
  - **Çıkış Zili:** Ders bittiğinde.
- **Ses Kütüphanesi:** Zil sesleri internetten eklenir. Soldaki menüden **«Sesler»** sayfasını açın,
  YouTube (veya yt-dlp'nin desteklediği başka bir site) bağlantısını yapıştırıp **«İndir»**e basın. Bilgisayardaki
  ya da USB bellekteki ses dosyaları da eklenebilir. Her zil türüne farklı bir ses verilebilir.
  - Sesler **Opus** biçiminde (96 kbit/s, dakikası yaklaşık 0,7 MB) kaydedilir; baştaki sessizlik kırpılır ve
    ses düzeyleri eşitlenir, böylece her şarkı aynı yükseklikte ve hemen başlar.
  - Uzun adlar kısaltılır: «İstiklal Marşı (TBMM Resmî Kayıt) | 4K Remastered…» →
    `istiklal-marsi-tbmm-resmi-kayit-4k-3fa9c2.opus`.
  - **Oynatma listesi** bağlantısında iki kez uyarı çıkar. «Vazgeç» büyük ve mavidir; onay düğmesi bilerek
    sade gridir ve ikinci uyarıda yer değiştirir, 5 saniye geri sayımdan sonra etkinleşir. En fazla 100 ses indirilir.
  - **Bölüm seçimi:** «Yalnızca bir bölümünü indir» işaretlenip başlangıç–bitiş yazılırsa (ör. `5:30` – `5:35`;
    `dk:sn`, `sa:dk:sn` ya da saniye) yalnızca o kısım kaydedilir. Site izin veriyorsa yalnızca o bölüm indirilir,
    böylece uzun videolarda da hızlıdır. Bölüm seçiminde baştaki sessizlik kırpılmaz; ses tam seçilen saniyeden başlar.
    Yalnızca tek ses bağlantılarında kullanılabilir, oynatma listelerinde kullanılamaz.
  - **Değişen zil sesi (isteğe bağlı):** Ayarlar → Zil Sesleri'nde her zil için «🔀 Ses düzenli olarak değişsin»
    açılır; sıklık (her gün / her hafta / her ay) ve kütüphaneden en az bir ses seçilir. Her yeni dönemde bu
    seslerden bir öncekinden farklı biri rastgele seçilir ve dönem boyunca aynı kalır (program yeniden açılsa da).
    Haftalar pazartesi, aylar ayın 1'inde değişir. «Şimdi değiştir» ile hemen yeni bir ses seçilebilir.
  - Hem şarkı hem liste içeren YouTube bağlantılarında (`watch?v=…&list=…`) yalnızca o şarkı indirilir.
  - **Hazır zil sesi:** Program, Für Elise'in açılış cümlesiyle gelir (ilk 15 saniyesi programa gömülü). Zil
    yaklaşık 10 saniye çalar ve müzik cümlesi bittiği yerde yumuşakça susar; kütüphaneden başka ses seçilebilir.
  - Seçilen ses silinmiş ya da bozuksa zil sessiz kalmaz: uyarı sesi çalar ve ana ekranda
    sarı uyarı görünür.
  - YouTube için gereken Deno çalıştırıcısı ilk YouTube indirmesinde bir kez otomatik indirilir (~40 MB).
    YouTube değiştiğinde «Sesler» sayfasındaki **«İndirme aracını güncelle»** düğmesiyle indirici güncellenir.

| Ses Kütüphanesi | Oynatma listesi ikinci uyarısı (geri sayımlı) |
|---|---|
| ![Kütüphane](docs/kutuphane.png) | ![Oynatma listesi uyarısı](docs/oynatma_listesi_uyari.png) |

![Değişen zil sesi](docs/degisen_ses.png)

- **Türkçe sesli anons (isteğe bağlı):** Zilden sonra örneğin *«Sayın öğretmenlerimiz, üçüncü ders
  başlamıştır.»* gibi bir anons okunur. Metinler düzenlenebilir.
- **Beş ayar düzeyi:** **Çok Kolay → Basit → Gelişmiş → Uzman → Profesyonel**. Program «Basit» ile başlar;
  Ayarlar sayfasının sağ üstündeki «Görünen ayarlar» düğmesiyle değiştirilir.
- **Zil çalma süresi:** Her zilin kaç saniye çalacağı ayarlanır (varsayılan **3,5 sn**, en az **1,5 sn**, en çok **30 sn**).
  Ses bu süreden kısaysa başa sarılarak tekrarlanır, uzunsa süre dolunca yumuşakça kısılarak durur.
  Anons, zil bittikten sonra okunur.
- **Sabah zilleri kapatılabilir:** 08:28 öğrenci zili ve 08:30 öğretmen zili ayrı ayrı açılıp kapatılabilir
  (her düzeyde, Ayarlar → Sabah Zilleri).
- **Toplanma zili (isteğe bağlı, varsayılan kapalı):** Açılırsa her okul günü ilk dersten 10 dakika önce (08:30'da
  başlayan okulda 08:20) «Toplanma Zili» çalar; öğrenciler toplandığı için o sabahki 08:28 öğrenci zili çalmaz,
  08:30 öğretmen zili ders başında çalar. Dakika ayarlanabilir; sesi ve anons metni ayrıdır (Ayarlar → Sabah Zilleri).
  **Uzman ve Profesyonel** düzeyde ayrıca: zilin adı (ör. «Bayrak Töreni Zili»), sabit saat (ör. 08:15), hangi
  günler çalacağı (ör. yalnızca pazartesi ve cuma), sabah öğrenci zilinin de çalması ve ikili öğretimde öğlenciler
  için de çalması seçilebilir.
- **Zilleri tek tek kapatma:** «Bugünün Zilleri» sayfasındaki «Bugün çalma» düğmesiyle herhangi bir zil yalnızca bugün için
  kapatılır. Profesyonel düzeyde ziller kalıcı olarak, her gün ya da belirli bir gün için kapatılabilir.
- Elle zil çalma (onay sorulur), anlık anons, «Sustur» düğmesi, «Bugün çalmasın» düğmesi.
- **Güvenlik:** Ziller kapatıldığında ekranın üstünde kırmızı «ZİLLER KAPALI» uyarısı ve tek tıkla
  açma düğmesi görünür. Zilleri kapatmak, elle zil çalmak ve programı kapatmak onay ister.
  Program iki kez açılamaz (ziller iki kez çalmaz). Ses aygıtı sonradan bağlanırsa ses kendiliğinden düzelir;
  bozuk ya da silinmiş bir ses dosyasında uyarı sesi çalar.
- **Sistem tepsisi:** Pencere kapatılınca program kapanmaz, saatin yanındaki zil simgesinde çalışmaya devam eder.
  Tamamen kapatmak için simgeye sağ tıklayıp «Programı kapat» seçilir (Ayarlar → Genel'den kapatılabilir).
  Linux'ta pencere görev çubuğuna küçülür; tamamen kapatmak için soldaki menüden «Programı kapat».
- **Kendiliğinden yeniden açılma:** Program beklenmedik şekilde kapanırsa 5 dakika içinde yeniden açılır
  (Windows: Görev Zamanlayıcı, Linux: systemd zamanlayıcısı). Bilerek kapatılan program açılmaz.
- **Uyku engeli:** İlk zilden 30 dk önce ile son zilden 5 dk sonra arasında bilgisayar uykuya geçmez.
- **Saati internetten al (isteğe bağlı, varsayılan kapalı):** Ziller bilgisayarın saati yerine internet saatine göre
  çalar (SNTP, olmazsa web sunucusunun saati; 30 dakikada bir). Bilgisayarın saati değiştirilmez; internet yoksa son
  alınan saatle devam edilir. Ana ekranın altında «🌐 İnternet saati» yazar.
- **Denetimler:** Bilgisayarın sesi kapalı / çok kısıksa ya da hoparlör yoksa kırmızı uyarı; bilgisayar saati internet
  saatinden 1 dakikadan fazla farklıysa sarı uyarı (internet varsa).
- **Kendini güncelleme:** Yeni sürüm çıkınca soldaki menüde «Güncelleme var» düğmesi görünür; «Güncelle» yeni sürümü indirir,
  sessizce kurar ve programı yeniden açar (Windows ve Linux).
- **Ses Testi:** «Zil Çal» sayfasındaki «Ses testini aç» düğmesiyle açılan pencerede hoparlörler yumuşak deneme sesleriyle
  denenir: kısa, uzun, yüksek, kısık, yalnız sol, yalnız sağ, soldan sağa, kalın (bas) ve ince (tiz). Sesler
  programın içinde üretilir (çan ve marimba tınısı, bip sesi değil); okulun zil sesleri ve sesli anons da denenebilir.
- **Tam yedek:** Ayarlar ve bütün sesler tek bir .zip dosyasına; yeni bilgisayarda tek tıkla geri yüklenir.
- **MEB çalışma takvimi:** Ara tatiller, yarıyıl, bayramlar, 28 Ekim öğleden sonra ve yaz tatili tek tıkla eklenir.
  Takvim bu depodaki [`takvim/meb_takvim.json`](takvim/meb_takvim.json) dosyasından haftada bir indirilir; yeni eğitim
  yılının takvimi açıklanınca okulların tatilleri kendiliğinden güncellenir (okulun elle girdiği tatillere dokunulmaz).
  Yarım günlük tatiller desteklenir (belirtilen saatten sonraki ziller çalmaz).
- **Çalınacak bölüm:** Kütüphanede her ses için zilde çalınacak bölüm seçilir (ör. nakarat 1:05–1:20).
  Ek ziller «sonuna kadar çal» seçeneğiyle İstiklal Marşı gibi uzun sesleri tam çalabilir.
- Açık ve koyu tema. Küçük ekranlarda ve Windows ölçeklendirmesinde (%125, %150) pencereler ekrana sığar;
  «Sustur» düğmesi sığmayacaksa ana ekran sıkışık düzene geçer.

## Ayar düzeyleri

![Düzey seçimi](docs/duzey_secimi.png)

| Düzey | Görünen ayarlar |
|---|---|
| **Çok Kolay** | Tek sayfa: ses düzeyi, zil çalma süresi (üç zil için tek ayar), sabah zillerini (08:28 / 08:30) açma-kapatma, otomatik başlatma |
| **Basit** | Okul adı, tema, ilk ders saati, ders, teneffüs ve öğle arası süreleri, ikili öğretim, öğrenci zilinin kaç dakika önce çalacağı, kütüphaneden zil sesleri, her zilin çalma süresi, ses düzeyi, tam yedek |
| **Gelişmiş** | Basit düzeydekilere ek olarak: ders saatlerini tek tek girme, kendi ses dosyalarınız (MP3/WAV/OGG), okul günleri, tatiller (resmî tatilleri tek tıkla ekleme), Türkçe sesli anonslar ve metinleri |
| **Uzman** | Gelişmiş düzeydekilere ek olarak: güne özel ders saatleri (ör. Cuma erken çıkış), ek ziller (bayrak töreni vb.), ek zillerin çalma süresi, zile özel ses düzeyi, anons motoru, hızı ve ses düzeyi, ayarları yedekleme/geri yükleme, kayıtlar |
| **Profesyonel** | Uzman düzeydekilere ek olarak: **Zil Listesi** (günün her zilini tek tek, her gün için ya da belirli bir gün için kapatma), **Zil Programları** (ör. «Kısaltılmış Ders», «Sınav Haftası» programlarını kaydetme, her gün kullanma veya belirli tarihlere atama), teknik ayarlar |

Düzey yalnızca **neyin görüneceğini** belirler. Üst düzeyde yapılan ayarlar düzey düşürülse de geçerli kalır.
Kapatılan ziller ana ekranda gri ve «Kapalı» olarak görünmeye devam eder.

| Çok Kolay | Profesyonel – Zil Listesi |
|---|---|
| ![Çok Kolay](docs/ayarlar_cok_kolay.png) | ![Zil Listesi](docs/ayarlar_zil_listesi.png) |

| Zil Sesleri (kütüphaneden seçim) ve çalma süresi | Profesyonel – Zil Programları |
|---|---|
| ![Zil Sesleri](docs/ayarlar_zil_sesleri.png) | ![Programlar](docs/ayarlar_programlar.png) |

## Örnek zil çizelgesi

Kurulum sihirbazındaki **Lise** şablonu (tekli öğretim, 8 ders, 40 dk ders, 10 dk teneffüs, 5. dersten sonra
40 dk öğle arası), Pazartesi–Cuma:

| Ders | Öğrenci Zili | Öğretmen Zili (başlangıç) | Çıkış Zili (bitiş) | Sonrasında |
|---|---|---|---|---|
| 1 | 08:28 (kapatılabilir) | 08:30 (kapatılabilir) | 09:10 | 10 dk teneffüs |
| 2 | 09:18 | 09:20 | 10:00 | 10 dk teneffüs |
| 3 | 10:08 | 10:10 | 10:50 | 10 dk teneffüs |
| 4 | 10:58 | 11:00 | 11:40 | 10 dk teneffüs |
| 5 | 11:48 | 11:50 | 12:30 | 40 dk öğle arası |
| 6 | 13:08 | 13:10 | 13:50 | 10 dk teneffüs |
| 7 | 13:58 | 14:00 | 14:40 | 10 dk teneffüs |
| 8 | 14:48 | 14:50 | 15:30 | Okul dağılır |

## Kurulum (Windows)

### En kolay yol: hazır kurulum programı

[**Sürümler (Releases)**](../../releases/latest) sayfasından **`OkulZili-Kurulum-….exe`** dosyasını indirip
çift tıklayın. Windows «bilinmeyen yayımcı» uyarısı verirse **«Ek bilgi» → «Yine de çalıştır»** seçin.
Kurulum sırasında «Bilgisayar açılınca otomatik başlasın» seçeneğini işaretli bırakın.
Kurulum gerektirmeyen **`OkulZili-Tasinabilir-….exe`** de aynı sayfadadır.

## Kurulum (Linux: Lubuntu, Ubuntu, Mint, Debian…)

### Tek komutla (paketi indirip açmadan)

Bir uçbirim (terminal) açıp şunu yapıştırın (yönetici izni gerekmez):

```sh
curl -fsSL https://raw.githubusercontent.com/PrintGoldenMan/okul-zili/HEAD/installer/linux/okulzili-yonet.sh | bash
```

`curl` yoksa: `wget -qO- https://raw.githubusercontent.com/PrintGoldenMan/okul-zili/HEAD/installer/linux/okulzili-yonet.sh | bash`

Betik en yeni Linux sürümünü bulur, indirir, SHA256 ile doğrular ve kurar (kuruluysa günceller; ayarlar ve sesler
korunur). Ardından **«Yeni sürümler kendiliğinden kurulsun mu?»** diye sorar: evet derseniz bilgisayar açıldıktan
15 dakika sonra ve 6 saatte bir yeni sürüme bakılır, varsa kendiliğinden kurulur. Zil ya da tören (İstiklal Marşı)
çalarken beklenir; program yeni sürümle birkaç saniye içinde yeniden açılır. Kayıtlar:
`~/.local/share/OkulZili/otomatik-guncelleme.log`. Sonradan açıp kapatmak için:
`okulzili-yonet otomatik-guncelleme ac | kapat`. Aynı betik her sürümün sayfasında `okulzili-yonet.sh` olarak da
vardır: indirip `bash okulzili-yonet.sh` yazmak da olur.

### Paketle

[**Sürümler (Releases)**](../../releases) sayfasından en yeni **`OkulZili-Linux-x86_64-….tar.gz`** dosyasını
indirip açın. Açılan klasörde bir uçbirim (terminal) açıp şunu yazın (yönetici izni gerekmez):

```sh
bash kur.sh                    # kurar ya da eski sürümü günceller (ayarlar ve sesler korunur, önce yedeklenir)
bash kur.sh --denetle          # yalnızca sistemi denetler
bash kur.sh --sifirla-ayarlar  # kurarken ayarları sıfırlar (sesler kalır); --sifirla-hepsi her şeyi
bash kur.sh --kaldir           # kaldırır (ayarlar ve sesler silinmez; --verileri-de-sil ile silinir)
bash kur.sh --evet             # hiçbir şey sormaz
```

`kur.sh` sistemi baştan sona denetler (işlemci, glibc, masaüstü, tepsi simgesi desteği, PipeWire/PulseAudio ve sesin
kapalı olup olmadığı, uyku engeli, systemd, yazı tipleri, boş yer, internet), kurulu sürümü bulup günceller, açık
olan programı kapatıp yeni sürümle yeniden açar, eski kopyaları gösteren kayıtları düzeltir, paket bütünlüğünü SHA256
ile doğrular ve isterseniz ayarları ya da her şeyi (yedekleyerek) sıfırlar.

### Uçbirimden yönetim: `okulzili-yonet`

Kurulumla birlikte `okulzili-yonet` komutu da gelir (1.6.1 ve sonrası). Paketi bir daha elle indirmeniz gerekmez:
kurulu sürümü GitHub'daki en yeni sürümle karşılaştırır, paketi indirip SHA256 ile doğrular ve kurar. Yalnızca
`okulzili-yonet` yazılırsa ne yapmak istediğinizi bir menüden sorar.

```sh
okulzili-yonet                 # menü (program kurulu değilse kurulum)
okulzili-yonet kurulum         # kur ya da güncelle, sonra otomatik güncellemeyi aç (sorarak)
okulzili-yonet otomatik-guncelleme ac|kapat   # yeni sürümler kendiliğinden kurulsun mu?
okulzili-yonet durum           # kurulu sürüm, en yeni sürüm, program açık mı, veri klasörü
okulzili-yonet guncelle        # en yeni sürüme güncelle (ayarlar korunur, önce yedeklenir; açık program yeniden açılır)
okulzili-yonet kur 1.6.0       # belirli bir sürümü kur / eski sürüme dön (ayarlar korunsun mu diye sorar)
okulzili-yonet kaldir          # kaldır: ayarlar ve sesler kalsın mı, yedeklenip mi silinsin, silinsin mi diye sorar
okulzili-yonet yedekle         # ayarlar + sesler → ~/OkulZili-yedek-….tar.gz
okulzili-yonet geri-yukle DOSYA
okulzili-yonet sifirla         # ayarları ya da her şeyi sıfırla (eskisi kenara alınır, silinmez)
okulzili-yonet baslat | durdur | yeniden-baslat | otomatik ac|kapat
okulzili-yonet surumler | notlar [SÜRÜM] | gunluk | sistem | temizle | kendini-guncelle
okulzili-yonet guncelle --evet # hiçbir şey sormadan (ör. zamanlanmış görevde)
```

Kurmadan denemek için klasördeki `./okulzili` dosyasını çalıştırmanız yeterlidir. Paket Ubuntu 24.04'te
derlenir; **Lubuntu/Ubuntu 24.04, 26.04** ve aynı ya da daha yeni sistemlerde Python kurmadan çalışır.

Linux'ta farklı olanlar:

| Özellik | Linux'ta nasıl? |
|---|---|
| Otomatik başlatma | `~/.config/autostart/okulzili.desktop` (LXQt, GNOME, KDE, XFCE) |
| Kapanırsa yeniden açma (bekçi) | systemd kullanıcı zamanlayıcısı `okulzili-bekci.timer` (5 dakikada bir) |
| Okul saatlerinde uyku engeli | `systemd-inhibit` (program kapanınca, çökse bile engel kalkar) |
| Ses kapalı/kısık uyarısı | PipeWire (`wpctl`) ya da PulseAudio (`pactl`) |
| Tepsi simgesi | StatusNotifierItem / AppIndicator (LXQt, KDE, XFCE, Cinnamon; GNOME'da eklentiyle). Pencere kapatılınca simgede durur; panel simge göstermiyorsa görev çubuğuna küçülür. Tamamen kapatmak için **«Programı kapat»** |
| Bilgisayar açılınca | Pencere açılmadan, simge olarak başlar (Ayarlar → Genel) |
| İnternetsiz sesli anons | `espeak-ng` (Türkçe sesi var): `sudo apt install espeak-ng` |
| «Ses ayarlarını aç» düğmesi | `pavucontrol-qt` / `pavucontrol` |
| Güncelleme | «Güncelleme var» düğmesi yeni paketi indirip programı yeniler ve yeniden açar; uçbirimde `okulzili-yonet guncelle`; kendiliğinden: `okulzili-yonet otomatik-guncelleme ac` (systemd zamanlayıcısı `okulzili-guncelleme.timer`, yoksa cron) |
| Veriler | `~/.local/share/OkulZili` |

Kaynak koddan çalıştırmak için: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt &&
.venv/bin/python main.py` (Ubuntu'da önce `sudo apt install python3-venv python3-tk`).

### Yeni sürüm yayınlama (geliştiriciler için)

`okul_zili/__init__.py` içindeki `__version__` değerini artırıp aynı numarayla bir etiket gönderin
(ör. `git tag v1.0.1 && git push origin v1.0.1`). GitHub Actions kurulum programını Windows'ta, Linux paketini
Ubuntu'da derler,
testleri ve açılış denetimini çalıştırır ve sürümü otomatik olarak yayınlar (`.github/workflows/release.yml`).
Actions sekmesinden «Run workflow» ile elle de yayınlanabilir; **platform: linux** seçilirse yalnızca Linux paketi
yayınlanır (sürüm notları `installer/SURUM_NOTLARI_LINUX.md`). Böyle bir sürüm «en son sürüm» yapılmaz; Windows'taki
programlar onu görmez, Linux'taki programlar ve `okulzili-yonet` sürüm listesine baktığı için görür.

### Kendiniz derlemek isterseniz: tek dosya (.exe)

1. [python.org](https://www.python.org/downloads/) adresinden Python 3.10 veya üstünü kurun
   (kurulumda **«Add Python to PATH»** kutusunu işaretleyin).
2. Bu klasördeki **`build_windows.bat`** dosyasına çift tıklayın.
3. İşlem bitince **`dist\OkulZili.exe`** dosyası oluşur. Bu dosyayı zil bilgisayarına kopyalamanız yeterlidir.

### Seçenek 2: Doğrudan çalıştırma

Python kuruluysa **`baslat.bat`** dosyasına çift tıklayın. İlk açılışta gerekli paketler otomatik yüklenir.

### Öneriler

- Ayarlar → Genel bölümünde **«Bilgisayar açılınca program otomatik başlasın»** seçeneğini işaretleyin.
- Program okul saatlerinde bilgisayarın uykuya geçmesini kendisi engeller; yine de bilgisayarın kapanmadığından
  emin olun. Program yalnızca açıkken zil çalabilir.
- Sesli anonslar ilk kez internet bağlantısıyla hazırlanır ve bilgisayara kaydedilir. Sonra internet
  olmadan da çalar. İnternet hiç yoksa Uzman düzeyde «Bilgisayardaki sesler» motoru seçilebilir. Türkçe
  telaffuz için Windows'a Türkçe konuşma paketi, Linux'a `espeak-ng` yüklü olmalıdır.

## Veriler

Ayarlar, ses kütüphanesi (`kutuphane`), anons önbelleği ve kayıtlar `%APPDATA%\OkulZili` (Linux'ta
`~/.local/share/OkulZili`) klasöründe tutulur.
Programın yanına `tasinabilir.txt` adlı boş bir dosya koyarsanız veriler programın yanındaki
`veriler` klasörüne yazılır (USB bellekte taşımak için).

## Geliştirici notları

```
python main.py                          # programı başlatır
python -m unittest discover -s tests    # testleri çalıştırır
```

| Dosya | Görevi |
|---|---|
| `okul_zili/config.py` | Varsayılan ayarlar, kaydetme ve yükleme |
| `okul_zili/schedule.py` | Ders saatlerinden günlük zil listesini hesaplar |
| `okul_zili/scheduler.py` | Saati izler, zamanı gelen zili çalar |
| `okul_zili/audio.py` | Zil ve anonsları sırayla çalar (pygame) |
| `okul_zili/sounds.py` | Zil sesi kimliklerini kütüphanedeki dosyalara çevirir |
| `okul_zili/system.py` | Uyku engeli, ses düzeyi, internet saati, yeniden başlatma görevi (Windows ve Linux) |
| `okul_zili/test_sounds.py` | Ses Testi penceresinin deneme sesleri (programın içinde üretilir) |
| `okul_zili/clock.py` | Programın saati: bilgisayar saati ya da (isteğe bağlı) internet saati |
| `okul_zili/autostart.py` | Açılışta otomatik başlatma (Windows kayıt defteri / Linux autostart) |
| `okul_zili/ceremony.py` | Tören düğmeleri (İstiklal Marşı, Saygı Duruşu + İstiklal Marşı) |
| `okul_zili/gomulu_sesler.py` | Programla gelen sesler: tören sesleri ve zil sesi (Opus, bayt olarak gömülü; `tools/` ile üretilir) |
| `okul_zili/tray.py` | Sistem tepsisi simgesi |
| `okul_zili/updater.py` | Programın kendini güncellemesi (GitHub sürümleri) |
| `okul_zili/backup.py` | Tam yedek (ayarlar + sesler) |
| `okul_zili/meb_takvim.py` | MEB çalışma takvimi (yerleşik + internetten güncellenen `takvim/meb_takvim.json`) |
| `okul_zili/templates.py` | Kurulum sihirbazındaki okul türü şablonları |
| `okul_zili/rotation.py` | Değişen zil sesi (gün/hafta/ay için rastgele seçim) |
| `okul_zili/library.py` | Ses kütüphanesi (kayıt listesi, kısa dosya adları) |
| `okul_zili/downloader.py` | yt-dlp ile indirme, ffmpeg ile Opus'a dönüştürme, yt-dlp/Deno güncelleme |
| `okul_zili/tts.py` | Türkçe sesli anons (edge-tts / pyttsx3 / Linux'ta espeak-ng) |
| `okul_zili/ui/` | Arayüz (customtkinter) |
| `installer/` | Windows kurulumu (Inno Setup), Linux kurulum betiği (`linux/kur.sh`), yönetim aracı (`linux/okulzili-yonet.sh`), sürüm notları |
| `tools/gomulu_sesler_olustur.py` | Tören seslerini programa gömer |

### Tören seslerini değiştirme

Yeni kayıtları `toren_kaynak/istiklal.<uzantı>` ve `toren_kaynak/saygi.<uzantı>` olarak koyup
`python tools/gomulu_sesler_olustur.py` çalıştırın: sesler Opus 160 kb/sn'ye çevrilir (yalnızca baştaki/sondaki
sessizlik kırpılır, ses düzeyi değişmez) ve `okul_zili/gomulu_sesler.py` yeniden üretilir.

### MEB takvimini güncelleme (her yıl)

Yeni eğitim yılının takvimi açıklanınca [`takvim/meb_takvim.json`](takvim/meb_takvim.json) dosyasına o yılı
ekleyin (aynı biçimde: `"2027-2028": {"holidays": [...]}`); programlar bir hafta içinde indirir.
Yarım günlük tatillerde `"from": "13:00"` gibi zillerin susacağı saat yazılır.

## Geliştirici

<img src="assets/gelistirici.png" width="72" alt="PrintGoldenMan"> **GoldenMan0_0** · [@PrintGoldenMan](https://github.com/PrintGoldenMan)

Programda: ana ekranın sağ alt köşesindeki **ⓘ Hakkında**, Ayarlar → Genel → Yardım ya da tepsi menüsü.

## Lisans

[MIT](LICENSE) – ücretsiz kullanılabilir, değiştirilebilir ve dağıtılabilir.
