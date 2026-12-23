# SPDX-License-Identifier: GPL-2.0-or-later
"""Offline help. Reuse the live gesture labels and default actions."""
from .profiles import GESTURES, ACTIONS


def chapters(tr):
    i = 1 if tr else 0
    gestures = "\n".join(f"{label[i]} — {ACTIONS[key][i]}" for key,label in GESTURES.items())
    if tr:
        return [
            ("Başlarken", "TouchWiz, AccessiMind Okuyucu’nun dokunmatik yüzeyle gezinme özelliğidir. "
             "Tercihler > Ayarlar > TouchWiz yolunu izleyin veya Insert+Shift+Alt+J tuşlarına basın. "
             "Dokunmatik yüzey komutlarını açın. Uygula değişiklikleri kaydeder. Tamam ayrıca pencereyi kapatır. "
             "İptal, son uygulamadan sonraki değişiklikleri atar.\n\n"
             "Bu kılavuzda bölüm seçmek için ok tuşlarını, metne geçmek için Tab, geri dönmek için Shift+Tab kullanın. "
             "Metni oklarla okuyabilir, Ctrl+A ve Ctrl+C ile kopyalayabilirsiniz. Escape kılavuzu kapatır."),
            ("Varsayılan hareketler", gestures + "\n\nÜst ve alt kenar hareketlerini iki parmağınızla aynı kenarda yapın. "
             "OpenDive için uygulamanın kurulu olması gerekir."),
            ("Rotor ve klavye", "Rotor, hangi tür öğeler arasında gezineceğinizi belirler. İki parmağınızı çevirip kaldırın. "
             "Örneğin Başlık türünü duyana kadar tekrarlayın. Bir parmakla sağa veya sola kaydırın. "
             "Seçilen öğeyi etkinleştirmek için iki kez dokunun.\n\n"
             "Insert+Shift+Alt ile aşağı ve yukarı ok türü değiştirir. Sağ ve sol ok sonraki ve önceki öğeye geçer. "
             "Enter seçilen öğeyi etkinleştirir. Bu tuşlara aynı üç tuşu basılı tutarak basın. "
             "Insert+Shift+Alt+W dokunmatik yüzey komutlarını açar veya kapatır. İşaretçi takibi Fare ayarlarından yönetilir."),
            ("Hareket atama", "Insert+Shift+Alt+J ile ayarları açın. Tab ile profil, hareket ve eylem alanlarına geçin. "
             "Seçenekleri oklarla değiştirin. Örneğin Tüm uygulamalar profilinde Dört parmakla dokun için Odağı oku seçin. "
             "Uygula ile kaydedin. Uygulama profili genel ayara göre önceliklidir. "
             "Varsayılanı kullan seçili atamayı kaldırır. Devre dışı yalnızca o hareketi kapatır."),
            ("Windows ve fiziksel Linux", "Windows panelinde varsayılan Alt+Shift+G denetimi Linux’a, Windows+Shift+G Windows’a verir. "
             "Hassas dokunmatik yüzey temasları yalnızca tam aktarım sırasında iletilir. Windows’ta NVDA TouchWiz etkinse önce onun dokunmatik yüzey dolaşımını kapatın. "
             "Panelde kısayolları değiştirdiyseniz kendi tuşlarınızı kullanın.\n\n"
             "Fiziksel Linux’ta etkin yerel oturum ve okunabilir çoklu dokunmatik yüzey gerekir. Sistem hareketleri de çalışabilir. "
             "Yanıt alamazsanız yüzeyi bağlayıp Insert+Shift+Alt+W ile yeniden deneyin veya klavye komutlarını kullanın."),
        ]
    return [
        ("Getting started", "TouchWiz provides touchpad navigation in AccessiMind Reader. "
         "Open Preferences > Settings > TouchWiz or press Insert+Shift+Alt+J. Enable touchpad commands. "
         "Apply saves your changes. OK also closes settings. Cancel discards changes made since the last Apply.\n\n"
         "Use the arrows to choose a section, Tab to read the text and Shift+Tab to return. "
         "Read with the arrow keys or copy with Ctrl+A and Ctrl+C. Escape closes the guide."),
        ("Default gestures", gestures + "\n\nFor edge gestures, place both fingers along the same edge. "
         "OpenDive must be installed to launch it."),
        ("Rotor and keyboard", "The rotor selects the type of item to navigate. Rotate two fingers and lift them. "
         "For example, repeat until you hear Heading. Swipe right or left with one finger to move between headings. "
         "Double-tap to activate the selected item.\n\n"
         "Hold Insert+Shift+Alt and press Down or Up to change the type, Right or Left to move to the next or previous item, "
         "or Enter to activate it. Insert+Shift+Alt+W toggles touchpad commands. Pointer tracking is controlled in Mouse settings."),
        ("Assigning gestures", "Press Insert+Shift+Alt+J. Tab through Profile, Gesture and Action. Use the arrows to select a value. "
         "For example, select All applications, Four fingers, tap and Report focus. Press Apply to save. "
         "Application profiles override global assignments. Use default removes an assignment. Disabled turns off just that gesture."),
        ("Windows and native Linux", "In the Windows panel, Alt+Shift+G transfers control to Linux and Windows+Shift+G returns it to Windows by default. "
         "Precision Touchpad contacts are sent only during full capture. If NVDA TouchWiz is active on Windows, turn off its touchpad navigation first. "
         "Use your own shortcuts if you changed them in the panel.\n\n"
         "Native Linux requires an active local session and a readable multitouch pad. System gestures may also respond. "
         "If there is no response, connect the pad and retry using Insert+Shift+Alt+W or use the keyboard commands."),
    ]
