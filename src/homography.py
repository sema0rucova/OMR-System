"""Aşama 4 · Homografi (görevler #18, #19, #20).

Fotoğrafta eğik duran kâğıdı düz bir dikdörtgene çevirmek için "perspektif dönüşümü" (homografi) gerekir.
4 köşe çiftinden 3x3 bir H matrisi hesaplanır.

Hepsi sadece NumPy dizileriyle elle yazıldı: cv2.getPerspectiveTransform, np.linalg.solve/inv/svd KULLANILMADI
(bunlar yalnızca testlerde ve deneylerde bağımsız doğrulama için kullanılır).

Koordinat sözleşmesi (INTERFACE.md ile aynı): nokta = (x=sütun, y=satır); köşe sırası TL, TR, BR, BL.
H şu yönde çalışır:   dst ~ H · src   (homojen koordinatla; x' = (h11 x + h12 y + h13) / (h31 x + h32 y + h33))
"""
import numpy as np

from . import config as C


# --------------------------------------------------------------------------
# #18  Hedef dikdörtgen
# --------------------------------------------------------------------------
def target_corners(width=None, height=None):
    """Düzleştirilmiş kâğıdın köşeleri: TL, TR, BR, BL.

    Piksel merkezleri tam sayı koordinatlardadır, bu yüzden son piksel (w-1, h-1)'dir.
    Böylece çıktı tam olarak width x height piksel olur ve kâğıdın kenarları görüntü kenarına oturur.
    Varsayılan boyut config.WARP_W x config.WARP_H = 850 x 1100 (A4 oranı 1 : 1.294).
    """
    w = C.WARP_W if width is None else width
    h = C.WARP_H if height is None else height
    return np.array([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]], dtype=np.float64)


# --------------------------------------------------------------------------
# Elle yazılmış doğrusal sistem çözücü (np.linalg.solve yerine)
# --------------------------------------------------------------------------
def solve_linear(A, b, tol=1e-12):
    """A x = b sistemini Gauss eliminasyonu + kısmi pivotlama ile çözer.

    Kısmi pivotlama: her adımda, o sütunda mutlak değeri en büyük satırı pivot yap.
    Küçük sayıya bölmeyi önler (yuvarlama hatası büyümez).
    Matris tekilse (pivot ~ 0) ValueError verir: örn. 3 köşe aynı doğru üzerindeyse.
    """
    A = np.array(A, dtype=np.float64)          # kopya: girdiyi bozma
    b = np.array(b, dtype=np.float64)
    n = A.shape[0]
    if A.shape != (n, n) or b.shape != (n,):
        raise ValueError("A must be square (n,n) and b must be (n,)")
    scale = max(np.abs(A).max(), 1.0)
    for k in range(n):
        p = k + int(np.argmax(np.abs(A[k:, k])))      # en büyük pivotun satırı
        if abs(A[p, k]) < tol * scale:
            raise ValueError("singular system: degenerate corners (e.g. 3 points on one line)")
        if p != k:
            A[[k, p]] = A[[p, k]]
            b[[k, p]] = b[[p, k]]
        for i in range(k + 1, n):                      # k. sütunun altını sıfırla
            f = A[i, k] / A[k, k]
            A[i, k:] -= f * A[k, k:]
            b[i] -= f * b[k]
    x = np.zeros(n)
    for i in range(n - 1, -1, -1):                     # geriye doğru yerine koy
        x[i] = (b[i] - A[i, i + 1:] @ x[i + 1:]) / A[i, i]
    return x


# --------------------------------------------------------------------------
# #19  DLT: 4 nokta eşleşmesi -> 8x8 doğrusal sistem
# --------------------------------------------------------------------------
def _check_points(src, dst):
    src = np.asarray(src, dtype=np.float64)
    dst = np.asarray(dst, dtype=np.float64)
    if src.shape != (4, 2) or dst.shape != (4, 2):
        raise ValueError("src and dst must be (4,2)")
    return src, dst


