# AccessiMind OS 1.7.4 · Secure Boot Preview 2

[GitHub Release](https://github.com/sarperarikan/AccessiMind-OS/releases/tag/v1.7.4-secureboot-preview.2)

## English

This x64 preview adds a spoken live USB menu and a dedicated **Install alongside Windows** path for Secure Boot. It includes AccessiMind Reader, 11 add-on directories including Enhanced Object Navigation, and IBM ECI voice components. eSpeak is the initial voice. The Windows readiness tool only reports disk and firmware conditions.

1. Download **AccessiMind-DualBoot-SecureBoot.exe** for the read-only Windows check. Stop if BitLocker, available space, backups or the disk layout are uncertain.
2. For the ISO, download **get-secureboot.py** from this release. Allow 7 GiB free and run **python get-secureboot.py** with Python 3.9 or newer in an empty folder. It fetches the numbered parts, checks their SHA-256 and assembles the ISO. The numbered files are not independently bootable.
3. Test on spare hardware or in a VM first. Keep Secure Boot enabled. Press **1** for the live desktop, **2** for checks, **4** to change language, **R** to repeat and **S** to change audio output.

Virtual UEFI tests covered the spoken menu and a separate signed Debian kernel boot through Btrfs with a test initramfs. No physical Windows dual-boot installation or recovery was verified. The installer uses the entire eligible unallocated region, at least 32 GiB. Back up your data before proceeding. There is no automatic rollback.

## Türkçe

Bu x64 ön sürümü, sesli canlı USB menüsünü ve Secure Boot destekli **Windows yanında kur** yolunu içerir. AccessiMind Okuyucu, gelişmiş nesne dolaşımı dahil 11 eklenti dizini ve IBM ECI ses bileşenleri korunmuştur. Başlangıç sesi eSpeak’tir. Windows hazırlık aracı disk ve ürün yazılımı durumunu salt okunur olarak raporlar.

1. Windows denetimi için **AccessiMind-DualBoot-SecureBoot.exe** dosyasını indirin. BitLocker, ayrılmamış alan, yedek veya disk düzeninde belirsizlik varsa durun.
2. ISO için bu sürümden **get-secureboot.py** dosyasını indirin. En az 7 GiB boş alanı olan bir klasörde Python 3.9 veya üzeriyle **python get-secureboot.py** komutunu çalıştırın. Araç numaralı parçaları indirir, SHA-256 değerlerini denetler ve ISO’yu birleştirir. Tek bir parça ile kurulum yapılamaz.
3. İlk denemeyi yedek cihazda veya sanal makinede yapın. Secure Boot açık kalsın. **1** canlı masaüstünü, **2** denetimleri açar. **4** dili değiştirir, **R** tekrarlatır, **S** ses çıkışını değiştirir.

Sanal UEFI’de sesli menü ve ayrı bir Btrfs test diskinde imzalı Debian çekirdeği sınandı. Fiziksel Windows yanında kurulum ve kurtarma doğrulanmadı. Kurucu en az 32 GiB büyüklüğündeki uygun ayrılmamış alanın tamamını kullanır. Verilerinizi önceden yedekleyin. Otomatik geri alma yoktur.

[English guide](https://github.com/sarperarikan/AccessiMind-OS/blob/main/src/aos/native/DualBoot-en.md) · [Türkçe kılavuz](https://github.com/sarperarikan/AccessiMind-OS/blob/main/src/aos/native/DualBoot-tr.md)

Third-party terms apply. IBM ECI and other third-party components retain their respective licenses. Existing source archives and inventories do not cover all Nix inputs. This is an independent preview.
Üçüncü taraf bileşenler kendi lisanslarına tabidir. Mevcut kaynak arşivleri ve envanterler tüm Nix girdilerini kapsamaz. Bu bağımsız bir ön sürümdür.

[Report a problem / Sorun bildir](https://github.com/sarperarikan/AccessiMind-OS/issues/new)
