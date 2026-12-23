using System;
using System.IO;
using System.Windows.Forms;
using System.Collections.Generic;

// Only fixed UI strings are translated. Never translate credentials or user-entered values.
internal static class PanelLanguage {
    const string pref="PanelLanguage.txt";
    public static bool English;
    public static string KeyboardLayout;
    static PanelLanguage(){
        string[] settings;
        try{settings=PanelSettings.Lines(pref);}
        catch(IOException){settings=new string[0];}
        catch(UnauthorizedAccessException){settings=new string[0];}
        English=settings.Length>0 && (settings[0]=="tr" || settings[0]=="en") ? settings[0].Trim()=="en" : System.Globalization.CultureInfo.CurrentUICulture.TwoLetterISOLanguageName!="tr";
        string saved=settings.Length>1?settings[1].Trim():"";
        KeyboardLayout=saved=="tr" || saved=="tr:f" || saved=="us"?saved:(English?"us":"tr");
    }
    public static bool Save(IWin32Window owner){
        try {
            if(!PanelSettings.Write(pref,(English?"en":"tr")+Environment.NewLine+KeyboardLayout))throw new IOException();
        } catch(Exception){
            MessageBox.Show(owner,English?"The language and keyboard apply to this session only.":"Dil ve klavye düzeni yalnızca bu oturumda geçerli.");
            return false;
        }
        return true;
    }
    static readonly Dictionary<string,string> labels=new Dictionary<string,string>{
        {"Windows yanında kurulum hazırlığı", "Prepare to install alongside Windows"},
        {"İlk kurulum sihirbazını yeniden çalıştır", "Run setup wizard again"},
        {"Windows Ollama bağlantısını aç", "Connect Windows Ollama"},
        {"Uygulama mağazası", "App store"},
        {"Tercihler okunamadı. Varsayılanlar kullanılacak.", "Cannot read preferences. Using defaults."},
        {"Tercihler kaydedilemedi. Yalnızca bu oturumda geçerli.", "Cannot save preferences. They apply to this session only."},
        {"Donanım taraması tamamlanamadı.", "Hardware scan failed."},
        {" Windows’ta kullanılıyor. Başka geçiş tuşu seçin.", " is in use by Windows. Choose another shortcut."},
        {"Profil alınamadı.", "Cannot read profile."},
        {"Linux masaüstü (", "Linux desktop ("},
        {"Linux masaüstü yeniden başlatılsın mı?", "Restart Linux desktop?"},
        {"Linux masaüstü kapatılsın mı?", "Shut down Linux desktop?"},
        {" Kaydedilmemiş Linux çalışmaları kaybolabilir.", " Unsaved work in Linux could be lost."},
        {"Linux yeniden başlatılıyor.", "Restarting Linux."},
        {"Linux kapatılıyor.", "Shutting down Linux."},
        {"Linux’u &başlat", "&Start Linux"},
        {"Linux penceresi bulunamadı. Klavye Windows’ta.", "Linux window not found. Keyboard is in Windows."},
        {"Klavye Windows’ta. Linux penceresini seçip ", "Keyboard is in Windows. Select the Linux window and press "},
        {" tuşlarına tekrar basın.", " again."},
        {"Klavye Linux’ta. Dönüş ", "Keyboard is in Linux. Return with "},
        {"Pano metni çok uzun.", "Clipboard text too long."},
        {"Okuyucudan ses sinyali alındı.", "Screen reader audio detected."},
        {"Okuyucunun ses bağlantısı kesildi. Linux’u yeniden başlatın.", "Screen reader audio disconnected. Restart Linux."},
        {"Tuş iletilemedi.", "Could not send key."},
        {" işlemci, ", " CPUs, "},
        {"Linux açık. Klavye Windows’ta. ", "Linux is running. Keyboard is in Windows. "},
        {"Linux için ", "Enter Linux with "},
        {". Dönüş ", ". Return with "},
        {"Geçiş kısayolu kullanılıyor. Linux masaüstü düğmesini kullanın.", "Shortcut in use. Choose Linux desktop."},
        {"İşlem tamamlanamadı (", "Operation failed ("},
        {"Panoda metin bulunamadı.", "No text on clipboard."},
        {"Linux'a açılacak klasörü seçin", "Select a folder to share with Linux"},
        {" içindeki dosyalar Linux tarafından değiştirilebilir veya silinebilir. Devam edilsin mi?", " may be modified or deleted by Linux. Continue?"},
        {" erişimi açıldı. ", " access enabled. "},
        {"Klavye Windows’ta. Linux için ", "Keyboard is in Windows. Enter Linux with "},
        {"Linux açık. ", "Linux is running. "},
        {" Bu oturumda okuyucu sesi alındı.", " Reader audio detected in this session."},
        {" Henüz okuyucu sesi alınmadı.", " No reader audio yet."},
        {"Linux masaüstü kapalı.", "Linux desktop is off."},
        {"Linux’u &yeniden başlat", "&Restart Linux"},
        {"Okuyucuyu yeniden &başlat", "Restart screen rea&der"},
        {"Ekran okuyucu yeniden başlatılıyor.", "Restarting screen reader."},
        {"&Donanım ve depolama", "&Hardware and storage"},
        {"&Reader menüsü", "Reader &menu"},
        {"&Çerçeveler", "&Frames"},
        {"Odağı oku", "Read focus"},
        {"Shared klasörünü aç", "Open Shared folder"},
        {"Klasör paylaş (salt okunur)", "Share folder (read only)"},
        {"Klasör paylaş (yazılabilir)", "Share folder (writable)"},
        {"Paylaşımı kes", "Disconnect share"},
        {"İsteğe bağlı paylaşım kapandı.", "Optional share disconnected."},
        {"Son pano işlemini oku", "Read last clipboard status"},
        {"Henüz pano işlemi yapılmadı.", "No clipboard action yet."},
        {"Panel çıktısını Windows panosuna kopyala", "Copy panel output to Windows clipboard"},
        {"Panoyu Linux’a gönder", "Send clipboard to Linux"},
        {"Panoda 1 ile 1048576 karakter arasında metin olmalı.", "Clipboard must contain 1 to 1048576 characters."},
        {"Metin Linux panosuna gönderildi.", "Text sent to Linux clipboard."},
        {"Metin Windows panosuna alındı.", "Text sent to Windows clipboard."},
        {"Pano boş.", "Clipboard empty."},
        {"Projeyi destekleyin", "Support the project"},
        {"Güncellemeleri denetle", "Check for updates"},
        {"Kurulum ve kullanım", "Setup and usage"},
        {"İşlemin bitmesini bekleyin.", "Please wait until the operation finishes."},
        {"AccessiMind başlatılıyor. Donanım taranıyor.", "AccessiMind is starting. Checking hardware."},
        {"Başlatma iptal edildi. Linux kapalı.", "Startup cancelled. Linux is off."},
        {"Linux masaüstü ve AccessiMind Okuyucu hazırlanıyor.", "Preparing the Linux desktop and AccessiMind Reader."},
        {"Linux masaüstü kapandı.", "Linux desktop closed."},
        {"Linux kapandı. Panel açık.", "Linux is off. Panel open."},
        {"Linux başlatılamadı. Durum alanını kontrol edin.", "Could not start Linux. Check status."},
        {"AccessiMind OS zaten açık. Denetim paneline geçin.", "AccessiMind OS is already open. Switch to the control panel."},
        {"UTF-8 biçimli .wslconfig gerekiyor.", "Save .wslconfig as UTF-8."},
        {"Birden çok [wsl2] bölümü var.", "More than one [wsl2] section found."},
        {"Bağlantı dosyası düzenlenemez.", "Cannot edit a linked file."},
        {"Dosya değişti. Ayarları yeniden açın.", "The file changed. Reopen settings."},
        {"varsayılan", "default"},
        {"WSL varsayılanı", "WSL default"},
        {"Donanım ayarları", "Hardware settings"},
        {"Bu uygulamaya ait WSL diski bulunamadı.", "The WSL disk for this application was not found."},
        {"Bağlantı klasörü kullanılamaz.", "Cannot use a linked folder."},
        {"Klasör bağlanamadı. Önceki paylaşımı kullanan dosyaları kapatıp yeniden deneyin.", "Could not mount folder. Close files on the previous share and try again."},
        {"İşlemci, bellek ve depolama", "Processor, memory and storage"},
        {"&Masaüstü işlemci sınırı (0 otomatik)", "&Desktop CPU limit (0 for automatic)"},
        {"Yalnız bu masaüstü için &kaydet", "&Save for this desktop only"},
        {"Sonraki açılışta uygulanır", "Applies on next start"},
        {"Sınır sonraki masaüstü açılışında geçerli. Kullanılabilir işlemci sayısı aşılmaz.", "The limit applies next time the desktop starts, up to the number of available CPUs."},
        {"Linux disk dosyası ve boş alan", "Linux disk image and free space"},
        {"{0:N1} GiB, {1} boş {2:N1} GiB", "{0:N1} GiB, {1} free space {2:N1} GiB"},
        {"Ek &veri klasörü bağla…", "Mount extra &data folder…"},
        {"Başlatınca ~/Windows", "On launch at ~/Windows"},
        {"Yerel diskte AccessiMindOSData klasörünün konumunu seçin", "Choose a location for AccessiMindOSData on a local drive"},
        {"Yerel bir disk seçin.", "Select a local drive."},
        {"\nBu klasör oluşturulacak veya varsa kullanılacak. Linux içeriği değiştirebilir ve silebilir. Mevcut isteğe bağlı paylaşımın yerini alacak. Devam edilsin mi?", "\nThis folder will be created or reused. Linux can change or delete its contents. It replaces the current optional share. Continue?"},
        {" klasörü sihirbaz tamamlandığında bağlanacak.", " will be mounted when the wizard finishes."},
        {"\nLinux ~/Windows üzerinden erişebilirsiniz. Bağlantıyı panelde Paylaşımı kes ile kapatabilirsiniz.", "\nOpen ~/Windows in Linux. Choose Disconnect share in the panel to unmount it."},
        {"Tüm WSL 2 • &İşlemci sayısı", "All WSL 2 • &CPU count"},
        {"Tüm WSL 2 • &RAM üst sınırı", "All WSL 2 • &RAM limit"},
        {"Tüm WSL 2 • &Takas alanı", "All WSL 2 • S&wap size"},
        {"WSL değişikliklerini &incele…", "&Review WSL changes…"},
        {"Değişiklik yok.", "No changes."},
        {"\nBu ayarlar tüm WSL 2 dağıtımlarını etkiler. Varsa .wslconfig önce yedeklenir. Ayarlar WSL tamamen kapatılıp açıldığında uygulanır. Şimdi yalnızca kaydedilsin mi?", "\nThese settings affect all WSL 2 distributions. Any existing .wslconfig will be backed up. Changes take effect after a full WSL restart. Save without restarting?"},
        {"Kaydedildi. Oturumlar kapatılmadı.", "Saved. Sessions are still open."},
        {"\nYedek dosyası\n", "\nBackup file\n"},
        {"WSL ayarları kullanılamıyor", "WSL settings unavailable"},
        {"WSLg ses bağlantısı zaman aşımına uğradı.", "WSLg audio connection timed out."},
        {"WSLg ses sunucusuna ulaşılamadı.", "WSLg audio server unavailable."},
        {" düzeyi, yüzde", " volume, percent"},
        {" düzeyi (%)", " volume (%)"},
        {"Ses düzeyi ve susturma diğer WSLg oturumlarını da etkileyebilir. Çıkışı kapatmak ekran okuyucuyu da susturur. Fiziksel ses kartını ve mikrofonu Windows’ta seçin. Bu seçim diğer Windows uygulamalarını da etkileyebilir.", "Volume and mute settings may affect other WSLg sessions. Muting output also silences the screen reader. Select the sound card and microphone in Windows. This can affect other Windows applications."},
        {"Çıkış", "Output"},
        {"&Çalma aygıtları", "&Playback devices"},
        {"&Kayıt aygıtları", "&Recording devices"},
        {"Değişiklikler WSLg sesine hemen uygulanacak. Devam edilsin mi?", "These changes immediately affect WSLg audio. Continue?"},
        {"Windows ses paneli açılamadı. Windows Ayarları içinden Sistem ve Ses seçeneklerine gidin.", "Could not open Windows audio settings. Go to System and Sound in Windows Settings."},
        {"Ses aygıtları okunuyor…", "Reading audio devices…"},
        {"Bazı ayarlar uygulanamadı. ", "Some settings could not be applied. "},
        {"Güncel ayarlar okundu. ", "Current settings loaded. "},
        {"Çıkış ", "Output "},
        {"kullanılamıyor", "unavailable"},
        {". Windows aygıtı değişince sesi yeniden başlatmak gerekebilir.", ". After changing Windows devices you may need to restart audio."},
        {"Ses durumu doğrulanamadı. WSLg bağlantısını denetleyip Yenile düğmesini kullanın.", "Cannot verify audio status. Check WSLg and choose Refresh."},
        {"Dil, klavye ve Linux kullanıcısı", "Language, keyboard and Linux account"},
        {"&Dil / Language", "&Language / Dil"},
        {"Linux klavye dü&zeni", "Linux &keyboard layout"},
        {"Türkçe Q", "Turkish Q"},
        {"Türkçe F", "Turkish F"},
        {"İngilizce (ABD)", "English (US)"},
        {"Dil   ", "Language   "},
        {"Linux klavye düzeni   ", "Linux keyboard layout   "},
        {"Dil değiştiğinde önerilen klavye seçilir. İsterseniz farklı bir düzen seçin.", "Changing the language selects the suggested keyboard. You can choose a different layout."},
        {"Donanım ve depolama", "Hardware and storage"},
        {"Geçiş kısayolları", "Keyboard shortcuts"},
        {"Seçimleri gözden geçirin", "Review your settings"},
        {"İ&leri", "&Next"},
        {"&Vazgeç", "&Cancel"},
        {"Mevcut hesabınızı seçin veya yeni bir Linux kullanıcı adı girin. Küçük İngilizce harfle başlayın. Rakam, alt çizgi ve kısa çizgi de kullanabilirsiniz. En fazla 31 karakter girin.", "Choose an existing account or enter a new Linux username. Start with a lowercase English letter. You can use digits, underscores and hyphens. Maximum 31 characters."},
        {"&Kullanıcı adı", "&Username"},
        {"Yeni &parola (isteğe bağlı)", "New &password (optional)"},
        {"Parolayı &tekrarlayın", "&Repeat password"},
        {"Boş bırakırsanız mevcut parola değişmez. Yeni hesapta parolayla oturum açma kapalı kalır. WSL açılırken Linux parolası sorulmaz.", "Leave blank to keep your current password. New accounts will have password login disabled. WSL does not ask for your Linux password at startup."},
        {"Mevcut parolayı korumak için boş bırakın.", "Leave blank to keep your current password."},
        {"&Algılanan sistem ve önerilen profil", "&Detected system and suggested profile"},
        {"İşlemci, &bellek ve depolama ayarları", "Processor, &memory and storage settings"},
        {"Windows &çalma aygıtları", "Windows &playback devices"},
        {"Windows &mikrofon ve kayıt aygıtları", "Windows &microphone and recording devices"},
        {"Otomatik ayarlarla ilerleyebilirsiniz. Ek klasör, masaüstü açıldığında bağlanır. Ortak WSL ayarları WSL tamamen kapatılıp açılınca uygulanır. Burada ayrıca kaydedilen donanım ayarları iptal edilse de korunur.", "You can keep automatic settings. Your extra folder connects when the desktop starts. Shared WSL settings take effect after a full WSL restart. Hardware settings saved separately persist even if you cancel the wizard."},
        {"Linux’a geçiş &tuşları", "Linux &modifiers"},
        {"Linux’a geçiş &harfi", "Linux &letter"},
        {"Windows’a dönüş t&uşları", "Windows m&odifiers"},
        {"Windows’a dönüş h&arfi", "Windows le&tter"},
        {"Varsayılan &kısayolları geri yükle", "Restore &default shortcuts"},
        {"Linux’a geçiş için Alt+Shift+G, Windows’a dönüş için Windows+Shift+G önerilir. Ctrl+Alt, AltGr ile çakışabilir. Windows kısayol çakışması açılışta algılanırsa sihirbaza dönüp seçiminizi değiştirebilirsiniz.", "Use Alt+Shift+G to enter Linux and Windows+Shift+G to return. Ctrl+Alt may conflict with AltGr. If Windows reserves a shortcut, choose another in the wizard."},
        {"Başlatma &özeti", "Startup &summary"},
        {"Değiştirmek için Geri düğmesini kullanın. Linux’u başlat düğmesiyle hesap ve kısayol seçimlerinizi uygulayın.", "Choose Back to make changes or Start Linux to apply the account and shortcut settings."},
        {"Windows ses paneli açılamadı. Windows Ayarları içindeki Ses bölümünü kullanın.", "Could not open Windows audio settings. Go to Sound in Windows Settings."},
        {"&Linux’u başlat", "Start &Linux"},
        {"Linux kullanıcısı   ", "Linux user   "},
        {"Linux parolası ayarlanacak.", "The Linux password will be set."},
        {"\r\nLinux’a geçiş   ", "\r\nSwitch to Linux   "},
        {"\r\nWindows’a dönüş   ", "\r\nReturn to Windows   "},
        {"\r\n\r\nSistem taraması\r\n", "\r\n\r\nSystem scan\r\n"},
        {"Geçerli bir Linux kullanıcı adı girin. root ve nobody kullanılamaz.", "Enter a valid Linux username. You cannot use root or nobody."},
        {"Parolalar eşleşmiyor. İkinci parolayı tekrar girin.", "Passwords do not match. Repeat the password."},
        {"Parola iki nokta veya satır sonu içeremez. En fazla 511 UTF-8 bayt kullanın.", "Passwords cannot contain a colon or line break. The limit is 511 UTF-8 bytes."},
        {"Geçiş ve dönüş kısayolları farklı olmalı.", "Use two different shortcuts to switch systems."},
        {"Windows sistem kısayoluyla çakışıyor. Başka bir harf seçin.", "This shortcut is reserved by Windows. Choose another letter."},
        {"Linux kullanıcı adı geçersiz.", "Invalid Linux username."},
        {"Linux parolası geçersiz.", "Invalid Linux password."},
        {"Bu ad ayrılmış veya farklı bir Linux hesabına ait. Başka ad seçin.", "This name is reserved or belongs to another account. Choose another name."},
        {"Linux kullanıcısı oluşturulamadı. Disk alanını ve kullanıcı adını kontrol edin.", "Cannot create Linux account. Check disk space and username."},
        {"Kullanıcı masaüstü hazırlanamadı.", "Cannot prepare desktop."},
        {"Paylaşılan klasör hesaba bağlanamadı. Açık paylaşımları kapatıp tekrar deneyin.", "Cannot attach share. Close open shares and try again."},
        {"Linux hesabı hazır ancak parola atanamadı. Parolayı kontrol edip tekrar deneyin.", "Account ready but password could not be set. Check your password and try again."},
        {"Linux kullanıcı hesabı hazırlanamadı. WSL bağlantısını ve kurulumu kontrol edin.", "Cannot prepare Linux account. Check WSL connection and setup."},
        {"Windows ses hatası ", "Windows audio error "},
        {"Ses çıkışı açılamadı veya kesildi. ", "Audio output disconnected or unavailable. "},
        {"Linux kullanıcısı geçersiz.", "Invalid Linux user."},
#if !PUBLIC_RELEASE
        {"Kişisel paket beklenenden büyük.", "Personal package too large."},
        {"Personal.tar doğrulanamadı. Özgün paketi geri yükleyin veya dosyayı uygulama klasöründen çıkarın.", "Cannot verify Personal.tar. Restore the original package or remove the file from the application folder."},
#endif
        {"Kişisel eklentiler hazırlanamadı. Linux profil klasörlerini ve disk alanını kontrol edin.", "Cannot prepare personal add-ons. Check Linux profile folders and disk space."},
        {"&Geri", "&Back"},
        {"Yeni parola atanmayacak.", "No new password will be set."},
        {"Kapat", "Close"},
        {"Koru • ", "Keep • "},
        {"Ortak kaynaklar", "Shared resources"},
        {"Bu oturumda ~/Windows", "~/Windows for this session"},
        {"Yinelenen ayar var. ", "Duplicate setting. "},
        {" sesini kapat", " mute"},
        {"&Uygula", "&Apply"},
        {"&Yenile", "&Refresh"},
        {"Ses durumu", "Audio status"},
        {"Ses ve mikrofon", "Audio and microphone"},
        {"Mikrofon", "Microphone"},
        {". Mikrofon ", ". Microphone "},
        {"Oturum durumu", "Session status"},
        {"Linux’u &kapat", "Shut &down Linux"},
        {"Linux profili ", "Linux profile "},
        {"okuma ve yazma", "read and write"},
        {"salt okunur", "read only"},
        {"AccessiMind OS • Denetim paneli", "AccessiMind OS • Control panel"},
        {"Durumu &oku", "Read &status"},
        {"Klavye Linux’ta.", "Keyboard is in Linux."},
        {"Klavye Windows’ta.", "Keyboard is in Windows."},
        {"Se&s ve mikrofon", "Audio and micro&phone"},
        {"&Uygulamalar", "&Applications"},
        {"&Paneller", "Pane&ls"},
        {"&Eklentiler", "Add-&ons"},
        {"Dosyalar", "Files"},
        {"Panoyu Windows’a al", "Get clipboard from Linux"},
        {"Sistem arşivi doğrulanıyor…", "Verifying system archive…"},
        {"Linux ilk kez kuruluyor. Bu işlem birkaç dakika sürebilir.", "Installing Linux for the first time. This may take a few minutes."},
    };
    public static string T(string source){
        string value;
        return English && source!=null && labels.TryGetValue(source,out value)?value:source;
    }
    public static string Scan(string value){
        if(!English)return value;
        return value.Replace("İşlemci   ","Processor   ").Replace("model okunamadı","model unavailable")
            .Replace("fiziksel çekirdek","physical cores").Replace("mantıksal işlemci","logical processors")
            .Replace("Mimari   ","Architecture   ").Replace("Takılı RAM","Installed RAM")
            .Replace("Windows toplam belleği","Windows total memory").Replace("RAM okunamadı","Memory unavailable")
            .Replace("Uygulama sürücüsünde","Application drive").Replace("boş alan bilinmiyor","space unknown")
            .Replace("boş alan","free").Replace(" profil."," profile.").Replace("Linux pencere boyutu","Linux window size")
            .Replace("Grafik aygıtı","Display adapter").Replace("Ses aygıtları","Audio devices")
            .Replace("Dengeli","Balanced").Replace("Yüksek","High").Replace("Düşük","Low");
    }
    // Capture the original captions once, so changing languages is reversible.
    public static Action Bind(Control root){
        Action update=delegate{};
        if(root is Button || root is Label || root is Form){
            var original=root.Text;
            update+=()=>root.Text=T(original);
        }
        if(root.AccessibleDescription!=null){
            var original=root.AccessibleDescription;
            update+=()=>root.AccessibleDescription=T(original);
        }
        foreach(Control child in root.Controls)update+=Bind(child);
        return update;
    }
}
