# not-skills — ders ve toplantıyı kaydet, yazıya dök, not çıkar

[English](README.en.md) · [![test](https://github.com/aliugur1/not-skills/actions/workflows/test.yml/badge.svg)](https://github.com/aliugur1/not-skills/actions/workflows/test.yml)

<img src="docs/tanitim.gif" alt="not-skills tanıtımı" width="720">

<img src="docs/ornek-defter.png" alt="Örnek ders defteri sayfası" width="420">

Online ders, eğitim, webinar veya toplantı sırasında **bilgisayardan çıkan sesi ve ekranı kaydeden**, konuşmayı **yerelde Whisper ile yazıya döken** ve **ekran görüntülü, zaman damgalı ders notu** ile **kareli defter görünümlü PDF** çıkaran [Claude Code](https://claude.com/claude-code) skill'leri; not çıkarma Codex, Gemini ve yerel Ollama modelleriyle de yapılabilir. Türkçe, İngilizce, İspanyolca, Almanca, Rusça, Çince ve Japonca için dil seçeneği var. Zoom, Microsoft Teams ve Google Meet görüşmeleri için ayrı bir toplantı notu özelliği içerir.

**Erken sürüm.** Tek bir Linux bilgisayarında denendi; en uzun deneme 277 dakikalık çevrim içi bir ders.

## Bir ders günü

Ders dört buçuk saat sürecek. Hoca hızlı konuşuyor, slaytlar akıp gidiyor, sen ise hem dinlemeye hem yazmaya çalışıyorsun. Bir noktada ikisinden biri kaybediyor.

Bunun yerine Claude Code'a **"dersi kaydet"** diyorsun. Bilgisayardan çıkan ses kaydedilmeye başlıyor, ekran değiştikçe fotoğraflanıyor. Sen yalnızca dinliyorsun.

Hoca "bu çok önemli" dediğinde `Super+Shift+I` tuşuna basıyorsun; o an notun en başına yazılacak. Bir ara dalıp gidiyorsun ve **"şu ana kadar ne anlatıldı?"** diye soruyorsun: kayıt durmadan, son kısım yazıya dökülüp özetleniyor.

Ders bitiyor. Ses kendi bilgisayarında, Whisper ile yazıya dökülüyor. Ardından Claude dökümü baştan sona okuyup notu çıkarıyor: konu konu anlatım, örnekler, sorular, ödevler; aralarında yalnızca slayta kırpılmış görüntüler. Not kısa geldiyse "daha ayrıntılı yaz" demen yeterli.

Son olarak Claude soruyor: **"Ses kaydını ve görüntüleri sileyim mi?"** Sen onaylamadan hiçbir şey silinmiyor.

Bu akış 12 Aralık 2026'da gerçek bir derste yaşandı: 277 dakika kayıt, 8 dakikada döküm ([ölçümler](#gerçek-bir-derste-denendi)). İlk not fazla kısa çıktı, görüntülerde de tarayıcı çubuğu ve kamera kutuları vardı. "Ayrıntılı yaz" ve "yalnızca slayta kırp" kuralları o günden kaldı.

## Ne yapar?

| Adım | Sonuç |
|---|---|
| **Kaydet** | Hoparlörden çıkan ses; ekran yalnızca değiştiğinde fotoğraflanır |
| **Yazıya dök** | `[00:04:11] ...` biçiminde zaman damgalı döküm, ses bilgisayardan çıkmadan |
| **Ara not** | Kayıt sürerken "ne anlatıldı?" sorusuna yalnızca yeni kısmı dökerek cevap |
| **Not çıkar** | Önemli yerler, konu konu ayrıntılı not, kendini sına soruları |
| **Araştır** | Ayrı dosyada internet kaynakları; derste söylenenle karışmaz |
| **Defter yap** | Tahta / slayt görüntülü A4 PDF |

## İşaretle ve tek tuşla kayıt

```bash
~/.claude/skills/ders-kayit/scripts/kisayol.sh            # GNOME kısayollarını ekler
~/.claude/skills/ders-kayit/scripts/kisayol.sh --kaldir   # geri alır
```

| Kısayol | Ne yapar |
|---|---|
| `Super+Shift+K` | Kaydı başlatır, tekrar basınca durdurur. Görüntü yalnızca o an öndeki pencereden alınır |
| `Super+Shift+I` | O anı "önemli" diye işaretler; notta en başta çıkar |

GNOME dışındaki masaüstlerinde `ac-kapat.sh` ve `isaretle.sh` betiklerini kendi kısayoluna bağla.

## Ders sürerken ara not

```bash
~/.claude/skills/ders-kayit/scripts/canli.py --dil tr
```

Son çağrıdan beri gelen sesi yazıya döker ve basar; kayıt etkilenmez. Claude Code içinde "şu ana kadar ne anlatıldı" demen yeterli.

## PDF ve slayt kırpma

```bash
cd ~/.claude/skills/ders-kayit/scripts
./kirp.py 790:580:292:257 ~/dersler/<ders>/kareler-*/kare-00643.jpg   # yalnızca slayt kalır, not güncellenir
./pdf.py ~/dersler/<ders>                                             # not*.md -> A4 PDF
```

`kirp.py` slaydın yerini kendisi bulmaz: `G:Y:X:Y` kutusunu verirsin (Claude Code içinde Claude bir kareye bakıp seçer). `pdf.py` için Chrome veya Chromium gerekir.

## Kendi notunu ekle

Derste kendin de not tuttuysan ders klasörüne `benim-notum.md` (ya da `.txt`) olarak koy; not çıkarılırken her maddesi "kendi notum" diye işaretlenip katılır, dökümle çelişen yer iki haliyle yazılır. Claude Code içinde "notuma ekle: ..." demen veya el yazısı fotoğrafı / PDF vermen de yeter; fotoğraf ve PDF'i `not.py` okumaz, yalnızca ajan okur.

## YouTube linkinden not

```bash
~/.claude/skills/ders-kayit/scripts/indir.py https://www.youtube.com/watch?v=...
```

Videoyu (en fazla 720p) ders klasörüne indirir, videonun altyazısı varsa döküm olarak onu kullanır (yoksa Whisper), değişen kareleri ayıklar; sonrası normal not akışı. Claude Code içinde "şu videodan not çıkar: <link>" demen yeterli. Güncel `yt-dlp` (`pipx install 'yt-dlp[default]'`) ve YouTube için `deno` ya da `node` gerekir. İndirdiğin içeriğin kullanım koşullarına ve telifine uy.

## Ders bitince ve sonrasında

- Kaydı durdurunca döküm kendiliğinden başlar, bitince bildirim gelir (`--dokme` kapatır, dil kendiliğinden algılanır, `--dil en` ile sabitleyebilirsin).
- Kaydın dili ne olursa olsun not istediğin dilde çıkar: İngilizce videodan Türkçe not için "notu Türkçe çıkar" demen yeterli.
- Birbirinin tekrarı olan ekran görüntüleri `elenen/` klasörüne ayrılır; bu adımda hiçbir şey silinmez. Kamera veya sohbet paneli yüzünden aynı slayt tekrar tekrar kalıyorsa `ayikla.py <kareler> --alan G:Y:X:Y` yalnızca slayt alanını karşılaştırır.
- Toplantı dökümünde olası yankılar `[OLASI YANKI]` etiketiyle işaretlenir ve satırlar korunur.

```bash
cd ~/.claude/skills/ders-kayit/scripts
./ara.py ikili arama                   # bütün derslerde ara
./not.py ~/dersler/<ders> --tur kart   # Anki kartları (kartlar.csv)
./not.py --son 7                       # bugün dahil son 7 takvim günü
```

## Kayıt nasıl çalışır?

Mikrofonla odayı dinlemez, toplantıya bot sokmaz. PipeWire'ın hoparlör çıkışını (monitor) doğrudan kaydeder:

- Zoom, Meet, Teams, YouTube veya ders portalı fark etmez; sesi duyuyorsan kaydedilir.
- Kulaklık takılıyken de çalışır, ortam gürültüsü girmez.
- **Senin sesin (mikrofon) varsayılan olarak kaydedilmez**; toplantı için `--mikrofon` ile açılır.
- Ses 16 kHz mono tutulur: saatte yaklaşık 115 MB.
- Kayıt süreci zorla kapansa bile o ana kadarki ses okunabilir.
- Ders boyunca bilgisayarın uykuya geçmesi engellenir.
- `kaydet.sh <ad> --sure 60`: 60 dakika sonra kayıt kendiliğinden durur ve döküm başlar. Video bitince otomatik açılan sonraki videonun kayda girmesini önler. Süre vermezsen (kısayol dahil) kayıt sen durdurana kadar sürer.
- 45. saniyede ses yoksa uyarı verir; boş kaydı ders bitince fark etmezsin.
- Ekran 10 saniyede bir kontrol edilir. Varsayılan **tüm ekrandır** (bildirim ve şifreler dahil; kayıt başlarken bu uyarı yazılır); `--pencere` yalnızca öndeki ders penceresini alır (üstü başka pencereyle kapalı olsa da), `--ekransiz` kapatır. Simge durumuna küçültülen pencere çekilemez; aynı penceredeki başka sekme çekilir.

## Toplantı notu (isteğe bağlı)

`toplanti-notu` skill'i Zoom, Teams, Meet veya herhangi bir görüşme uygulamasında çalışır; toplantıya bot katılmaz.

```bash
kaydet.sh haftalik --mikrofon --ekransiz                 # karşı taraf + senin sesin
dok.py ~/dersler/*haftalik/kayit-*.wav --dil en          # satırlar BEN: / KARSI:
not.py ~/dersler/*haftalik --tur toplanti --dil tr       # kararlar, yapılacaklar
```

Kulaklık kullan: hoparlörden dinlersen karşı tarafın sesi mikrofona da girer. Uygulamada "sessize al" mikrofon kaydını durdurmaz.

## Diller

| Kod | Dil |
|---|---|
| `tr` | Türkçe (varsayılan) |
| `en` | İngilizce |
| `es` | İspanyolca |
| `de` | Almanca |
| `ru` | Rusça |
| `zh` | Çince |
| `ja` | Japonca |

`dok.py --dil` kaydın dilini (`auto` da var), `not.py --dil` notun dilini seçer; ikisi farklı olabilir. Dili biliyorsan `auto` yerine yaz. `en`, `es`, `de` kısa sentez sesle denendi; `ru`, `zh`, `ja` gerçek konuşmayla henüz denenmedi. Betiklerin ekran mesajları Türkçedir. Çince ve Japonca PDF için Noto CJK fontları gerekir.

Not hazır olunca Claude, onayını alarak ekran görüntülerini ve ses kaydını siler; not, kırpılmış slaytlar ve döküm kalır.

## Gerçek bir derste denendi

12 Aralık 2026'da çevrim içi, Türkçe bir ders (Zoom, tarayıcıda) baştan sona kaydedildi ve nota çevrildi.

| Ölçüm | Değer |
|---|---|
| Kayıt süresi | 277 dakika (4 saat 37 dakika) |
| Ekran görüntüsü | 1635 çekildi (10 sn'de bir), tekrarlar ayıklanınca 730 kaldı, notta 11'i kullanıldı |
| Döküm | faster-whisper `large-v3-turbo`, RTX 4050 Laptop (6 GB); yaklaşık 8 dakika, 6248 satır |
| Not | yaklaşık 6700 kelime, yalnızca slayta kırpılmış 11 görselle |

**Yapay zekâ token'ı** (Claude Code, `claude-sonnet-5-5`; döküm yerelde olduğu için token harcamaz):

| İş | Çıktı | Yeni girdi | Önbellekten okunan |
|---|---|---|---|
| Kaydı yönetmek ve notu yazmak | yaklaşık 71 bin | yaklaşık 278 bin | yaklaşık 9,6 milyon |
| Ders sırasında skill geliştirmek (ayrı) | yaklaşık 11 bin | yaklaşık 23 bin | yaklaşık 1,2 milyon |

Sayılar oturum kaydından toplandı. Ders boyunca sorulan durum soruları, ara not ve ilk (kısa kalan) not taslağı da ilk satırda. "Önbellekten okunan", her adımda uzun sohbetin yeniden okunmasıdır ve yeni sohbette çok daha düşük olur. Arka planda çalışan eklentilerin harcaması sayılmadı.

## Kurulum

```bash
git clone https://github.com/aliugur1/not-skills.git
cd not-skills
./install.sh          # NVIDIA yoksa veya CPU yeterliyse: NO_GPU=1 ./install.sh
```

İlk dökümde Whisper `large-v3-turbo` modeli indirilir (yaklaşık 1,6 GB). GPU kütüphaneleriyle kurulum yaklaşık 2,5 GB yer tutar. Yavaş bilgisayarda daha küçük model için `dok.py --model small` ya da `DERS_KAYIT_MODEL=small` kullan. Araçlar eksikse `install.sh` durur (`FORCE=1 ./install.sh` yine de kurar); güncellemek için yeniden çalıştır, kaldırmak için `./install.sh --kaldir` (kayıtların kalır). Bağımlılıklar `requirements.lock` ile hash'li kurulur (olmazsa `requirements.txt`). `DERS_KAYIT_MODEL_REVISION` modelin Hugging Face sürümünü sabitler. Toplantıda konuşmacıları ayırmak için (isteğe bağlı): `uv tool install whisperx`, Hugging Face'te `pyannote/speaker-diarization-community-1` modelinin koşullarını kabul et, `HF_TOKEN` ortam değişkenini tanımla ve `dok.py --konusmaci` ya da `DERS_KAYIT_KONUSMACI=1` kullan (yaklaşık 7 GB ek kurulum). Toplantıdaki `[OLASI YANKI]` eşiği `DERS_KAYIT_YANKI_SN` (varsayılan 3) ve `DERS_KAYIT_YANKI_ORAN` (0.8) ile ayarlanır.

Neyin çalışıp neyin eksik olduğunu görmek için (hiçbir şey kaydetmez):

```bash
~/.claude/skills/ders-kayit/scripts/kontrol.sh
```

## Kullanım

Claude Code içinde:

- "dersi kaydet, adı python-egitimi"
- "şunu çek" (anlık ekran görüntüsünü aktif oturumun klasörüne kaydeder)
- "ders bitti, notu çıkar"
- "bu videodan ders notu çıkar: ~/Videolar/ders1.mp4"
- "bu nottan defter yap"

Claude olmadan da kayıt ve döküm alabilirsin:

```bash
~/.claude/skills/ders-kayit/scripts/kaydet.sh python-egitimi      # Ctrl+C ile bitir
~/.claude/skills/ders-kayit/scripts/dok.py ~/dersler/*python*/kayit-*.wav
```

Çıktılar `~/dersler/<tarih>-<ad>/` altındadır (`DERS_KAYIT_ROOT=/yol` ile başka klasöre alınır; tüm betikler aynı değişkeni okur).

## Diğer yapay zekâlar

Kayıt ve döküm hiçbir yapay zekâ aracına bağlı değildir. Notu istediğinle çıkarabilirsin:

```bash
cd ~/.claude/skills/ders-kayit/scripts
./not.py ~/dersler/2026-01-01-ders --ai claude     # varsayılan
./not.py ~/dersler/2026-01-01-ders --ai codex
./not.py ~/dersler/2026-01-01-ders --ai gemini
./not.py ~/dersler/2026-01-01-ders --ai ollama --model <model-adi>   # tamamen yerel
```

Önce ilgili aracın kurulu ve giriş yapılmış olması gerekir. Sonuç `not-<araç>.md` dosyasına yazılır.

- `not.py` yalnızca döküm metnini işler: ekran görüntülerine bakmaz ve internet araştırması istemez. Bunlar için skill'i bir ajan içinde kullan.
- `claude`, `codex` ve `gemini` döküm metnini ilgili şirkete gönderir. `ollama` bilgisayarında kalır, ancak küçük modeller Türkçede hata yapabilir ve ayrıntı uydurabilir.
- `install.sh`, Codex veya Gemini CLI kuruluysa skill'leri `~/.agents/skills` altına da bağlar. Skill'ler ajan içinde yalnızca Claude Code ile denendi.

## Gereksinimler

- Linux + PipeWire (`pw-record`), systemd, `flock` (util-linux)
- Ekran görüntüsü için **X11**; **Wayland**'da `grim` (wlroots), `spectacle` (KDE) veya `gnome-screenshot` (GNOME) kuruluysa tüm ekran alınır, hiçbiri yoksa yalnızca ses kaydedilir. `--pencere` yalnızca X11'de çalışır ve `xprop` (x11-utils) ister. Wayland yolu sahte araçla test edildi; gerçek bir Wayland masaüstünde denenmedi
- Bildirimler için `notify-send` (libnotify-bin), isteğe bağlı; Debian/Ubuntu'da `python3-venv`
- `ffmpeg`, `python3` (venv), `curl`
- Defter PDF'i için `google-chrome` ve `pdfinfo` (poppler-utils); fontlar (Kalam, Caveat, SIL OFL) depoyla gelir, ağ gerekmez
- İsteğe bağlı: NVIDIA ekran kartı (CPU ile de çalışır, yavaştır)

Windows ve macOS desteklenmiyor.

## Sınırlar

- Döküm hatasız değildir; özel adlar ve teknik terimler yanlış yazılabilir.
- Tahtada gösterilip söylenmeyen şeyler yalnızca ekran görüntüsünde kalır.
- Not ve araştırma Claude tarafından üretilir; sınava girmeden kontrol et.
- Ses yerelde yazıya dökülür, ancak not çıkarırken döküm ve bakılan görüntüler Claude'a gönderilir.

## İzin ve telif

Kayıt almadan önce konuşanın veya kurumun iznini al; toplantıda katılımcılar kaydı bilmeli. Kayıtlar, görüntüler ve notlar kişisel çalışma içindir. Başkasının ders içeriğini paylaşma. Sorumluluk kullanıcıdadır.

## Testler

```bash
python3 -m unittest discover -s tests
tests/test_kaydet.sh
tests/test_kisayol.sh
tests/test_bitir.sh
tests/test_pencere.sh
tests/test_wayland.sh
tests/test_kareler.sh
bash tests/test_pdf.sh
```

Yukarıdaki hızlı testler model indirmez ve ses kaydetmez. PDF testi Chrome veya Chromium ve Poppler kullanarak tek sayfalık bir defterin sayfa sayısını ve metnini doğrular.

Gerçek ses ve döküm akışını sınamak için GitHub Actions'ta **test** iş akışını **Run workflow** ile başlat. Yerelde PipeWire, WirePlumber, `dbus-run-session` ve Flite destekli FFmpeg kuruluysa şu komutu kullan:

```bash
bash tests/test_e2e.sh
```

Test, ayrı bir PipeWire oturumunda sentetik konuşma kaydeder ve otomatik dökümde beklenen kelimeleri arar. Varsayılan kurulumdaki Whisper ortamını kullanır. Başka bir sanal ortamı komuta argüman olarak verebilirsin. Model önbellekte yoksa ilk çalıştırmada indirilir.

## Katkı

Herkes geliştirebilir: fork'la, dal aç, pull request gönder. Hata ve fikirler için issue aç. İşe yarayacak başlıklar:

- Wayland'da gerçek masaüstünde deneme (GNOME, KDE, Sway) ve `--pencere` desteği
- Windows ve macOS'ta kayıt
- Toplantıda konuşmacıları ayırma
- Farklı bilgisayarlarda ve 1 saatten uzun kayıtlarda deneme, hata bildirimi
- Rusça, Çince, Japonca için gerçek kayıtla deneme
- Betik mesajlarının diğer dillere çevrilmesi

Kayıt, ses dosyası veya başkasının ders içeriğini issue ya da PR'a ekleme.

## Lisans

MIT
