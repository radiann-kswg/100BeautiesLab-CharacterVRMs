"""png/ の描画から、User に見せる2枚(plan.png, findings.png)を組む。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
here = Path(__file__).resolve().parent; src = here.parents[3] / '.cache/corecheck/png'
F = lambda s: ImageFont.truetype('C:/Windows/Fonts/BIZ-UDGothicB.ttc', s); BG = (176, 182, 186)
S = 440


def sheet(name, title, cells, cols):
    rows = -(-len(cells) // cols); im = Image.new('RGB', (cols * S, 80 + rows * (S + 64)), 'white'); d = ImageDraw.Draw(im)
    d.text((20, 22), title, 'black', F(34))
    for i, (n, view, text) in enumerate(cells):
        x, y = i % cols * S, 80 + i // cols * (S + 64)
        im.paste(Image.open(src / f'{n}-F1-{view}.png').convert('RGB').resize((S, S), Image.LANCZOS), (x, y))
        d.multiline_text((x + 12, y + S + 6), text, 'black', F(21), spacing=4)
    im.save(here / name)


sheet('plan.png', 'コアの大きさと表示板の案（どれも同じ縮尺。形の検討用の仮形）', [
    (n + t, v, f'{n}　{lab}\n{"斜め前" if v == "front" else "真横（左が前）"}')
    for n in ('82', '225') for v in ('front', 'side')
    for t, lab in (('', '今：球 約28cm、板が前に出る'), ('a', '案あ：球 約28cm、板を球面に沿わせる'), ('b', '案い：球 約35cm、板も球面に沿わせる'))], 3)
sheet('findings.png', 'ほかの機体で気になった所（今のモデル）', [
    ('182', 'side', '182・382　真横\n脚の間がV字に開き、下半分が閉じない'),
    ('381', 'front', '181・381　斜め前\n車輪は球に見える。中央の帯が開いている'),
    ('00', 'side', '7274の多く（例：00）　真横\n背中の扉が本体から離れて見える'),
    ('20', 'side', '20・30・06（例：20）　真横\n底が欠けて、丸い底になっていない'),
    ('189', 'side', '189・89・124（例：189）　真横\n表示板・計器板が前に出る'),
    ('LD1', 'front', '755IUの5機（例：LD1）\n球として良好。直す所は無し')], 3)
