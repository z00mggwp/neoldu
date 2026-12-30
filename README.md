# neoldu

[![CI](https://github.com/z00mggwp/neoldu/actions/workflows/ci.yml/badge.svg)](https://github.com/z00mggwp/neoldu/actions/workflows/ci.yml)

**Terminaldeki hata ne diyor? Türkçe anlatır, hiçbir yere göndermez.**
*Explains the error in your terminal, in Turkish or English. Offline.*

```text
$ neoldu -- node server.js
Error: listen EADDRINUSE: address already in use :::3000

● 3000 portu dolu
  Neden: Başka bir program, çoğu zaman bunun açık kalmış eski kopyası, bu portu dinliyor.
  Çözüm: Programı bul (Windows: netstat -ano | findstr :3000, Linux/macOS: lsof -i :3000) ve kapat ya da başka port kullan.
```

## Neden bir tane daha?

- **İnternet ve API anahtarı yok.** Loglarında parola, yol ve şirket kodu olabilir; hiçbiri bilgisayarından çıkmaz.
- **Türkçe.** Dil, sistem ayarından seçilir (`--lang tr` / `--lang en`).
- **Tahmin yürütmez.** Açıklamalar o anda üretilmez, depodaki sabit listeden gelir. Tanımadığı hatada "tanımıyorum" der.

## Kurulum

Python 3.9+ ve git yeterli, başka bağımlılık yok.
`pip` `externally-managed-environment` derse (Ubuntu, Debian, Homebrew) `pip install` yerine `pipx install` kullan.
Windows `neoldu` komutunu bulamazsa `py -m neoldu` yaz.

```bash
pip install git+https://github.com/z00mggwp/neoldu
```

## Kullanım

```bash
neoldu -- npm run dev          # komutu çalıştırır, hata verirse açıklar
npm run build 2>&1 | neoldu    # çıktıyı boru ile ver
neoldu build.log               # kayıtlı bir logu oku
neoldu --json build.log        # sonucu JSON olarak al (editör ve betikler için)
neoldu --list                  # tanıdığı hataları göster
```

`--` ile çalıştırınca komutun çıkış kodu korunur. Komutun çıktısı yakalandığı için soru soran
(etkileşimli) komutlarda `neoldu` kullanma.

## Tanıdığı hatalar

Python, Node ve npm, git ve SSH, kabuk (bash, PowerShell, cmd), Docker, Rust, C# ve ağ. Tam liste: [neoldu/errors/](neoldu/errors).

## Hata eklemek

Her hata `neoldu/errors/` altında tek bir küçük dosya. Kod yazmana gerek yok: [CONTRIBUTING.md](CONTRIBUTING.md).

## In English

`neoldu` ("what happened?") matches your output against a folder of known errors and explains them.
The explanations are fixed text in this repo; nothing is generated when you run it.
No network, no API key, no dependencies. Add an error by adding one JSON file.

## Teşekkürler / Thanks

[@THEclaudi1](https://github.com/THEclaudi1): Rust E0382 ("borrow of moved value"), Python UnicodeDecodeError.

[@Desert-Fox-Rommel](https://github.com/Desert-Fox-Rommel): git "dubious ownership", pip "Microsoft Visual C++ required".

## Lisans

[MIT](LICENSE)
