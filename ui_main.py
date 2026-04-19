import customtkinter as ctk
import os
from tkinter import messagebox
from tkinter import filedialog # Dosya seçme penceresi için eklendi
# Veritabanı ve PDF fonksiyonlarını 'services.py' dosyasından çağırıyoruz
from services import DatabaseService, PdfService
import logging # Hata kaydı için eklendi

# Ana programda tanımlanan logger'ı (kayıtçıyı) al
logger = logging.getLogger("EtiketAppLogger")

# Uygulamanın ana sınıfı
class EtiketApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        logger.info("EtiketApp __init__ başladı.")

        # --- Yolları Ayarla ---
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        logger.debug(f"Ana dizin: {self.base_dir}")

        # --- Servisleri Başlat ---
        try:
            # ÖNEMLİ: db_service artık önce başlatılmalı
            self.db_service = DatabaseService(self.base_dir)
            logger.info("DatabaseService başarıyla başlatıldı.")
            # PdfService artık ayarları okumak için db_service'e ihtiyaç duyuyor
            self.pdf_service = PdfService(self.base_dir, self.db_service)
            logger.info("PdfService başarıyla başlatıldı.")
        except Exception as e:
            logger.critical(f"Servisler başlatılamadı! Hata: {e}", exc_info=True)
            messagebox.showerror("Kritik Hata", f"Servisler başlatılamadı, program kapatılacak: {e}")
            self.destroy() # Programı kapat
            return

        # --- Pencere Ayarları ---
        self.title("Kargo Etiket Yazdırma Programı")
        self.geometry("900x670") # Menü çubuğu için yüksekliği artırdık
        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")
        logger.debug("Pencere ayarları yapıldı.")
        
        # Ayarlar penceresinin durumunu takip etmek için
        self.ayarlar_penceresi = None

        # --- Arayüzü Oluştur ---
        self.create_widgets()

        # --- Başlangıç Verilerini Yükle ---
        self.load_musteriler_to_combo()
        self.load_yazicilar_to_combo()
        logger.info("Arayüz kurulumu ve veri yükleme tamamlandı.")

    def create_widgets(self):
        logger.debug("create_widgets() fonksiyonu başladı.")
        
        # 0. satır: Menü Çubuğu
        # 1. satır: Ana İçerik (sol ve sağ paneller)
        
        self.grid_rowconfigure(0, weight=0) # Menü Çubuğu (sabit)
        self.grid_rowconfigure(1, weight=1) # Ana İçerik (esnek)
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        # --- Üst Menü Çerçevesi ---
        self.menu_frame = ctk.CTkFrame(self, height=40, corner_radius=0)
        self.menu_frame.grid(row=0, column=0, columnspan=2, sticky="ew", padx=0, pady=0)

        self.btn_ayarlar = ctk.CTkButton(self.menu_frame, text="Ayarlar", width=100, command=self.open_ayarlar_penceresi)
        self.btn_ayarlar.pack(side="left", padx=10, pady=5)
        
        # --- Sol Taraf: Alıcı, Paket ve Sipariş Bilgileri ---
        self.sol_frame = ctk.CTkFrame(self, corner_radius=10)
        self.sol_frame.grid(row=1, column=0, padx=(20, 10), pady=20, sticky="nsew")
        self.sol_frame.grid_columnconfigure(1, weight=1)

        # --- Müşteri (Alıcı) Bilgileri ---
        self.lbl_musteri_baslik = ctk.CTkLabel(self.sol_frame, text="Müşteri (Alıcı) Bilgileri", font=ctk.CTkFont(size=16, weight="bold"))
        self.lbl_musteri_baslik.grid(row=0, column=0, columnspan=2, padx=10, pady=(10, 5))
        self.lbl_ad_soyad = ctk.CTkLabel(self.sol_frame, text="Ad Soyad / Firma Adı:")
        self.lbl_ad_soyad.grid(row=1, column=0, padx=10, pady=(5, 5), sticky="w")
        self.entry_ad_soyad = ctk.CTkEntry(self.sol_frame, placeholder_text="Örn: ABC Teknoloji")
        self.entry_ad_soyad.grid(row=1, column=1, padx=10, pady=(5, 5), sticky="ew")
        self.lbl_telefon = ctk.CTkLabel(self.sol_frame, text="Telefon:")
        self.lbl_telefon.grid(row=2, column=0, padx=10, pady=(5, 5), sticky="w")
        self.entry_telefon = ctk.CTkEntry(self.sol_frame, placeholder_text="Örn: 555 123 45 67")
        self.entry_telefon.grid(row=2, column=1, padx=10, pady=(5, 5), sticky="ew")
        self.lbl_adres = ctk.CTkLabel(self.sol_frame, text="Adres:")
        self.lbl_adres.grid(row=3, column=0, padx=10, pady=(5, 5), sticky="nw")
        self.entry_adres = ctk.CTkTextbox(self.sol_frame, height=90)
        self.entry_adres.grid(row=3, column=1, padx=10, pady=(5, 5), sticky="ew")

        # --- QR Kod Verisi Alanı (KALDIRILDI) ---

        # --- Sipariş Numarası (Butonlu) ---
        self.lbl_siparis_no = ctk.CTkLabel(self.sol_frame, text="Sipariş No:")
        self.lbl_siparis_no.grid(row=4, column=0, padx=10, pady=(10, 5), sticky="w") # row güncellendi
        self.siparis_frame = ctk.CTkFrame(self.sol_frame, fg_color="transparent")
        self.siparis_frame.grid(row=4, column=1, padx=10, pady=(10, 5), sticky="ew") # row güncellendi
        self.siparis_frame.grid_columnconfigure(0, weight=3)
        self.siparis_frame.grid_columnconfigure(1, weight=1)
        self.entry_siparis_no = ctk.CTkEntry(self.siparis_frame, placeholder_text="Yeni No Oluştur ->")
        self.entry_siparis_no.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.btn_yeni_siparis_no = ctk.CTkButton(self.siparis_frame, text="Yeni No Oluştur", command=self.generate_siparis_no)
        self.btn_yeni_siparis_no.grid(row=0, column=1, sticky="ew")
        
        # --- Kargo Paket Bilgileri (Desi Hesaplama) ---
        self.lbl_paket_baslik = ctk.CTkLabel(self.sol_frame, text="Kargo Paket Bilgileri", font=ctk.CTkFont(size=16, weight="bold"))
        self.lbl_paket_baslik.grid(row=5, column=0, columnspan=2, padx=10, pady=(10, 5)) 
        self.paket_frame = ctk.CTkFrame(self.sol_frame, fg_color="transparent")
        self.paket_frame.grid(row=6, column=0, columnspan=2, padx=10, pady=0, sticky="ew") 
        self.paket_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)
        self.lbl_paket_en = ctk.CTkLabel(self.paket_frame, text="En (cm)")
        self.lbl_paket_en.grid(row=0, column=0, padx=5, sticky="w")
        self.entry_paket_en = ctk.CTkEntry(self.paket_frame, placeholder_text="0")
        self.entry_paket_en.grid(row=1, column=0, padx=5, sticky="ew")
        self.lbl_paket_boy = ctk.CTkLabel(self.paket_frame, text="Boy (cm)")
        self.lbl_paket_boy.grid(row=0, column=1, padx=5, sticky="w")
        self.entry_paket_boy = ctk.CTkEntry(self.paket_frame, placeholder_text="0")
        self.entry_paket_boy.grid(row=1, column=1, padx=5, sticky="ew")
        self.lbl_paket_yukseklik = ctk.CTkLabel(self.paket_frame, text="Yük (cm)")
        self.lbl_paket_yukseklik.grid(row=0, column=2, padx=5, sticky="w")
        self.entry_paket_yukseklik = ctk.CTkEntry(self.paket_frame, placeholder_text="0")
        self.entry_paket_yukseklik.grid(row=1, column=2, padx=5, sticky="ew")
        self.lbl_paket_kilo = ctk.CTkLabel(self.paket_frame, text="Kilo (kg)")
        self.lbl_paket_kilo.grid(row=0, column=3, padx=5, sticky="w")
        self.entry_paket_kilo = ctk.CTkEntry(self.paket_frame, placeholder_text="0")
        self.entry_paket_kilo.grid(row=1, column=3, padx=5, sticky="ew")
        self.btn_desi_hesapla = ctk.CTkButton(self.sol_frame, text="Desi Hesapla", command=self.desi_hesapla)
        self.btn_desi_hesapla.grid(row=7, column=0, columnspan=2, padx=10, pady=10, sticky="ew") 
        self.lbl_desi_sonuc = ctk.CTkLabel(self.sol_frame, text="Hesaplanan Desi: 0", font=ctk.CTkFont(size=14, weight="bold"))
        self.lbl_desi_sonuc.grid(row=8, column=0, columnspan=2, padx=10, pady=5) 
        self.hesaplanan_desi_degeri = "0"

        # --- Sağ Taraf: Ayarlar ve İşlemler ---
        self.sag_frame = ctk.CTkFrame(self, corner_radius=10)
        self.sag_frame.grid(row=1, column=1, padx=(10, 20), pady=20, sticky="nsew")
        self.sag_frame.grid_columnconfigure(0, weight=1)

        # --- Kayıtlı Müşteriler (AKILLI ARAMA) ---
        self.lbl_musteri_kayit_baslik = ctk.CTkLabel(self.sag_frame, text="Kayıtlı Müşteri Ara", font=ctk.CTkFont(size=16, weight="bold"))
        self.lbl_musteri_kayit_baslik.grid(row=0, column=0, columnspan=2, padx=10, pady=(10, 5))
        
        self.combo_musteriler = ctk.CTkComboBox(self.sag_frame, values=["Aramak için yazın..."], command=self.musteri_yukle_buton) 
        self.combo_musteriler.set("Aramak için yazın...") 
        
        self.combo_musteriler.bind("<KeyRelease>", self.on_musteri_search_typing)
        self.combo_musteriler.bind("<FocusIn>", self.on_musteri_combo_focus_in)
        self.combo_musteriler.bind("<FocusOut>", self.on_musteri_combo_focus_out)
        
        self.combo_musteriler.grid(row=1, column=0, columnspan=2, padx=10, pady=5, sticky="ew")
        self.btn_musteri_kaydet = ctk.CTkButton(self.sag_frame, text="Soldaki Müşteriyi Kaydet", fg_color="dark orange", hover_color="#C06000", command=self.musteri_kaydet)
        self.btn_musteri_kaydet.grid(row=2, column=0, columnspan=2, padx=10, pady=5, sticky="ew")

        # --- Etiket Ayarları ---
        self.lbl_etiket_baslik = ctk.CTkLabel(self.sag_frame, text="Etiket Ayarları", font=ctk.CTkFont(size=16, weight="bold"))
        self.lbl_etiket_baslik.grid(row=3, column=0, columnspan=2, padx=10, pady=(10, 5))
        self.etiket_ayar_frame = ctk.CTkFrame(self.sag_frame, fg_color="transparent")
        self.etiket_ayar_frame.grid(row=4, column=0, columnspan=2, padx=10, pady=0, sticky="ew")
        self.etiket_ayar_frame.grid_columnconfigure((0, 1), weight=1)
        self.lbl_genislik = ctk.CTkLabel(self.etiket_ayar_frame, text="Genişlik (mm):")
        self.lbl_genislik.grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.entry_genislik = ctk.CTkEntry(self.etiket_ayar_frame)
        self.entry_genislik.insert(0, "100")
        self.entry_genislik.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        self.lbl_yukseklik = ctk.CTkLabel(self.etiket_ayar_frame, text="Yükseklik (mm):")
        self.lbl_yukseklik.grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.entry_yukseklik = ctk.CTkEntry(self.etiket_ayar_frame)
        self.entry_yukseklik.insert(0, "100")
        self.entry_yukseklik.grid(row=1, column=1, padx=5, pady=5, sticky="ew")
        self.btn_100x100 = ctk.CTkButton(self.etiket_ayar_frame, text="100x100mm", command=self.set_size_100x100)
        self.btn_100x100.grid(row=2, column=0, padx=5, pady=5, sticky="ew")
        self.btn_50x30 = ctk.CTkButton(self.etiket_ayar_frame, text="50x30mm", command=self.set_size_50x30)
        self.btn_50x30.grid(row=2, column=1, padx=5, pady=5, sticky="ew")
        
        # --- Yazıcı Ayarları ---
        self.lbl_yazici_baslik = ctk.CTkLabel(self.sag_frame, text="Yazıcı Seçimi", font=ctk.CTkFont(size=16, weight="bold"))
        self.lbl_yazici_baslik.grid(row=5, column=0, columnspan=2, padx=10, pady=(10, 5))
        self.yazici_frame = ctk.CTkFrame(self.sag_frame, fg_color="transparent")
        self.yazici_frame.grid(row=6, column=0, columnspan=2, padx=10, pady=0, sticky="ew")
        self.yazici_frame.grid_columnconfigure(0, weight=3)
        self.yazici_frame.grid_columnconfigure(1, weight=1)
        self.combo_yazicilar = ctk.CTkComboBox(self.yazici_frame, values=["Yazıcı Bulunamadı"])
        self.combo_yazicilar.set("Yazıcı Seçin...")
        self.combo_yazicilar.grid(row=0, column=0, padx=(0, 10), pady=5, sticky="ew")
        self.btn_yazici_yenile = ctk.CTkButton(self.yazici_frame, text="Yenile", command=self.load_yazicilar_to_combo)
        self.btn_yazici_yenile.grid(row=0, column=1, padx=(0, 0), pady=5, sticky="ew")

        # --- İşlem Butonları ---
        self.btn_onizle = ctk.CTkButton(self.sag_frame, text="Önizle", command=self.onizle_etiket)
        self.btn_onizle.grid(row=7, column=0, columnspan=2, padx=10, pady=(10, 5), sticky="ew")
        self.btn_yazdir = ctk.CTkButton(self.sag_frame, text="YAZDIR", height=40, fg_color="green", hover_color="dark green", command=self.yazdir_etiket)
        self.btn_yazdir.grid(row=8, column=0, columnspan=2, padx=10, pady=5, sticky="ew")
        logger.debug("create_widgets() fonksiyonu bitti.")

    # --- Buton Fonksiyonları ---

    # --- YENİ FONKSİYON: Ayarlar Penceresi (İçerik Dolduruldu) ---
    def open_ayarlar_penceresi(self):
        """Yeni bir 'Ayarlar' penceresi açar."""
        
        if self.ayarlar_penceresi is not None and self.ayarlar_penceresi.winfo_exists():
            self.ayarlar_penceresi.focus()
            return

        logger.info("Ayarlar penceresi açılıyor...")
        self.ayarlar_penceresi = ctk.CTkToplevel(self)
        self.ayarlar_penceresi.title("Ayarlar")
        self.ayarlar_penceresi.geometry("600x450")
        
        self.ayarlar_penceresi.transient(self)
        self.ayarlar_penceresi.grab_set() # Odağı bu pencereye kilitle
        
        self.ayarlar_penceresi.grid_columnconfigure(0, weight=1)

        # --- Arka Plan Şablonu Ayarı ---
        bg_frame = ctk.CTkFrame(self.ayarlar_penceresi, corner_radius=10)
        bg_frame.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="ew")
        bg_frame.grid_columnconfigure(0, weight=1)

        lbl_bg_baslik = ctk.CTkLabel(bg_frame, text="Arka Plan Şablonu", font=ctk.CTkFont(size=16, weight="bold"))
        lbl_bg_baslik.grid(row=0, column=0, columnspan=2, padx=15, pady=(10, 5))

        lbl_bg_not = ctk.CTkLabel(bg_frame, text="Not: En iyi sonuç için 100x100mm (yaklaşık 1181x1181 piksel) boyutunda\nJPG veya PNG dosyası seçin. Şablonunuzdaki ALICI BİLGİLERİ,\nDESİ BİLGİLERİ başlıklarının yerleşimi önemlidir.",
                                  justify="left", font=ctk.CTkFont(size=11))
        lbl_bg_not.grid(row=1, column=0, columnspan=2, padx=15, pady=5)
        
        # Mevcut arka plan yolunu göstermek için etiket
        self.lbl_current_bg = ctk.CTkLabel(bg_frame, text=f"Mevcut: {self.pdf_service.png_sablon_yeni}", font=ctk.CTkFont(size=10, slant="italic"))
        self.lbl_current_bg.grid(row=2, column=0, columnspan=2, padx=15, pady=(0, 5), sticky="w")

        btn_bg_sec = ctk.CTkButton(bg_frame, text="Yeni Arka Plan Şablonu Seç...", command=self.select_bg_image)
        btn_bg_sec.grid(row=3, column=0, padx=15, pady=(5, 15), sticky="ew")
        
        btn_bg_sifirla = ctk.CTkButton(bg_frame, text="Varsayılana Dön", command=self.reset_bg_image, fg_color="gray")
        btn_bg_sifirla.grid(row=3, column=1, padx=15, pady=(5, 15), sticky="ew")

        # --- Sabit QR Kod Ayarı ---
        qr_frame = ctk.CTkFrame(self.ayarlar_penceresi, corner_radius=10)
        qr_frame.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        qr_frame.grid_columnconfigure(0, weight=1)

        lbl_qr_baslik = ctk.CTkLabel(qr_frame, text="Sabit QR Kod", font=ctk.CTkFont(size=16, weight="bold"))
        lbl_qr_baslik.grid(row=0, column=0, columnspan=2, padx=15, pady=(10, 5))

        lbl_qr_not = ctk.CTkLabel(qr_frame, text="Not: Etiket sağ altta görünecek sabit QR kod (örn: WhatsApp, Web Sitesi).\nEn iyi sonuç için kare (örn: 300x300 piksel) JPG veya PNG dosyası seçin.",
                                  justify="left", font=ctk.CTkFont(size=11))
        lbl_qr_not.grid(row=1, column=0, columnspan=2, padx=15, pady=5)

        self.lbl_current_qr = ctk.CTkLabel(qr_frame, text=f"Mevcut: {self.pdf_service.static_qr_path}", font=ctk.CTkFont(size=10, slant="italic"))
        self.lbl_current_qr.grid(row=2, column=0, columnspan=2, padx=15, pady=(0, 5), sticky="w")

        btn_qr_sec = ctk.CTkButton(qr_frame, text="Yeni QR Kod Resmi Seç...", command=self.select_qr_image)
        btn_qr_sec.grid(row=3, column=0, padx=15, pady=(5, 15), sticky="ew")
        
        btn_qr_sifirla = ctk.CTkButton(qr_frame, text="Varsayılana Dön", command=self.reset_qr_image, fg_color="gray")
        btn_qr_sifirla.grid(row=3, column=1, padx=15, pady=(5, 15), sticky="ew")
        
    def select_bg_image(self):
        """Arka plan şablonu için resim seçme penceresi açar."""
        new_path = filedialog.askopenfilename(
            title="Arka Plan Şablonu Seç (100x100mm)",
            filetypes=[("Resim Dosyaları", "*.jpg *.png")]
        )
        
        if new_path: # Eğer kullanıcı bir dosya seçtiyse
            try:
                self.db_service.save_setting('custom_bg_path', new_path)
                self.pdf_service.png_sablon_yeni = new_path # Servisi anında güncelle
                self.lbl_current_bg.configure(text=f"Mevcut: {new_path}")
                messagebox.showinfo("Başarılı", "Arka plan şablonu güncellendi.", parent=self.ayarlar_penceresi)
                logger.info(f"Arka plan şablonu güncellendi: {new_path}")
            except Exception as e:
                messagebox.showerror("Hata", f"Ayar kaydedilemedi: {e}", parent=self.ayarlar_penceresi)
                logger.error(f"Arka plan ayarı kaydedilemedi: {e}", exc_info=True)

    def reset_bg_image(self):
        """Arka plan şablonunu varsayılana sıfırlar."""
        try:
            self.db_service.save_setting('custom_bg_path', '') # Veritabanındaki yolu temizle
            default_path = self.pdf_service.get_default_bg_path()
            self.pdf_service.png_sablon_yeni = default_path # Servisi varsayılana döndür
            self.lbl_current_bg.configure(text=f"Mevcut: {default_path}")
            messagebox.showinfo("Başarılı", "Arka plan varsayılana sıfırlandı.", parent=self.ayarlar_penceresi)
            logger.info("Arka plan varsayılana sıfırlandı.")
        except Exception as e:
            messagebox.showerror("Hata", f"Ayar sıfırlanamadı: {e}", parent=self.ayarlar_penceresi)
            logger.error(f"Arka plan ayarı sıfırlanamadı: {e}", exc_info=True)

    def select_qr_image(self):
        """Sabit QR kod için resim seçme penceresi açar."""
        new_path = filedialog.askopenfilename(
            title="Sabit QR Kod Seç (Kare)",
            filetypes=[("Resim Dosyaları", "*.jpg *.png")]
        )
        
        if new_path: # Eğer kullanıcı bir dosya seçtiyse
            try:
                self.db_service.save_setting('custom_qr_path', new_path)
                self.pdf_service.static_qr_path = new_path # Servisi anında güncelle
                self.lbl_current_qr.configure(text=f"Mevcut: {new_path}")
                messagebox.showinfo("Başarılı", "Sabit QR kod güncellendi.", parent=self.ayarlar_penceresi)
                logger.info(f"Sabit QR kod güncellendi: {new_path}")
            except Exception as e:
                messagebox.showerror("Hata", f"Ayar kaydedilemedi: {e}", parent=self.ayarlar_penceresi)
                logger.error(f"QR kod ayarı kaydedilemedi: {e}", exc_info=True)

    def reset_qr_image(self):
        """Sabit QR kodu varsayılana sıfırlar."""
        try:
            self.db_service.save_setting('custom_qr_path', '') # Veritabanındaki yolu temizle
            default_path = self.pdf_service.get_default_qr_path()
            self.pdf_service.static_qr_path = default_path # Servisi varsayılana döndür
            self.lbl_current_qr.configure(text=f"Mevcut: {default_path}")
            messagebox.showinfo("Başarılı", "Sabit QR kod varsayılana sıfırlandı.", parent=self.ayarlar_penceresi)
            logger.info("Sabit QR kod varsayılana sıfırlandı.")
        except Exception as e:
            messagebox.showerror("Hata", f"Ayar sıfırlanamadı: {e}", parent=self.ayarlar_penceresi)
            logger.error(f"QR kod ayarı sıfırlanamadı: {e}", exc_info=True)
    # --- BİTTİ ---

    def generate_siparis_no(self):
        logger.debug("Yeni Sipariş No oluşturuluyor...")
        try:
            yeni_no = self.db_service.get_yeni_siparis_no()
            siparis_no_str = f"TO{yeni_no:06d}"
            self.entry_siparis_no.delete(0, "end")
            self.entry_siparis_no.insert(0, siparis_no_str)
            logger.info(f"Yeni Sipariş No oluşturuldu: {siparis_no_str}")
        except Exception as e:
            logger.error(f"Sipariş No oluşturulamadı: {e}", exc_info=True)
            messagebox.showerror("Veritabanı Hatası", f"Yeni sipariş numarası alınamadı: {e}")

    # --- DÜZGÜN FORMAT ---
    def desi_hesapla(self):
        logger.debug("Desi hesapla butonuna basıldı.")
        try:
            en = float(self.entry_paket_en.get() if self.entry_paket_en.get() else 0)
            boy = float(self.entry_paket_boy.get() if self.entry_paket_boy.get() else 0)
            yukseklik = float(self.entry_paket_yukseklik.get() if self.entry_paket_yukseklik.get() else 0)
            kilo = float(self.entry_paket_kilo.get() if self.entry_paket_kilo.get() else 0)
            volumetrik_desi = (en * boy * yukseklik) / 3000.0
            sonuc_desi = max(volumetrik_desi, kilo)
            self.hesaplanan_desi_degeri = f"{sonuc_desi:.2f}"
            self.lbl_desi_sonuc.configure(text=f"Hesaplanan Desi: {self.hesaplanan_desi_degeri}")
            logger.info(f"Desi hesaplandı: {self.hesaplanan_desi_degeri}")
        except ValueError:
            logger.warning("Desi hesaplama hatası: Sayısal olmayan değer girildi.", exc_info=True)
            self.lbl_desi_sonuc.configure(text="Hata: Lütfen sadece sayı girin")
            self.hesaplanan_desi_degeri = "HATA"
        except Exception as e:
            logger.error(f"Desi hesaplamada beklenmedik hata: {e}", exc_info=True)
            self.lbl_desi_sonuc.configure(text=f"Hata: {e}")
            self.hesaplanan_desi_degeri = "HATA"

    def set_size_100x100(self):
        logger.debug("Boyut 100x100 olarak ayarlandı.")
        self.entry_genislik.delete(0, "end")
        self.entry_genislik.insert(0, "100")
        self.entry_yukseklik.delete(0, "end")
        self.entry_yukseklik.insert(0, "100")

    def set_size_50x30(self):
        logger.debug("Boyut 50x30 olarak ayarlandı.")
        self.entry_genislik.delete(0, "end")
        self.entry_genislik.insert(0, "50")
        self.entry_yukseklik.delete(0, "end")
        self.entry_yukseklik.insert(0, "30")

    # --- DÜZGÜN FORMAT ---
    def load_yazicilar_to_combo(self):
        logger.info("Yazıcı listesi yenileniyor...")
        try:
            printers = self.pdf_service.get_printer_list()
            default_printer = self.pdf_service.get_default_printer()
            if not printers: 
                printers = ["Yazıcı Bulunamadı"]
            self.combo_yazicilar.configure(values=printers)
            if default_printer and default_printer in printers:
                self.combo_yazicilar.set(default_printer)
            elif printers: 
                self.combo_yazicilar.set(printers[0])
            logger.info("Yazıcı listesi ComboBox'a yüklendi.")
        except Exception as e:
            logger.error(f"Yazıcı listesi yüklenemedi: {e}", exc_info=True)
            self.combo_yazicilar.configure(values=["Hata Oluştu"])
            self.combo_yazicilar.set("Hata Oluştu")

    # --- Veritabanı ile İletişim Fonksiyonları ---

    def on_musteri_combo_focus_in(self, event=None):
        current_text = self.combo_musteriler.get()
        if current_text == "Aramak için yazın...":
            self.combo_musteriler.set("")
            logger.debug("Müşteri arama kutusuna odaklanıldı, placeholder temizlendi.")
            
    def on_musteri_combo_focus_out(self, event=None):
        current_text = self.combo_musteriler.get().strip()
        if current_text == "":
            logger.debug("Müşteri arama kutusundan odak çıkıldı, placeholder geri yüklendi.")
            self.combo_musteriler.set("Aramak için yazın...")
            self.combo_musteriler.configure(values=[])

    def on_musteri_search_typing(self, event=None):
        if event and event.keysym in ('Return', 'Tab', 'Up', 'Down'):
            logger.debug(f"Arama: '{event.keysym}' tuşu algılandı, arama yapılmadı.")
            return 
        query = self.combo_musteriler.get().strip()
        logger.debug(f"Müşteri aranıyor: '{query}'")
        if query == "Aramak için yazın..." or len(query) < 2:
            self.combo_musteriler.configure(values=[])
            self.combo_musteriler.close_dropdown()
            return
        try:
            results = self.db_service.search_musteriler(query)
            if not results:
                self.combo_musteriler.configure(values=["Sonuç bulunamadı..."])
            else:
                self.combo_musteriler.configure(values=results)
            self.after(50, lambda: self.combo_musteriler.event_generate("<Down>"))
        except Exception as e:
            logger.error(f"Müşteri arama sırasında hata: {e}", exc_info=True)

    def musteri_kaydet(self):
        logger.debug("Müşteri kaydet butonuna basıldı.")
        musteri_adi = self.entry_ad_soyad.get()
        tel = self.entry_telefon.get()
        adres = self.entry_adres.get("1.0", "end-1c")
        if not musteri_adi:
            logger.warning("Müşteri kaydetme denemesi: Müşteri adı boş.")
            messagebox.showwarning("Eksik Bilgi", "Lütfen müşteriyi kaydetmek için bir 'Ad Soyad / Firma Adı' girin.")
            return
        try:
            self.db_service.musteri_kaydet(musteri_adi, tel, adres)
            logger.info(f"'{musteri_adi}' müşterisi başarıyla kaydedildi/güncellendi.")
            messagebox.showinfo("Başarılı", f"'{musteri_adi}' müşterisi başarıyla kaydedildi/güncellendi.")
        except Exception as e:
            logger.error(f"Müşteri kaydedilirken arayüzde hata oluştu: {e}", exc_info=True)
            messagebox.showerror("Veritabanı Hatası", f"Müşteri kaydedilirken hata oluştu: {e}")

    def load_musteriler_to_combo(self):
        logger.info("Müşteri listesi placeholder'ı ayarlandı.")
        self.combo_musteriler.configure(values=["Aramak için yazın..."])
        self.combo_musteriler.set("Aramak için yazın...")

    def musteri_yukle_buton(self, secim=None):
        secilen_musteri = self.combo_musteriler.get()
        logger.debug(f"Müşteri yükle (combobox) seçildi: {secilen_musteri}")
        
        if secilen_musteri in ["Müşteri Seçin...", "Aramak için yazın...", "Sonuç bulunamadı...", ""]:
            logger.debug("Geçersiz seçim, yükleme yapılmadı.")
            self.entry_ad_soyad.delete(0, "end")
            self.entry_telefon.delete(0, "end")
            self.entry_adres.delete("1.0", "end")
            self.combo_musteriler.set("Aramak için yazın...")
            self.focus()
            return

        try:
            data = self.db_service.get_musteri_detay(secilen_musteri)
            if data:
                self.entry_ad_soyad.delete(0, "end")
                self.entry_telefon.delete(0, "end")
                self.entry_adres.delete("1.0", "end")
                self.entry_ad_soyad.insert(0, data[0]) # ad
                self.entry_telefon.insert(0, data[1]) # tel
                self.entry_adres.insert("1.0", data[2]) # adres
                logger.info(f"'{secilen_musteri}' müşterisi alanlara yüklendi.")
                self.combo_musteriler.set("Aramak için yazın...")
                self.focus()
            else:
                logger.warning(f"'{secilen_musteri}' müşterisi veritabanında bulunamadı (data=None).")
        except Exception as e:
            logger.error(f"Müşteri yüklenirken arayüzde hata oluştu: {e}", exc_info=True)
            messagebox.showerror("Veritabanı Hatası", f"Müşteri yüklenirken hata oluştu: {e}")

    # --- PDF ile İletişim Fonksiyonları ---

    # --- DÜZGÜN FORMAT ---
    def _toplu_veri_cek(self):
        """Arayüzdeki tüm verileri PDF servisine göndermek için toplar."""
        veri = {
            "alici_ad": self.entry_ad_soyad.get(),
            "alici_tel": self.entry_telefon.get(),
            "alici_adres": self.entry_adres.get("1.0", "end-1c"),
            # "qr_data": self.entry_qr_data.get(), # KALDIRILDI
            "siparis_no": self.entry_siparis_no.get(),
            "en": self.entry_paket_en.get(),
            "boy": self.entry_paket_boy.get(),
            "yukseklik": self.entry_paket_yukseklik.get(),
            "kilo": self.entry_paket_kilo.get(),
            "desi": self.hesaplanan_desi_degeri,
            "etiket_en_mm": float(self.entry_genislik.get() if self.entry_genislik.get() else 100),
            "etiket_boy_mm": float(self.entry_yukseklik.get() if self.entry_yukseklik.get() else 100)
        }
        logger.debug(f"Toplu veri çekildi: {veri}")
        return veri

    # --- DÜZGÜN FORMAT (HATA BURADAYDI) ---
    def onizle_etiket(self):
        logger.info("Önizle butonuna basıldı.")
        try:
            veri = self._toplu_veri_cek()
            self.pdf_service.onizle_pdf(veri)
            logger.info("PDF önizlemesi başarıyla oluşturuldu ve açıldı.")
        except PermissionError as e:
             logger.warning(f"İzin Hatası (PermissionError) - PDF dosyası muhtemelen açık: {e}", exc_info=False)
             messagebox.showwarning("Dosya Kilitli",
                "PDF oluşturulamadı. 'etiket_onizleme.pdf' dosyası başka bir programda (Adobe Reader, Chrome vb.) açık görünüyor.\n\n"
                "Lütfen PDF'i kapatıp tekrar 'Önizle' butonuna basın.")
        except Exception as e:
             logger.error(f"PDF önizlemesi oluşturulamadı (Genel Hata): {e}", exc_info=True)
             messagebox.showerror("Önizle Hatası", f"PDF önizlemesi oluşturulamadı: {e}")

    # --- DÜZGÜN FORMAT (HATA BURADAYDI) ---
    def yazdir_etiket(self):
        logger.info("--- YAZDIRMA İŞLEMİ BAŞLADI ---")
        secilen_yazici = self.combo_yazicilar.get()
        logger.info(f"Seçilen yazıcı: {secilen_yazici}")
        if secilen_yazici == "Yazıcı Seçin..." or secilen_yazici == "Yazıcı Bulunamadı":
            logger.warning("Yazdırma denemesi: Geçerli bir yazıcı seçilmedi.")
            messagebox.showwarning("Eksik Bilgi", "Lütfen geçerli bir yazıcı seçin.")
            return
        try:
            veri = self._toplu_veri_cek()
            basarili = self.pdf_service.yazdir_pdf(veri, secilen_yazici)
            if basarili:
                logger.info("--- YAZDIRMA İŞLEMİ BAŞARILI ---")
                messagebox.showinfo("Yazdırma Başarılı",
                    f"Etiket başarıyla '{secilen_yazici}' adlı yazıcıya gönderildi.")
            else:
                logger.warning("--- YAZDIRMA İŞLEMİ BAŞARISIZ (Servis 'False' döndürdü) ---")
        except PermissionError as e:
             logger.warning(f"İzin Hatası (PermissionError) - PDF dosyası muhtemelen açık: {e}", exc_info=False)
             messagebox.showwarning("Dosya Kilitli",
                "Yazdırma işlemi başlatılamadı. 'etiket_onizleme.pdf' dosyası başka bir programda (Adobe Reader, Chrome vb.) açık görünüyor.\n\n"
                "Lütfen PDF'i kapatıp tekrar 'YAZDIR' butonuna basın.")
        except Exception as e:
             logger.critical(f"YAZDIRMA İŞLEMİNDE KRİTİK HATA (Arayüzde yakalandı): {e}", exc_info=True)
             messagebox.showerror("Kritik Yazdırma Hatası", f"PDF oluşturulurken veya yazdırılırken beklenmedik bir hata oluştu: {e}")