def build_dlt_system(src, dst):
    """8x8 sistemi kurar:  A h = b,  h = [h11 h12 h13 h21 h22 h23 h31 h32],  h33 = 1.

    Her nokta çifti (x,y) -> (u,v) iki denklem verir (paydayı çarpınca doğrusal olur):
        h11 x + h12 y + h13           - h31 x u - h32 y u = u
                    h21 x + h22 y + h23 - h31 x v - h32 y v = v
    4 nokta x 2 denklem = 8 denklem, 8 bilinmeyen.
    """
    src, dst = _check_points(src, dst)
    A = np.zeros((8, 8))
    b = np.zeros(8)
    for i in range(4):
        x, y = src[i]
        u, v = dst[i]
        A[2 * i] = [x, y, 1, 0, 0, 0, -x * u, -y * u]
        A[2 * i + 1] = [0, 0, 0, x, y, 1, -x * v, -y * v]
        b[2 * i], b[2 * i + 1] = u, v
    return A, b


def _normalization(pts):
    """Hartley normalizasyonu: noktaları merkeze taşı, merkeze ortalama uzaklık sqrt(2) olacak şekilde ölçekle.
    Fotoğraf koordinatları binlerce, hedef yüzlerce olabilir; ölçekleri eşitlemek sistemin sayısal
    koşulunu iyileştirir. Döndürür: (T, T_ters) -- ikisi de 3x3 benzerlik matrisi (ters kapalı formda)."""
    c = pts.mean(axis=0)
    d = np.sqrt(((pts - c) ** 2).sum(axis=1)).mean()
    s = np.sqrt(2.0) / d if d > 0 else 1.0
    T = np.array([[s, 0, -s * c[0]], [0, s, -s * c[1]], [0, 0, 1.0]])
    Ti = np.array([[1 / s, 0, c[0]], [0, 1 / s, c[1]], [0, 0, 1.0]])
    return T, Ti


# --------------------------------------------------------------------------
# #20  Sistemi çöz -> H; köşeleri H ile map ederek doğrula
# --------------------------------------------------------------------------
def compute_homography(src_pts, dst_pts, normalize=True):
    """4 nokta eşleşmesinden 3x3 homografi H (dst ~ H src). H[2,2] = 1.

    normalize=True: önce Hartley normalizasyonu uygulanır (varsayılan), sonra H geri dönüştürülür.
    4 nokta için çözüm normalizasyonla da onsuz da matematiksel olarak aynıdır; fark sayısal doğruluktadır.
    """
    src, dst = _check_points(src_pts, dst_pts)
    if normalize:
        Ts, Ts_i = _normalization(src)
        Td, Td_i = _normalization(dst)
        s = (np.c_[src, np.ones(4)] @ Ts.T)[:, :2]
        d = (np.c_[dst, np.ones(4)] @ Td.T)[:, :2]
    else:
        s, d = src, dst
    A, b = build_dlt_system(s, d)
    h = solve_linear(A, b)
    Hn = np.append(h, 1.0).reshape(3, 3)
    H = Td_i @ Hn @ Ts if normalize else Hn
    if abs(H[2, 2]) < 1e-15:
        raise ValueError("H[2,2] ~ 0: the transform goes to infinity")
    return H / H[2, 2]


def apply_homography(H, pts):
    """(N,2) noktaları H ile dönüştürür (homojen bölme ile). Tek nokta (2,) de verilebilir."""
    pts = np.asarray(pts, dtype=np.float64)
    single = pts.ndim == 1
    p = np.atleast_2d(pts)
    q = np.c_[p, np.ones(len(p))] @ np.asarray(H).T
    w = q[:, 2:3]
    if np.any(np.abs(w) < 1e-12):
        raise ValueError("homogeneous coordinate w ~ 0: the point goes to infinity")
    out = q[:, :2] / w
    return out[0] if single else out


def reprojection_error(H, src, dst):
    """Her köşe için |H(src) - dst| (Öklid, piksel). Doğru H'de ~1e-10 civarı olmalı."""
    src, dst = _check_points(src, dst)
    return np.sqrt(((apply_homography(H, src) - dst) ** 2).sum(axis=1))


