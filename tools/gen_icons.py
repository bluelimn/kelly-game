"""PWA·브라우저 아이콘: 남색 바탕에 은색 아홉 가닥 문장."""
from PIL import Image

from gen_fx import emblem
from pixel import BG, NAVY, PUBLIC, save


def icon(size, emblem_scale, bg=NAVY):
    img = Image.new('RGBA', (size, size), bg + (255,))
    e = emblem(32)
    e = e.resize((32 * emblem_scale, 32 * emblem_scale), Image.NEAREST)
    img.alpha_composite(e, ((size - e.width) // 2, (size - e.height) // 2))
    return img


def build():
    out = PUBLIC / 'icons'
    save(icon(512, 12), out / 'icon-512.png')
    save(icon(192, 5), out / 'icon-192.png')
    # maskable: 가장자리가 잘려도 되도록 문장을 안전 영역(가운데 80%) 안에 작게 둔다.
    save(icon(512, 9), out / 'icon-512-maskable.png')
    save(icon(180, 4), out / 'apple-touch-icon.png')
    save(icon(32, 1, bg=BG), out / 'favicon.png')


if __name__ == '__main__':
    build()
