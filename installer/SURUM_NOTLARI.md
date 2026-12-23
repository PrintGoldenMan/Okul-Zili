## Okul Zili – okullar için otomatik zil programı

### İndirme
| Dosya | Ne için? |
|---|---|
| **OkulZili-Kurulum-….exe** | **Önerilen.** Programı bilgisayara kurar, Başlat menüsüne ve isteğe bağlı masaüstüne kısayol ekler, bilgisayar açılınca otomatik başlatabilir. Denetim Masası'ndan kaldırılabilir. |
| OkulZili-Tasinabilir-….exe | Kurulum gerektirmez; çift tıklayınca çalışır (USB bellekten kullanım için). |
| OkulZili-Linux-x86_64-….tar.gz | **Linux** (Lubuntu, Ubuntu, Mint…): paketi açıp `bash kur.sh`. |

### Kurulum
1. **OkulZili-Kurulum-….exe** dosyasını indirip çift tıklayın.
2. Windows «Bilinmeyen yayımcı / Windows bilgisayarınızı korudu» uyarısı gösterirse **«Ek bilgi» → «Yine de çalıştır»** seçin.
   (Program dijital olarak imzalanmadığı için bu uyarı normaldir.)
3. Kurulumda **«Bilgisayar açılınca Okul Zili otomatik başlasın»** seçeneğini işaretli bırakın.
4. Program ilk açılışta okulun adını, türünü ve ders saatlerini sorar.

### Zil sesleri
Program hazır bir zil sesiyle gelir (Für Elise'in açılış cümlesi; zil yaklaşık 10 saniye çalar ve cümle bitince
susar). Başka bir ses kullanmak isterseniz:
1. Soldaki menüden **«Sesler»** sayfasını açın.
2. YouTube'daki şarkının / zil sesinin bağlantısını yapıştırıp **«İndir»**e basın
   (ya da **«Bilgisayardan ekle…»** ile USB bellekteki bir dosyayı seçin).
3. İndirme bitince çıkan **Öğrenci Zili / Öğretmen Zili / Çıkış Zili** düğmelerinden birine basın.

Şarkının yalnızca bir kısmını istiyorsanız «Yalnızca bir bölümünü indir» kutusunu işaretleyip başlangıç ve
bitişi yazın (ör. 5:30 – 5:35).

Her hafta (ya da her gün / her ay) farklı bir şarkı çalması için Ayarlar → Zil Sesleri'nde
**«🔀 Ses düzenli olarak değişsin»** seçeneğini açıp kütüphaneden birden fazla ses işaretleyin.

Ses seçilmemiş zil sessiz kalmaz, uyarı sesi çalar; ana ekranda sarı uyarı görünür.
Oynatma listesi bağlantısı yapıştırılırsa program iki kez uyarır.

### Linux (Lubuntu, Ubuntu, Mint…)
**OkulZili-Linux-x86_64-….tar.gz** dosyasını indirip açın; klasörde uçbirimde `bash kur.sh` yazın (yönetici izni
gerekmez; eski sürüm varsa ayarlar korunarak güncellenir). Program uygulama menüsüne eklenir: Eğitim → Okul Zili. Ayrıntılar paketteki BENIOKU.txt dosyasında.

### Bu sürümde yeni (1.7.0 – Windows ve Linux)
- **Yepyeni, sade arayüz:** solda büyük, yazılı menü; her sayfa tek bir iş yapar. Yazılar ve düğmeler büyüdü,
  renkler daha okunaklı. «Sustur» her sayfada aynı yerde. Sorular Türkçe ve ne yapacağını söyleyen düğmelerle sorulur.
- **Bugün ziller nasıl çalsın?** Ana ekranda tek dokunuş: Normal / Kısa dersler / Bugün çalmasın.
- **Zil Geçmişi:** hangi zil çaldı, hangisi neden çalmadı (son 60 gün, yalnızca bu bilgisayarda).
- **Yardım sayfası** (F1): en sık yapılan işler adım adım.
- **Tam ekran gösterge** (F11): koridordaki ekran için büyük saat, süren ders ve sıradaki zil.
- Program yeni sürümleri ve MEB takvimini yeni adresinden (PrintGoldenMan/okul-zili) alır.

