# ders-skills — dersi kaydet, yazıya dök, defter yap

Online ders, eğitim, webinar veya toplantı sırasında **bilgisayardan çıkan sesi ve ekranı kaydeden**, konuşmayı **yerelde Whisper ile yazıya döken** ve **ekran görüntülü, zaman damgalı ders notu** ile **kareli defter görünümlü PDF** çıkaran [Claude Code](https://claude.com/claude-code) skill'leri; not çıkarma Codex, Gemini ve yerel Ollama modelleriyle de yapılabilir. Türkçe dersler için yazıldı.

> **English:** Claude Code skills that record a lecture or meeting (system audio + screen), transcribe it locally with faster-whisper, and turn it into detailed, timestamped notes and a handwritten-style study PDF. Written for Turkish; Linux only.

**Erken sürüm.** Tek bir bilgisayarda, kısa kayıtlarla denendi.

## Ne yapar?

| Adım | Sonuç |
|---|---|
| **Kaydet** | Hoparlörden çıkan ses; ekran yalnızca değiştiğinde fotoğraflanır |
| **Yazıya dök** | `[00:04:11] ...` biçiminde zaman damgalı döküm, ses bilgisayardan çıkmadan |
| **Not çıkar** | Önemli yerler, konu konu ayrıntılı not, kendini sına soruları |
| **Araştır** | Ayrı dosyada internet kaynakları; derste söylenenle karışmaz |
| **Defter yap** | Tahta / slayt görüntülü A4 PDF |

## Kayıt nasıl çalışır?

Mikrofonla odayı dinlemez, toplantıya bot sokmaz. PipeWire'ın hoparlör çıkışını (monitor) doğrudan kaydeder:

- Zoom, Meet, Teams, YouTube veya ders portalı fark etmez; sesi duyuyorsan kaydedilir.
- Kulaklık takılıyken de çalışır, ortam gürültüsü girmez.
- **Senin sesin (mikrofon) kaydedilmez.**
- Ses 16 kHz mono tutulur: saatte yaklaşık 115 MB.
- Ders boyunca bilgisayarın uykuya geçmesi engellenir.
- 45. saniyede ses yoksa uyarı verir; boş kaydı ders bitince fark etmezsin.
- Ekran 10 saniyede bir kontrol edilir, görüntü belirgin değiştiyse kaydedilir. **Tüm ekran alınır**; `--ekransiz` ile kapatılır.

## Kurulum

```bash
git clone https://github.com/aliugur1/ders-skills.git
cd ders-skills
./install.sh          # NVIDIA yoksa veya CPU yeterliyse: NO_GPU=1 ./install.sh
```

İlk dökümde Whisper `large-v3-turbo` modeli indirilir (yaklaşık 1,6 GB). GPU kütüphaneleriyle kurulum yaklaşık 2,5 GB yer tutar.

## Kullanım

Claude Code içinde:

- "dersi kaydet, adı python-egitimi"
- "şunu çek" (anlık ekran görüntüsü)
- "ders bitti, notu çıkar"
- "bu videodan ders notu çıkar: ~/Videolar/ders1.mp4"
- "bu nottan defter yap"

Claude olmadan da kayıt ve döküm alabilirsin:

```bash
~/.claude/skills/ders-kayit/scripts/kaydet.sh python-egitimi      # Ctrl+C ile bitir
~/.claude/skills/ders-kayit/scripts/dok.py ~/dersler/*python*/kayit-*.wav
```

Çıktılar `~/dersler/<tarih>-<ad>/` altındadır.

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

- Linux + PipeWire (`pw-record`), systemd
- Ekran görüntüsü için **X11** (Wayland'da çalışmaz; `--ekransiz` kullan)
- `ffmpeg`, `python3` (venv), `curl`
- Defter PDF'i için `google-chrome` ve `pdfinfo` (poppler-utils); fontlar ilk derlemede indirilir
- İsteğe bağlı: NVIDIA ekran kartı (CPU ile de çalışır, yavaştır)

Windows ve macOS desteklenmiyor.

## Sınırlar

- Döküm hatasız değildir; özel adlar ve teknik terimler yanlış yazılabilir.
- Tahtada gösterilip söylenmeyen şeyler yalnızca ekran görüntüsünde kalır.
- Not ve araştırma Claude tarafından üretilir; sınava girmeden kontrol et.
- Ses yerelde yazıya dökülür, ancak not çıkarırken döküm ve bakılan görüntüler Claude'a gönderilir.

## İzin ve telif

Kayıt almadan önce konuşanın veya kurumun iznini al; toplantıda katılımcılar kaydı bilmeli. Kayıtlar, görüntüler ve notlar kişisel çalışma içindir. Başkasının ders içeriğini paylaşma. Sorumluluk kullanıcıdadır.

## Katkı

Herkes geliştirebilir: fork'la, dal aç, pull request gönder. Hata ve fikirler için issue aç. İşe yarayacak başlıklar:

- Wayland'da ekran görüntüsü
- Windows ve macOS'ta kayıt
- Mikrofonu da kaydetme seçeneği (toplantılar için)
- Uzun (1 saat ve üzeri) kayıtlarda deneme ve hata bildirimi
- Başka dillerde ders desteği ve not şablonları

Kayıt, ses dosyası veya başkasının ders içeriğini issue ya da PR'a ekleme.

## Lisans

MIT
