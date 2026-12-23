# MP4 для карточек из готовых петель: python3 tools/thumbs/video.py 24 squat back-squat   (из корня проекта)
# Фон запекается в видео: цвета --surface-2 тёмной и светлой темы.
import subprocess, sys
from PIL import Image
fps, ids = sys.argv[1], sys.argv[2:]
for ex in ids:
    for who in 'mf':
        im = Image.open(f'img/ex/{ex}-{who}.anim.webp'); frames = []
        for i in range(im.n_frames):
            im.seek(i); frames.append(im.convert('RGBA'))
        for theme, bg in (('dark', (0x1d, 0x20, 0x25)), ('light', (0xe8, 0xea, 0xee))):
            raw = b''.join(Image.alpha_composite(Image.new('RGBA', f.size, bg + (255,)), f).convert('RGB').tobytes() for f in frames)
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % im.size, '-r', fps, '-i', '-',
                            '-c:v', 'libx264', '-profile:v', 'main', '-preset', 'veryslow', '-crf', '26', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-an',
                            f'img/ex/{ex}-{who}-{theme}.mp4'], input=raw, check=True)