Düzeltilen hatalar:
- Zil çaldıktan hemen sonra yeniden açılan program (güncelleme) aynı zili ikinci kez çalmaz.
- Ayarlarda dinlenen bir ses, o anda zamanı gelen gerçek zili geciktirmez.
- Yarım gün tatillerde ana ekran öğleden sonra ders varmış gibi gösteriyordu; düzeltildi.
- Ayarlardan ek zil silinince diğer ek zil yeniden çalabiliyordu; düzeltildi.
- Alt düzeyde kaydedince öğlencilerin elle girilmiş saatleri kaybolmaz; «tek tek gireyim» seçilince tablo okulun
  o anki saatleriyle dolar; «Varsayılan ayarlara dön» okulun adını silmez.
- Linux'ta fare tekerleği listeleri kaydırmıyordu; düzeltildi.
- Linux'ta güncelleme beklerken (zil çalıyorken) program dosyası erken değiştirildiği için bazı düğmeler
  çalışmayabiliyordu; dosya artık yeniden açılmadan hemen önce değiştirilir.
- Bozulan ses listesi dosyası, klasördeki seslerden yeniden oluşturulur.
- İndirilen güncelleme, yayınlanan SHA256 özetiyle doğrulanır; doğrulanamayan Linux paketi kurulmaz.

### 1.6.4 (yalnızca Linux)
- Otomatik güncelleme daha güvenli: elle güncelleme ile aynı anda çalışmaz; internet yokken hata vermez; doğrulanamayan
  paketi kurmaz; eski bir paket daha yeni `okulzili-yonet`'in yerine geçmez; crontab okunamazsa dokunmaz.
- Kaldırınca bütün zamanlayıcılar kapanır.

### 1.6.3 (yalnızca Linux)
- **Tek komutla kurulum:** paketi indirip açmadan, uçbirimde
  `curl -fsSL https://raw.githubusercontent.com/PrintGoldenMan/okul-zili/HEAD/installer/linux/okulzili-yonet.sh | bash`
- **Otomatik güncelleme:** `okulzili-yonet otomatik-guncelleme ac` (kurulumda da sorulur). Açılıştan 15 dakika
  sonra ve 6 saatte bir yeni sürüme bakılır; zil ya da tören çalarken beklenir, ayarlar ve sesler korunur.

### 1.6.2 (yalnızca Linux)
- **İstiklal Marşı** düğmesinin programla gelen kaydı yenilendi (yaklaşık 65 saniye). Ayarlar'dan başka bir kayıt
  seçmediyseniz yeni kayıt kendiliğinden kullanılır; ek zillerde seçili «İstiklal Marşı» da yenisini çalar.
  «Saygı Duruşu + İstiklal Marşı» değişmedi.

### 1.6.1 (yalnızca Linux)
- **`okulzili-yonet`**: Linux'ta uçbirimden yönetim aracı. Kurulu sürümü GitHub'daki en yeni sürümle karşılaştırır;
  kurar, günceller, belirli bir sürüme döner, kaldırır (ayarlar ve sesler kalsın mı / yedeklenip silinsin mi diye
  sorar), yedek alır ve geri yükler, sıfırlar, programı başlatır/durdurur, kayıtları ve sistemi denetler.
  Yalnızca `okulzili-yonet` yazılırsa menü açılır.
- Program yeni sürümü ararken artık bu bilgisayar için dosyası olan en yeni sürüme bakar (yalnızca bir işletim
  sistemi için yayınlanan sürümler diğerine önerilmez).
- Windows'ta değişiklik yok; Windows için en son sürüm 1.6.0'dır.

