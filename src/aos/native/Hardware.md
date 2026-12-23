# AccessiMind OS 1.3 Personal • Donanım ve ayarlar

Linux masaüstünde Windows tuşuyla birlikte küçük i harfini kullanın. Türkçe Q düzeninde bu noktalı İ tuşudur. Alternatif olarak Windows+R ile Çalıştır penceresine geçip mate-control-center yazın. OpenDive içindeyken F7 ile araçlara geçin. “Sistem Ayarları” veya “Donanım ve sürücüler” yazıp Enter’a basın. F7 ile listeyi kapatabilirsiniz. Bu araçlar model anahtarı ve ekran paylaşımı istemez. Sistemin istediği yönetici parolası ve diske yazma onayı geçerlidir.

Fiziksel Linux oturumunda “Wi-Fi ayarlarını aç” bağlantı düzenleyicisini açar. Ağ seçimi için ağ bildirim simgesini kullanın. “Bluetooth ayarlarını aç” Blueman’ı açar. “Sürücüleri göster” komutu PCI sürücülerini, ses çıkışını ve kurulu firmware paketlerini listeler. Raporu Yenile ile güncelleyin. Windows içindeki sürümde fiziksel sürücüler Windows tarafından yönetilir.

## Kurulumdan önce

- Bu kişisel ISO Intel ve AMD x86-64 cihazlar içindir. ARM cihazlarda çalışmaz. BIOS ve UEFI başlangıç seçenekleri vardır. Secure Boot önizlemesinde 64 bit UEFI ve Windows yanında kur seçeneği imzalı Debian önyükleyicisini kullanır. Donanım yazılımı bu imzaya güvenmelidir.
- Önce canlı masaüstünde ses, ekran okuyucu, klavye, dokunmatik yüzey, kablosuz ağ ve hedef diski kontrol edin. Görüntü sorunu olursa GRUB menüsündeki güvenli grafik seçeneğini deneyin. Donanım raporu uyumluluk garantisi vermez.
- Donanım desteği Debian çekirdeğine ve main ile non-free-firmware depolarına dayanır. Intel ve AMD mikro kodları, AMD, Intel ve NVIDIA grafik firmware dosyaları, kablosuz ağ ve ses paketleri dahildir. NVIDIA’nın özel grafik sürücüsü kurulmaz.
- Kurulum öncesi dosyalarınızı yedekleyin. Windows yanında kurulum için BitLocker kurtarma anahtarını hazır tutun. Disk veya bölüm seçiminden emin değilseniz kurulumu durdurun.
- Kişisel eklentiler ve firmware kendi lisanslarına tabidir. Paket bildirimleri /usr/share/doc altında bulunur. Bu sürüm kişisel kullanım için hazırlanmıştır.

## English

Press Super+i in MATE (use dotted i with Turkish Q) for System Settings or F7 in OpenDive to search tools. Hardware and drivers reports PCI drivers, the audio sink and firmware. Try the live desktop before installing and check sound, networking, keyboard, display and storage. Back up data first. The Secure Boot preview uses signed Debian loaders for x64 UEFI and Install alongside Windows. Firmware must trust the signing chain. It includes Debian non-free-firmware packages and personal add-ons. Hardware compatibility depends on the device.
