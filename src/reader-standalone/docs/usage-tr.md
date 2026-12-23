# AccessiMind Reader kullanımı

[English](usage-en.md)

Bu kılavuz bağımsız Linux okuyucusu içindir. AccessiMind OS veya Windows kurulumu gerekmez. Okuyucu, NVDA’nın Linux portu Linda üzerine kuruludur. Windows’a özgü eklentiler ve tuşlar Linux’ta farklı çalışabilir.

## İlk deneme

1. Mevcut ekran okuyucunuzu nasıl yeniden başlatacağınızı öğrenin. İlk denemede otomatik başlatmayı kapalı tutun.
2. Oturum açtığınız grafik masaüstünde normal kullanıcı olarak bir terminal açın. `echo "$XDG_SESSION_TYPE"` komutunu çalıştırın. X11’de komut tuşları doğrudan kullanılabilir. Wayland kullanıyorsanız önce aşağıdaki klavye bölümünü okuyun.
3. `accessimind-reader-preview --doctor` ile ortamı denetleyin. Oturumda D-Bus, AT-SPI erişilebilirlik hizmeti ve çalışan bir ses çıkışı gerekir. Konuşmayı okuyucuyu başlatmadan deneyin.

```sh
accessimind-reader-preview say --synth espeak --voice tr "Merhaba, ses denemesi."
```

4. Ses duyduysanız çakışmayı önlemek için mevcut okuyucunuzu geçici olarak kapatın. `accessimind-reader-preview` komutunu çalıştırın. Açılan karşılama penceresinde Tab ile seçenekleri dinleyin ve Enter ile onaylayın. Aynı ekranda daha önce çalışan Linda oturumu değişebilir.
5. Insert+T ile pencere başlığını dinleyin. Tab ile sonraki öğeye geçin ve Insert+Tab ile odağı doğrulayın. Insert+N ile menüyü açıp Esc ile çıkın.

## Dil ve ses

- Insert+Ctrl+G ile genel ayarları açın. Dil listesinden Türkçeyi seçip onaylayın ve istendiğinde okuyucuyu yeniden başlatın. Yalnız bu oturum için `accessimind-reader-preview --lang tr` kullanabilirsiniz.
- Insert+Ctrl+S ile eSpeak NG’yi seçin. Insert+Ctrl+V ile konuşma ayarlarına girip Türkçe sesi ve hızı seçin. Arayüz dili ile konuşma sesi ayrı ayarlardır.
- Insert+Ctrl+C ile ayarları kaydedin. Olağan profil dizini `~/.config/accessimind-reader-preview` yolundadır.

## Klavye ile gezinme

Insert yerine yapılandırdığınız okuyucu tuşunu da kullanabilirsiniz.

- Insert+1 ile giriş yardımını açın. Tuşları dinleyip Insert+1 ile yardımdan çıkın.
- Insert+Alt+P ile panelleri ve menüleri, Insert+Alt+F ile pencereleri listeleyin. Oklarla öğeyi seçin. Enter ile etkinleştirin veya Esc ile vazgeçin.
- “İnceleme imleci taşındı” duyarsanız klavye odağı değişmemiş olabilir. Yazmadan önce Insert+Tab ile odağı kontrol edin. Gerekirse Alt+Tab ile pencereye geçin.
- Desteklenen web belgelerinde Insert+Boşluk ile tarama ve odak kipleri arasında geçin. Tarama kipinde H sonraki başlığa, Shift+H önceki başlığa gider.
- Insert+Alt+A eklenti yönetimini açar. Yalnızca güvendiğiniz, Linux uyumlu eklentileri kullanın.
- Insert+Q ile okuyucudan çıkın. Komutlar yanıt vermiyorsa aynı oturumda `accessimind-reader-preview --quit` çalıştırın.

## Wayland ve klavye erişimi

Wayland’da konuşma duyulsa bile kısayollar için ayrı `linda-keyd` sistem hizmeti gerekir. Hizmet klavye girdisine erişir. Güvendiğiniz kaynaktan kurmadan önce [hizmetin erişim koşullarını ve kurulumunu](https://github.com/getlinda/linda/blob/871900ff363f213b4f618c72d37e3df3bbfb79e9/docs/wayland.md) inceleyin. `systemctl is-active linda-keyd` çıktısı `active` olmalıdır. Hizmeti kullanmak istemiyorsanız masaüstünüz sunuyorsa X11 oturumu seçin.

**Yazdıklarınız uygulamalara ulaşmıyorsa Backspace, Esc ve Enter tuşlarını birlikte basılı tutun.** Hizmet klavyeyi serbest bırakır. Aynı Wayland oturumunda denetimi yeniden almak için `accessimind-reader-preview --take-keyboard` çalıştırın. Wayland’da ekran perdesi ekranı gizlemez.

## Sorun giderme

- Konuşma yoksa ses çıkışını ve sessiz durumunu kontrol edin. Insert+S ile konuşma kiplerini dolaşın. Oturumu `accessimind-reader-preview --session-report` ile inceleyin.
- Tek bir uygulama sessizse çalışmanızı kaydedin. Okuyucuyu önce, uygulamayı sonra başlatın. Bir uygulamanın AT-SPI üzerinden bildirmediği öğeler listede görünmeyebilir.
- Eklentilerden şüpheleniyorsanız okuyucuyu kapatıp `accessimind-reader-preview --disable-addons` ile açın. Eski ayarlarınızı silmeden ayrı bir deneme profili için `accessimind-reader-preview -c "$HOME/reader-test"` kullanın.
- Denetimler başarılıysa `accessimind-reader-preview --autostart-on` ile kullanıcı oturumu açıldığında başlatmayı etkinleştirin. Kapatmak için `accessimind-reader-preview --autostart-off` kullanın. Bu ayar oturum açma ekranını kapsamaz.

Bir sorunu bildirirken dağıtım ve masaüstü sürümünü, oturum türünü, tuşları, beklenen ve duyulan metni yazın. Günlüklerden özel bilgileri çıkarın.
