# Değişiklikler

## Yayımlanmadı

- `dok.py --konusmaci` / `DERS_KAYIT_KONUSMACI=1`: isteğe bağlı `whisperx` ile konuşmacılar ayrılıyor (`K1`, `K2`…; toplantıda `KARSI K1:`). `whisperx` yoksa veya başarısız olursa normal döküm yazılıyor.

## 0.3.0

- `kirp.py`: ekran görüntülerini slayta kırpar ve nottaki bağlantıları günceller.
- `pdf.py`: Markdown notu A4 PDF'e çevirir (yeni bağımlılık: `markdown`).
- README: "Bir ders günü" anlatımı.
- `ders-kayit`: not yazıldıktan sonra onay alıp ekran görüntülerini ve ses kaydını siler.
- `ders-kayit`: nottaki ekran görüntüleri yalnızca slayta kırpılır.
- `canli.py`: kayıt sürerken yeni gelen sesi yazıya döker; ders bitmeden ara not alınabilir.
- `ayikla.py --alan G:Y:X:Y`: tekrar ayıklama yalnızca slayt alanına bakabilir (kamera ve sohbet paneli değişiklikleri sayılmaz).
- `indir.py`: YouTube ve diğer video bağlantılarından döküm (altyazı ya da Whisper) ve ekran görüntüsü.
- Kullanıcının kendi notu (`benim-notum*`) ders ve toplantı notuna katılıyor.

## 0.2.0
- Wayland'da `grim`, `spectacle` veya `gnome-screenshot` ile ekran görüntüsü (`ekran-yakala.sh`).
- Kayıt başlarken tüm ekran alındığı açıkça uyarılıyor.
- `dok.py --model` / `DERS_KAYIT_MODEL`; model indirilemezse CPU'da boşuna yeniden denenmiyor; CPU yeniden denemesi biten dosyaları tekrar dökmüyor.
- `not.py --ai ollama`: uzun dökümde parçalı notlar ikinci geçişle tek nota birleştiriliyor.
- Defter fontları depoyla geliyor (SIL OFL), `setup.sh` ağa çıkmıyor.
- CUDA kütüphaneleri ana sürüm aralığına bağlandı (`>=12,<13`, `>=9,<10`).
- `install.sh`: eksik araçta duruyor (`FORCE=1`), `--kaldir` eklendi.
- CI: ShellCheck, ruff, Wayland testi; Dependabot.
- `CONTRIBUTING.md`, `SECURITY.md`, issue şablonları.
- `requirements.lock` (hash'li); `install.sh` önce onu dener, olmazsa `requirements.txt`'e döner.
- `DERS_KAYIT_MODEL_REVISION` ile model sürümü sabitlenebilir; yankı eşikleri `DERS_KAYIT_YANKI_SN` ve `DERS_KAYIT_YANKI_ORAN` ile ayarlanır.
- CI: Actions commit SHA'sına sabitlendi; gerçek ses/döküm testi haftalık da çalışıyor.
- Ekran görüntüleri artık saate göre çekiliyor: her çekim süresi bir sonrakine eklenip `kare-NNNNN × 10 sn` hesabını kaydırmıyor (uzun kayıtta dakikalarca sapabiliyordu). Yavaş çekimde atlanan numaralar boş bırakılır, zaman damgası doğru kalır.
