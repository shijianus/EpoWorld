from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
import hashlib
import json

PACKAGE = Path(__file__).resolve().parents[1]
SOURCE = PACKAGE / 'references' / 'mole_film_animation_scenes'
records = json.loads((SOURCE / 'sources.json').read_text(encoding='utf-8'))['items']
records.sort(key=lambda item: (['FM', 'TV', 'A'].index(item['id'].rstrip('0123456789')), item['id']))
assert len(records) == 52
font = ImageFont.truetype('arial.ttf', 16)
for page, offset in enumerate(range(0, len(records), 16), 1):
    sheet = Image.new('RGB', (1280, 810), '#101e21')
    draw = ImageDraw.Draw(sheet)
    for index, item in enumerate(records[offset:offset + 16]):
        file = SOURCE / item['package_path']
        assert hashlib.sha256(file.read_bytes()).hexdigest() == item['sha256'], item['id']
        with Image.open(file) as original:
            assert original.size == (item['width'], item['height'])
            thumb = ImageOps.contain(original.convert('RGB'), (308, 172))
        left, top = index % 4 * 320 + 6, index // 4 * 201 + 6
        sheet.paste(thumb, (left + (308 - thumb.width) // 2, top))
        draw.text((left + 6, top + 174), f"{item['id']}   {item['width']} × {item['height']}   {item['timestamp']}", font=font, fill='#d9eee8')
    sheet.save(PACKAGE / 'references' / f'overview_{page:02}.jpg', quality=91)
print('Verified 52 image sizes and SHA-256 hashes; wrote 4 contact sheets.')
