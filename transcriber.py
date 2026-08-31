import os
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import threading
import tempfile
import subprocess
import time
import shutil

# Для транскрибации
from faster_whisper import WhisperModel


class VideoTranscriberGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Нежный транскрибатор")
        self.root.geometry("760x640")
        self.root.resizable(True, True)
        self.colors = {
            "bg": "#FFF4FA",
            "panel": "#FFE4F1",
            "panel_light": "#FFF9FC",
            "accent": "#FFD1E5",
            "accent_dark": "#C93D82",
            "secondary": "#E6CCFF",
            "text": "#4A2B3A",
            "muted": "#8A6676",
            "log": "#FFFDFE",
            "border": "#F4BDD6",
        }
        self.root.configure(bg=self.colors["bg"])
        self.cute_cursor = self.get_supported_cursor(["heart", "star", "diamond_cross", "hand2", "arrow"])
        
        # Переменные
        self.video_paths = []
        self.video_path = None
        self.audio_path = None
        self.is_processing = False
        self.model = None
        self.processing_start_time = None
        self.output_dir = None
        self.ffmpeg_cmd = None
        
        # Настройка интерфейса
        self.setup_ui()
        
    def setup_ui(self):
        """Создание интерфейса"""
        bg = self.colors["bg"]
        panel = self.colors["panel"]
        panel_light = self.colors["panel_light"]
        accent = self.colors["accent"]
        accent_dark = self.colors["accent_dark"]
        secondary = self.colors["secondary"]
        text = self.colors["text"]
        muted = self.colors["muted"]
        
        # Заголовок
        title = tk.Label(
            self.root,
            text="Видео в текст",
            font=("Arial", 22, "bold"),
            bg=bg,
            fg=accent_dark,
            pady=8,
        )
        title.pack(pady=(12, 0))

        subtitle = tk.Label(
            self.root,
            text="Выбери одно или несколько видео, а я сохраню транскрипцию для каждого",
            font=("Arial", 11),
            bg=bg,
            fg=muted,
        )
        subtitle.pack(pady=(0, 12))
        
        # Рамка для выбора файла
        file_frame = tk.Frame(self.root, bg=panel, padx=14, pady=14)
        file_frame.pack(fill="x", padx=22, pady=(0, 12))
        
        self.file_label = tk.Label(file_frame, text="Файл не выбран", 
                                   font=("Arial", 11), fg=muted, bg=panel)
        self.file_label.pack(side="left", fill="x", expand=True)
        
        select_btn = tk.Button(file_frame, text="Выбрать видео",
                              command=self.select_video,
                              bg=accent, fg=text, activebackground="#FFC0DD",
                              activeforeground=text, disabledforeground=muted,
                              relief="flat", highlightthickness=1,
                              highlightbackground="#F0A9C8",
                              font=("Arial", 11, "bold"), padx=20, pady=8,
                              cursor=self.cute_cursor)
        select_btn.pack(side="right", padx=(10, 0))
        
        # Рамка для настроек
        settings_frame = tk.LabelFrame(self.root, text="Настройки", 
                                      font=("Arial", 12, "bold"), pady=10,
                                      bg=panel_light, fg=accent_dark,
                                      labelanchor="n", bd=1, relief="solid")
        settings_frame.pack(fill="x", padx=22, pady=(0, 12))
        
        # Язык
        lang_frame = tk.Frame(settings_frame, bg=panel_light)
        lang_frame.pack(fill="x", padx=10, pady=5)
        
        tk.Label(lang_frame, text="Язык:", font=("Arial", 10, "bold"), bg=panel_light, fg=text).pack(side="left", padx=(0, 10))
        
        self.language_var = tk.StringVar(value="ru")
        lang_menu = tk.OptionMenu(lang_frame, self.language_var, 
                                 "ru", "en", "auto")
        lang_menu.config(width=10, bg="#FFEAF4", fg=text, activebackground="#FFD7EA", relief="flat")
        lang_menu.pack(side="left")
        
        # Модель
        model_frame = tk.Frame(settings_frame, bg=panel_light)
        model_frame.pack(fill="x", padx=10, pady=5)
        
        tk.Label(model_frame, text="Модель:", font=("Arial", 10, "bold"), bg=panel_light, fg=text).pack(side="left", padx=(0, 10))
        
        self.model_var = tk.StringVar(value="small")
        model_menu = tk.OptionMenu(model_frame, self.model_var,
                                  "tiny", "base", "small", "medium", "large")
        model_menu.config(width=10, bg="#FFEAF4", fg=text, activebackground="#FFD7EA", relief="flat")
        model_menu.pack(side="left")
        
        tk.Label(model_frame, text="(small - оптимально)", 
                font=("Arial", 9), fg=muted, bg=panel_light).pack(side="left", padx=(10, 0))

        # Процессор
        device_frame = tk.Frame(settings_frame, bg=panel_light)
        device_frame.pack(fill="x", padx=10, pady=5)

        tk.Label(device_frame, text="Обработка:", font=("Arial", 10, "bold"), bg=panel_light, fg=text).pack(side="left", padx=(0, 10))

        self.device_var = tk.StringVar(value="CPU")
        device_menu = tk.OptionMenu(device_frame, self.device_var, "CPU", "Авто / видеокарта Mac")
        device_menu.config(width=22, bg="#FFEAF4", fg=text, activebackground="#FFD7EA", relief="flat")
        device_menu.pack(side="left")

        tk.Label(device_frame, text="если ускорение недоступно, будет CPU", 
                font=("Arial", 9), fg=muted, bg=panel_light).pack(side="left", padx=(10, 0))
        
        # Кнопка запуска
        self.process_btn = tk.Button(self.root, text="Начать транскрибацию", 
                                    command=self.start_processing,
                                    bg=accent, fg=text, 
                                    activebackground="#FFC0DD",
                                    activeforeground=text,
                                    disabledforeground=muted,
                                    relief="flat", cursor=self.cute_cursor,
                                    highlightthickness=1,
                                    highlightbackground="#F0A9C8",
                                    font=("Arial", 13, "bold"),
                                    padx=34, pady=12)
        self.process_btn.pack(pady=10)
        
        # Прогресс
        self.progress_label = tk.Label(self.root, text="Готов к работе", 
                                      font=("Arial", 10, "bold"),
                                      bg=bg, fg=secondary)
        self.progress_label.pack(pady=5)

        progress_frame = tk.Frame(self.root, bg=bg)
        progress_frame.pack(fill="x", padx=22, pady=(0, 6))

        self.progress_canvas = tk.Canvas(
            progress_frame,
            height=14,
            bg="#FFE5F1",
            highlightthickness=1,
            highlightbackground="#F0A9C8",
        )
        self.progress_canvas.pack(fill="x")
        self.progress_bar = self.progress_canvas.create_rectangle(
            0,
            0,
            0,
            14,
            fill="#E7549A",
            outline="",
        )

        progress_info_frame = tk.Frame(self.root, bg=bg)
        progress_info_frame.pack(fill="x", padx=22, pady=(0, 8))

        self.percent_label = tk.Label(
            progress_info_frame,
            text="0%",
            font=("Arial", 10, "bold"),
            bg=bg,
            fg=text,
        )
        self.percent_label.pack(side="left")

        self.time_label = tk.Label(
            progress_info_frame,
            text="Время: 00:00",
            font=("Arial", 10),
            bg=bg,
            fg=muted,
        )
        self.time_label.pack(side="right")
        
        # Статус
        self.status_text = scrolledtext.ScrolledText(self.root, 
                                                    height=12,
                                                    font=("Consolas", 10),
                                                    wrap=tk.WORD,
                                                    bg=self.colors["log"],
                                                    fg=text,
                                                    insertbackground=accent,
                                                    relief="solid",
                                                    bd=1)
        self.status_text.pack(fill="both", expand=True, padx=22, pady=10)
        
        # Кнопки внизу
        bottom_frame = tk.Frame(self.root, bg=bg)
        bottom_frame.pack(fill="x", padx=22, pady=(0, 12))
        
        clear_btn = tk.Button(bottom_frame, text="Очистить лог", 
                             command=self.clear_log,
                             bg="#FFE0EF", fg=text, activebackground="#FFD0E8",
                             activeforeground=text, disabledforeground=muted,
                             relief="flat", highlightthickness=1,
                             highlightbackground="#F0A9C8",
                             cursor=self.cute_cursor, padx=16, pady=7)
        clear_btn.pack(side="left")
        
        self.open_btn = tk.Button(bottom_frame, text="Открыть папку с результатом", 
                                 command=self.open_output_folder,
                                 bg=secondary, fg=text, activebackground="#DCC0FF",
                                 activeforeground=text, disabledforeground=muted,
                                 relief="flat", highlightthickness=1,
                                 highlightbackground="#CDA8E8",
                                 cursor=self.cute_cursor, padx=16, pady=7,
                                 state="disabled")
        self.open_btn.pack(side="right")
        
        # Настройка лога
        self.log("🚀 Программа запущена!")
        self.log("Выберите видео файл для транскрибации")

    def get_supported_cursor(self, cursor_names):
        """Выбирает первый поддерживаемый системный курсор"""
        probe = tk.Frame(self.root)

        for cursor_name in cursor_names:
            try:
                probe.config(cursor=cursor_name)
                self.root.config(cursor=cursor_name)
                probe.destroy()
                return cursor_name
            except tk.TclError:
                continue

        probe.destroy()
        return "arrow"
        
    def log(self, message):
        """Добавление сообщения в лог"""
        self.status_text.insert(tk.END, f"{message}\n")
        self.status_text.see(tk.END)
        self.root.update()

    def update_progress(self, percent, status=None):
        """Обновление прогресса и времени работы"""
        percent = max(0, min(100, int(percent)))
        width = self.progress_canvas.winfo_width()
        if width <= 1:
            width = 1

        self.progress_canvas.coords(self.progress_bar, 0, 0, width * percent / 100, 14)
        self.percent_label.config(text=f"{percent}%")

        if status:
            self.progress_label.config(text=status)

        if self.processing_start_time:
            elapsed = time.time() - self.processing_start_time
            self.time_label.config(text=f"Время: {self.format_duration(elapsed)}")

        self.root.update_idletasks()

    def format_duration(self, seconds):
        """Форматирование длительности"""
        seconds = int(seconds)
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        seconds = seconds % 60

        if hours:
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

        return f"{minutes:02d}:{seconds:02d}"
        
    def clear_log(self):
        """Очистка лога"""
        self.status_text.delete(1.0, tk.END)
        
    def select_video(self):
        """Выбор одного или нескольких видео через проводник"""
        file_types = [
            ("Видео файлы", "*.mp4 *.avi *.mkv *.mov *.wmv *.flv *.webm"),
            ("Все файлы", "*.*")
        ]
        
        file_paths = filedialog.askopenfilenames(
            title="Выберите видео файлы",
            filetypes=file_types
        )
        
        if file_paths:
            self.video_paths = list(file_paths)
            self.video_path = self.video_paths[0]

            if len(self.video_paths) == 1:
                file_name = os.path.basename(self.video_path)
                file_size = os.path.getsize(self.video_path) / (1024 * 1024)
                self.file_label.config(text=f"{file_name} ({file_size:.1f} MB)", fg=self.colors["text"])
                self.log(f"✅ Выбран файл: {file_name}")
                self.log(f"   Размер: {file_size:.1f} MB")
            else:
                total_size = sum(os.path.getsize(path) for path in self.video_paths) / (1024 * 1024)
                self.file_label.config(
                    text=f"Выбрано видео: {len(self.video_paths)} шт. ({total_size:.1f} MB)",
                    fg=self.colors["text"]
                )
                self.log(f"✅ Выбрано видео: {len(self.video_paths)} шт.")
                self.log(f"   Общий размер: {total_size:.1f} MB")

            self.process_btn.config(state="normal")
            
    def start_processing(self):
        """Запуск обработки в отдельном потоке"""
        if not self.video_paths:
            messagebox.showwarning("Предупреждение", "Сначала выберите видео файл или файлы!")
            return
            
        if self.is_processing:
            return

        self.output_dir = self.choose_output_dir()
        if not self.output_dir:
            return
            
        # Запускаем в отдельном потоке, чтобы интерфейс не зависал
        self.is_processing = True
        self.processing_start_time = time.time()
        self.update_progress(0, "Идет обработка...")
        self.process_btn.config(state="disabled", text="Обработка...")
        
        thread = threading.Thread(target=self.process_video)
        thread.daemon = True
        thread.start()
        
    def process_video(self):
        """Основной процесс транскрибации"""
        try:
            self.log("\n" + "="*60)
            self.log("🎬 НАЧАЛО ТРАНСКРИБАЦИИ")
            self.log("="*60)
            
            start_time = self.processing_start_time or time.time()
            
            # Проверяем наличие ffmpeg
            if not self.check_ffmpeg():
                self.log("❌ FFmpeg не найден! Установите FFmpeg.")
                messagebox.showerror("Ошибка", 
                                   "FFmpeg не найден!\n\n"
                                   "Установите FFmpeg:\n"
                                   "1. Скачайте с https://ffmpeg.org/download.html\n"
                                   "2. Добавьте в PATH\n"
                                   "3. Перезапустите программу")
                return
            
            output_dir = self.output_dir

            # 1. Загружаем модель
            self.update_progress(15, "Загружаю модель...")
            self.log(f"\n🧠 Шаг 1: Загрузка модели '{self.model_var.get()}'...")
            self.log("   Это может занять 1-2 минуты...")
            
            model_size = self.model_var.get()
            device, compute_type = self.get_whisper_runtime()
            self.log(f"   Режим обработки: {self.device_var.get()}")

            try:
                self.model = WhisperModel(
                    model_size,
                    device=device,
                    compute_type=compute_type
                )
            except Exception as e:
                if device == "auto":
                    self.log(f"   ⚠️ Аппаратное ускорение недоступно: {e}")
                    self.log("   Переключаюсь на CPU...")
                    self.model = WhisperModel(
                        model_size,
                        device="cpu",
                        compute_type="int8"
                    )
                    self.device_var.set("CPU")
                else:
                    raise

            self.log("   ✅ Модель загружена!")

            output_paths = []
            total_files = len(self.video_paths)

            for index, video_path in enumerate(self.video_paths, 1):
                self.video_path = video_path
                file_name = os.path.basename(video_path)
                base_percent = 20 + ((index - 1) / total_files) * 75
                file_weight = 75 / total_files

                self.log("\n" + "-" * 60)
                self.log(f"🎬 Видео {index}/{total_files}: {file_name}")
                self.log("-" * 60)

                self.update_progress(base_percent, f"Видео {index}/{total_files}: извлекаю аудио...")
                self.log("\n📀 Шаг 2: Извлечение аудио из видео...")
                audio_path = self.extract_audio_ffmpeg(video_path)
                self.audio_path = audio_path

                self.update_progress(base_percent + file_weight * 0.2, f"Видео {index}/{total_files}: транскрибирую...")
                self.log(f"\n🎤 Шаг 3: Транскрибация (язык: {self.language_var.get()})...")
                self.log("   ⏳ Это займет некоторое время...")

                results = self.transcribe_audio(
                    audio_path,
                    progress_start=base_percent + file_weight * 0.2,
                    progress_span=file_weight * 0.7,
                    file_index=index,
                    total_files=total_files
                )

                self.update_progress(base_percent + file_weight * 0.95, f"Видео {index}/{total_files}: сохраняю...")
                self.log("\n💾 Шаг 4: Сохранение результата...")
                output_path = self.save_results(results, output_dir, video_path)
                output_paths.append(output_path)

                self.cleanup_audio()
            
            elapsed_time = time.time() - start_time
            minutes = int(elapsed_time // 60)
            seconds = int(elapsed_time % 60)
            
            self.log("\n" + "="*60)
            self.log("✅ ТРАНСКРИБАЦИЯ ЗАВЕРШЕНА!")
            self.log(f"⏱️ Время обработки: {minutes} мин {seconds} сек")
            self.log(f"📄 Создано файлов: {len(output_paths)}")
            for output_path in output_paths:
                self.log(f"   {output_path}")
            self.log("="*60 + "\n")
            self.update_progress(100, f"Готово за {self.format_duration(elapsed_time)}")
            
            if output_paths:
                self.show_preview(output_paths[-1])
            
            # Сохраняем путь для кнопки открытия
            self.output_path = output_paths[-1] if output_paths else output_dir
            self.open_btn.config(state="normal")
            
            # Уведомление
            messagebox.showinfo("Готово!", 
                               f"✅ Транскрибация завершена!\n\n"
                               f"Создано файлов: {len(output_paths)}\n"
                               f"Папка:\n{output_dir}\n\n"
                               f"Время обработки: {minutes} мин {seconds} сек")
            
        except Exception as e:
            self.log(f"\n❌ ОШИБКА: {str(e)}")
            import traceback
            self.log(traceback.format_exc())
            messagebox.showerror("Ошибка", f"Произошла ошибка:\n{str(e)}")
            
        finally:
            self.is_processing = False
            self.process_btn.config(state="normal", text="Начать транскрибацию")
            if not self.progress_label.cget("text").startswith("Готово"):
                self.update_progress(0, "Готов")
            
            self.cleanup_audio()
    
    def check_ffmpeg(self):
        """Проверка наличия ffmpeg в системе"""
        self.ffmpeg_cmd = self.find_ffmpeg()
        if not self.ffmpeg_cmd:
            return False

        try:
            subprocess.run([self.ffmpeg_cmd, '-version'], 
                         capture_output=True, check=True)
            return True
        except:
            self.ffmpeg_cmd = None
            return False

    def find_ffmpeg(self):
        """Ищет ffmpeg в PATH, рядом с проектом и в ffmpeg_downloader."""
        candidates = [
            shutil.which("ffmpeg"),
            os.path.join(os.getcwd(), "ffmpeg.exe"),
            os.path.join(os.getcwd(), "bin", "ffmpeg.exe"),
            os.path.join(os.getcwd(), ".venv-win", "Scripts", "ffmpeg.exe"),
        ]

        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            candidates.append(
                os.path.join(
                    local_app_data,
                    "ffmpegio",
                    "ffmpeg-downloader",
                    "ffmpeg",
                    "bin",
                    "ffmpeg.exe",
                )
            )

        try:
            import ffmpeg_downloader

            downloaded_ffmpeg = ffmpeg_downloader.installed("ffmpeg", return_path=True)
            if downloaded_ffmpeg:
                candidates.append(downloaded_ffmpeg)
            else:
                ffmpeg_downloader.add_path()
                candidates.append(shutil.which("ffmpeg"))
        except Exception:
            pass

        for candidate in candidates:
            if candidate and os.path.exists(candidate):
                return candidate

        return None

    def get_whisper_runtime(self):
        """Возвращает режим запуска faster-whisper"""
        if self.device_var.get().startswith("Авто"):
            return "auto", "default"

        return "cpu", "int8"
                    
    def extract_audio_ffmpeg(self, video_path):
        """Извлечение аудио через ffmpeg"""
        self.log(f"   Читаем видео: {os.path.basename(video_path)}")
        
        # Создаем временный файл для аудио
        temp_audio = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
        temp_audio.close()
        audio_path = temp_audio.name
        
        # Команда ffmpeg для извлечения аудио
        cmd = [
            self.ffmpeg_cmd or 'ffmpeg',
            '-i', video_path,
            '-vn',  # Без видео
            '-acodec', 'pcm_s16le',  # WAV формат
            '-ar', '16000',  # 16kHz (оптимально для Whisper)
            '-ac', '1',  # Моно
            '-y',  # Перезаписать если существует
            audio_path
        ]
        
        try:
            self.log("   Извлекаем аудио (это может занять время)...")
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            
            # Проверяем размер файла
            if os.path.exists(audio_path):
                size_mb = os.path.getsize(audio_path) / (1024 * 1024)
                self.log(f"   ✅ Аудио извлечено! Размер: {size_mb:.1f} MB")
                return audio_path
            else:
                raise Exception("Аудио файл не создан")
                
        except subprocess.CalledProcessError as e:
            self.log(f"   ❌ Ошибка ffmpeg: {e.stderr}")
            raise Exception(f"Ошибка извлечения аудио: {e.stderr}")
                    
    def transcribe_audio(self, audio_path, progress_start=25, progress_span=70, file_index=1, total_files=1):
        """Транскрибация аудио"""
        language = self.language_var.get()
        if language == "auto":
            language = None
            
        self.log("   ⏳ Обработка аудио (это может занять много времени)...")
        
        segments, info = self.model.transcribe(
            audio_path,
            language=language,
            task="transcribe",
            beam_size=5,
            vad_filter=True,
            vad_parameters={
                "threshold": 0.5,
                "min_speech_duration_ms": 250,
            }
        )
        
        self.log(f"   🌐 Определен язык: {info.language}")
        self.log(f"   📊 Вероятность: {info.language_probability:.2f}")
        
        results = []
        segment_count = 0
        
        for segment in segments:
            results.append(segment.text.strip())
            segment_count += 1

            if info.duration:
                percent = progress_start + (segment.end / info.duration) * progress_span
                self.update_progress(
                    percent,
                    f"Видео {file_index}/{total_files}: {segment.end:.0f}/{info.duration:.0f} сек"
                )
            
            # Показываем прогресс каждые 10 сегментов
            if segment_count % 10 == 0:
                self.log(f"   Обработано сегментов: {segment_count}")
                
        self.log(f"   ✅ Распознано {len(results)} сегментов")
        return results

    def choose_output_dir(self):
        """Выбор папки для сохранения всех результатов"""
        initialdir = os.path.dirname(self.video_paths[0]) if self.video_paths else os.getcwd()

        output_dir = filedialog.askdirectory(
            title="Выберите папку для сохранения результатов",
            initialdir=initialdir
        )
        
        if not output_dir:
            output_dir = initialdir
            self.log(f"   Используем папку с видео: {output_dir}")

        return output_dir
        
    def save_results(self, results, output_dir, video_path):
        """Сохранение результатов в текстовый файл"""
        
        # Создаем имя файла
        base_name = os.path.splitext(os.path.basename(video_path))[0]
        output_path = os.path.join(output_dir, f"{base_name}_транскрипция.txt")
        
        # Проверяем существование файла
        counter = 1
        while os.path.exists(output_path):
            output_path = os.path.join(output_dir, f"{base_name}_транскрипция_{counter}.txt")
            counter += 1
        
        # Сохраняем только чистый текст без таймкодов.
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(" ".join(results).strip())
                
        self.log(f"   ✅ Файл сохранен: {output_path}")
        return output_path

    def show_preview(self, output_path):
        """Показывает первые строки последней транскрипции"""
        self.log("📝 Первые строки последней транскрипции:")
        self.log("-" * 40)

        with open(output_path, 'r', encoding='utf-8') as f:
            text = f.read().strip()

        preview = text[:800]
        if preview:
            for line in preview.splitlines()[:10]:
                if line.strip():
                    self.log(f"  {line.strip()[:100]}...")
            if len(text) > len(preview):
                self.log("  ...")
        else:
            self.log("  Файл пустой")

        self.log("-" * 40)

    def cleanup_audio(self):
        """Удаление временного аудиофайла"""
        if self.audio_path and os.path.exists(self.audio_path):
            try:
                os.remove(self.audio_path)
                self.log("🗑️ Временные файлы удалены")
            except:
                pass
            finally:
                self.audio_path = None

    def open_output_folder(self):
        """Открытие папки с результатом"""
        if hasattr(self, 'output_path'):
            folder = os.path.dirname(self.output_path)
            # Открываем папку в проводнике
            if os.name == 'nt':  # Windows
                os.startfile(folder)
            elif os.name == 'posix':  # Mac/Linux
                subprocess.Popen(['open', folder])  # Mac
            else:
                subprocess.Popen(['xdg-open', folder])  # Linux


# ======================== ЗАПУСК ========================

if __name__ == "__main__":
    root = tk.Tk()
    app = VideoTranscriberGUI(root)
    root.mainloop()
