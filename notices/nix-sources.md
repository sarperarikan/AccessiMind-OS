# Reader dependency inventory

[Machine-readable graph](nix-sources.json) for the AccessiMind OS 1.4 TTS Linux image, derived from the packaged Reader path list and the original Nix store database.

* **Runtime.** All 602 listed paths include the hash and size of their Nix archive (NAR). For 310 paths the matched local derivation agrees with the recorded producer. Another 290 have a locally available derivation with the exact same output path but a different recorded producer. Both identifiers are shown. The two direct inputs are strip.sh and Cargo.lock.
* **Build inputs.** Follow the derivation field into the 5,184-entry graph, then recursively follow inputs and inputSources. The inputs array records NAR hashes for 642 source paths. These include scripts and patches.
* **Fetches.** All 2,406 fixed-output derivations include expected hashes. The 2,383 with URL lists include Nix mirror references. The remaining 23 include generated dependency bundles. URLs and hashes are recorded from the build metadata. Remote availability was not tested.
* **Limits.** Only 50 fixed-output paths were present in the inspected local store. The graph is a dependency index and does not supply all corresponding source files. For the modified Reader source and notices see `/usr/share/doc/accessimind-os/` in the image.

## Türkçe

[Bağımlılık dizini](nix-sources.json) Linux 1.4 TTS kalıbındaki okuyucunun 602 çalışma zamanı yolunu, 5.184 derleme tarifini ve 642 kaynak girdisini kapsar. 310 yolun kayıtlı ve yerel üreticileri aynıdır. 290 yol için aynı çıktıyı tanımlayan farklı bir yerel tarif bulundu. İki girdi doğrudan kaynak dosyasıdır.

Sabit çıktılı 2.406 tarifin tamamında beklenen özet değerleri, 2.383 tarifte indirme adresleri bulunur. Yalnızca 50 sabit çıktı yerel depoda mevcuttu. Uzak adreslerin erişilebilirliği doğrulanmadı. Bu dizin bütün kaynak dosyalarını içermez. Değiştirilmiş okuyucunun kaynakları ve lisans bilgileri kalıptaki `/usr/share/doc/accessimind-os/` dizinindedir.
