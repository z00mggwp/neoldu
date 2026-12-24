# Hata eklemek / Adding an error

1. `neoldu/errors/<konu>/<ad>.json` dosyası aç (benzer bir dosyayı kopyala).
2. `pattern`: hatayı yakalayan Python düzenli ifadesi. `(?P<name>...)` ile yakaladığını metinde `{name}` olarak kullanabilirsin.
3. `example`: gerçek hata satırı. Loglarındaki kişisel bilgileri sil.
4. `en` ve `tr`: `title` (ne oldu), `why` (neden), `fix` (ne yapmalı). Kısa ve sade yaz. Veri silen bir komut önereceksen bunu açıkça söyle.
5. `python -m unittest discover -s tests -t .`

One file per error. Keep the pattern narrow: a wrong explanation is worse than none.
