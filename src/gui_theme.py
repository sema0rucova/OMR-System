"""Arayüz renk temaları (tkinter'sız, önizlemede ve testlerde de kullanılabiliyor).

İki tema var: "renkli" (açık renkli, pastel ve hareketli balonlar; projeksiyonda ya da ekran paylaşırken rahat görünüyor)
ve "kis" (açık mavi kış gökyüzü, yağan kar). İkisinde de koyu zemin yok.
"""

def mix(c1, c2, t):
    """İki #RRGGBB rengi arasında doğrusal bir karışım verir."""
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(x + (y - x) * t) for x, y in zip(a, b))


_TILE = {"correct": ("#DCFCE7", "#166534"), "wrong": ("#FEE2E2", "#991B1B"), "blank": ("#E8EEF5", "#475569"),
         "invalid": ("#FFEDD5", "#9A3412"), "empty": ("#EEF3F9", "#A3B3C7")}

PALETTES = {
    "renkli": dict(
        NAME="Colorful", ICON="☀", KIND="bubbles",
        BG0="#E8F0FF", SKY=None, CARD="#FFFFFF", LINE="#D3DEF0", TEXT="#0F172A", MUTED="#475569", DIM="#94A3B8",
        ACCENT="#0891B2", ACCENT_DK="#0E7490", VIOLET="#7C3AED", VIOLET_HOVER="#6D28D9",
        GOOD="#16A34A", BAD="#DC2626", WARN="#D97706", ORANGE="#EA580C",
        PRIMARY="#2563EB", PRIMARY_HOVER="#1D4ED8", ON_PRIMARY="#FFFFFF",
        BTN2="#E2E8F0", BTN2_HOVER="#CBD5E1", BTN2_FG="#0F172A", DIS_BG="#E2E8F0", DIS_FG="#94A3B8", TRACK="#E2E8F0",
        BANNER_WARN=("#FEF3C7", "#92400E"), BANNER_ERR=("#FEE2E2", "#991B1B"),
        INPUT_BG="#F1F5F9", INPUT_FG="#1D4ED8", THUMB_BG="#F1F5F9",
        HEAD_TITLE="#0B2545", HEAD_ACCENT="#2563EB", HEAD_SUB="#334155", STATUS="#334155", CREDIT="#64748B",
        STEP_IDLE_FILL="#FFFFFF", STEP_IDLE_LINE="#9DB4D0", STEP_LINE="#9DB4D0", STEP_IDLE_TEXT="#64748B",
        BLOBS=(("#A78BFA", 0.0), ("#67E8F9", 2.1), ("#F9A8D4", 4.2), ("#86EFAC", 5.5)), BLOB_STRENGTH=0.8,
        PARTICLES=("#A78BFA", "#22D3EE", "#F472B6", "#4ADE80", "#FBBF24"), SNOW_EDGE=None, TILE=_TILE),
    "kis": dict(
        NAME="Winter", ICON="❄", KIND="snow",
        BG0="#9CC6EA", SKY=("#7DB4E2", "#B2D3EF"), CARD="#F8FBFF", LINE="#B5D0EA", TEXT="#0B2A4A", MUTED="#3F5F80", DIM="#8FA9C4",
        ACCENT="#1D6FB8", ACCENT_DK="#155A99", VIOLET="#4F63D8", VIOLET_HOVER="#3F51BF",
        GOOD="#15803D", BAD="#C62828", WARN="#B45309", ORANGE="#C2410C",
        PRIMARY="#1F7AC9", PRIMARY_HOVER="#1763A8", ON_PRIMARY="#FFFFFF",
        BTN2="#DCEAF7", BTN2_HOVER="#C5DBF0", BTN2_FG="#0B2A4A", DIS_BG="#DCE6F0", DIS_FG="#8FA9C4", TRACK="#DCE9F5",
        BANNER_WARN=("#FEF3C7", "#92400E"), BANNER_ERR=("#FEE2E2", "#991B1B"),
        INPUT_BG="#EAF3FB", INPUT_FG="#155A99", THUMB_BG="#EAF3FB",
        HEAD_TITLE="#08243F", HEAD_ACCENT="#0F4C8A", HEAD_SUB="#0F3358", STATUS="#0B2A4A", CREDIT="#3F5F80",
        STEP_IDLE_FILL="#F8FBFF", STEP_IDLE_LINE="#6E9CC8", STEP_LINE="#6E9CC8", STEP_IDLE_TEXT="#3F5F80",
        BLOBS=(("#FFFFFF", 0.0), ("#BFE0FA", 2.6)), BLOB_STRENGTH=0.6,
        PARTICLES=("#FFFFFF", "#FFFFFF", "#F4FAFF"), SNOW_EDGE="#9CC3E6", TILE=_TILE),
}
THEME_ORDER = ("renkli", "kis")
