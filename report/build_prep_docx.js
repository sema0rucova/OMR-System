// Sunuma hazırlık dosyası (Türkçe).  Çalıştır (repo kökünden):  node report/build_prep_docx.js
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, ShadingType,
  AlignmentType, LevelFormat, HeadingLevel, BorderStyle, PageBreak,
} = require("docx");

const FONT = "Calibri";
const W = 9638; // A4, 2 cm kenar boşluğu → içerik genişliği (DXA)
const NAVY = "12355B", TEAL = "0F766E", GREY = "5A6370", AMBER = "B45309";

const r = (t, o = {}) => new TextRun({ text: t, font: FONT, size: 22, ...o });
const P = (t, o = {}) => new Paragraph({ spacing: { after: 100, line: 276 }, ...o.p, children: Array.isArray(t) ? t : [r(t, o.r)] });
const B = (t, lvl = 0) => new Paragraph({ numbering: { reference: "b", level: lvl }, spacing: { after: 60 }, children: Array.isArray(t) ? t : [r(t)] });
const H1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: t, font: FONT })] });
const H2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: t, font: FONT })] });
const EN = (t) => new Paragraph({ spacing: { after: 100, line: 276 }, indent: { left: 240 },
  border: { left: { style: BorderStyle.SINGLE, size: 12, color: TEAL, space: 8 } }, children: [r(t, { italics: true })] });
const NOTE = (t) => new Paragraph({ spacing: { after: 100 }, children: [r("Not: ", { bold: true, color: AMBER }), r(t, { color: GREY })] });
const bd = { style: BorderStyle.SINGLE, size: 4, color: "BFC7D1" };
const borders = { top: bd, bottom: bd, left: bd, right: bd };

function table(widths, rows, headFill = NAVY) {
  const mk = (txt, i, head) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA }, borders,
    margins: { top: 60, bottom: 60, left: 90, right: 90 },
    shading: head ? { fill: headFill, type: ShadingType.CLEAR, color: "auto" } : undefined,
    children: String(txt).split("\n").map((l) => new Paragraph({ spacing: { after: 20 }, children: [r(l, { size: 19, bold: head, color: head ? "FFFFFF" : "1F2633" })] })),
  });
  return new Table({
    width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA }, columnWidths: widths,
    rows: rows.map((row, ri) => new TableRow({ tableHeader: ri === 0, cantSplit: true, children: row.map((c, i) => mk(c, i, ri === 0)) })),
  });
}
const gap = () => new Paragraph({ spacing: { after: 120 }, children: [] });

const c = []; // içerik

// ------------------------------------------------------------------ kapak
c.push(new Paragraph({ spacing: { before: 400, after: 120 }, children: [new TextRun({ text: "Sunuma Hazırlık Dosyası", font: FONT, size: 44, bold: true, color: NAVY })] }));
c.push(P("Otomatik OMR Sistemi — CENG471 Görüntü İşlemeye Giriş, Proje ID8", { r: { size: 26, color: GREY } }));
c.push(P("Sama Orujova (23118080401) · Roujina Ghasemi (23118080406)", { r: { size: 22, color: GREY } }));
c.push(gap());
c.push(P([r("Bu dosya ne işe yarar: ", { bold: true }), r("10 dakikalık sunumun (her kişi 5 dk) zaman planını, slayt slayt konuşma metnini (İngilizce, yanında Türkçe not), her kişinin bilmesi gereken kod bölümlerini, canlı demo adımlarını ve jüriden gelebilecek sorulara hazır cevapları içerir. Sunum dili İngilizce olduğu için konuşma metinleri İngilizce yazıldı; açıklamalar Türkçe.")]));
c.push(P([r("En önemli kural (proje yönergesi): ", { bold: true, color: AMBER }), r("Her iki kişi de projenin TAMAMINI açıklayabilmeli. Teknik anlayışını gösteremeyen kişi o proje notundan 0 alır. Bu yüzden 4. bölümdeki soru-cevapları ve 3. bölümdeki kod haritasını ikiniz de baştan sona okuyun; Roujina Sama'nın bölümünü, Sama Roujina'nın bölümünü anlatabilecek düzeyde bilmeli.")]));

