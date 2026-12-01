"""Draws cards on a Tk canvas."""
from . import theme

CARD_W, CARD_H = 80, 116
SUIT_SYMBOLS = {"H": "♥", "D": "♦", "C": "♣", "S": "♠"}
RANK_NAMES = {1: "A", 11: "J", 12: "Q", 13: "K"}


def rank_name(rank: int) -> str:
    return RANK_NAMES.get(rank, str(rank))


def pretty_codes(codes: str) -> str:
    """'AS 10H' -> 'A♠ 10♥' (for the history table)."""
    return " ".join(c[:-1] + SUIT_SYMBOLS.get(c[-1], c[-1]) for c in codes.split())


def _rounded_rect(canvas, x1, y1, x2, y2, r=10, **kw):
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(pts, smooth=True, **kw)


def draw_card(canvas, x, y, card, back_color="Blue"):
    """Draws one card with its top-left corner at (x, y)."""
    if not card.faceUp:
        color = theme.CARD_BACKS.get(back_color, theme.CARD_BACKS["Blue"])
        _rounded_rect(canvas, x, y, x + CARD_W, y + CARD_H, fill=color, outline="#ffffff", width=2)
        _rounded_rect(canvas, x + 7, y + 7, x + CARD_W - 7, y + CARD_H - 7, r=6, fill="", outline="#ffffff")
        cx, cy = x + CARD_W / 2, y + CARD_H / 2
        for dx, dy in ((0, 0), (0, -28), (0, 28)):
            canvas.create_polygon(cx + dx, cy + dy - 12, cx + dx + 12, cy + dy, cx + dx, cy + dy + 12,
                                  cx + dx - 12, cy + dy, fill="", outline="#ffffff", width=2)
        return
    color = theme.CARD_RED if card.suit in "HD" else theme.CARD_BLACK
    symbol = SUIT_SYMBOLS[card.suit]
    label = rank_name(card.rank)
    _rounded_rect(canvas, x, y, x + CARD_W, y + CARD_H, fill=theme.CARD_FACE, outline="#9a9a9a", width=1)
    canvas.create_text(x + 8, y + 6, text=label, anchor="nw", fill=color, font=(theme.FAMILY, 15, "bold"))
    canvas.create_text(x + 9, y + 27, text=symbol, anchor="nw", fill=color, font=(theme.FAMILY, 13))
    canvas.create_text(x + CARD_W / 2, y + CARD_H / 2 + 6, text=symbol, fill=color, font=(theme.FAMILY, 34))
    canvas.create_text(x + CARD_W - 8, y + CARD_H - 6, text=label, anchor="se", fill=color,
                       font=(theme.FAMILY, 15, "bold"))
