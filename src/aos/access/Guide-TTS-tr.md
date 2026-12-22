# AccessiMind OS 1.4 kullanım kılavuzu

## USB ile başlatma

Bu kalıp Intel ve AMD 64 bit bilgisayarlar içindir. ISO dosyasını doğrulamak için PowerShell'de `Get-FileHash .\AccessiMind-OS-1.4-TTS-Personal-amd64.iso -Algorithm SHA256` çalıştırın. Sonucu yanındaki .sha256 dosyasıyla karşılaştırın. USB belleğin içeriğini yedekleyin. Kalıbı bir USB yazdırma aracıyla belleğe yazın. Bilgisayarın önyükleme menüsünden USB'yi seçin. Bu sürümün imzalı Güvenli Önyükleme desteği yoktur.

Açılış menüsü seslendirilmez. İlk 10 saniyede 1 ile canlı masaüstünü, 2 ile kurulum öncesi denetimi, 3 ile güvenli grafikleri seçebilirsiniz. Beklerseniz canlı masaüstü açılır. 4 diğer dilin menüsüne geçer.

## Canlı masaüstü ve kurulum

Karşılama ekranında Enter ile Hemen kullan düğmesini çalıştırın. Tab ile Kurulumu başlat düğmesine geçebilirsiniz. Daha sonra Windows+F9 ile kuruluma dönebilirsiniz. Canlı oturumda oluşturduğunuz dosyaları yeniden başlatmadan önce kalıcı bir konuma kaydedin.

Kurulum öncesi denetimde sistem ve disk bilgilerini okuyun. Kurulum sihirbazını aç düğmesiyle ilerleyin. Windows'u koruyacaksanız önce yedek alın ve Windows ile aynı önyükleme modunu kullanın. Yanına kurma seçeneği sunulmuyorsa veya hedef diski doğrulayamıyorsanız geri dönün. Diski sil seçeneği verilerinizi siler.

## Erişilebilirlik

Windows tuşuyla Başlat'ı açın. Erişilebilirlik altında AccessiMind Okuyucu, Büyüteç ve Renk ve kontrast seçenekleri bulunur. Insert+N okuyucu menüsünü açar. Büyüteçte artı ve eksi ile 2–12 kat büyütme, F8 ile üst veya alt kenara taşıma, Escape ile kapatma kullanılabilir. Renk ve kontrast bölümünde yazı, zemin ve vurgu renklerini, yazı ve işaretçi boyutunu değiştirebilirsiniz.

F6 masaüstü alanlarını dolaşır. Windows+R ile accessimind-language komutunu çalıştırarak sonraki oturumun dilini seçebilirsiniz.

## Sesli başlangıç

Açılış menüsünden sonra Linux ses aygıtı hazır olduğunda masaüstü veya kurulum hazırlığı seslendirilir. Bu anons internet kullanmaz. Ses aygıtı bulunamazsa açılış devam eder. Kablosuz kulaklıklar oturum açılmadan bağlanmayabilir. Yalnızca başlangıç anonsunu o açılışta kapatmak için GRUB menüsünde E tuşuyla girdiyi düzenleyin, linux satırının sonuna bir boşluk ve accessimind.speech=0 ekleyin ve Ctrl+X ile başlatın. Okuyucu normal çalışır.

## Projeyi destekleyin

İlk masaüstü açılışında destek bağlantısı görünür. Bir daha gösterme kutusunu işaretlediğinizde bilgilendirme kapanıştan sonra tekrar gösterilmez. Masaüstündeki Projeyi destekleyin kısayolu kalır. Destek isteğe bağlıdır. Bağlantı yalnızca siz seçtiğinizde tarayıcıda açılır.
Kalıcı depolaması olmayan canlı oturumda tercih yeniden başlatma sonrasında sıfırlanır.