// ------------------------------------------------------------------ 1 plan
c.push(H1("1. Zaman planı ve kim hangi slaytı anlatıyor"));
c.push(table([700, 2000, 1500, 5438], [
  ["Slayt", "Konu", "Süre", "Kim / not"],
  ["1", "Başlık, ekip, görev dağılımı", "0:20", "Roujina — kendimizi tanıt, işi ikiye böldüğümüzü söyle"],
  ["2", "Problem ve pipeline", "0:45", "Roujina — mavi kutular Roujina'nın, yeşil kutular Sama'nın"],
  ["3", "İlgili çalışmalar", "0:40", "Roujina — iki ana makale + OpenCV tabanlı araçlar"],
  ["4", "Veri", "0:30", "Roujina — 14 fotoğraf, 6 kâğıt, 280 soru"],
  ["5", "Kenar bulma + morfoloji", "1:20", "Roujina — görev listesi #6–#13"],
  ["6", "Kâğıdı bulma (köşeler)", "1:20", "Roujina — görev listesi #14–#17, sonda Sama'ya devir"],
  ["", "Roujina toplam", "≈5:00", ""],
  ["7", "Homografi + warping", "1:15", "Sama — görev listesi #18–#23"],
  ["8", "Baskı geometrisi bulgusu + ince hizalama", "1:00", "Sama — #24 (hizalama)"],
  ["9", "Baloncuk okuma + puanlama", "0:50", "Sama — #25–#28"],
  ["10", "Sonuçlar", "1:00", "Sama — #29–#31 deney sonuçları"],
  ["11", "Sınırlar ve öğrendiklerimiz", "0:45", "Sama anlatır; son cümleyi (öğrenme çıktısı) HER İKİNİZ söyler"],
  ["", "Sama toplam", "≈4:50", ""],
  ["12", "Canlı demo", "3–4 dk (ek)", "İkiniz birlikte; adımlar 5. bölümde"],
], NAVY));
c.push(gap());
c.push(NOTE("Yönerge: en az 10 dakika sunum + 5 dakika soru-cevap + canlı demo. Demo süresi sunumun 10 dakikasına dahil mi değil mi dersin hocasına sorun; plan hem 10 dk'yı slaytlarla doldurur hem de demoyu ayrıca (≈3 dk) bırakır. Süre kısalırsa 3. ve 11. slaytı kısaltın. Konuşma hızı: dakikada yaklaşık 130 kelime; metinler buna göre yazıldı. En az bir kez saatle prova yapın."));

// ------------------------------------------------------------------ 2 metinler
c.push(new Paragraph({ children: [new PageBreak()] }));
c.push(H1("2. Slayt slayt konuşma metni"));
c.push(P("İngilizce paragraf = konuşma metni (ezberlemeyin, kendi cümlelerinizle söyleyin; sayılar ve terimler doğru kalsın). “Not” = Türkçe açıklama / dikkat edilecekler."));

