# AccessiMind Reader 1.1.1

Ubuntu 24.04 x86-64, WSL, Xvfb, D-Bus, bubblewrap ve geçici kullanıcı profili kullanıldı. Fiziksel ses donanımı, Wayland ve tüm dağıtımlarda yerel paket kurulumu sınanmadı. Depo dizinleri ve paketler imzasızdır.

| Denetim / Check | Sonuç / Result |
| --- | --- |
| Nix | Offline rebuild matched the cached output. 602 runtime paths verified. |
| Birim testleri / Unit tests | 11/11 |
| Türkçe eSpeak NG | tr, 3.230 s, peak 10166 |
| English eSpeak NG | en-us, 3.098 s, peak 8940 |
| Taşınabilir / Portable | Version, per-user launcher, autostart on/off, menu integration and removal passed. |
| AccessiMind taskbar | 7 panel controls, 5 tray items, 1 Start item. The audio level was unavailable in this virtual session. |
| Packages | DEB metadata, RPM digest, Arch database and zstd integrity checks passed. SHA-256 checked on all copied packages and indexes. |

Görev çubuğu sınamasında Başlat ve Wi-Fi ayarları okundu. Sanal oturumda ses düzeyi alınamadığı için Ses bilinmiyor anonsu yapıldı. WAV sinyali konuşmanın üretildiğini gösterir. Sesin anlaşılırlığı dinlenerek değerlendirilmedi.
