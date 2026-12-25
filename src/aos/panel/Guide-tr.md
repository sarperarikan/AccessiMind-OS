# Windows için AccessiMind OS 1.7.6

Bu paket için 64 bit Intel veya AMD işlemcili Windows, WSL 2, WSLg, etkin sanallaştırma ve ilk Linux hazırlığında en az 22 GB boş alan gerekir. 

## AccessiMind OS 1.7.6 · Bildirim merkezi ve klavye kısayolları

Linux masaüstünde Super (Windows tuşu) ile T görev çubuğuna, B bildirim alanına gider. Super+Esc Başlat menüsünü, Super+N bildirim merkezini açar. ISO ile kurulumda Windows gerekmez.

Bildirimlerde oklarla gezinin. Enter ile açın, Shift+F10 ile yönetin, Delete ile silin. Tab ile Odak moduna ve uygulama ayarlarına geçin. Odak modu ön izlemeleri gizler. Oturum boyunca en fazla 100 bildirim tutulur.

Uçak modu fiziksel Linux sisteminde desteklenen kablosuz aygıtları yönetir ve yetkilendirme isteyebilir. WSL’de Windows ayarlarını açar.

## Otomatik WSL denetimi

Kurulum sonunda AccessiMind OS’u açma seçeneği işaretlidir. Taşınabilir sürümde AccessiMindOS.exe dosyasını açın. Windows 10 derleme 19044 veya daha yeni bir sürüm, x64 ve etkin donanım sanallaştırması gerekir.

İlk denetimde WSL, WSLg ve Sanal Makine Platformu kontrol edilir. Eksik bir bileşen varsa açıklamayı okuyun. Tab ile önerilen Kur, Güncelle veya Etkinleştir düğmesine gidin. Wi-Fi ayarlarına buradan ulaşabilirsiniz. Windows yönetici izni isteyebilir. Daha sonra seçeneğiyle panelde kalırsınız. Linux’u başlat düğmesi denetimi tekrarlar.

Windows yeniden başlatma isterse çalışmalarınızı kaydedip bilgisayarı yeniden başlatın ve uygulamayı tekrar açın. Başka bir dağıtım varsayılan olarak kurulmaz. Bu uygulamanın eski WSL 1 diskini WSL 2’ye dönüştürmeden önce yedek alın.

## Bir kullanım biçimi seçin

- Taşınabilir kullanım için Portable ZIP dosyasını yazılabilir bir yerel klasöre tamamen çıkarın. AccessiMind OS klasöründen AccessiMindOS.exe uygulamasını çalıştırın. İlk açılıştan sonra klasörü taşımayın. WSL bu bilgisayarda System klasöründeki sanal diskin konumunu kaydeder.
- Kurulum için Setup EXE ve Portable ZIP dosyalarını adlarını değiştirmeden aynı klasörde tutun. Setup uygulamasını çalıştırın. Kurulum ZIP dosyasını doğrular ve kullanıcı hesabınıza açar. Başlat menüsünden AccessiMind OS uygulamasını açın.
- İki biçim ayrı Linux diskleri kullanır. İkisini aynı anda açmayın. Kaldırma işlemi Linux kaydını, System diskini, ayarları ve Shared dosyalarını korur.

## Sihirbaz ve panel

İlk kurulumu tamamladığınızda panel kullanıcı adını, geçiş kısayollarını, dili, klavye düzenini ve erişilebilirlik tercihlerini kaydeder. Parola kaydedilmez. Sonraki açılışlarda kurulum otomatik atlanır. Ayarlar eksik veya geçersizse ya da giriş kısayolu kullanılamıyorsa sihirbaz yeniden açılır. Elle açmak için Alt+M ile Oturum grubuna gidin ve İlk kurulum sihirbazını yeniden çalıştır komutunu seçin. Açık oturumda değişiklikleri uygulamak için Linux yeniden başlatılır. Önce çalışmalarınızı kaydedin.

Wi-Fi sayfasında Windows ayarlarını açıp bağlanın, Alt+Tab ile dönün ve durumu yenileyin. Çevrimdışı da ilerleyebilirsiniz. Erişilebilirlikte okuyucu varsayılan olarak açıktır. Büyüteci veya renk ve kontrast ayarlarının açılmasını seçebilirsiniz.

Alt+M ile soldaki menüye geçin. Yukarı ve aşağı okla gezin. Sağ okla grubu genişletin, sol okla daraltın. Enter veya Boşluk seçimi çalıştırır. Escape menüyü kapatır. F6 ve Shift+F6 ile menü, komutlar ve durum günlüğü arasında ilerleyin. Varsayılan olarak Alt+Shift+G Linux'a, Windows+Shift+G Windows'a geçer.

## Projeyi destekleyin

İlk masaüstü açılışında destek bağlantısı görünür. Bir daha gösterme kutusunu işaretlediğinizde bilgilendirme kapanıştan sonra tekrar gösterilmez. Masaüstündeki Projeyi destekleyin kısayolu kalır. Destek isteğe bağlıdır. Bağlantı yalnızca siz seçtiğinizde tarayıcıda açılır.
Windows panelinde Yardım grubunda da bulunur.

## Kalıcı ayarlar

Her kopya kendi uygulama klasöründeki Settings dizinini kullanır. Taşınabilir sürümde AccessiMindOS.exe ile aynı dizinde, kurulu sürümde ise %LOCALAPPDATA%\Programs\AccessiMind OS altında bulunur. Önceki dil, klavye, kullanıcı adı, geçiş tuşları, erişilebilirlik ve masaüstü işlemci sınırı tercihleri okunurken aktarılır. Parola bu dosyalara yazılmaz.

Destek hatırlatmasını gizleme tercihi Linux hesabına göre saklanır. Ses ve mikrofon penceresinde düzeyleri hatırlama kutusunu seçip Uygula düğmesine basabilirsiniz. Ses düzeyleri ortak WSLg oturumlarını etkileyebilir. Mikrofon açılışta otomatik olarak sessizden çıkarılmaz.

Kaldırma işlemi Settings, System ve Shared dizinlerini korur. Linux uygulama verileri System diskinde kalır. Windows Wi-Fi profilleri, fiziksel aygıt seçimleri ve tüm dağıtımlara uygulanan .wslconfig ayarları Windows tarafından yönetilir. İsteğe bağlı klasör paylaşımı oturumla sınırlıdır.

## Windows yanında kurulum hazırlığı

Alt+M ile Donanım ve ses grubundaki Windows yanında kurulum hazırlığı komutunu seçin. WSL açmadan kullanmak için `AccessiMindOS.exe --dual-boot` çalıştırın. Bağımsız sürümün adı `AccessiMind-DualBoot-SecureBoot.exe`.

Tab ile disk raporuna ve hedef boyuta gidin. 150 GiB örnek değerdir. Yedek ve kurtarma ortamını kontrol edin. Şifreleme açıksa kurtarma anahtarına erişebildiğinizi doğrulayın. Anahtarı bu araca girmeyin. Planı incele ile rapora dönün. Durun uyarısı alırsanız kuruluma geçmeyin. Yeniden tara ile raporu güncelleyin. Escape ile kapatın. Bu araç yalnızca plan sunar. Disk veya önyükleme kayıtlarını değiştirmez.