def invert_homography(H):
    """3x3 matrisin tersi (adjugate / determinant, kapalı formül). H dst~H src ise sonuç dst->src yönüdür.
    Warp'ta (#21) çıktı pikselinden kaynak fotoğrafa gitmek için gerekecek."""
    H = np.asarray(H, dtype=np.float64)
    a, b, c = H[0]; d, e, f = H[1]; g, h, i = H[2]
    det = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
    if abs(det) < 1e-18:
        raise ValueError("H is singular")
    adj = np.array([[e * i - f * h, c * h - b * i, b * f - c * e],
                    [f * g - d * i, a * i - c * g, c * d - a * f],
                    [d * h - e * g, b * g - a * h, a * e - b * d]])
    Hi = adj / det
    return Hi / Hi[2, 2]


# --------------------------------------------------------------------------
# Yardımcı: köşe sırası / dışbükeylik kontrolü
# --------------------------------------------------------------------------
def is_convex_quad(pts):
    """Dörtgenin köşeleri verilen sırayla dışbükey bir çokgen oluşturuyor mu?
    Ardışık kenarların vektörel çarpımlarının işareti aynı olmalı. Sıra karışırsa (çapraz) False döner."""
    p = np.asarray(pts, dtype=np.float64)
    s = []
    for i in range(4):
        a, b, c = p[i], p[(i + 1) % 4], p[(i + 2) % 4]
        s.append((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]))
    s = np.array(s)
    return bool((s > 0).all() or (s < 0).all())


# --------------------------------------------------------------------------
# Karşılaştırma için alternatif: afin dönüşüm (3 nokta, 6 bilinmeyen)
# --------------------------------------------------------------------------
def compute_affine(src_pts, dst_pts):
    """İlk 3 nokta çiftinden afin dönüşüm (paralelliği korur, perspektifi KORUMAZ). Yalnızca
    homografiyle karşılaştırmak için: eğik çekimde neden afin yetmediğini göstermek amacıyla."""
    src, dst = _check_points(src_pts, dst_pts)
    A = np.zeros((6, 6)); b = np.zeros(6)
    for i in range(3):
        x, y = src[i]
        A[2 * i] = [x, y, 1, 0, 0, 0]
        A[2 * i + 1] = [0, 0, 0, x, y, 1]
        b[2 * i], b[2 * i + 1] = dst[i]
    h = solve_linear(A, b)
    return np.array([[h[0], h[1], h[2]], [h[3], h[4], h[5]], [0.0, 0.0, 1.0]])


# --------------------------------------------------------------------------
# Kâğıt (A4) köşelerinin şablon (sheet) koordinatındaki yeri
# --------------------------------------------------------------------------
def a4_paper_corners_in_sheet(dpi=200, margin_mm=15):
    """Fiziksel A4 kâğıdın 4 köşesi (TL, TR, BR, BL), 850x1100 şablonun koordinat sisteminde.

    NEDEN GEREKLİ: şablon, A4 sayfaya kenar boşluğuyla (`make_template.a4_pdf`) yerleştirilir. Yani şablonun
    siyah çerçevesi kâğıdın KENARI DEĞİL; kâğıt şablondan daha büyüktür. Fotoğrafta bulunan KÂĞIT köşeleri
    850x1100 dikdörtgenin köşelerine gönderilirse baloncuk ızgarası kayar. Doğru hedef: kâğıt köşeleri -> bu köşeler
    (negatif koordinatlar normaldir: kâğıt, şablonun dışına taşar). Çıktı yine şablon bölgesi [0,850) x [0,1100)'dir.
    Sayılar make_template.a4_pdf ile aynı kaynaktan (A4 = 8.27 x 11.69 inç, dpi, kenar boşluğu) türetilir.
    """
    pw, ph = int(8.27 * dpi), int(11.69 * dpi)
    m = int(margin_mm / 25.4 * dpi)
    s = C.WARP_W / (pw - 2 * m)                       # sayfa pikseli -> şablon pikseli
    page = np.array([[0, 0], [pw, 0], [pw, ph], [0, ph]], dtype=np.float64)
    return (page - m) * s