const slides = [
  ["Slayt 1 — Başlık (Roujina, 0:20)", TEAL,
    "Hello, we are Roujina and Sama. Our project is an automatic grader for multiple-choice answer sheets: you take a photo with a phone, and the program returns the answers and the score. All image-processing steps are written by us in NumPy, without OpenCV. I will present the first half of the pipeline, from the photo to the four paper corners. Sama will present the second half, from the corners to the score, and the results. At the end we will show a live demo.",
    "Şu cümleyi mutlaka söyleyin: görüntü işleme adımlarının hepsi bizim yazdığımız NumPy kodu (src/ içinde cv2, skimage, scipy.ndimage yok). Hoca bunu bilerek puanlıyor."],
  ["Slayt 2 — Problem ve pipeline (Roujina, 0:45)", TEAL,
    "The input is one phone photo of a printed sheet with twenty questions and five options each. The output is, for every question, the marked option, or blank, or multiple marks, and the final score. The difficulty is that a real photo is tilted, has perspective distortion, shadows, blur and printing errors. Our success criteria are simple: all answers correct, and never a silent wrong grade. If the photo is bad, the program must say so. Here is the pipeline. The blue steps are mine: edge detection and finding the four paper corners. The teal steps are Sama's: homography, warping, binarization, reading the bubbles and grading.",
    "Pipeline: Foto → Kenarlar (Gaussian, Sobel, NMS, Otsu) → Kâğıt köşeleri (bileşenler, hull, doğru uydurma) → Homografi (DLT 8×8) → Düzeltilmiş sayfa (ters eşleme, bilinear) → Doluluk oranı (adaptif eşik) → Puan. Başarı ölçütü: 'sessiz yanlış not yok'."],
  ["Slayt 3 — İlgili çalışmalar (Roujina, 0:40)", TEAL,
    "There are two central studies. Hernández-Mier and colleagues, in 2025, graded about six thousand scanned sheets with Otsu thresholding, a homography and morphology, and report 99.95 percent correct answers. Arias Fisteus and colleagues built Eyegrade in 2013; it works with webcam images, uses an adaptive threshold and Hough lines, and reports 97 percent. Open-source tools such as OMRChecker and the PyImageSearch tutorial use OpenCV for every geometric step. We only read their documentation and reused no code. Our position is the same classical chain, written from scratch, aimed at phone photos, plus a study of how and when it fails. We do not claim to beat their accuracy, because their datasets are much larger.",
    "Dürüst ol: 'onlardan iyiyiz' DEME. Veri setleri farklı (6029 tarama vs. bizim 14 fotoğraf). Raporda tam künye var (J. Imaging 11(9):308; JSET 22(4):560–571)."],
  ["Slayt 4 — Veri (Roujina, 0:30)", TEAL,
    "Our data is self-collected, because there is no public benchmark for this layout. We printed our own sheet, filled it according to a plan with deliberate hard cases, and photographed it flat, tilted, in shadow and in dim light. That gives fourteen photos of six sheets and two hundred eighty labelled questions. The ground truth comes from our filling plan, not from our algorithm. Our system has no training, so there is no train-test split. We tuned and tested on the same fourteen photos, and we state this as a limitation.",
    "Sayılar: 14 foto (3 tanesi 3024×4032, 11'i ≈960×1280), 6 kâğıt A–F, 280 soru = 268 tek işaret + 6 boş + 6 çoklu. Cevap anahtarı BADCEABDCEEBCADBACDE. Gerçek zemin 'doldurma planından' → elle kontrol ettiniz mi? Raporda bu cümleyi doğrulayın."],
  ["Slayt 5 — Kenar bulma ve morfoloji (Roujina, 1:20)", TEAL,
    "First, gray conversion, then a Gaussian blur with sigma 1.5, which removes paper texture. The Sobel filters give the horizontal and vertical derivatives; the gradient magnitude is the square root of Gx squared plus Gy squared. Non-maximum suppression keeps only the local maxima along the gradient direction, so edges become one pixel wide. The threshold comes from Otsu's method, which chooses the split of the magnitude histogram that maximizes the between-class variance, so we have no manual parameter. One detail: we compute Otsu before suppression. In our first version we computed it after, the threshold rose, and the weak outer border of the paper broke. Finally, a three-by-three closing joins one-pixel gaps. We also tested opening, but on one-pixel edges it deletes everything, F1 drops to zero, so we do not use it. We checked sigma from one to four, other closing shapes and switching suppression off: the paper is found in all fourteen photos and the corners move by at most one pixel; only without suppression up to 3.6 pixels.",
    "Bu slayttaki her kelimeyi Roujina bilmeli, Sama da açıklayabilmeli. Fonksiyonlar: rgb_to_gray, gaussian_blur, sobel_gradients, gradient_magnitude, non_max_suppression, otsu_threshold, closing (src/preprocess.py, edges.py, morphology.py)."],
  ["Slayt 6 — Kâğıdı bulma (Roujina, 1:20)", TEAL,
    "From the edge map we label the 8-connected components with a breadth-first search and keep the three largest. We compute their convex hull with Andrew's monotone chain. Among the hull vertices we search the four that form the quadrilateral with the largest area. We reject it if the area is outside ten to ninety-nine point five percent of the image, if it is not convex, or if the side ratio is above six; then the program says paper not found. A rounded paper corner would bias the hull, so we refine: we fit a total-least-squares line to the edge points near each side, reject outliers, and intersect neighbouring lines. The four corners, ordered top-left, top-right, bottom-right, bottom-left, go to Sama. This step takes about 0.09 seconds. Sama, please continue.",
    "Neden TLS (toplam en küçük kareler)? Dik uzaklığı en aza indirir; y=ax+b dikey doğruda patlar. Fonksiyonlar: label_components, largest_components, convex_hull, best_quadrilateral, fit_line_robust, intersect_lines, find_paper_corners (contours.py, paper.py). Süre: 0.07–0.12 s ölçüldü."],
  ["Slayt 7 — Homografi ve warping (Sama, 1:15)", NAVY,
    "Four corner pairs give eight linear equations, with the last matrix entry fixed to one. We build this eight-by-eight system, the direct linear transform, and solve it with our own Gaussian elimination with partial pivoting. We normalize the points first, as Hartley proposed, which reduces the condition number from about ten to the seventh to 3.4. The target is the whole A4 paper in template coordinates, because the template is printed inside a fifteen-millimetre margin. To warp, we use inverse mapping: for every output pixel we compute the source position with the inverse homography and sample the photo with bilinear interpolation. Forward mapping would leave 56 to 66 percent of the output empty on our one-megapixel photos. An affine map is not enough: on tilted pages its mean error is 64 to 214 pixels, while a bubble has a radius of 12 pixels. Because four corners can be assigned in four cyclic orders, we test the four orientations with a normalized cross-correlation.",
    "Her çıktı pikseli için kaynak koordinat: [u,v,w]ᵀ = H⁻¹[x,y,1]ᵀ, kaynak nokta (u/w, v/w). Köşe sırasını kaydırmak yeniden-projeksiyon hatasını 0 yapar ama sayfayı döndürür — bu yüzden NCC ile yön seçimi var (doğru ≈0.82, yanlış ≈0.17). Fonksiyonlar: compute_homography, build_dlt_system, solve_linear, invert_homography, warp_perspective, inverse_map, bilinear_sample."],
  ["Slayt 8 — Baskı geometrisi (Sama, 1:00)", NAVY,
    "After warping we measured how far each bubble ring is from the template. Our expectation was that better corners give better alignment. The result was no: crude corners 5.2 pixels, hull 7.4, line fit 6.9. The offsets were the same in every photo, so they were systematic. The cause is the printing: the sheet was scaled by about minus 0.9 percent horizontally and shifted by about five pixels. So we added a fine registration: we compare each printed ring with the blank template by normalized cross-correlation, fit an affine displacement, correct the target and warp once more. The mean misalignment drops to 0.57 pixels, and the last wrong answer disappears. One caveat: after registration this metric is partly self-referential; the independent evidence is the reading accuracy and the unmarked fill ratio of zero.",
    "Tablo: kaba köşe 5.21 px (279/280, 13/14 tam puan), hull 7.43, hull+çizgi 6.90 (hepsi 279/280), ince hizalama sonrası 0.57 px ve 280/280, 14/14. Bu slayt 'beklentimiz yanlış çıktı' dersi — jüri bunu sever; ama kendi metriğimizin döngüsel olduğunu da söyleyin."],
  ["Slayt 9 — Okuma ve puanlama (Sama, 0:50)", NAVY,
    "On the registered page we binarize with an adaptive local mean: a 61-pixel window, computed fast with an integral image, and a pixel counts as dark if it is more than 15 percent below that local mean. The fill ratio of a bubble is the share of dark pixels inside a disk of 0.6 times the radius, so the printed ring is excluded. The decision rule: if the strongest option is below 0.40, the question is blank. Otherwise every option with at least 0.7 times the maximum counts as marked. One marked option is the answer, several are a multiple mark, which is invalid, none is blank. The score is the number of correct answers out of twenty. This grading policy is our own assumption. Fills between 0.20 and 0.75 are flagged as uncertain.",
    "Adaptif eşik: piksel < yerel_ortalama × (1 − c) ise koyu (pencere 61, c=0.15; gölgede de çalışır çünkü fark parlaklıkla ölçeklenir). Entegral görüntü → pencere toplamı O(1). Fonksiyonlar: adaptive_threshold, local_mean, integral_image, fill_ratio, decide, grade."],
  ["Slayt 10 — Sonuçlar (Sama, 1:00)", NAVY,
    "All 280 answers are read correctly and all 14 scores are exact. Marked bubbles have a fill of at least 0.64, unmarked ones at most zero, so the threshold sits in the middle of a plateau: zero errors for any threshold from 0.05 to 0.60. We also ran a stress test: three photos, twenty-two degradations, sixty-six runs. Forty-six were correct, twenty ended with an explicit error message, and none gave a silent wrong grade. Noise, blur sigma 2, darkness, low contrast, shadows and rotations by 90 and 180 degrees are handled; strong blur, very low resolution, a cropped border or no paper are rejected with a message. The main lesson: with a global Otsu threshold, a gradient shadow made four of six cases silently wrong, so we switched to the adaptive threshold. We made that choice after seeing this test, so it is not an independent validation. Again: tuning and testing used the same fourteen photos.",
    "'4 of 6' = stage9_stress_otsu.csv; adaptif eşikte hepsi doğru. Süre: 3–6 s/foto (12 MP olanlar daha yavaş). Bu sonuçları raporda Tablo/Şekil olarak da gösteriyoruz."],
  ["Slayt 11 — Sınırlar ve öğrenilenler (Sama, 0:45)", NAVY,
    "The limits: fourteen photos, one printer and one phone, no independent test set; a fixed layout of twenty questions with five options; the paper must lie flat with four visible corners; and half-filled bubbles depend on one threshold. What we learned: first, measure before assuming; corner accuracy was not the bottleneck, the printing geometry was. Second, a failure must be loud: explicit errors are better than silent wrong grades. Third, tests need mutation checks, and tuning data is not test data. (Then each of us adds one personal sentence about what he or she learned.)",
    "Son kısımda HER İKİNİZ kendi öğrenme cümlenizi söyleyin (slayttaki turuncu yazıyı kendi cümlenizle değiştirin). Raporun 'Individual contributions and learning outcomes' bölümüyle tutarlı olsun."],
  ["Slayt 12 — Canlı demo (ikiniz, ≈3 dk)", GREY,
    "Now we run the program live, offline, on our laptop. Roujina starts with a tilted photo and shows the corner detection; Sama shows the grading of a sheet with double marks and half-filled bubbles. Then we show a strong shadow, and a blurred photo that the program rejects with a clear message.",
    "Adımlar ve komutlar 5. bölümde."],
];
for (const [title, col, en, note] of slides) {
  c.push(H2(title));
  c.push(EN(en));
  c.push(NOTE(note));
}

