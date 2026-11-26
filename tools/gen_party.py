"""동료 스프라이트 — 정면 서 있는 모습 + 숨 쉬는 대기 2프레임 (M0 확인 화면용).

전투용 옆모습은 gen_battle.py 에 있다. 격자 문자는 pixel.PALETTE 참고.
"""
from pixel import IMG, breathe, grid_to_image, pad_to, save, strip

KELLY = [
    "........................",
    ".........OOOOOO.........",
    ".......OOHHHHHHOO.......",
    "..OO..OHHhHHHHhHHO......",
    "..Ot..OHhHHHHHHHHHO.....",
    "..OtO.OHHHHHHHHHHHO.....",
    "..OtO.OHHSHHSHHSHHHO....",
    "..OtO.OHSSSSSSSSSSHO....",
    "..OtO.OHSSESSSSESSHO....",
    "..OtO.OHSSuSSSSuSSHO....",
    "..OtO.OHHSSSSSSSSHHO....",
    "..OtO..OHsSSSSSSsHO.....",
    "..OtO...OOOssssOOO......",
    "..OtO...OnNGGGGNnO......",
    "..OtO.OOnNNNGGNNNnOO....",
    "..OtOOnnNNNNNNNNNNnnO...",
    "..OtOnnNNNNNMMNNNNNnnO..",
    "..OtOnnNNNNMnnMNNNNnnO..",
    "..OtOnnLNNNMnnMNNNLnnO..",
    "..OtOnnNNNNNMMNNNNNnnO..",
    "..OtOnnNNNNMNNMNNNNnnO..",
    "..OtOWWNNNNNNNNNNNNWWO..",
    "..OSSSONNNNNNNNNNNNOSSO.",
    "..OSSSOnNNNNNNNNNNnOSO..",
    "..OtO.OnNNNNLNNNNNNnO...",
    "..OtO.OnNNNNLNNNNNNnO...",
    "..OtOOnNNNNNNNNNNNNNnO..",
    "..OtOOWWWWWWWWWWWWWWWO..",
    "..OtO..OggO....OggO.....",
    "..OtO..OggO....OggO.....",
    "..OtO.OBbBO....OBbBO....",
    "..OOO.OOOOO....OOOOO....",
]

BART = [
    "..........................",
    "..........OOOOOO..........",
    "........OORRRRRROO........",
    ".......ORRSSSSSSRRO.......",
    ".......OSSSSSSSSSSO.......",
    ".......OSSESSSSESSO.......",
    ".......OSSSSSSSSSSO.......",
    ".......OSrSSssSSrSO.......",
    ".......OKrrrrrrrrsO.......",
    "........OOrrrrrrOO........",
    "......OOOsKssssssOOO......",
    "....OOSSSAAAAAAAASSSOO....",
    "...OSSSSAAAAAAAAAASSSSO...",
    "...OSKSSAAAaAAaAAASSSSO...",
    "...OSSSSAAAAAAAAAASSKSO...",
    "...OSSSOAAAAAAAAAAOSSSO...",
    "...OSSSOAAAAAAAAAAOSSSO...",
    "...OSSSOAAAAAAAAAAOSSSO...",
    "...OSSSOOCOCOCOCOCOSSSO...",
    "...OSSSOVOvOVOvOVOOSSSO...",
    "....OOOOVOvOVOvOVOOOOO....",
    ".......OAAAAAAAAAAO.......",
    ".......OAAAAaaAAAAO.......",
    ".......OPPPPOOPPPPO.......",
    ".......OPPPPOOPPPPO.......",
    ".......OPPPO..OPPPO.......",
    "......OBBbBO..OBbBBO......",
    "......OOOOOO..OOOOOO......",
]


def build():
    for name, rows, legs_from in (('kelly', KELLY, 28), ('bart', BART, 23)):
        base = grid_to_image(rows, name)
        frames = [pad_to(f, 32, 32) for f in (base, breathe(base, legs_from))]
        save(strip(frames), IMG / 'party' / f'{name}_stand.png')


if __name__ == '__main__':
    build()
