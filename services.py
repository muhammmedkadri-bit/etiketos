import sqlite3
import os
import platform
import webbrowser
from tkinter import messagebox
import time
import logging # Hata kaydı için eklendi
import string # Karakter kontrolü için eklendi
import subprocess # Otomatik kapatma için eklendi

# Ana programda tanımlanan logger'ı (kayıtçıyı) al
logger = logging.getLogger("EtiketAppLogger")

# --- pywin32 Kütüphaneleri ---
if platform.system() == "Windows":
    try:
        import win32api
        import win32print
        # Gizli çalıştırma için gereken bayrak
        CREATE_NO_WINDOW = 0x08000000 
        logger.info("pywin32 (win32api, win32print) başarıyla import edildi.")
    except ImportError:
        logger.critical("KRİTİK HATA: pywin32 kütüphanesi yüklü değil. 'Yazdır' fonksiyonu çalışmayacak.")
        win32api = None
        win32print = None
        CREATE_NO_WINDOW = 0
else:
    logger.warning("Windows dışı bir sistem algılandı. Yazdırma fonksiyonları devre dışı.")
    win32api = None
    win32print = None
    CREATE_NO_WINDOW = 0
# --- BİTTİ ---


# ReportLab (PDF) kütüphaneleri
try:
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import mm, inch # inch eklendi
    from reportlab.lib.pagesizes import A4, landscape # Gerekirse
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib import colors # Renkler için
    from reportlab.lib.utils import ImageReader # Resim eklemek için
    from reportlab.graphics.barcode import code128
    logger.info("ReportLab kütüphaneleri (ve barcode) başarıyla import edildi.")
except ImportError:
    logger.critical("KRİTİK HATA: 'reportlab' ve/veya 'Pillow' kütüphaneleri yüklü değil.")
    logger.critical("Lütfen konsola 'pip install reportlab pillow' yazarak yükleyin.")
# --- BİTTİ ---