// ------------------------------------------------------------------ 3 kod haritası
c.push(new Paragraph({ children: [new PageBreak()] }));
c.push(H1("3. Kod haritası: hangi dosyada ne var"));
c.push(P("Canlı demoda jüri “bu kısmın kodunu göster” diyebilir. Her dosya src/ klasöründedir. Aşağıdaki fonksiyon adları gerçek kodla birebir aynıdır."));
c.push(H2("Roujina'nın bölümü (görev listesi #6–#17)"));
c.push(table([2000, 7638], [
  ["Dosya", "Önemli fonksiyonlar ve ne yaptıkları"],
  ["preprocess.py", "rgb_to_gray (0.299 R + 0.587 G + 0.114 B), load_gray, shrink, pad_image, convolve2d (kendi konvolüsyonumuz), gaussian_kernel_1d / gaussian_kernel (boyut 2⌈3σ⌉+1), gaussian_blur (ayrılabilir)"],
  ["edges.py", "sobel_gradients (Gx, Gy), gradient_magnitude (√(Gx²+Gy²)), gradient_direction (atan2), otsu_threshold (sınıflar arası varyans), non_max_suppression, threshold_edges, edge_map (tüm zincir)"],
  ["morphology.py", "structuring_element, dilate, erode, opening, closing"],
  ["contours.py", "label_components (8-komşu, BFS), largest_components, convex_hull (Andrew), polygon_area, best_quadrilateral (en büyük alanlı 4 köşe), order_corners, fit_line (TLS), fit_line_robust, intersect_lines"],
  ["paper.py", "detect_paper, refine_corners (kenar noktalarına doğru uydurma), find_paper_corners (dışarıya verilen ana fonksiyon), PaperNotFound (hata)"],
]));
c.push(gap());
c.push(H2("Sama'nın bölümü (görev listesi #18–#28)"));
c.push(table([2000, 7638], [
  ["Dosya", "Önemli fonksiyonlar ve ne yaptıkları"],
  ["homography.py", "target_corners, a4_paper_corners_in_sheet (A4 kâğıt köşeleri şablon koordinatında (−70.7,−70.7)…(920.7,1330.7)), build_dlt_system (8×8), solve_linear (Gauss + kısmi pivotlama), compute_homography (Hartley normalizasyonu dahil), apply_homography, invert_homography, reprojection_error, compute_affine"],
  ["warp.py", "inverse_map, bilinear_sample, block_downscale (12 MP fotoğraflarda ön süzgeç), warp_perspective"],
  ["alignment.py / register.py", "ring_mask, fit_affine_offsets, alignment_report; refine_registration (halka NCC ±14 px → afin → tek yeniden warp)"],
  ["binarize.py", "integral_image, local_mean, adaptive_threshold, otsu_threshold, binarize (yöntem seçimi: adaptive varsayılan)"],
  ["bubbles.py", "bubble_roi, fill_ratio (0.6R disk), fill_matrix, decide, decide_all"],
  ["grade.py", "read_sheet, grade (boş→boş, çoklu→geçersiz, puan/20), format_report, compare_with_ground_truth"],
]));
c.push(gap());
c.push(H2("Ortak"));
c.push(table([2000, 7638], [
  ["Dosya", "İçerik"],
  ["main.py", "process_gray / process_file (tüm hat), choose_orientation (4 yön, NCC), SheetMismatch hatası, komut satırı (--key, --out, --json, --method, --no-refine)"],
  ["config.py", "NUM_QUESTIONS=20, BUBBLE_R=12, ANSWER_KEY, FILL_THRESHOLD=0.40, FILL_REL=0.7, FILL_DISC_FRAC=0.6, BINARIZE_METHOD='adaptive', EDGE_SIGMA=1.5"],
  ["make_template.py", "Cevap kâğıdı şablonu ve PDF üretimi"],
  ["experiments_stage2…9.py, tests/", "Deney betikleri (rapordaki tablolar bunlardan) ve 185 test (python -m tests.run_all)"],
]));
c.push(gap());
c.push(NOTE("Görev listesinde #14–#17 (konturlar, kâğıt, dörtgen) Roujina'ya yazılı. Kodun gerçekte kim tarafından yazıldığı ve araç/yapay zekâ yardımı kullanımı hakkında raporda yazdığınız ifade ile sunumda söyleyeceğiniz şey AYNI olmalı (akademik dürüstlük kuralı). Bu kararı ikiniz verin ve raporun ilgili kırmızı [[TEAM: …]] yerlerini buna göre doldurun."));

