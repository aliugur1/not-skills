# Katkı / Contributing

Pull request ve issue açabilirsin. Büyük bir değişiklikten önce issue açıp konuşmak işi kolaylaştırır.

```bash
python3 -m unittest discover -s tests          # model ve ses gerekmez
for t in kaydet kisayol bitir pencere wayland kareler; do tests/test_$t.sh; done
bash tests/test_pdf.sh                          # Chrome/Chromium + poppler-utils
ruff check .                                    # ruff.toml
shellcheck -S warning -x install.sh tests/*.sh skills/*/scripts/*.sh
```

- Betik mesajları Türkçe, kod yorumları İngilizcedir.
- Değişiklik yeni davranış getiriyorsa test ekle ve `CHANGELOG.md`'ye yaz.
- Kayıt, ses dosyası, ekran görüntüsü veya başkasının ders içeriğini issue/PR'a ekleme.
- Gerçek ses ve döküm testi (`tests/test_e2e.sh`) Actions'ta elle başlatılır (**test** → *Run workflow*).
