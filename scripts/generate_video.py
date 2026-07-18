#!/usr/bin/env python3
"""
presentation-to-video
Генерирует видео из презентации и текста доклада.
"""

import argparse
import tempfile
import subprocess
from pathlib import Path
from typing import List, Tuple

from pptx import Presentation
from PIL import Image, ImageDraw, ImageFont
import pyttsx3
import imageio
import PyPDF2
from tqdm import tqdm


def normalize_path(p: str) -> Path:
    import re
    s = str(p)
    m = re.match(r"^/([a-z])/(.*)", s)
    if m:
        s = f"{m.group(1).upper()}:/{m.group(2)}"
    return Path(s).resolve()


def extract_text_from_pdf(pdf_path: Path) -> List[str]:
    reader = PyPDF2.PdfReader(str(pdf_path))
    return [page.extract_text().strip() or "Пустой слайд" for page in reader.pages]


def generate_slide_images(texts: List[str], output_dir: Path) -> List[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    slides = []
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 32)
        title_font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 44)
    except:
        font = ImageFont.load_default()
        title_font = font

    for i, text in enumerate(texts):
        img = Image.new("RGB", (1920, 1080), (25, 25, 40))
        draw = ImageDraw.Draw(img)
        draw.text((960, 70), f"Слайд {i+1}", fill=(80, 180, 255), font=title_font, anchor="mm")
        y = 160
        for line in text.split("\n")[:14]:
            if line.strip():
                draw.text((80, y), line.strip()[:95], fill=(230, 230, 240), font=font)
                y += 48
        path = output_dir / f"slide_{i:03d}.png"
        img.save(path)
        slides.append(path)
    return slides


def text_to_speech(text: str, out_path: Path) -> float:
    engine = pyttsx3.init()
    for v in engine.getProperty("voices"):
        if "ru" in v.id.lower() or "russian" in v.name.lower():
            engine.setProperty("voice", v.id)
            break
    engine.setProperty("rate", 145)
    engine.save_to_file(text, str(out_path))
    engine.runAndWait()

    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(out_path)],
        capture_output=True, text=True, check=True
    )
    return float(probe.stdout.strip())


def build_video(slide_images: List[Path], durations: List[float], output_path: Path):
    writer = imageio.get_writer(str(output_path), fps=1)
    for img_path, dur in zip(slide_images, durations):
        img = imageio.imread(str(img_path))
        for _ in range(int(dur)):
            writer.append_data(img)
    writer.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pptx", required=False, help="Путь к .pptx (пока не используется)")
    parser.add_argument("--transcript", required=True, help="Путь к PDF с текстом доклада")
    parser.add_argument("--output", required=True, help="Путь для сохранения видео")
    args = parser.parse_args()

    transcript_path = normalize_path(args.transcript)
    output_path = normalize_path(args.output)

    texts = extract_text_from_pdf(transcript_path)
    print(f"Слайдов: {len(texts)}")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        slides_dir = tmp / "slides"
        audio_dir = tmp / "audio"
        slides_dir.mkdir()
        audio_dir.mkdir()

        slide_images = generate_slide_images(texts, slides_dir)

        print("Озвучка...")
        durations = []
        for i, text in enumerate(tqdm(texts)):
            wav = audio_dir / f"slide_{i:03d}.wav"
            dur = text_to_speech(text, wav) + 5.0
            durations.append(dur)

        print("Сборка видео...")
        build_video(slide_images, durations, output_path)

    print(f"\n✅ Готово: {output_path}")


if __name__ == "__main__":
    main()