class DatabaseService:
    def __init__(self, base_dir):
        logger.info("DatabaseService __init__ başladı.")
        self.db_path = os.path.join(base_dir, "veritabani.db")
        self.setup_database()

    def setup_database(self):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS musteriler (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                musteri_ad TEXT NOT NULL UNIQUE,
                musteri_tel TEXT,
                musteri_adres TEXT
            )
            """)
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS ayarlar (
                anahtar TEXT PRIMARY KEY,
                deger TEXT
            )
            """)
            cursor.execute("INSERT OR IGNORE INTO ayarlar (anahtar, deger) VALUES ('son_siparis_no', '0')")
            cursor.execute("INSERT OR IGNORE INTO ayarlar (anahtar, deger) VALUES ('custom_bg_path', '')")
            cursor.execute("INSERT OR IGNORE INTO ayarlar (anahtar, deger) VALUES ('custom_qr_path', '')")

            conn.commit()
            conn.close()
            logger.info(f"Veritabanı (musteriler ve ayarlar) başarıyla kuruldu/kontrol edildi: {self.db_path}")
        except Exception as e:
            logger.error(f"Veritabanı kurulum hatası: {e}", exc_info=True)
            raise e

    def musteri_kaydet(self, musteri_adi, tel, adres):
        logger.debug(f"'{musteri_adi}' müşterisi veritabanına kaydediliyor...")
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM musteriler WHERE musteri_ad = ?", (musteri_adi,))
            data = cursor.fetchone()
            if data:
                logger.debug("Müşteri bulundu, güncelleniyor...")
                cursor.execute("UPDATE musteriler SET musteri_tel = ?, musteri_adres = ? WHERE musteri_ad = ?", (tel, adres, musteri_adi))
            else:
                logger.debug("Müşteri yeni, ekleniyor...")
                cursor.execute("INSERT INTO musteriler (musteri_ad, musteri_tel, musteri_adres) VALUES (?, ?, ?)", (musteri_adi, tel, adres))
            conn.commit()
            conn.close()
            logger.info(f"'{musteri_adi}' müşterisi veritabanına işlendi.")
        except Exception as e:
            logger.error(f"Müşteri kaydetme hatası: {e}", exc_info=True)
            raise e

    def search_musteriler(self, query):
        """Veritabanında müşteri adlarını (LIKE) arar."""
        logger.debug(f"Müşteri aranıyor (veritabanı): {query}")
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            search_term = f"{query}%"
            cursor.execute("SELECT musteri_ad FROM musteriler WHERE musteri_ad LIKE ? ORDER BY musteri_ad LIMIT 20", (search_term,))
            musteriler = cursor.fetchall()
            conn.close()
            musteri_listesi = [m[0] for m in musteriler]
            logger.debug(f"{len(musteri_listesi)} sonuç bulundu.")
            return musteri_listesi
        except Exception as e:
            logger.error(f"Müşteri arama hatası (veritabanı): {e}", exc_info=True)
            return []

    def load_musteriler(self):
        logger.debug("Müşteri listesi veritabanından çekiliyor...")
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT musteri_ad FROM musteriler ORDER BY musteri_ad")
            musteriler = cursor.fetchall()
            conn.close()
            musteri_listesi = [m[0] for m in musteriler]
            logger.debug(f"{len(musteri_listesi)} müşteri bulundu.")
            return musteri_listesi
        except Exception as e:
            logger.error(f"Müşteri listesi yüklenemedi: {e}", exc_info=True)
            return []

    def get_musteri_detay(self, musteri_adi):
        logger.debug(f"'{musteri_adi}' müşterisinin detayları çekiliyor...")
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT musteri_ad, musteri_tel, musteri_adres FROM musteriler WHERE musteri_ad = ?", (musteri_adi,))
            data = cursor.fetchone()
            conn.close()
            logger.debug(f"Detaylar bulundu: {data}")
            return data
        except Exception as e:
            logger.error(f"Müşteri detayı alınamadı: {e}", exc_info=True)
            return None

    def get_yeni_siparis_no(self):
        """Veritabanından son sipariş numarasını alır, 1 artırır, kaydeder ve yeni numarayı döndürür."""
        logger.debug("Yeni sipariş numarası veritabanından alınıyor...");
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT deger FROM ayarlar WHERE anahtar = 'son_siparis_no'")
            son_no_tuple = cursor.fetchone()
            if not son_no_tuple:
                 logger.warning("'son_siparis_no' ayarı bulunamadı, sıfırdan oluşturuluyor.")
                 cursor.execute("INSERT OR REPLACE INTO ayarlar (anahtar, deger) VALUES ('son_siparis_no', '0')")
                 son_no = 0
            else:
                son_no = int(son_no_tuple[0]) # Değer INTEGER
            yeni_no = son_no + 1
            cursor.execute("UPDATE ayarlar SET deger = ? WHERE anahtar = 'son_siparis_no'", (str(yeni_no),))
            conn.commit()
            conn.close()
            logger.info(f"Sipariş No sayacı {yeni_no} olarak güncellendi.")
            return yeni_no
        except Exception as e:
            logger.error(f"Sipariş numarası alınamadı/güncellenemedi: {e}", exc_info=True)
            raise e
            
    def save_setting(self, anahtar, deger):
        """Veritabanına bir ayarı kaydeder (veya günceller)."""
        logger.info(f"Ayar kaydediliyor: {anahtar} = {deger}")
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("INSERT OR REPLACE INTO ayarlar (anahtar, deger) VALUES (?, ?)", (anahtar, deger))
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"Ayar '{anahtar}' kaydedilemedi: {e}", exc_info=True)
            raise e
            
    def load_setting(self, anahtar):
        """Veritabanından bir ayarı okur."""
        logger.debug(f"Ayar okunuyor: {anahtar}")
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT deger FROM ayarlar WHERE anahtar = ?", (anahtar,))
            deger_tuple = cursor.fetchone()
            conn.close()
            if deger_tuple:
                logger.debug(f"Ayar bulundu: {anahtar} = {deger_tuple[0]}")
                return deger_tuple[0]
            else:
                logger.warning(f"Ayar bulunamadı: {anahtar}")
                return "" # Bulunamazsa boş string döndür
        except Exception as e:
            logger.error(f"Ayar '{anahtar}' okunamadı: {e}", exc_info=True)
            return ""