// ------------------------------------------------------------------ 4 soru-cevap
c.push(new Paragraph({ children: [new PageBreak()] }));
c.push(H1("4. Olası sorular ve cevaplar"));
c.push(P("Cevaplar koddan ve ölçülen sonuçlardan alındı. Bilmediğiniz bir şeyi uydurmayın: “Bunu ölçmedik, ama beklentimiz şu” demek puan kaybettirmez; yanlış iddia kaybettirir."));
const qa = [
  ["Neden OpenCV kullanmadınız?", "Proje görüntü işleme dersi için: algoritmaları anlamak ve kendimiz yazmak hedefti. src/ içinde cv2, skimage, scipy.ndimage yok; dosya okuma/çizim için yalnızca Pillow, testlerde karşılaştırma için scipy var."],
  ["Gaussian bulanıklaştırmayı neden Sobel'den önce yaptınız?", "Türev gürültüyü büyütür. σ=1.5 kâğıt dokusunu ve JPEG gürültüsünü bastırır. σ=1–4 denedik: kâğıt 14/14 fotoğrafta bulundu, köşe kayması ≤1 px."],
  ["Sobel nedir, büyüklük ve yön nasıl bulunur?", "İki 3×3 çekirdek: biri yatay (Gx), biri dikey (Gy) türevi yaklaştırır. Büyüklük √(Gx²+Gy²), yön atan2(Gy,Gx)."],
  ["Non-maximum suppression ne işe yarar?", "Sobel kalın kenar verir. NMS her pikseli gradyan yönündeki iki komşusuyla karşılaştırır; yerel maksimum değilse siler. Sonuç 1 piksel kalınlığında kenar. NMS kapalıyken köşe 3.6 px'e kadar kayıyor."],
  ["Otsu yöntemi nasıl çalışır? Neden NMS'den önce?", "Histogramı iki gruba böler; gruplar arası varyansı en büyük yapan eşiği seçer (tüm adaylar denenir). NMS'den sonra çoğu piksel sıfır ve kalanlar güçlü kenarlar; eşik yükseliyor ve kâğıdın zayıf dış kenarı kopuyordu. Bu yüzden magnitüd üzerinde NMS'den önce hesaplıyoruz."],
  ["Neden closing, opening değil?", "NMS sonrası kenarlar 1 piksel kalın; opening (aşındır+genişlet) onları siler (F1=0, ölçtük). Closing küçük kopuklukları kapatır."],
  ["Konveks zarf (convex hull) nedir, neden gerekli?", "Bileşenin tüm noktalarını saran en küçük konveks çokgen (Andrew monotone chain, O(n log n)). Kâğıdın şeklini az köşeli bir çokgene indirger; dörtgen adaylarını bu köşelerden seçiyoruz."],
  ["Neden 'en büyük alanlı dörtgen' ve ne zaman hata verir?", "Kâğıt görüntüdeki en büyük dörtgen nesnedir. Alan %10–99.5, konveks ve kenar oranı ≤6 değilse PaperNotFound hatası verir; yanlış dörtgenle sessizce devam etmez."],
  ["Neden toplam en küçük kareler (TLS) ile doğru uydurdunuz?", "Dik uzaklığı en aza indirir; y=ax+b dikey doğrularda çöker. Aykırı noktaları 4 turda eler (bant %2 köşegen, tolerans 1.5 px). Bu, yuvarlak kâğıt köşelerinin zarfı bozmasını azaltır."],
  ["Homografi nedir? Neden 4 nokta yeter?", "Bir düzlemin iki görüntüsü arasındaki 3×3 projektif dönüşüm; ölçek dışı 8 serbestlik derecesi var. Her nokta çifti 2 denklem verir → 4 nokta = 8 denklem = 8×8 sistem (h33=1 alınır)."],
  ["Neden Hartley normalizasyonu?", "Koordinatlar binlerce piksel olduğu için DLT matrisi kötü koşullu (koşul sayısı ≈10⁷). Noktaları merkeze alıp ölçekleyince 3.4'e iniyor; sayısal hata azalıyor."],
  ["8×8 sistemi nasıl çözdünüz?", "Kendi yazdığımız Gauss eliminasyonu, kısmi pivotlama ile (solve_linear). Matris tekilse hata verir. np.linalg ile yalnızca testlerde karşılaştırdık."],
  ["Neden ters eşleme (inverse mapping)?", "Her çıktı pikseli tam bir kez hesaplanır, delik kalmaz. İleri eşleme 960×1280 fotoğrafta çıktının %56–66'sını boş bırakıyor."],
  ["Bilinear interpolasyon nasıl?", "Kaynak nokta (u,v) tam sayı değilse çevresindeki 4 pikselin ağırlıklı ortalaması: ağırlıklar fx,fy kesirli kısımlarından gelir. 12 MP fotoğrafta aliasing olmasın diye önce blok ön süzgeci uygulanıyor."],
  ["Neden afin dönüşüm yetmiyor?", "Afin paralel çizgileri paralel tutar, perspektif tutmaz. Eğik sayfalarda ortalama hata 64–214 px; baloncuk yarıçapı 12 px."],
  ["Köşe sırası yanlış olursa ne olur?", "Reprojeksiyon hatası yine 0 olur ama sayfa döner. Bu yüzden 4 döngüsel kaydırmayı halka NCC ile deniyoruz: doğru ≈0.82, yanlış ≈0.17. En iyi NCC <0.5 ise 'şablon eşleşmedi' hatası."],
  ["Neden köşeleri iyileştirmek hizalamayı iyileştirmedi?", "Kalan hata sistematikti: baskı yatayda ≈−%0.9 ölçeklenmiş ve ≈−5 px kaymış. Bunu şablonla karşılaştırarak (NCC + afin) düzelttik: 0.57 px."],
  ["Bu 0.57 px güvenilir mi?", "Kısmen döngüsel: ölçtüğümüz şeyi aynı zamanda düzeltiyoruz. Bağımsız kanıt: 280/280 doğru okuma ve işaretsiz şıkların doluluğunun 0.00 olması."],
  ["Neden adaptif eşik? Global Otsu neden olmadı?", "Gölgede sayfanın bir yarısı koyu; tek eşik oradaki boş baloncukları dolu sayabiliyor. Stres testinde global Otsu 6 gölge durumunun 4'ünde sessiz yanlış okudu. Adaptif (yerel ortalama, pencere 61) hepsinde doğru. Dürüst not: bu kararı o testi gördükten sonra verdik."],
  ["Integral image nedir?", "Her pikselde sol-üst dikdörtgenin toplamı. Herhangi bir pencerenin toplamı 4 değerden O(1) çıkar; yerel ortalama pencere boyutundan bağımsız hızlı."],
  ["Doluluk oranı ve neden 0.6R disk?", "Baloncuğun içindeki koyu piksel oranı. Basılı halkayı (kenar çizgisi) dışarıda bırakmak için yarıçapın %60'ı kadar disk kullanıyoruz."],
  ["0.40 ve 0.7 eşiklerini nasıl seçtiniz?", "İşaretli şıklar ≥0.64, işaretsiz ≤0.00 çıktı; arası geniş bir plato: 0.05–0.60 arası her eşikte 0 hata (0.70'ten itibaren hata). 0.40 platonun ortasında. Bağıl kural 0.7 ile çoklu işaretleri yakalıyor."],
  ["İki işaret ya da yarım dolu baloncuk ne olur?", "Birden fazla işaret → 'çoklu', geçersiz sayılır (puan yok). Doluluk 0.20–0.75 arasındaysa 'emin değil' uyarısı verilir. Bu puanlama kuralı bizim varsayımımız; sınav kuralına göre değişebilir."],
  ["Programın doğruluğu nasıl test edildi?", "185 otomatik test (python -m tests.run_all) + 'mutasyon kontrolü' (koda bilerek hata koyup testin yakalayıp yakalamadığına bakmak). Uçtan uca 14 fotoğraf: 280/280. 66 stres koşusu: 46 doğru, 20 açık hata, 0 sessiz yanlış."],
  ["Sonuçlar genellenir mi?", "Bunu iddia etmiyoruz: 14 fotoğraf, tek yazıcı, tek telefon; ayar ve test aynı fotoğraflarda. Bağımsız test seti yok. Bu, raporda ve slaytta açıkça sınır olarak yazılı."],
  ["Süre ne kadar, zaman nerede harcanıyor?", "Fotoğraf başına ≈3–6 s (12 MP'ler daha yavaş), saf Python/NumPy. Kâğıt bulma ≈0.1 s; asıl süre warp ve ince hizalamada (≈1.5–1.9 s)."],
  ["Farklı bir cevap kâğıdı kullanılabilir mi?", "Şablon (make_template.py) ve config.py sabit 20×5 düzen için yazıldı. Başka düzen için şablon ve yerleşim sabitleri değişmeli; bu bir sınır."],
  ["Neden Hough dönüşümü kullanmadınız?", "Kâğıdın 4 kenarı zaten bileşen+hull+doğru uydurma ile bulunuyor; Hough ek parametre ve maliyet getirirdi. Eyegrade Hough kullanıyor; biz kenar noktalarına doğrudan TLS doğru uydurduk."],
  ["Yapay zekâ / araç yardımı aldınız mı?", "Raporun 'tools used' bölümündeki ifadenizle aynı şeyi söyleyin. Uydurmayın ve gizlemeyin."],
];
qa.forEach(([q, a], i) => {
  c.push(new Paragraph({ spacing: { before: 120, after: 40 }, keepNext: true, children: [r(`${i + 1}. ${q}`, { bold: true, color: NAVY })] }));
  c.push(P(a));
});

