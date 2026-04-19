import customtkinter as ctk
from ui_main import EtiketApp # Arayüzü yeni dosyadan çağırıyoruz
import logging # Hata kaydı için eklendi
import os # Dosya yolu için eklendi

def setup_logging():
    """
    Tüm uygulama için 'etiket_logs.txt' dosyasına kayıt yapan
    ana logger'ı (kayıtçıyı) ayarlar.
    """
    # Programın çalıştığı klasörü bul
    base_dir = os.path.dirname(os.path.abspath(__file__))
    log_path = os.path.join(base_dir, "etiket_logs.txt")

    # 'EtiketAppLogger' adında bir logger (kayıtçı) oluştur
    # Diğer dosyalardan bu isme sahip logger'ı çağıracağız
    logger = logging.getLogger("EtiketAppLogger")
    logger.setLevel(logging.DEBUG) # En düşük seviyedeki (DEBUG) logları bile yakala

    # Dosya yazıcısını (FileHandler) ayarla
    # 'w' modu: Her program açılışında log dosyasını sıfırlar (eski loglar silinir)
    fh = logging.FileHandler(log_path, mode='w', encoding='utf-8')
    fh.setLevel(logging.DEBUG)

    # Log formatını ayarla (Tarih - Seviye - Mesaj)
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - (%(filename)s:%(lineno)d) - %(message)s')
    fh.setFormatter(formatter)

    # Handler'ı logger'a ekle
    if not logger.hasHandlers():
        logger.addHandler(fh)

    logger.info("***********************************")
    logger.info("EtiketApp Hata Kayıt Sistemi Başlatıldı.")
    logger.info(f"Log dosyası: {log_path}")
    logger.info("***********************************")

# Programı Başlat
if __name__ == "__main__":
    
    # 1. Hata Kayıt Sistemini kur
    setup_logging()
    
    # Ana logger'ı al
    logger = logging.getLogger("EtiketAppLogger")
    logger.info("Ana program (__main__) çalıştırıldı.")

    try:
        # CustomTkinter'in ölçekleme sorunlarını (özellikle yüksek DPI ekranlarda)
        # önlemek için DPI farkındalığını ayarlamak iyi bir pratiktir.
        try:
            from ctypes import windll
            windll.shcore.SetProcessDpiAwareness(1) 
            logger.info("Windows DPI ayarı yapıldı.")
        except Exception as e:
            logger.warning(f"DPI ayarı yapılamadı (Sadece Windows 10/11): {e}")

        # Ana uygulamayı başlat
        logger.info("EtiketApp() sınıfı başlatılıyor...")
        app = EtiketApp()
        app.mainloop()
        logger.info("Uygulama kapatıldı (mainloop bitti).")

    except Exception as e:
        # Uygulamanın başlamasını engelleyen çok kritik bir hata olursa
        logger.critical(f"UYGULAMA BAŞLATILAMADI! Kritik Hata: {e}", exc_info=True)
        # exc_info=True -> Hatanın tam dökümünü (traceback) log dosyasına yazar