class PdfService:
    """
    Tüm PDF oluşturma ve yazdırma işlemlerini yöneten sınıf.
    """
    def __init__(self, base_dir, db_service: DatabaseService): # db_service eklendi
        logger.info("PdfService __init__ başladı.")
        self.base_dir = base_dir
        self.preview_pdf_path = os.path.join(self.base_dir, "etiket_onizleme.pdf")
        
        # --- VARSAYILAN YOLLAR ---
        # PNG UZANTISI KULLANILIYOR
        self.default_bg_path = os.path.join(self.base_dir, "arka_plan.png") 
        self.default_qr_path = os.path.join(self.base_dir, "WhatsApp.png")
        
        # --- AYARLARI VERİTABANINDAN YÜKLE ---
        custom_bg = db_service.load_setting('custom_bg_path')
        custom_qr = db_service.load_setting('custom_qr_path')
        
        # Eğer özel yol varsa onu kullan, yoksa varsayılanı kullan
        self.png_sablon_yeni = custom_bg if custom_bg else self.default_bg_path
        self.static_qr_path = custom_qr if custom_qr else self.default_qr_path

        # >>> KONTROL: ESKİ/YANLIŞ YOL VERİTABANINDAN GELİYORSA SIFIRLA <<<
        if custom_bg and not os.path.exists(self.png_sablon_yeni):
            logger.warning(f"Kayıtlı özel arka plan yolu '{self.png_sablon_yeni}' bulunamadı. Varsayılana dönülüyor ve ayar sıfırlanıyor.")
            db_service.save_setting('custom_bg_path', '') # Ayarı sıfırla
            self.png_sablon_yeni = self.default_bg_path # Varsayılanı kullan
        
        # QR Kod kontrolü
        if custom_qr and not os.path.exists(self.static_qr_path):
             logger.warning(f"Kayıtlı özel QR yolu '{self.static_qr_path}' bulunamadı. Varsayılana dönülüyor ve ayar sıfırlanıyor.")
             db_service.save_setting('custom_qr_path', '') # Ayarı sıfırla
             self.static_qr_path = self.default_qr_path # Varsayılanı kullan
        
        logger.debug(f"Kullanılacak Arka Plan: {self.png_sablon_yeni}")
        logger.debug(f"Kullanılacak QR Kod: {self.static_qr_path}")
        
        self.oswald_font_path = os.path.join(self.base_dir, "Oswald-Bold.ttf")
        self.kullanilacak_font = self._register_fonts()

    def get_default_bg_path(self):
        return self.default_bg_path 
    
    def get_default_qr_path(self):
        return self.default_qr_path

    def get_printer_list(self):
        logger.debug("get_printer_list() çağrıldı.")
        if platform.system() == "Windows" and win32print:
            try:
                printers = win32print.EnumPrinters(win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS, None, 2)
                printer_names = [printer['pPrinterName'] for printer in printers]
                logger.debug(f"Bulunan yazıcılar: {printer_names}")
                return printer_names
            except Exception as e:
                logger.error(f"Yazıcı listesi alınamadı (win32print hatası): {e}", exc_info=True)
                return []
        else:
            logger.warning("Yazıcı listeleme sadece Windows'ta destekleniyor veya pywin32 yüklü değil.")
            return []

    def get_default_printer(self):
        logger.debug("get_default_printer() çağrıldı.")
        if platform.system() == "Windows" and win32print:
            try:
                printer_name = win32print.GetDefaultPrinter()
                logger.debug(f"Varsayılan yazıcı: {printer_name}")
                return printer_name
            except Exception as e:
                logger.error(f"Varsayılan yazıcı bulunamadı: {e}", exc_info=True)
                return None
        else:
            return None

    def _register_fonts(self):
        """Arial ve (varsa) Oswald fontlarını kaydeder, kullanılacak ana font adını döndürür."""
        logger.debug("Fontlar kaydediliyor...")
        arial_path = ""; arial_bold_path = ""
        kullanilacak_font_adi = 'Arial-Bold' # Varsayılan

        system = platform.system()
        if system == "Windows":
            arial_path = "C:\\Windows\\Fonts\\Arial.ttf"
            arial_bold_path = "C:\\Windows\\Fonts\\Arialbd.ttf"
        
        try:
            # Arial (Normal)
            if os.path.exists(arial_path): 
                pdfmetrics.registerFont(TTFont('Arial', arial_path))
            else: 
                logger.warning(f"'Arial' fontu '{arial_path}' yolunda bulunamadı.")
                pdfmetrics.registerFont(TTFont('Arial', 'Helvetica'))
            # Arial (Kalın)
            if os.path.exists(arial_bold_path): 
                pdfmetrics.registerFont(TTFont('Arial-Bold', arial_bold_path))
            else: 
                logger.warning(f"'Arial Bold' fontu '{arial_bold_path}' yolunda bulunamadı.")
                pdfmetrics.registerFont(TTFont('Arial-Bold', 'Helvetica-Bold'))

            # Oswald Bold
            try:
                if os.path.exists(self.oswald_font_path):
                    pdfmetrics.registerFont(TTFont('Oswald-Bold', self.oswald_font_path))
                    logger.info(f"Oswald-Bold fontu '{self.oswald_font_path}' yolundan yüklendi.")
                    kullanilacak_font_adi = 'Oswald-Bold'
                else:
                    try:
                        pdfmetrics.registerFont(TTFont('Oswald-Bold', 'Oswald-Bold.ttf'))
                        logger.info("Oswald-Bold fontu sistemden yüklendi (Muhtemelen Linux/Mac).")
                        kullanilacak_font_adi = 'Oswald-Bold'
                    except:
                        logger.warning(f"Oswald-Bold fontu bulunamadı. Arial-Bold kullanılacak.")
            except Exception as e_oswald:
                logger.error(f"Oswald-Bold fontu yüklenirken hata oluştu: {e_oswald}. Arial-Bold kullanılacak.")

            logger.info(f"PDF fontları kaydedildi. Ana font: {kullanilacak_font_adi}")
            return kullanilacak_font_adi

        except Exception as e:
            logger.error(f"Font kayıt hatası: {e}. Varsayılan fontlar kullanılacak.", exc_info=True)
            pdfmetrics.registerFont(TTFont('Arial', 'Helvetica'))
            pdfmetrics.registerFont(TTFont('Arial-Bold', 'Helvetica-Bold'))
            return 'Helvetica-Bold'

    def _draw_multiline_text(self, canvas, x_mm, y_top_mm, text_data, font_name='Arial', font_size=9, line_height=3.5, max_width_mm=None):
        try:
            canvas.setFont(font_name, font_size)
        except Exception as font_err:
            logger.warning(f"Hata: {font_name} fontu ({font_size}pt) set edilemedi: {font_err}. Varsayılana dönülüyor.")
            canvas.setFont('Helvetica', font_size)
            font_name = 'Helvetica'

        text_object = canvas.beginText()
        text_object.setTextOrigin(x_mm * mm, y_top_mm * mm)
        text_object.setLeading(line_height * mm)
        lines = text_data.split('\n')

        if max_width_mm:
            processed_lines = []
            max_width_points = max_width_mm * mm
            current_font_name, current_font_size = font_name, font_size

            for line in lines:
                current_line = ""
                words = line.split(' ')
                for word in words:
                    test_line = current_line + " " + word if current_line else word
                    try:
                        line_width = canvas.stringWidth(test_line, current_font_name, current_font_size)
                    except KeyError:
                         logger.warning(f"Genişlik hesaplanırken {current_font_name} bulunamadı, Helvetica kullanılıyor.")
                         line_width = canvas.stringWidth(test_line, 'Helvetica', current_font_size)
                         current_font_name = 'Helvetica'

                    if line_width <= max_width_points:
                        current_line = test_line
                    else:
                        if current_line:
                            processed_lines.append(current_line)
                        current_line = word
                        try:
                            word_width = canvas.stringWidth(word, current_font_name, current_font_size)
                        except KeyError:
                             word_width = canvas.stringWidth(word, 'Helvetica', current_font_size)
                        if word_width > max_width_points:
                             logger.warning(f"Kelime '{word}' tek başına bile sığmıyor.")
                processed_lines.append(current_line)
            lines = processed_lines

        for line in lines:
            text_object.textLine(line)
        canvas.drawText(text_object)


    def olustur_pdf(self, veri):
        logger.info("PDF oluşturma işlemi başladı... (Türkçe Karakter Düzeltmesi)")
        try:
            genislik = 100
            yukseklik = 100
            logger.debug(f"PDF boyutu: {genislik}x{yukseklik} mm (Sabit)")

            c = canvas.Canvas(self.preview_pdf_path, pagesize=(genislik * mm, yukseklik * mm))

            ana_font = self.kullanilacak_font
            font_boyutu = 9 # pt
            line_height_mm = 3.5 # mm (satır aralığı)

            # 1. Arka Plan Resmini Çiz
            bg_hata = None 
            try:
                # ReportLab Hata Çözümü: Dosya nesnesi ile okuma (PNG)
                with open(self.png_sablon_yeni, 'rb') as f: 
                    bg_reader = ImageReader(f);
                    c.drawImage(bg_reader, 0, 0, width=genislik * mm, height=yukseklik * mm)
                
                logger.info(f"Arka plan (PNG) '{self.png_sablon_yeni}' başarıyla yüklendi (File Object Metodu).")

            except FileNotFoundError: 
                bg_hata = "KRİTİK HATA: Arka plan PNG dosyası bulunamadı."
                logger.critical(f"{bg_hata}: '{self.png_sablon_yeni}'. Lütfen ana dizinde 'arka_plan.png' adında bir dosya olduğundan emin olun.")
                messagebox.showerror("Dosya Hatası", f"Arka plan şablonu bulunamadı:\n{self.png_sablon_yeni}") 
            except Exception as e: 
                bg_hata = "HATA: Arka plan (PNG) yüklenemedi"
                logger.error(f"{bg_hata}: '{self.png_sablon_yeni}'. {e}", exc_info=True)

            # Arka plan yüklenemezse etikete hata mesajını yazdır
            if bg_hata: 
                c.setFont('Arial-Bold', 8)
                c.setFillColor(colors.red)
                c.drawString(5*mm, yukseklik*mm - 10*mm, bg_hata)
                c.setFillColor(colors.black)
                
            # 2. Dinamik Metinleri Yazdır
            alici_x_mm = 0.22; alici_y_top_mm_user = 45.34; alici_y_top_mm_rl = yukseklik - alici_y_top_mm_user; alici_max_width_mm = 37.32
            
            # TÜRKÇE BÜYÜK HARF DÜZELTMESİ
            firma_adi = veri.get('alici_ad', '').replace('i', 'İ').upper()
            telefon = veri.get('alici_tel', '').replace('i', 'İ').upper()
            adres = veri.get('alici_adres', '').replace('i', 'İ').upper()

            alici_metni = ( f"{firma_adi}\n\n" f"{adres}\n\n" f"{telefon}" )
            self._draw_multiline_text(c, alici_x_mm, alici_y_top_mm_rl, alici_metni, font_name=ana_font, font_size=font_boyutu, line_height=line_height_mm, max_width_mm=alici_max_width_mm)

            # --- Desi Bilgileri ---
            desi_x_mm = 51.76; desi_y_top_mm_user = 56.59; desi_y_top_mm_rl = yukseklik - desi_y_top_mm_user; desi_max_width_mm = 37.32; desi_deger_x_right_mm = desi_x_mm + desi_max_width_mm
            c.setFont(ana_font, font_boyutu); current_y = desi_y_top_mm_rl - line_height_mm; line_spacing = line_height_mm + 1.0
            c.drawString(desi_x_mm * mm, current_y * mm, "EN :"); c.drawRightString(desi_deger_x_right_mm * mm, current_y * mm, f"{veri.get('en', '0')}"); current_y -= line_spacing
            c.drawString(desi_x_mm * mm, current_y * mm, "BOY :"); c.drawRightString(desi_deger_x_right_mm * mm, current_y * mm, f"{veri.get('boy', '0')}"); current_y -= line_spacing
            c.drawString(desi_x_mm * mm, current_y * mm, "YÜKSEKLİK :"); c.drawRightString(desi_deger_x_right_mm * mm, current_y * mm, f"{veri.get('yukseklik', '0')}"); current_y -= line_spacing
            c.drawString(desi_x_mm * mm, current_y * mm, "KİLO :"); c.drawRightString(desi_deger_x_right_mm * mm, current_y * mm, f"{veri.get('kilo', '0')}"); current_y -= (line_spacing + 1)
            desi_metni = f"DESİ: {veri.get('desi', '0')} DS."; c.drawString(desi_x_mm * mm, current_y * mm, desi_metni)


            # --- Sipariş No ve Barkod ---
            barcode_x_mm = 30; barcode_y_bottom_rl = 4; barcode_height_mm = 10; barcode_width_factor = 0.30
            siparis_no_str = veri.get('siparis_no', '').strip()
            barcode_error_message = None
            if siparis_no_str:
                is_valid_for_code128 = all(c in string.printable for c in siparis_no_str)
                if is_valid_for_code128:
                    try:
                        barcode = code128.Code128(siparis_no_str, barHeight=barcode_height_mm * mm, barWidth=barcode_width_factor * mm, humanReadable=False)
                        barcode.drawOn(c, barcode_x_mm * mm, barcode_y_bottom_rl * mm)
                        c.setFont('Arial', font_boyutu - 1); barcode_width_actual = barcode.width; text_x_center = barcode_x_mm + (barcode_width_actual / mm / 2); text_y = barcode_y_bottom_rl - (line_height_mm * 0.8)
                        c.drawCentredString(text_x_center * mm, text_y * mm, siparis_no_str)
                        logger.info(f"'{siparis_no_str}' için barkod başarıyla oluşturuldu.")
                    except ValueError as ve: logger.error(f"Barkod oluşturulamadı ('{siparis_no_str}') - ValueError: {ve}", exc_info=True); barcode_error_message = f"Barkod Hatası: Geçersiz veri ({ve})"
                    except Exception as e: logger.error(f"Barkod oluşturulamadı ('{siparis_no_str}') - Genel Hata: {e}", exc_info=True); barcode_error_message = "Barkod Hatası: Bilinmeyen sorun"
                else: logger.error(f"Barkod oluşturulamadı ('{siparis_no_str}') - Geçersiz Karakterler."); barcode_error_message = "Barkod Hatası: Geçersiz Karakter"
            else: logger.warning("Sipariş Numarası boş olduğu için barkod oluşturulmadı."); barcode_error_message = "Sipariş No Girilmedi"
            if barcode_error_message: c.setFont('Arial', 8); c.setFillColor(colors.red); error_text_width = c.stringWidth(barcode_error_message, 'Arial', 8); error_x_center = barcode_x_mm + (barcode_width_factor * mm * len(siparis_no_str) * 5) ; error_y = barcode_y_bottom_rl + (barcode_height_mm / 2); c.drawCentredString(error_x_center * mm , error_y * mm, barcode_error_message); c.setFillColor(colors.black)

            # --- SABİT QR Kod ---
            qr_error_message = None
            try:
                qr_reader = ImageReader(self.static_qr_path)
                logger.debug(f"Sabit QR kod resmi okunuyor: {self.static_qr_path}")

                qr_x_mm = 84.39
                qr_y_top_user = 84.68
                qr_size_mm = 11.83 * mm # Genişlik=Yükseklik
                qr_y_bottom_rl = yukseklik - qr_y_top_user - (qr_size_mm / mm) 

                logger.debug(f"Sabit QR Kod -> X:{qr_x_mm}, Y_RL:{qr_y_bottom_rl}, Boyut:{qr_size_mm/mm}")

                c.drawImage(qr_reader, qr_x_mm * mm, qr_y_bottom_rl * mm, width=qr_size_mm, height=qr_size_mm, mask='auto')
                logger.info(f"Sabit QR Kod '{self.static_qr_path}' başarıyla PDF'e eklendi.")

            except FileNotFoundError:
                 logger.critical(f"KRİTİK HATA: Sabit QR kod dosyası bulunamadı: '{self.static_qr_path}'. Lütfen Ayarlar'dan doğru dosyayı seçin.")
                 qr_error_message = "QR Dosyası Yok"
            except Exception as e:
                logger.error(f"HATA: Sabit QR kod dosyası yüklenemedi: '{self.static_qr_path}'. {e}", exc_info=True)
                qr_error_message = "QR Yükleme Hatası"

            # Eğer QR hatası varsa, PDF üzerine yaz
            if qr_error_message:
                c.setFont('Arial', 6); c.setFillColor(colors.red)
                qr_error_x = 84.39 + (11.83 / 2) 
                qr_error_y = (100 - 84.68 - (11.83 / 2))
                c.drawCentredString(qr_error_x * mm , qr_error_y * mm, qr_error_message)
                c.setFillColor(colors.black)


            c.save()
            logger.info(f"PDF (Türkçe Karakter Düzeltmesi) başarıyla oluşturuldu: {self.preview_pdf_path}")
            return self.preview_pdf_path

        except Exception as e:
            logger.error(f"PDF Oluşturma Hatası (Türkçe Karakter Düzeltmesi): {e}", exc_info=True)
            raise e

    def onizle_pdf(self, veri):
        logger.debug("onizle_pdf() çağrıldı.")
        pdf_yolu = self.olustur_pdf(veri)
        if pdf_yolu:
            try:
                if platform.system() == 'Windows':
                    logger.debug(f"'os.startfile' ('open' fiili) ile {pdf_yolu} açılıyor...")
                    os.startfile(pdf_yolu)
                elif platform.system() == 'Darwin':
                    logger.debug(f"'open' komutu ile {pdf_yolu} açılıyor...")
                    os.system(f'open "{pdf_yolu}"')
                else: # Linux etc.
                    logger.debug(f"'xdg-open' komutu ile {pdf_yolu} açılıyor...")
                    os.system(f'xdg-open "{pdf_yolu}"')
            except Exception as e:
                logger.error(f"PDF önizlemesi açılamadı: {e}", exc_info=True)
                messagebox.showerror("Önizle Hatası", f"PDF dosyası açılamadı...\n\nHata: {e}")

    # YAZDIRMA VE OTOMATİK KAPATMA FONKSİYONU GÜNCELLENDİ (Bekleme süresi 4 saniye)
    def yazdir_pdf(self, veri, printer_name):
        logger.info("yazdir_pdf() fonksiyonu çağrıldı. (Metod: win32api 'printto' + Otomatik Kapatma)")
        pdf_yolu = self.olustur_pdf(veri)
        if not pdf_yolu:
            logger.error("PDF oluşturulamadığı için yazdırma iptal edildi.")
            return False

        if platform.system() == "Windows":
            if win32api is None or win32print is None:
                logger.critical("Yazdırma Hatası: pywin32 kütüphaneleri yüklenmemiş.")
                messagebox.showerror("Yazdırma Hatası", "Yazdırma işlemi için 'pywin32' kütüphanesi gerekli.\nLütfen terminal/konsol açıp 'pip install pywin32' komutunu çalıştırın.")
                return False
            
            try:
                quoted_pdf_path = f'"{pdf_yolu}"'
                quoted_printer_name = f'"{printer_name}"'
                
                # 1. Yazdırma komutunu gönder (Pencereyi gizli (0: SW_HIDE) başlatır)
                logger.info(f"ShellExecute komutu: 'printto', Dosya: {quoted_pdf_path}, Yazıcı: {quoted_printer_name}")
                win32api.ShellExecute(0, "printto", quoted_pdf_path, quoted_printer_name, ".", 0)
                
                # 2. Yazdırma işinin kuyruğa gönderilmesi için bekle
                bekleme_suresi = 4 # saniye (Önceki soruna karşı 3'ten 4'e çıkarıldı)
                logger.info(f"Yazdırma komutu ('printto') gönderildi, {bekleme_suresi} saniye bekleniyor...")
                time.sleep(bekleme_suresi)
                
                # 3. PDF Görüntüleyiciyi Otomatik Kapatmaya Çalış (Taskkill kullanılarak)
                
                # Kapatılacak olası PDF görüntüleyici işlemlerini tanımlayın
                process_names = ["AcroRd32.exe", "Acrobat.exe", "FoxitReader.exe"]
                
                for proc_name in process_names:
                    try:
                        command = f'taskkill /f /im "{proc_name}"'
                        
                        # taskkill komutunu gizli çalıştırma
                        subprocess.run(
                            command, 
                            check=False, 
                            creationflags=CREATE_NO_WINDOW, # Komut penceresinin görünmesini engeller
                            capture_output=True, 
                            text=True
                        )
                        logger.debug(f"'{proc_name}' kapatma komutu gönderildi (Gizli).")
                        
                    except Exception as taskkill_e:
                        logger.error(f"'{proc_name}' kapatılırken hata oluştu: {taskkill_e}")


                logger.info("Yazdırma ve otomatik kapatma işlemi başarıyla tamamlandı.")
                return True
            
            except Exception as e:
                logger.critical(f"YAZDIRMA HATASI (win32api 'printto'): {e}", exc_info=True)
                messagebox.showerror("Yazdırma Hatası", 
                    f"Yazıcıya gönderilirken bir hata oluştu: {e}\n\n"
                    f"Lütfen '{printer_name}' yazıcısının açık ve bağlı olduğundan emin olun."
                )
                return False
        else:
            logger.warning("Windows dışı sistemde yazdırma denemesi.")
            messagebox.showwarning("Yazdırma Desteklenmiyor","Otomatik yazdırma şu anda sadece Windows'ta desteklenmektedir.")
            return False