// ------------------------------------------------------------------ 5 demo
c.push(new Paragraph({ children: [new PageBreak()] }));
c.push(H1("5. Canlı demo: adım adım"));
c.push(H2("Demodan önce (sunumdan 1 gün ve 10 dakika önce)"));
c.push(B("Kendi laptopunuzda, internet olmadan çalıştırıp deneyin. Python 3.10+ ve numpy, Pillow, matplotlib kurulu olmalı (pip install -r requirements.txt)."));
c.push(B("Terminali proje klasöründe (omr-system) açın. Komutlar her zaman o klasörden çalıştırılır."));
c.push(B("Yedek: outputs/ klasöründeki hazır çıktı görselleri ve rapordaki ekran görüntüleri. Demo çalışmazsa bunları gösterin ve hata mesajını okuyun."));
c.push(B("Her komut 4–7 saniye sürer: beklerken ne yaptığını anlatın (kâğıt bulunuyor, düzeltiliyor, balonlar okunuyor)."));
c.push(H2("Demo senaryosu"));
c.push(table([600, 1200, 4300, 3538], [
  ["#", "Kim", "Komut", "Ne göstereceksiniz / söyleyeceksiniz"],
  ["1", "Roujina", "python -m src.main data/photos/sheetB_left_tilt.jpg --out outputs/demo", "Eğik fotoğraf; outputs/demo/…_corners.png (bulunan 4 köşe) ve …_flat.png (düzeltilmiş sayfa). Beklenen: 16/20 puan, sapma ≈0.6 px."],
  ["2", "Sama", "python -m src.main data/photos/sheetD_flat.jpg", "Beklenen: 17/20; 3 soruda çift işaret → 'çoklu/geçersiz'. Puanlama kuralını anlat."],
  ["3", "Sama", "python -m src.main data/photos/sheetE_left_tilt.jpg", "Yarı dolu baloncuklar: 20/20 ama 'UYARI: Okuması belirsiz sorular (yarım dolu işaret): 7, 14' (doluluk ≈0.64)."],
  ["4", "Roujina", "python -m src.main data/demo/shadow80_sheetF.jpg", "Güçlü yapay gölge; adaptif eşik sayesinde yine 7/20 (doğru puan 7)."],
  ["5", "İkiniz", "python -m src.main data/demo/blur6_sheetB.jpg", "Çok bulanık: program puan UYDURMAZ, anlaşılır hata verir (çıkış kodu 2). 'Sessiz yanlış not yok' kriterimiz."],
  ["6", "İkiniz", "python -m src.main data/demo/no_paper.jpg", "Kâğıt yok: yine açık hata."],
  ["7", "Sama", "python -m src.main data/demo/rot90_sheetB.jpg", "(İsteğe bağlı) 90° döndürülmüş fotoğraf: yönelim otomatik bulunur, 16/20."],
], NAVY));
c.push(gap());
c.push(P([r("İsteğe bağlı pencere arayüzü: ", { bold: true }), r("py -m src.gui (Mac/Linux: python3 -m src.gui). “Fotoğraf Seç…” ile ya da listeden örnek seçin; fotoğraf, düzeltilmiş sayfa ve puan yan yana çıkar. Yukarıdaki komut satırı demosunun yerine ya da yanında kullanabilirsiniz. Önce kendi laptopunuzda deneyin; pencere açılmazsa komut satırı demosuna dönün.")]));
c.push(P("Kodu gezme: jüri istediğini açabilsin diye şu dosyaları editörde hazır tutun: edges.py (sobel_gradients, non_max_suppression), paper.py, homography.py (compute_homography), warp.py (bilinear_sample), bubbles.py (decide), main.py (process_gray)."));
c.push(H2("Hata mesajları ne demek"));
c.push(table([3800, 5838], [
  ["Mesaj", "Anlamı"],
  ["Kâğıt bulunamadı …", "Kâğıt kenarı bulunamadı ya da dörtgen kontrolleri geçilmedi (PaperNotFound). Fotoğrafı düzgün çekin."],
  ["… baloncuk düzeni şablonla eşleşmiyor (benzerlik …)", "Kâğıt bulundu ama üzerindeki desen şablona benzemiyor (bulanık, çok küçük, yanlış kâğıt). Çıkış kodu 2."],
  ["UYARI: Okuması belirsiz sorular …", "Bir baloncuğun doluluğu 0.20–0.75 arasında (yarım işaret); sonucu gözle kontrol edin."],
]));

