# AccessiMind Reader 1.1.1 · Bağımsız Linux ön sürümü

[Bağımsız Linux ön sürümünü indir](https://github.com/sarperarikan/AccessiMind-OS/releases/tag/reader-v1.1.1-preview). Aynı klasöre yalnızca bir paket, `install.sh` ve `SHA256SUMS` indirin.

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
tar --zstd -xf accessimind-reader-preview-1.1.1-linux-x86_64.tar.zst
cd accessimind-reader-preview-1.1.1-linux-x86_64
./start --doctor
./start say --synth espeak --voice tr "Merhaba"
./start
```

Tek kullanıcı için menüye kurmak isterseniz sistem paketi yerine ana klasörde `bash install.sh --portable` çalıştırın. Komut yolu `~/.local/bin/accessimind-reader-preview` olur. Eski taşınabilir 1.1.0 menü bağlantısı varsa önce o sürümün dizininde `python3 install.py --remove` çalıştırın. İki ön sürüm aynı ~/.config/accessimind-reader-preview ayar dizinini kullanır. Önceki ayarlarla deneme yapmak istemiyorsanız `./start -c "$HOME/reader-111-test"` ile ayrı profil açın.

Kaldırmadan önce otomatik başlatmayı açtıysanız kapatın ve okuyucudan çıkın. Sistem paketini paket yöneticisinden kaldırın. Taşınabilir menü bağlantıları için kurulu klasörde `python3 install.py --remove` çalıştırın.
