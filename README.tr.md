<div align="center">
<img src="docs/assets/logo.png" width="284" alt="AccessiMind OS">

# AccessiMind OS

**Sesle takip edebileceğiniz, klavyeyle yönetebileceğiniz bir Debian masaüstü.**

[English](README.md) · Türkçe · [Proje sayfası](https://sarperarikan.github.io/AccessiMind-OS/tr.html) · [Sürümler](https://github.com/sarperarikan/AccessiMind-OS/releases) · [Sorun bildirin](https://github.com/sarperarikan/AccessiMind-OS/issues/new)

</div>

## AccessiMind OS 1.7.6 · Bildirim merkezi ve klavye kısayolları

[Türkçe sesli ekran kayıtları](https://sarperarikan.github.io/AccessiMind-OS/tr.html#demos) · [English narrated demos](https://sarperarikan.github.io/AccessiMind-OS/index.html#demos)

AccessiMind OS 1.7.6, IBM ECI ses bileşenlerini ve 11 eklenti dizinini içerir.

[İndirme aracı (get-accessimind.py)](https://github.com/sarperarikan/AccessiMind-OS/releases/download/v1.7.6-notifications-preview/get-accessimind.py) · [Paketler ve kurulum kılavuzu](https://github.com/sarperarikan/AccessiMind-OS/releases/tag/v1.7.6-notifications-preview) · [SHA-256](https://github.com/sarperarikan/AccessiMind-OS/releases/download/v1.7.6-notifications-preview/SHA256SUMS-1.7.6.txt)

İndirme aracını boş bir klasöre kaydedin. Python 3.9 veya üzeriyle o klasörde aşağıdaki komutlardan birini çalıştırın. Araç parçaları indirir, SHA-256 değerlerini doğrular ve birleştirir.

- Linux ISO ve canlı USB — `python get-accessimind.py iso`
- Windows ZIP ve kurulum EXE’si — `python get-accessimind.py windows`

Kurulum için ZIP ve EXE dosyalarını adlarını değiştirmeden aynı klasörde tutun. Taşınabilir kullanımda ZIP’i yeni bir klasöre açın. Kurucu imzasızdır. Eski yerel 1.7.6 dosyalarını bu sürümle karıştırmayın. Bu sürüm 1.7.5’ten ayrı bir WSL kaydı kullanır. Yerel 1.7.6’yı daha önce başlattıysanız aynı kayıt yeniden kullanılabilir. Yeni klasöre çıkarmak mevcut Linux ortamını güncellemez. Önce verilerinizi yedekleyin ve hangi ortamın açıldığını kontrol edin.

- Linux masaüstünde Super (Windows tuşu) ile T görev çubuğuna, B bildirim alanına gider. Super+Esc Başlat menüsünü, Super+N bildirim merkezini açar. ISO ile kurulumda Windows gerekmez.
- Bildirimlerde oklarla gezinin. Enter ile açın, Shift+F10 ile yönetin, Delete ile silin. Tab ile Odak moduna ve uygulama ayarlarına geçin. Odak modu ön izlemeleri gizler. Oturum boyunca en fazla 100 bildirim tutulur.
- Uçak modu fiziksel Linux sisteminde desteklenen kablosuz aygıtları yönetir ve yetkilendirme isteyebilir. WSL’de Windows ayarlarını açar.
- Windows panelinden Alt+Shift+G ile Linux’a geçin. Başlangıçta WSLg grafik hızlandırması denetlenir. Bu Bilgisayar ve seçim duyurularının kullanımı aşağıdaki 1.7.5 bölümündedir.

## AccessiMind OS 1.7.5 · Bu Bilgisayar ve seçim duyuruları

Bu özellikler 1.7.6 sürümünde de bulunur.

- Masaüstünden veya Başlat menüsünden Bu Bilgisayar’ı açın. Disk ve USB belleklerin adlarını, boş alanlarını ve kapasitelerini inceleyin. Sürücü işlemleri için Shift+F10’a basın.
- Windows sürücülerini Linux içinde Caja ile açın. Bağlıyken Linux uygulamaları Windows hesabınızın izin verdiği dosyaları değiştirebilir veya silebilir. İşiniz bitince Shift+F10 ile Linux bağlantısını kesin.
- Caja’da sol Alt ile Dosya, Düzen ve Görünüm menülerine ulaşın. Ctrl+2 ile liste görünümünde boyut ve değiştirilme tarihini inceleyin.
- Ctrl+ok ile seçimi değiştirmeden gezinin. Ctrl+Boşluk ile seçimi değiştirin. Shift+ok ile seçim aralığını genişletirken veya daraltırken Reader öğe adını ve seçili öğe sayısını duyurur.

## AccessiMind OS 1.7.4 · TouchWiz

USB için hibrit ISO’yu, taşınabilir Windows ZIP dosyasını veya Windows kurulum programını indirin. Sürümde parçaları indirip doğrulayan ve birleştiren araç bulunuyor. Windows kurulumu için aynı sürümün ZIP dosyasını kurulum programıyla aynı klasörde tutun.

[İşletim sistemi indirmeleri ve yönergeler](https://github.com/sarperarikan/AccessiMind-OS/releases/tag/v1.7.4-touchwiz-preview)

## AccessiMind Okuyucu 1.1.4 · TouchWiz

Tercihler → Ayarlar → TouchWiz yolunu izleyin veya Insert+Shift+Alt+J tuşlarına basın. 15 hareketi tüm uygulamalar veya tek bir uygulama için ayarlayın. Yardım menüsündeki beş bölümlük kılavuz Türkçe ve İngilizce sunuluyor.

[Bağımsız Linux derlemeleri · DEB, RPM, Arch, tar.zst](https://github.com/sarperarikan/AccessiMind-OS/releases/tag/reader-v1.1.4-touchwiz-preview) · [TouchWiz kullanım kılavuzu](https://sarperarikan.github.io/AccessiMind-OS/TouchWiz-tr.html)

## AccessiMind Okuyucu 1.1.1

Başlat, ses ve Wi-Fi denetimlerine klavyeyle ulaşın. x86-64 Linux için DEB, RPM, Arch veya taşınabilir paketi seçin.

[Bağımsız Linux ön sürümünü indir](https://github.com/sarperarikan/AccessiMind-OS/releases/tag/reader-v1.1.1-preview) · [1.1.1 kurulum kılavuzu](https://github.com/sarperarikan/AccessiMind-OS/blob/1dfab34637e1000c92963e4c1640d4df5f845b9a/src/reader-standalone/README.tr.md)

## [Sürüm notları · AccessiMind Okuyucu 1.1.0](https://github.com/sarperarikan/AccessiMind-OS/releases/tag/reader-v1.1.0-preview)

**Linux yaması · Ön sürüm** · Uyumlu AccessiMind OS sistemlerine elle kurulur. Windows paneli bu yamayı otomatik kurmaz.

Belgeden ayrılmadan ses düzeyini kontrol edin. Insert + Shift + Alt + T ile bildirim alanını açın, ok tuşlarıyla Ses öğesine gelin ve Esc ile belgeye dönün.

PCManFM-Qt, sekme de odak bildirdiğinde seçili dosyanın adını okur. Nemo’da odaklanan dosya simgesinin yanlışlıkla görünmez olarak anons edilmesi düzeltildi.

[Tüm değişiklikler ve kısayollar](https://sarperarikan.github.io/AccessiMind-OS/tr.html#release-notes) · [Kurulum ve kaldırma](src/aos/reader/desktop11/README.md)

## Linux erişilebilirlik ekosistemi

[Debian](https://www.debian.org/) paketleri, [Linux](https://www.kernel.org/) ise sistemin çekirdeğini sağlar. [MATE](https://mate-desktop.org/) masaüstü ve uygulamalar, denetimleri ve odağı [AT-SPI](https://gitlab.gnome.org/GNOME/at-spi2-core) üzerinden iletir. [Linda](https://github.com/getlinda/linda), [NV Access](https://www.nvaccess.org/) ve katkıda bulunanların geliştirdiği [NVDA](https://github.com/nvaccess/nvda)’yı [Linux](https://www.kernel.org/)’a taşır. AccessiMind iki dilde kullanım desteği ve masaüstü kısayolları ekler.

USB ile canlı masaüstünü deneyin veya Windows içinde çalıştırın. Başlat → Erişilebilirlik menüsünden AccessiMind Okuyucu, fare işaretçisini izleyen büyüteç ve kontrast ayarlarına ulaşabilirsiniz. Türkçe ve İngilizce desteklenir.

[Türkçe açılış anonsunu dinleyin](https://sarperarikan.github.io/AccessiMind-OS/tr.html#listen)

| Sürüm | Gereksinimler |
| --- | --- |
| [Windows 1.5](#windows) | Windows 10 derleme 19044 veya üzeri, Intel veya AMD x64, sanallaştırma, WSL 2 ve WSLg. Arşivi açtıktan sonra Linux için en az 22 GiB boş alan ayırın. |
| [USB 1.4 TTS](#usb) | Intel veya AMD x64, BIOS veya UEFI. Güvenli Önyükleme desteklenmiyor. |

> **[Kaynak kapsamı](https://github.com/sarperarikan/AccessiMind-OS/blob/main/notices/nix-sources.md)** — Nix bağımlılıklarının tüm kaynakları pakette yoktur. Üçüncü tarafların yeniden dağıtım koşullarının tamamı doğrulanmadı.

## NVDA’dan Linux masaüstüne

AccessiMind Okuyucu, NV Access ve katkıda bulunanların geliştirdiği NVDA ekran okuyucusunun Linux portu [Linda](https://github.com/getlinda/linda) üzerine kuruldu. AccessiMind bu temele Türkçe arayüz metinleri, panel ve çerçeve komutları ekliyor. Konuşma için eSpeak NG kullanılıyor. Bağımsız uyarlama, NV Access tarafından onaylanmış bir ürün değildir. Her Windows eklentisinin çalışacağı garanti edilmez. [Okuyucunun kaynak geçmişi](notices/reader/PROVENANCE.txt)

Fare kullanmadan bir görev deneyin. F6 ile bildirim alanına, sağ okla Wi-Fi ayarlarına geçin. Windows tuşuyla Başlat’ı açıp Erişilebilirlik seçeneklerini keşfedin. LibreOffice ile belge yazabilir, mağazada yazılım arayabilir veya OpenDive içinde bir yapay zekâ sağlayıcısı seçebilirsiniz.

[44 saniyelik masaüstü kaydını dinleyin ve tuşları takip edin](https://sarperarikan.github.io/AccessiMind-OS/tr.html#tours)

## Windows paneli için otomatik güncelleme

1.5 kullanıyorsanız paneli kapatın. Sürümünüze uygun yamayı AccessiMindOS.exe ile aynı klasöre kaydedip bir kez çalıştırın. AccessiMindOS.exe dosyasını yeniden açın. [Yamayı indir](https://github.com/sarperarikan/AccessiMind-OS/releases/tag/v1.5.2)

1.5.2 ile panel her açılışta GitHub’ı denetler, uyumlu yeni yamanın imzasını doğrular ve kapandığında yamayı uygular. Elle denetlemek için Alt+M → Yardım → Güncellemeleri denetle yolunu kullanın. Ön sürümler dahildir. Linux diski, ayarlar ve USB kalıbı değişmez.

## Nesne dolaşımı ve IBM TTS

1.5.2 Windows paneliyle Linux’a geçin. Insert+Ctrl+Shift+Boşluk ile gelişmiş nesne dolaşımını açın. Oklarla nesne ağacında gezinin. Düğmeler için B, yazı alanları için E, başlıklar için H kullanın. Geri gitmek için Shift ekleyin. Enter öğeyi çalıştırır, Esc kipten çıkar. Insert+Ctrl+Enter penceredeki nesneleri listeler.

Windows NVDA profilinizde lisanslı IBM TTS motoru kuruluysa panel motoru algılayıp yerel köprüyü başlatır. Linux’ta okuyucu menüsünün konuşma ayarlarından IBM TTS’yi seçin. Köprüyle İngilizce sesleri kullanabilirsiniz. Türkçe için eSpeak NG’yi seçin. IBM motoru ve ses dosyaları pakete dahil değildir.

[Doğrudan Linux kurulumu için nesne dolaşımı eklentisi](https://github.com/sarperarikan/AccessiMind-OS/releases/download/v1.5.2/enhancedObjectNavigation.nvda-addon)

Doğrudan Linux kurulumunda eklentiyi ZIP olarak boş ~/.config/linda/addons/enhancedObjectNavigation/ dizinine açın. Okuyucuyu yeniden başlatın. IBM köprüsü Windows panelini gerektirir.

<a id="download"></a>
## İndirme ve doğrulama

Eski 1.4 ve 1.5 paketlerinde özel eklentiler, kişisel profiller ve IBM ses verileri yoktur. Yukarıdaki 1.7.4 Secure Boot ön sürümünde eklentiler ve IBM ECI ses bileşenleri bulunur.

[download.py](https://raw.githubusercontent.com/sarperarikan/AccessiMind-OS/main/download.py) dosyasını yeni bir klasöre indirin. v1.5 için aynı klasörde Python 3.9 veya üzeriyle aşağıdaki komutlardan **birini** çalıştırın. Araç numaralı parçaları birleştirir, SHA-256 değerini doğrular ve dosyayı kendiliğinden çalıştırmaz.

| Seçenek | Komut |
| --- | --- |
| Windows kurulumu ve gerekli ZIP | `python download.py windows --tr` |
| Yalnızca taşınabilir ZIP | `python download.py portable --tr` |
| USB için ISO | `python download.py iso --tr` |
| Bileşen kaynakları | `python download.py sources --tr` |

**Elle indirme.** [Sürümler](https://github.com/sarperarikan/AccessiMind-OS/releases/tag/v1.5) bölümünden istediğiniz dosyanın `.001` ile başlayan tüm parçalarını indirin. 7-Zip Dosya Yöneticisi → Dosya → Dosyaları birleştir seçeneğiyle sırasıyla birleştirin. Sonucun özetini `SHA256SUMS.txt` ile karşılaştırın. Kurulu kullanım için ayrıca Setup EXE dosyasını indirin. Dosya adlarını değiştirmeyin.

## Windows

1. Kurulum için Setup dosyasını birleştirilmiş ZIP’in yanında çalıştırın. Taşınabilir kullanım için ZIP’in tamamını yazılabilir bir yerel klasöre çıkarıp **AccessiMindOS.exe** dosyasını açın.
2. Önkoşul denetimini izleyin. Windows yönetici izni isteyebilir. Yeniden başlatma gerekirse çalışmalarınızı kaydedin ve ardından paneli tekrar açın.
3. Dil, klavye, ağ ve erişilebilirlik seçeneklerini belirleyin. WSL diski kaydettikten sonra klasörü taşımayın. Ayarlar uygulamanın yanında saklanır. İki sürüm ayrı diskler kullanır.
4. **Alt+M** ile panel menüsüne geçin. **Alt+Shift+G** ile klavyeyi Linux’a aktarın, **Windows+Shift+G** ile Windows’a dönün.

## USB

1. USB belleğinizi yedekleyin. Birleştirilmiş ISO’yu disk kalıbı olarak yazın ve bilgisayarınızı USB’den başlatın.
2. Seslendirilmeyen açılış menüsü 10 saniye sonra Türkçe canlı masaüstünü başlatır. **1** canlı masaüstü, **2** kurulum denetimi, **3** güvenli grafikler ve **4** İngilizce menüdür. Seslendirme Linux ses aygıtı hazır olunca başlar.
3. **Hemen kullan** düğmesini seçin. **Windows tuşu** Başlat menüsünü, **F6** masaüstü bölümlerini, **Insert+N** okuyucu menüsünü açar. **Windows+F9** kurulum denetimine götürür.
4. Yeniden başlatmadan önce canlı oturum dosyalarını kalıcı bir konuma kaydedin. Kurulumdan önce mevcut sistemleri yedekleyin. Korumak istediğiniz diski silmeyin. Fiziksel kurulum tüm donanımlarda doğrulanmadı.

![Türkçe canlı masaüstü ve kurulum denetimi](docs/assets/desktop-tr.jpg)

## Kaynaklar ve geri bildirim

[Bileşenlerin lisans ve kaynak bilgilerini](notices/README.md) ve [proje kodunu](src/) inceleyebilirsiniz. Debian, MATE, Linda ve diğer projelerden yararlanan bağımsız bir çalışmadır. Bileşenlerin adları ve lisansları kendi sahiplerine aittir.

[Sorun bildirirken](https://github.com/sarperarikan/AccessiMind-OS/issues/new) sürüm, dil, adımlar, beklenen seslendirme ve sonucu yazın. Kişisel bilgileri kaldırın. [Projeyi destekleyin](https://buymeacoffee.com/sarperarikd?new=1).