// ------------------------------------------------------------------ 6 dürüstlük
c.push(H1("6. Söylenmemesi / dikkat edilmesi gerekenler"));
c.push(B("“Her fotoğrafta çalışır”, “%100 doğru”, “makalelerden iyi” DEMEYİN. Doğru ifade: 14 fotoğrafta 280/280; ayar ve test aynı fotoğraflarda; bağımsız test yok."));
c.push(B("Stres testinde adaptif eşiği, global Otsu'nun gölgede başarısız olduğunu gördükten SONRA seçtik. Bunu gizlemeyin."));
c.push(B("Gerçek zemin (ground truth) doldurma planından geliyor; planın fotoğraflarla elle kontrol edildiğini teyit etmeden “elle doğruladık” demeyin."));
c.push(B("Puanlama kuralları (boş, çoklu → geçersiz) bizim varsayımımızdır."));
c.push(B("Başka projelerden kod kullanmadık (OMRChecker, Open-MCR, PyImageSearch'e yalnızca baktık). Kodu başka biri yazdıysa/yardımla yazıldıysa rapordaki ifadeyle tutarlı olun."));
c.push(B("Bilmediğiniz soruda: “Bunu ölçmedik / emin değilim, kodda şuraya bakabilirim” deyip ilgili dosyayı açın."));
c.push(H1("7. Sunumdan önce yapılacaklar listesi"));
c.push(B("Rapordaki kırmızı [[TEAM: …]] yerlerini doldurun (ground truth kontrolü, kişisel katkılar, araç kullanımı, öğrenme çıktıları)."));
c.push(B("Slayt 11'deki turuncu “[one sentence]” yazısını kendi cümlelerinizle değiştirin."));
c.push(B("İki kişi de 4. bölümdeki tüm soruları yüksek sesle cevaplamayı deneyin; birbirinizi sorguya çekin."));
c.push(B("Saatle prova: Roujina ≈5:00, Sama ≈5:00; demo ≈3 dk."));
c.push(B("Laptopta demo komutlarını çalıştırın, hata mesajlarının beklenen şekilde çıktığını görün. Şarj aleti, ekran adaptörü, yedek USB (rapor PDF + slayt + kod + data)."));
c.push(B("Teslim: rapor PDF, slaytlar, çalışır kod, çalıştırma talimatı (README.md), veri (data/)."));

const doc = new Document({
  creator: "Sama Orujova & Roujina Ghasemi",
  title: "OMR - Sunuma hazırlık",
  styles: {
    default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 32, bold: true, color: NAVY }, paragraph: { spacing: { before: 280, after: 140 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 25, bold: true, color: TEAL }, paragraph: { spacing: { before: 220, after: 90 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [{ reference: "b", levels: [
    { level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } },
    { level: 1, format: LevelFormat.BULLET, text: "–", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 1000, hanging: 270 } } } },
  ] }] },
  sections: [{ properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } } }, children: c }],
});
Packer.toBuffer(doc).then((b) => { fs.writeFileSync(path.join(__dirname, "OMR_Presentation_Prep.docx"), b); console.log("ok"); });
