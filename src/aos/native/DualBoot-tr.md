# AccessiMind OS çift önyükleme önizlemesi

Bu kişisel deneme sürümünü yedeklenmemiş veya günlük kullanımda olan bir diskte çalıştırmayın. Fiziksel Windows kurulumuyla uçtan uca doğrulanmadı. Bu sürüm otomatik geri alma, Windows bölümünü küçültme veya önyükleyici onarımı yapmaz.

## Secure Boot ile başlatma

Bu kılavuz yalnızca adında SecureBoot geçen yeni ISO için geçerlidir. Secure Boot ayarını değiştirmeyin. Önce canlı USB ile deneyin. Aygıt yazılımı, Debian shim için Microsoft imzasına güvenmelidir. İmza reddedilirse durun. Anahtarları silmeyin ve doğrulamayı kapatmayın.

Windows yanında kur yolu Secure Boot açıkken çekirdek korumasını ve imzalı dosyaların bütünlüğünü denetler. EFI bölümünde en az 8 MiB boş alan gerekir. Mevcut EFI/AccessiMindOS dizininin üzerine yazılmaz. Genel kurulum bu korumalı yolun dışında kalır. Kurulum Microsoft önyükleyicisini değiştirmeden AccessiMind OS kaydı ekler. Windows BitLocker kurtarma anahtarını çevrimdışı saklayın. Bu sürümde Windows bölümü şifreliyse işlem durur.

## Windows hazırlık raporu

AccessiMind-DualBoot-SecureBoot.exe dosyasını açın. Tab ile hedef kapasiteyi (varsayılan 150 GiB), yedek ve kurtarma durumunu inceleyin. Planı incele veya Yeniden tara ile salt okunur raporu güncelleyin. Durun uyarısında kurulum yapmayın. C içinde boş alan ile ayrılmamış disk alanı farklıdır. Hedef sayı bir öneridir, ISO'ya aktarılmaz.

## Canlı USB ve kurulum denetimi

1. İlk konuşan menüde 1 canlı masaüstünü, 2 kurulum denetimlerini açar. 4 dili değiştirir. R tekrarlar, S ses çıkışını değiştirir.
2. Önce ses, ağ, ekran okuyucu ve klavyeyi canlı ortamda kontrol edin. Windows yanında kur seçeneğini kullanın. Genel kurulum Windows bölümlerini silebilir.
3. Özel yol tek bir dahili GPT disk, 64 bit UEFI, okunabilir Secure Boot durumu, doğrulanmış Windows Boot Manager, FAT EFI, Microsoft ayrılmış alanı ve şifrelenmemiş NTFS Windows bölümü bekler. Kurtarma bölümleri Windows bölümünün ardından gelebilir. Bağlı bölümler veya belirsiz düzen işlemi durdurur.
4. Bu önizleme Windows bölümünden sonra gelen tek uygun ayrılmamış alanın tamamını kullanır. En az 32 GiB gerekir. Başlangıç sektörü, kapasite, disk ve EFI bölümünü doğrulayın. Tereddütte iptal edin. Calamares içindeki son onaydan sonra GPT kaydı eklenir, yeni bölüm Btrfs olarak hazırlanır ve mevcut EFI bölümüne önyükleme dosyaları eklenir. Önyükleme sırası değişebilir. Hata halinde otomatik geri alma yoktur.

## Kurulu sistem

AccessiMind OS başlatıldığında Linux çekirdeği yüklendikten sonra, giriş ekranından önce Windows kaydı doğrulanırsa sesli menü gelir. 1 Linux'a devam eder. 2 tek açılışlık Windows isteği ayarlayıp yeniden başlatır. Oklar ve Enter ile seçim yapılabilir. Varsayılan Linux, bekleme 30 saniye. /etc/accessimind-dual-boot.conf içinde language=auto, tr veya en, default=linux veya windows, timeout=15 ile 120 saniye ve enabled=yes veya no desteklenir. Bu menü bilgisayarın kendi UEFI ekranını seslendirmez.
