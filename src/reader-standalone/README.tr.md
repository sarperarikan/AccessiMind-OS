# AccessiMind Reader 1.1.4 · Bağımsız Linux ön sürümü

[Bağımsız Linux derlemeleri](https://github.com/sarperarikan/AccessiMind-OS/releases/tag/reader-v1.1.4-touchwiz-preview)

Paketinizi, install.sh ve SHA256SUMS dosyalarını aynı sürümden indirin. Üçünü aynı klasöre koyup orada `bash install.sh --dry-run` çalıştırın. tar.zst için `bash install.sh --portable --dry-run` kullanın. Kurulum için `--dry-run` seçeneğini kaldırın.

[English](README.md) · [Kısayollar](shortcuts.md) · [Kullanım](docs/usage-tr.md) · [Kaynak derleme](BUILD.md)

Bu paket NVDA’nın Linda Linux portunu, eSpeak NG’yi ve AccessiMind masaüstü komutlarını içerir. AccessiMind OS, Windows veya sistemde Nix kurulumu gerektirmez. Kişisel eklentiler ve lisanslı IBM ses dosyaları dahil değildir.

Bu sürüm AccessiMind görev çubuğundaki Başlat, ses ve Wi-Fi denetimlerini tanır. İngilizce Restart düğmesi artık Start menüsüyle karışmaz. Insert+Shift+Alt ile P paneli, T bildirim alanını, M menüleri açar. Masaüstü bu denetimleri sunmadığında başlık hangi alternatif listenin açıldığını bildirir.

## Kurulum

Linux x86-64, yaklaşık 4 GiB boş alan, grafik oturumu, D-Bus, AT-SPI, PulseAudio veya PipeWire Pulse gerekir. X11 önerilir. Wayland kısayolları için ayrıca linda-keyd gerekir. [Klavye hizmeti ve güvenlik](docs/usage-tr.md) bölümünü inceleyin.

Bu dizini Linux'a taşıyın. Normal kullanıcı olarak ilk komutla paketi doğrulayın, ardından kurun.

```sh
bash install.sh --dry-run
bash install.sh
accessimind-reader-preview --doctor
```

DEB, RPM ve Arch paketleri için sistem paket yöneticisi kullanılır. DEB için zstd destekli dpkg gerekir. Paketler imzasızdır. İmza doğrulamasını kapatmayın.

## Taşınabilir kullanım

Tek başına denemek için Linux dosya sisteminde arşivi açın. Bash, coreutils, GNU tar, zstd, Python 3.8+ ve kullanıcı ad alanları etkin bubblewrap veya proot gerekir. Diğer okuyucuya nasıl geri döneceğinizi kontrol edin. İki okuyucuyu aynı anda çalıştırmayın.

```sh
tar --zstd -xf packages/portable/accessimind-reader-preview-1.1.4-linux-x86_64.tar.zst
cd accessimind-reader-preview-1.1.4-linux-x86_64
./start --doctor
./start say --synth espeak --voice tr "Merhaba"
./start
```

Tek kullanıcı için menüye kurmak isterseniz sistem paketi yerine ana klasörde `bash install.sh --portable` çalıştırın. Komut yolu `~/.local/bin/accessimind-reader-preview` olur. Eski taşınabilir 1.1.0 menü bağlantısı varsa önce o sürümün dizininde `python3 install.py --remove` çalıştırın. İki ön sürüm aynı ~/.config/accessimind-reader-preview ayar dizinini kullanır. Önceki ayarlarla deneme yapmak istemiyorsanız `./start -c "$HOME/reader-111-test"` ile ayrı profil açın.

Kaldırmadan önce otomatik başlatmayı açtıysanız kapatın ve okuyucudan çıkın. Sistem paketini paket yöneticisinden kaldırın. Taşınabilir menü bağlantıları için kurulu klasörde `python3 install.py --remove` çalıştırın.

## Okuyucu ayarları ve nesne taraması

Insert+Shift+Alt+S tuşlarına basın veya Insert+N ile Tercihler → Ayarlar yolunu izleyin. Oklarla kategori seçin. Tab ile seçeneklere, Ctrl+L ile kategorilere geçin. Uygula kaydeder ve pencereyi açık tutar. Tamam kaydedip kapatır. Escape henüz uygulanmamış değişiklikleri iptal eder.

Etkin penceredeki nesneleri taramak için Insert+Alt+Boşluk tuşlarına basın. Oklarla gezinin. B düğme, K bağlantı, H başlık, E yazı alanı, X onay kutusu, T tablo, M menü öğesi arar. Geriye aramak için Shift tuşunu basılı tutun. Enter veya Boşluk geçerli nesneyi etkinleştirir. Yazmadan önce Escape ile çıkın. Bu kip uygulamanın erişilebilirlik ağacını kullanır. Korumalı öğeleri atlar ve pencere değiştiğinde kapanır. Desteklenen uygulamalarda Insert+Boşluk belge tarama kipini yönetmeye devam eder.

Insert+N tuşlarını bırakın ve Tercihler → Ayarlar için iki kez Enter tuşuna basın. Sağ ok da alt menüyü açar. MATE ve GNOME üzerinde Linux masaüstü kategorisi metin imleci ve animasyon tercihlerini masaüstü hesabınıza uygular. Yalnızca desteklenen seçenekler gösterilir.

## Konuşma sözlükleri, imla ve girdi hareketleri

Insert+N ile Tercihler alt menüsünü açın. Konuşma sözlüklerinde varsayılan, sese özel veya geçici sözlüğü seçin. Varsayılan sözlüğü doğrudan açmak için Insert+Shift+Alt+D kullanın. Ctrl+N ile bir kayıt ekleyin. Aranacak sözcüğü ve okunuşunu girin, Enter ile kabul edin. Ctrl+S ile listeyi uygulayın. Geçici sözlük yalnızca bu oturumda kullanılır.

Insert+Shift+Alt+Y ile noktalama ve imla sözlüğünü açın. Ctrl+F ile süzün, Tab ile sembol listesine ve okunuş alanına geçin. Ctrl+N yeni sembol ekler. Düzeyi ve koruma seçeneğini belirleyip Ctrl+S ile kaydedin.

Insert+Shift+Alt+I ile Girdi Hareketleri’ni açın. Ctrl+F ile komutu bulun, ağaçta komutu seçin. Ekle ile hareketi yakalayabilir veya Ctrl+M ile NVDA+Control+F8 gibi bir kısayol yazabilirsiniz. Tamam ile kaydedin.

## TouchWiz Access

Araçlar menüsünde TouchWiz Access’i seçin veya Insert+Shift+Alt+W tuşlarına basın. Bildirim alanı Insert+Shift+Alt+T olarak kalır. TouchWiz okuyucuda yerleşiktir. İşaretçi takibi ve desteklenen dokunmatik yüzey komutları varsayılan olarak açıktır. Bu kısayol yalnızca dokunmatik yüzey komutlarını açıp kapatır.

Yardım menüsünde TouchWiz kullanım kılavuzunu seçin. Ayarlar için Tercihler > Ayarlar > TouchWiz yolunu izleyin veya Insert+Shift+Alt+J tuşlarına basın. Profil, hareket ve eylem seçin. Tamam ile kaydedin. Uygulama ayarı genel ayardan önce gelir. Varsayılanı kullan seçeneği atamayı kaldırır.

Windows panelinde Alt+Shift+G ile Linux’a geçin. Uyumlu Precision Touchpad üzerindeki parmak temasları yalnızca bu sırada aktarılır. Windows NVDA TouchWiz hareketleri etkinse önce Windows’ta bunları kapatın. Windows+Shift+G denetimi geri verir. Fiziksel Linux’ta etkin yerel oturum ve okunabilen çoklu dokunmatik yüzey gerekir. Sistem hareketleri etkin kalabilir. İki parmakla üst veya alt kenara iki kez dokunmak belgenin başına veya sonuna gider. Dört parmakla aşağı kaydırmak Çalıştır’ı açar.

Insert+Shift+Alt ile aşağı ve yukarı ok rotor türünü değiştirir. Sağ ve sol okla türe göre gezinin, Enter ile etkinleştirin. Fiziksel yüzeyde iki parmağı çevirerek tür seçin. Bir parmakla sağa veya sola kaydırın ve iki kez dokunarak etkinleştirin. Yukarı ve aşağı kaydırma önceki ve sonraki alana geçer. Üç parmakla yatay kaydırma pencereyi değiştirir. Üç parmakla çift dokunma kopyalar, üç kez dokunma yapıştırır. Dört parmakla tek dokunma kuruluysa OpenDive’ı açar. Windows yapay zekâ hizmetleri, hesaplar ve özel hareket profilleri aktarılmaz.
