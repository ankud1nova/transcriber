# RMS Transcriber

Графическое приложение для преобразования одного или нескольких видео в текст с помощью `faster-whisper`.

## Требования

- Windows 10/11, macOS или Linux;
- 64-битный Python 3.11;
- FFmpeg в `PATH` или установленный через `ffmpeg_downloader`;
- интернет при первой загрузке модели Whisper.

## Установка

Windows PowerShell:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

macOS:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

FFmpeg на macOS удобно установить через Homebrew:

```bash
brew install ffmpeg
```

## Запуск

Windows:

```powershell
python transcriber.py
```

На Windows можно запустить двойным кликом:

```text
run_transcriber.bat
```

macOS:

```bash
python transcriber.py
```

Или:

```bash
./run_transcriber.command
```

## Как пользоваться

1. Нажмите `Выбрать видео`.
2. Выберите одно или несколько видео.
3. Укажите язык: `ru`, `en` или `auto`.
4. Выберите модель. Для первого запуска обычно достаточно `small`.
5. Оставьте режим `CPU`, если аппаратное ускорение не настроено.
6. Нажмите `Начать транскрибацию` и выберите папку для результатов.

Для каждого видео создается UTF-8 файл:

```text
имя_видео_транскрипция.txt
```