### 1.6.0
- **Ses Testi** (ana ekranın sağ altında «🔊 Ses testi», ya da Ayarlar'da ses düzeyinin yanında): hoparlörleri
  yumuşak çan ve marimba tınılarıyla dener: kısa, uzun, yüksek, kısık, yalnız sol, yalnız sağ, soldan sağa, kalın
  (bas) ve ince (tiz) sesler. Okulun zil sesleri ve sesli anons da buradan denenir. Bilgisayarın ses düzeyi ve sessiz
  durumu pencerede görünür. Deneme sesi gerçek zilin önüne geçmez; tören sürerken çalmaz.

### 1.5.0
- **Hazır zil sesi:** Program artık kendi zil sesiyle gelir: Beethoven'ın Für Elise'inin açılış cümlesi (programa
  yalnızca ilk 15 saniyesi gömülüdür). Zil yaklaşık 10 saniye çalar ve müzik cümlesi bittiği yerde yumuşakça susar.
  Sesi hiç seçilmemiş zillere kendiliğinden verilir; kendi seçtiğiniz seslere dokunulmaz.
- **Toplanma zili** (Ayarlar → Ders Saatleri → Sabah Zilleri, varsayılan kapalı): açılırsa her okul günü ilk
  dersten 10 dakika önce (ör. 08:20) «Toplanma Zili» çalar; o sabahki 08:28 öğrenci zili çalmaz, 08:30 öğretmen zili
  ders başında çalar. Dakika, ses ve anons metni ayarlanabilir. Uzman/Profesyonel düzeyde ad (ör. «Bayrak Töreni
  Zili»), sabit saat, günler, öğrenci zilinin de çalması ve öğlenciler için de çalması ayarlanır.
- **Tepside başlama:** Bilgisayar açılınca (ya da program kendiliğinden yeniden açılınca) pencere açılmadan, saatin
  yanındaki simge olarak başlar (Ayarlar → Genel'den kapatılabilir).
- **Linux'ta tepsi simgesi:** Lubuntu/LXQt, KDE, XFCE ve diğerlerinde saatin yanında simge görünür (sustur, göster,
  programı kapat). Panel simge göstermiyorsa pencere görev çubuğuna küçülür.
- **Linux kurulumu (kur.sh) yenilendi:** sistemi baştan sona denetler, eski sürümü bulup ayarları yedekleyerek
  günceller, açık programı kapatıp yeniden açar, isterseniz ayarları ya da her şeyi sıfırlar
  (`bash kur.sh --yardim`).
- **Saati internetten al** (Ayarlar → Genel → Denetimler, varsayılan kapalı): açılırsa ziller bilgisayarın saatine
  göre değil internet saatine göre çalar; bilgisayarın saati yanlış olsa da ziller doğru zamanda çalar. Saat 30
  dakikada bir alınır; internet yoksa son alınan saatle, hiç alınamadıysa bilgisayar saatiyle devam edilir.

### 1.4.2 – hata düzeltmeleri
- **Ayarlar → Zil Sesleri açılmıyordu** (1.4.0 ve 1.4.1); düzeltildi.
- **Windows'ta güncelleme:** «Güncelle»den sonra kurulum / yeni program bazı bilgisayarlarda başlamayabiliyordu;
  güncelleme artık ayrı bir komut dosyasıyla güvenilir şekilde başlatılır. Yarıda kesilen indirme kurulmaz.
- Taşınabilir sürüm güncellenince otomatik başlatma ve «kapanırsa yeniden aç» yeni dosyayı gösterir.
- «Kapanırsa yeniden aç» ile açılan program 3 gün sonra Windows tarafından kapatılmaz.
- Ayarlar penceresi açıkken başka yerden yapılan değişiklikler (düzey, MEB takvimi, kütüphanede silinen ses,
  değişen ses) «Kaydet» ile geri alınmaz.
- Bozuk bir tatil ya da ek zil kaydı bütün günün zillerini bozmaz; yalnızca o kayıt yok sayılır. Aynı dakikadaki
  iki ek zil ikisi de çalar.
- Tören başladığı anda sırada bekleyen zil kaybolmaz, törenden sonra çalar.
- Kayıtlı internetsiz anons sesi «Kaydet»te sıfırlanmıyordu; ek zil kartları silindikten sonra üst üste
  binmiyor; pencereler çift tıklamayla iki kez açılmıyor; Linux'ta bazı yazılar kesilmiyor.
- Yedekten geri yüklerken o an çalan ses dosyası işlemi yarıda bırakmaz.

### 1.4.1
- Linux: Lubuntu/LXQt gibi eski X11 tepsisi olmayan masaüstlerinde tepsi simgesi hata veriyordu; artık
  denenmez (pencere kapatılınca görev çubuğuna küçülür, «⏻ Programı kapat» ile kapanır).

### 1.4.0
- **Linux desteği** (Lubuntu 26.04 ve diğerleri): hazır paket, otomatik başlatma, uyku engeli, kapanırsa yeniden
  açma, ses düzeyi uyarısı, internetsiz Türkçe anons (espeak-ng), kendini güncelleme.
- **Tören düğmeleri:** Ana ekranda **«İstiklal Marşı»** ve **«Saygı Duruşu + İstiklal Marşı»**. Sesler programla
  birlikte gelir; internet gerekmez. Programla gelen sesler ek zillerde de seçilebilir (ör. pazartesi İstiklal Marşı).
- Tören sürerken ziller çalmaz; zamanı gelen zil tören bitince birkaç saniye sonra çalar. Başlatmadan önce sorulur,
  çalarken düğme kalan süreyi gösterir ve «Durdur» olur. Elle zil ya da anons törenin üstüne binmez (önce sorulur).
- İnternetten indirilen tören sesleri olduğu gibi kaydedilir: ses düzeyi eşitlenmez, aradaki sessizlik kırpılmaz.
- Ayarlar → Zil Sesleri → **Tören Sesleri**: ses seçimi, ses düzeyi, yeniden indirme.
- Uyarı şeridi varken 1080p ekranda «Sustur» düğmesinin yarısı görünmüyordu; düzeltildi.

### 1.3.0
- **Her okul için:** İlk açılışta kurulum sihirbazı (okul adı, okul türü, tekli/ikili öğretim, ders saatleri).
- **İkili öğretim:** Sabahçı ve öğlenci gruplarının kendi ders saatleri; iki grubun zilleri art arda çalar.
- **Bugün kısaltılmış ders** düğmesi: yalnızca bugün için ders süreleri kısalır, yarın normale döner.
- **MEB takvimi internetten:** Yeni eğitim yılının takvimi açıklanınca tatiller kendiliğinden güncellenir.
- **Ders saatlerini paylaşma:** Ders saatleri dosyaya kaydedilip başka okula verilebilir; kurulumda yüklenebilir.
- «Hakkında» penceresi (geliştirici: GoldenMan0_0 · @PrintGoldenMan), «Sorun bildir» bağlantısı, MIT lisansı.

### 1.2.0
- Pencere kapatılınca program saatin yanındaki simgede çalışmaya devam eder; beklenmedik kapanmada kendiliğinden açılır.
- Okul saatlerinde bilgisayar uykuya geçmez. Windows sesi kapalıysa ya da saat yanlışsa uyarı verilir.
- «Güncelleme var» düğmesiyle program kendini günceller.
- Tam yedek (ayarlar + sesler), MEB 2026-2027 çalışma takvimi, yarım günlük tatiller.
- Kütüphanede her ses için zilde çalınacak bölüm; ek zillerde «sonuna kadar çal» (İstiklal Marşı için).

### Önemli
- Zil bilgisayarında **uyku modunu kapatın**. Program yalnızca açıkken zil çalar.
- Hoparlörün bağlı ve sesin açık olduğundan emin olun; Ayarlar → Zil Sesleri → «Dinle» ile deneyin.
- YouTube'dan indirme durursa «Sesler» sayfasındaki **«İndirme aracını güncelle»** düğmesine basıp programı yeniden açın.
