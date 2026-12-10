# Değişiklikler

## Yayımlanmadı
- Wayland'da `grim`, `spectacle` veya `gnome-screenshot` ile ekran görüntüsü (`ekran-yakala.sh`).
- Kayıt başlarken tüm ekran alındığı açıkça uyarılıyor.
- `dok.py --model` / `DERS_KAYIT_MODEL`; model indirilemezse CPU'da boşuna yeniden denenmiyor; CPU yeniden denemesi biten dosyaları tekrar dökmüyor.
- `not.py --ai ollama`: uzun dökümde parçalı notlar ikinci geçişle tek nota birleştiriliyor.
- Defter fontları depoyla geliyor (SIL OFL), `setup.sh` ağa çıkmıyor.
- CUDA kütüphaneleri ana sürüm aralığına bağlandı (`>=12,<13`, `>=9,<10`).
- `install.sh`: eksik araçta duruyor (`FORCE=1`), `--kaldir` eklendi.
- CI: ShellCheck, ruff, Wayland testi; Dependabot.
- `CONTRIBUTING.md`, `SECURITY.md`, issue şablonları.
