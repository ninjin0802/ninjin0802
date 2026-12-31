#!/usr/bin/env python3
"""README の切手（assets/stamp-*.svg と assets/hero.svg）を描く。

使い方: pip install fonttools && python scripts/stamps.py <フォントのフォルダ>
フォルダに置くもの: KaiseiTokumin-ExtraBold.ttf と ZenKakuGothicNew-Bold.ttf（Google Fonts、OFL）、
Ninfont.otf（github.com/ninjin0802/font）。
README の画像からは外部のフォントを読めないので、文字はすべて線の形に変換して埋め込む。
"""
import math
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

OUT = Path(__file__).resolve().parent.parent / "assets"

# インクは 6 色と紙だけ
BLUE, GREEN, RED, PINK, YELLOW, INK, PAPER = "#2747b8", "#0f7a63", "#f0682a", "#f6aebd", "#f7c83c", "#141d4a", "#fbfbf9"
PITCH, HOLE, MARGIN = 24, 6.5, 28  # 目打ちの間隔と半径、白い余白


def n(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


class Face:
    def __init__(self, path):
        self.font = TTFont(path)
        self.glyphs, self.cmap, self.upm = self.font.getGlyphSet(), self.font.getBestCmap(), self.font["head"].unitsPerEm

    def width(self, text, size):
        return sum(self.glyphs[self.cmap[ord(c)]].width for c in text) * size / self.upm

    def draw(self, text, x, y, size, fill, anchor="start"):
        k = size / self.upm
        x -= {"start": 0, "middle": 0.5, "end": 1}[anchor] * self.width(text, size)
        pen = SVGPathPen(self.glyphs, ntos=n)
        for c in text:
            g = self.glyphs[self.cmap[ord(c)]]  # 字が無ければ KeyError で止まる
            g.draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
            x += g.width * k
        return f'<path fill="{fill}" d="{pen.getCommands()}"/>'


# ---------------------------------------------------------------- 図形の部品


def circle(x, y, r, fill="none", extra=""):
    return f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="{fill}" {extra}/>'


def rect(x, y, w, h, fill="none", extra=""):
    return f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" fill="{fill}" {extra}/>'


def path(d, fill="none", extra=""):
    return f'<path d="{d}" fill="{fill}" {extra}/>'


def line(color, width, cap="butt"):
    return f'stroke="{color}" stroke-width="{width}" stroke-linecap="{cap}" stroke-linejoin="round"'


def poly(points):
    return "M" + "L".join(f"{n(x)} {n(y)}" for x, y in points) + "z"


def perforated(w, h):
    """目打ち（ふちの半円の欠け）のある紙の輪郭。隣り合う切手の欠けは、並ぶと丸い穴になる。"""
    assert w % PITCH == 0 and h % PITCH == 0, "大きさは目打ちの間隔の倍数にする"
    gap, d = PITCH - 2 * HOLE, "M0 0"
    for dx, dy, length in ((1, 0, w), (0, 1, h), (-1, 0, w), (0, -1, h)):
        for _ in range(length // PITCH):
            d += f"l{n(dx * gap / 2)} {n(dy * gap / 2)}a{HOLE} {HOLE} 0 0 0 {n(dx * 2 * HOLE)} {n(dy * 2 * HOLE)}l{n(dx * gap / 2)} {n(dy * gap / 2)}"
    return d + "z"


def sheet(w, h, ground, title, body, style=""):
    """切手 1 枚。body は余白の内側を原点とする絵。"""
    iw, ih = w - 2 * MARGIN, h - 2 * MARGIN
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t">'
        f'<title id="t">{title}</title>{style}<clipPath id="c">{rect(0, 0, iw, ih)}</clipPath>'
        # 明るい画面で白い紙が背景に溶けないよう、細い線で囲む
        f'<path d="{perforated(w, h)}" fill="{PAPER}" stroke="#8b93a7" stroke-opacity=".55" stroke-width="1.5"/>'
        f'<g transform="translate({MARGIN} {MARGIN})" clip-path="url(#c)">{rect(0, 0, iw, ih, ground)}{body}</g></svg>\n'
    )


# ---------------------------------------------------------------- 絵（幅 496、上から 300 くらいまで）


def art_nomige(_):  # 真上から見た、寄せ合うグラス
    out = ""
    for x, y, r, drink in ((158, 118, 98, YELLOW), (338, 104, 84, RED), (262, 226, 74, GREEN)):
        out += circle(x, y, r, PAPER) + circle(x, y, r - 14, drink) + circle(x - r * 0.2, y - r * 0.18, r * 0.36, PAPER)
        out += circle(x + r * 0.3, y + r * 0.32, r * 0.12, PAPER)
    return out


def art_posissue(_):  # 吹き出しが、そのまま Issue の印になる
    return (
        path("M248 34a118 118 0 1 1-62 218l-74 32 22-80a118 118 0 0 1 114-170z", PAPER)
        + circle(248, 152, 66, extra=line(GREEN, 22)) + circle(248, 152, 20, RED)
        + circle(414, 76, 26, YELLOW) + circle(76, 92, 16, PINK)
    )


def art_mho(_):  # 六角の盾を、部位ごとの板で組む
    cx, cy, out = 248, 160, ""
    corner = lambda i, r: (cx + r * math.sin(math.radians(60 * i)), cy - r * math.cos(math.radians(60 * i)))
    for i, color in enumerate((INK, PAPER, BLUE, INK, PAPER, BLUE)):
        push = 40 if i == 1 else 7  # 1 枚だけ、はめる直前
        mid = math.radians(60 * i + 30)
        ox, oy = push * math.sin(mid), -push * math.cos(mid)
        pts = [corner(i, 44), corner(i, 134), corner(i + 1, 134), corner(i + 1, 44)]
        out += path(poly([(x + ox, y + oy) for x, y in pts]), color)
    return out + path(poly([corner(i, 34) for i in range(6)]), YELLOW)


def art_itamae(_):  # 積み重なるスレを、包丁がすっと切る
    out = ""
    for i, w in enumerate((330, 270, 350, 230, 310, 280)):
        y = 40 + i * 42
        out += rect(40, y, w * 0.62, 26, INK if i % 2 else RED, 'rx="4"') + rect(40 + w * 0.62 + 34, y + 12, w * 0.38, 26, INK if i % 2 else RED, 'rx="4"')
    blade = path("M0 0H54V196Q50 236 0 262z", PAPER) + rect(8, -112, 34, 104, BLUE, 'rx="8"') + circle(25, -84, 5, PAPER) + circle(25, -36, 5, PAPER)
    return out + f'<g transform="translate(372 70) rotate(14)">{blade}</g>'


def art_seseragi(_):  # 何本も並んで流れる水
    out = ""
    for i in range(9):
        y, color = 20 + i * 34, (PAPER, PINK, PAPER, YELLOW, PAPER, PAPER, PINK, PAPER, PAPER)[i]
        d = f"M-20 {y}" + "".join(f"q{43} {-34 if (k + i // 3) % 2 else 34} 86 0" for k in range(7))
        out += path(d, extra=line(color, 13 if i % 3 else 20))
    return out


def art_seiton(_):  # 左は散らかった紙、右は整列した紙
    colors, out, round5 = (BLUE, INK, PAPER, RED), "", 'rx="5"'
    for i, (x, y, a) in enumerate(((52, 60, -24), (128, 44, 17), (76, 132, 38), (150, 128, -12), (44, 214, 9), (122, 226, -33), (186, 210, 24))):
        out += f'<g transform="translate({x} {y}) rotate({a})">{rect(-25, -31, 50, 62, colors[i % 4], round5)}</g>'
    for r in range(3):
        for c in range(3):
            out += rect(270 + c * 66, 34 + r * 82, 50, 66, colors[r], round5)
    return out


def art_spotfy(_):  # レコードと、音の高さ
    out = circle(170, 160, 128, INK) + "".join(circle(170, 160, r, extra=line(GREEN, 3)) for r in (108, 90, 72)) + circle(170, 160, 46, PINK) + circle(170, 160, 9, INK)
    for i, h in enumerate((70, 150, 220, 120, 180, 60)):
        out += rect(322 + i * 27, 160 - h / 2, 16, h, YELLOW if i % 2 else PAPER, 'rx="8"')
    return out


def art_snappurge(_):  # 切り抜き枠の中で、重なったスクショが分かれる
    out = "".join(rect(x, y, 92, 164, c, 'rx="12"') for x, y, c in ((118, 60, INK), (164, 72, PINK), (210, 84, YELLOW)))
    out += rect(300, 66, 92, 164, PAPER, 'rx="12"') + "".join(rect(316, 92 + i * 26, w, 10, BLUE) for i, w in enumerate((60, 44, 56, 30)))
    for x, y, sx, sy in ((62, 24, 1, 1), (434, 24, -1, 1), (62, 286, 1, -1), (434, 286, -1, -1)):
        out += path(f"M{x} {y + 46 * sy}V{y}H{x + 46 * sx}", extra=line(PAPER, 12))
    return out


def art_gamemode(_):  # 大きなスイッチのつまみが、十字ボタン
    return (
        rect(56, 60, 384, 192, RED, 'rx="96"') + circle(152, 156, 26, INK) + circle(218, 156, 14, INK)
        + circle(344, 156, 80, PAPER)
        + path("M326 104h36v34h34v36h-34v34h-36v-34h-34v-36h34z", INK)
    )


def art_kata(_):  # かみ合う型
    left = "M60 40H250V104A48 48 0 0 1 250 208V272H60z"
    right = "M286 40H436V272H286V208A48 48 0 0 0 286 104z"
    return path(left, BLUE) + path(right, INK) + "".join(circle(100, y, 11, PAPER) for y in (84, 156, 228)) + "".join(rect(358, y, 44, 14, PINK) for y in (77, 149, 221))


def art_font(faces):  # 本物の「にんふぉんと」の字
    return circle(248, 160, 142, PAPER) + faces["nin"].draw("にん", 248, 206, 128, RED, "middle")


def art_blog(_):  # 開いたページと、しおり
    return (
        path("M248 70Q170 24 62 48V262Q170 240 248 286z", PAPER) + path("M248 70Q326 24 434 48V262Q326 240 248 286z", YELLOW)
        + "".join(path(f"M96 {y}Q160 {y - 12} 214 {y + 14}", extra=line(BLUE, 9, "round")) for y in (100, 136, 172, 208))
        + path("M330 36V170L356 148 382 164V40Q356 34 330 36z", RED)
    )


# (ファイル名, 名前, 額面＝どこで動くか, 説明, 地の色, 絵)
STAMPS = (
    ("nomige", "飲みゲー", "ブラウザ", "みんなのスマホで遊ぶ飲み会ゲーム", PINK, art_nomige),
    ("posissue", "posissue", "ブラウザ", "サイトの声を GitHub Issue に届ける", GREEN, art_posissue),
    ("mho", "MHO装備", "ブラウザ", "モンハンの装備を自動で組み立てる", RED, art_mho),
    ("itamae", "いたまえ", "Mac", "5ch を軽く読む専用ブラウザ", YELLOW, art_itamae),
    ("seseragi", "Seseragi", "Mac", "X のタイムラインを静かに読む", BLUE, art_seseragi),
    ("seiton", "Seiton", "Mac", "散らかったデスクトップを整頓する", PINK, art_seiton),
    ("spotfy", "spotfy", "Android", "Spotify を公式アプリの操作感で", GREEN, art_spotfy),
    ("snappurge", "SnapPurge", "Android", "スクショを端末の中だけで整理する", BLUE, art_snappurge),
    ("gamemode", "GameMode", "Android", "ワンタップでゲームの準備が整う", YELLOW, art_gamemode),
    ("kata", "kata", "言語", "AI が読み書きするための実験的な言語", RED, art_kata),
    ("font", "にんふぉんと", "フォント", "にんじんの形をした手書きの字", INK, art_font),
    ("blog", "ブログ", "読みもの", "AIと僕とそして・・・", GREEN, art_blog),
)


def stamp(faces, name, place, note, ground, art):
    w, h = 552, 504
    text = PAPER if ground in (BLUE, GREEN, INK) else INK  # 地の色に対して読める濃さのほうを使う
    room = w - 2 * MARGIN - 48
    assert faces["body"].width(note, 24) <= room, f"説明が長い: {note}"
    assert faces["name"].width(name, 46) + faces["body"].width(place, 24) + 16 <= room, f"名前が長い: {name}"
    body = art(faces) + faces["name"].draw(name, 24, 372, 46, text) + faces["body"].draw(place, 472, 370, 24, text, "end")
    return sheet(w, h, ground, f"{name}。{note}", body + faces["body"].draw(note, 24, 418, 24, text))


def hero(faces):
    w, h = 1680, 600
    # にんじんを、輪切りの半円を積んだ形にする。先（左下）へ行くほど小さい
    root, x = "", 0
    for i, r in enumerate((150, 138, 124, 108, 90, 70, 48, 26)):
        root += path(f"M{n(-x)} {-r}A{r} {r} 0 0 0 {n(-x)} {r}z", (RED, YELLOW, RED, PINK)[i % 4])
        x += r * 0.62
    leaves = "".join(f'<g transform="rotate({a})">{path("M0 0Q70 -62 190 0Q70 62 0 0z", c)}</g>' for a, c in ((-58, GREEN), (58, GREEN), (-29, PAPER), (29, PAPER), (0, GREEN)))
    carrot = f'<g transform="translate(1270 214) rotate(-24)">{leaves}{root}</g>'
    waves = "".join(path(f"M-370 {y}" + "q22 -20 44 0t44 0t44 0t44 0t44 0", extra=line(PAPER, 7)) for y in (-48, -16, 16, 48))
    mark = circle(0, 0, 128, extra=line(PAPER, 7)) + circle(0, 0, 84, extra=line(PAPER, 5)) + faces["body"].draw("2nj.lol", 0, 13, 40, PAPER, "middle")
    style = (
        "<style>.m{transform-box:fill-box;transform-origin:50% 50%;animation:hit .32s .7s cubic-bezier(.3,0,.6,1) both}"
        "@keyframes hit{from{transform:scale(1.7);opacity:0}}"
        "@media (prefers-reduced-motion:reduce){.m{animation:none}}</style>"
    )
    body = (
        carrot
        + faces["name"].draw("ninjin", 84, 300, 250, PAPER)
        + faces["name"].draw("つくって、たしかめる。", 96, 420, 58, PAPER)
        + f'<g transform="translate(1470 404) rotate(-9)"><g class="m">{mark}{waves}</g></g>'
    )
    return sheet(w, h, BLUE, "ninjin。つくって、たしかめる。2nj.lol", body, style)


def main():
    fonts = Path(sys.argv[1])
    faces = {"name": Face(fonts / "KaiseiTokumin-ExtraBold.ttf"), "body": Face(fonts / "ZenKakuGothicNew-Bold.ttf"), "nin": Face(fonts / "Ninfont.otf")}
    (OUT / "hero.svg").write_text(hero(faces), encoding="utf-8")
    for key, *spec in STAMPS:
        (OUT / f"stamp-{key}.svg").write_text(stamp(faces, *spec), encoding="utf-8")
    print(f"{len(STAMPS) + 1} 枚を {OUT} に書き出した")


if __name__ == "__main__":
    main()
