"""게임 그림을 전부 다시 만든다.  사용: python tools/build_assets.py  (또는 code 폴더에서 npm run assets)

생성 결과는 img/ 와 code/public/icons/ 에 저장된다.
img/manifest.json 의 에셋 키는 손으로 관리한다(파일을 바꿔 끼워도 키는 그대로).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.stdout.reconfigure(encoding='utf-8')

import gen_battle  # noqa: E402
import gen_anims  # noqa: E402
import gen_bg  # noqa: E402
import gen_cuts  # noqa: E402
import gen_fx  # noqa: E402
import gen_icons  # noqa: E402
import gen_illust  # noqa: E402
import gen_m2  # noqa: E402
import gen_m4  # noqa: E402
import gen_m4_bg  # noqa: E402
import gen_m7  # noqa: E402
import gen_m8  # noqa: E402
import gen_m9  # noqa: E402
import gen_m10  # noqa: E402
import gen_m11  # noqa: E402
import gen_m12  # noqa: E402
import gen_hd  # noqa: E402
import gen_party  # noqa: E402
import gen_portraits  # noqa: E402
import gen_sd  # noqa: E402
import gen_sd_foe  # noqa: E402
import gen_towns  # noqa: E402
import gen_v14  # noqa: E402
import hd  # noqa: E402

STEPS = [
    ('동료 스프라이트', gen_party.build),
    ('전투 그림', gen_battle.build),
    ('M2 전투 그림(동료·적·요괴)', gen_m2.build),
    ('M4 전투 그림(적·가브릴·수레·종이좀)', gen_m4.build),
    ('M7 전투 그림(나루터·늪 짐승·징발대·저울 수레)', gen_m7.build_sprites),
    ('M8 전투 그림(앓는 짐승·사냥개·조사대·조사대 외골격)', gen_m8.build_sprites),
    ('M9 전투 그림(유안·호른 가르·드란 짐승·탈영병·남색 코트)', gen_m9.build_sprites),
    ('M10 전투 그림(곡물청 인부·징발 기병·징발관·위그·추적조·노름꾼 셋·그물잡이·부두 칼잡이)', gen_m10.build_sprites),
    ('M11 전투 그림(패잔병 우두머리·젊은 집검관·벨류엔 보병·군마·수송대장·베린·수달·왜가리·화덕·케이와 사호)', gen_m11.build_sprites),
    ('M12 전투 그림(노마 삼형제·노엘·비앙카·파스칼·메뚜기 떼·갈매기 떼·문서 뭉치·아르베인 관문)', gen_m12.build_sprites),
    ('2배로 새로 그린 인물(설계서 24 — 켈리)', gen_hd.build),
    ('2배 일행(설계서 24.7 — 정면 · 큰 얼굴)', gen_sd.build),
    ('2배 적 · 손님 · 짐승(설계서 24.7 — 정면 · 큰 얼굴)', gen_sd_foe.build),
    ('2배 그림(설계서 24 — 아직 새로 그리지 않은 인물은 Scale2x 로 키운다)', hd.upscale),
    ('전투 동작 프레임(공격·술법·피격·쓰러짐·걷기)', gen_anims.build),
    ('v0.14 백로가 된 고슈(쓰러짐 칸은 주저앉기)', gen_v14.build),
    ('전투 배경(코드)', gen_bg.build),
    ('M4 배경(코드)', gen_m4_bg.build),
    ('M7 배경(코드: 나루터·옛길 늪·모라 둑)', gen_m7.build_backgrounds),
    ('M8 배경(코드: 잿빛 개울·옛 돌산 구덩이·뿌리 밑·계곡)', gen_m8.build_backgrounds),
    ('M9 배경(코드: 안개 비탈·북쪽 망루·드란 산길·굽이의 밤·틈·할름 마을)', gen_m9.build_backgrounds),
    ('M10 배경(코드: 둑길·방앗간·장터 골목·창고 마을 뒷골목·버드나무 우물·갈대밭)', gen_m10.build_backgrounds),
    ('M11 배경(코드: 개울 판자 다리·지류 합류점·패인 길·모래밭·건너편 버드나무 둑)', gen_m11.build_backgrounds),
    ('M12 배경(코드: 산사태 관문·곡물청 헛간·밀밭 사잇길·세관 마당·빗속 여울·통과로 짐칸·안장 고개·아르베인 관문)', gen_m12.build_backgrounds),
    ('마을 거리(걷는 마을)', gen_towns.build),
    ('효과·UI', gen_fx.build),
    ('원작 삽화 변환', gen_illust.build),
    ('이벤트 컷(원작 삽화)', gen_cuts.build),
    ('대화창 초상화', gen_portraits.build),
    ('아이콘', gen_icons.build),
]

if __name__ == '__main__':
    for title, step in STEPS:
        print(f'[{title}]')
        step()
    print('완료')
