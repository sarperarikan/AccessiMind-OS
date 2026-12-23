# AccessiMind Reader 1.1.0 preview

For the pinned AccessiMind OS Linux runtime only. Close the reader, keep an alternative way to use the terminal, then run the following from the extracted package. Stop if the compatibility check fails.

Yalnızca uyumlu AccessiMind OS Linux sistemi içindir. Terminali başka bir yöntemle kullanabildiğinizden emin olun. Okuyucuyu kapatıp paketi açtığınız klasörde aşağıdaki komutları çalıştırın. Uyumluluk denetimi başarısız olursa durun.

```sh
sudo bash update.sh check
sudo bash update.sh install
```

Restart the reader. Insert+Shift+Alt+P opens the panel, T the tray and M the menu. Navigate with arrows, Enter and Escape. Unavailable shell controls fall back to windows, settings or applications. To remove this patch, close Reader, run `sudo bash update.sh remove` and restart Reader. Removal deletes the three matching modules even if installed previously.

Okuyucuyu yeniden açın. Insert+Shift+Alt ile P paneli, T bildirim alanını, M menüyü açar. Oklarla ilerleyin, Enter ile seçin, Esc ile çıkın. Öğeler alınamazsa pencereler, ayarlar veya uygulamalar listelenir. Kaldırmak için okuyucuyu kapatın, `sudo bash update.sh remove` çalıştırın ve okuyucuyu yeniden açın. Kaldırma, önceden kurulmuş olsa bile aynı üç modülü siler.

GPL-2.0-or-later · AccessiMind Reader · Based on Linda and NVDA
