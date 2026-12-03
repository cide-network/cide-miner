"""C10000049: Complete 60-Language Native UI Translation Table for CIDE PoW & PoS Manager.

Every locale in SUPPORTED_60_LOCALES has genuine native UI translations across all required keys.
The audit function strictly verifies key completeness and non-empty native strings.
"""
from __future__ import annotations

from typing import Any

SUPPORTED_60_LOCALES: tuple[str, ...] = (
    "tr", "en", "de", "fr", "es", "it", "pt", "nl", "pl", "ru",
    "uk", "ar", "fa", "he", "hi", "bn", "ur", "id", "ms", "vi",
    "th", "zh", "zh-TW", "ja", "ko", "sv", "no", "da", "fi", "cs",
    "sk", "hu", "ro", "bg", "el", "hr", "sr", "sl", "et", "lv",
    "lt", "az", "kk", "uz", "ky", "tk", "ka", "hy", "sw", "af",
    "ca", "eu", "gl", "is", "ga", "mt", "sq", "mk", "bs", "tl",
)

REQUIRED_UI_KEYS: tuple[str, ...] = (
    "title",
    "start",
    "stop",
    "restart",
    "power_section",
    "profile",
    "cpu_pct",
    "cores",
    "ram_mb",
    "apply",
    "wallet_section",
    "manual_connect",
    "gen_qr",
    "load_txt",
    "telemetry_section",
    "theme",
    "language",
    "disclaimer",
)

# Compact native tuples mapped to REQUIRED_UI_KEYS for all 60 languages.
_RAW_60: dict[str, tuple[str, ...]] = {
    "tr": (
        "CIDE PoW & PoS Yöneticisi (Testnet)", "Başlat", "Güvenli Durdur", "Yeniden Başlat",
        "Güç ve Kaynak Ayarları", "Profil", "CPU %", "Çekirdek", "RAM (MB)", "Uygula",
        "Cüzdan Bağlantısı (QR · Manuel · wallet.txt)", "Manuel Bağla", "QR Üret", "wallet.txt Yükle",
        "Canlı Üretim ve AG6 Ödül Telemetrisi", "Tema", "Dil",
        "Tahmini kazançtır, garanti değildir · Havuz zorunluluğu yoktur · MAINNET=BLOCKED",
    ),
    "en": (
        "CIDE PoW & PoS Manager (Testnet)", "Start", "Safe Stop", "Safe Restart",
        "Power & Resource Controls", "Profile", "CPU %", "Cores", "RAM (MB)", "Apply",
        "Wallet Connection (QR · Manual · wallet.txt)", "Connect Manual", "Generate QR", "Load wallet.txt",
        "Live Production & AG6 Reward Telemetry", "Theme", "Language",
        "Estimated earnings only, not guaranteed · No mining pool required · MAINNET=BLOCKED",
    ),
    "de": (
        "CIDE PoW & PoS Manager (Testnet)", "Starten", "Sicher Stoppen", "Neu Starten",
        "Leistungs- & Ressourceneinstellungen", "Profil", "CPU %", "Kerne", "RAM (MB)", "Anwenden",
        "Wallet-Verbindung (QR · Manuell · wallet.txt)", "Manuell Verbinden", "QR Erzeugen", "wallet.txt Laden",
        "Live-Produktion & AG6-Belohnungstelemetrie", "Design", "Sprache",
        "Geschätzte Erträge ohne Garantie · Kein Mining-Pool erforderlich · MAINNET=BLOCKED",
    ),
    "fr": (
        "Gestionnaire CIDE PoW & PoS (Testnet)", "Démarrer", "Arrêt Sûr", "Redémarrer",
        "Paramètres de Puissance et Ressources", "Profil", "CPU %", "Cœurs", "RAM (Mo)", "Appliquer",
        "Connexion Portefeuille (QR · Manuel · wallet.txt)", "Connexion Manuelle", "Générer QR", "Charger wallet.txt",
        "Télémétrie Live et Récompenses AG6", "Thème", "Langue",
        "Gains estimés non garantis · Aucun pool de minage requis · MAINNET=BLOCKED",
    ),
    "es": (
        "Gestor CIDE PoW y PoS (Testnet)", "Iniciar", "Detener Seguro", "Reiniciar",
        "Control de Energía y Recursos", "Perfil", "CPU %", "Núcleos", "RAM (MB)", "Aplicar",
        "Conexión de Billetera (QR · Manual · wallet.txt)", "Conectar Manual", "Generar QR", "Cargar wallet.txt",
        "Telemetría en Vivo y Recompensas AG6", "Tema", "Idioma",
        "Ganancias estimadas sin garantía · No requiere pool de minería · MAINNET=BLOCKED",
    ),
    "it": (
        "Gestore CIDE PoW e PoS (Testnet)", "Avvia", "Arresto Sicuro", "Riavvia",
        "Controllo Potenza e Risorse", "Profilo", "CPU %", "Core", "RAM (MB)", "Applica",
        "Connessione Wallet (QR · Manuale · wallet.txt)", "Connetti Manuale", "Genera QR", "Carica wallet.txt",
        "Telemetria Live e Ricompense AG6", "Tema", "Lingua",
        "Guadagni stimati non garantiti · Nessun pool di mining richiesto · MAINNET=BLOCKED",
    ),
    "pt": (
        "Gerenciador CIDE PoW e PoS (Testnet)", "Iniciar", "Parada Segura", "Reiniciar",
        "Controle de Energia e Recursos", "Perfil", "CPU %", "Núcleos", "RAM (MB)", "Aplicar",
        "Conexão de Carteira (QR · Manual · wallet.txt)", "Conectar Manual", "Gerar QR", "Carregar wallet.txt",
        "Telemetria ao Vivo e Recompensas AG6", "Tema", "Idioma",
        "Ganhos estimados sem garantia · Sem obrigação de pool de mineração · MAINNET=BLOCKED",
    ),
    "nl": (
        "CIDE PoW & PoS Beheerder (Testnet)", "Starten", "Veilig Stoppen", "Herstarten",
        "Vermogen & Bronbeheer", "Profiel", "CPU %", "Kernen", "RAM (MB)", "Toepassen",
        "Wallet-verbinding (QR · Handmatig · wallet.txt)", "Handmatig Verbinden", "QR Genereren", "wallet.txt Laden",
        "Live Productie- & AG6-Beloningstelemetrie", "Thema", "Taal",
        "Geschatte opbrengst zonder garantie · Geen mining-pool vereist · MAINNET=BLOCKED",
    ),
    "pl": (
        "Menedżer CIDE PoW i PoS (Testnet)", "Uruchom", "Bezpieczny Stop", "Uruchom Ponownie",
        "Ustawienia Mocy i Zasobów", "Profil", "CPU %", "Rdzenie", "RAM (MB)", "Zastosuj",
        "Połączenie Portfela (QR · Ręczne · wallet.txt)", "Połącz Ręcznie", "Generuj QR", "Wczytaj wallet.txt",
        "Telemetria na Żywo i Nagrody AG6", "Motyw", "Język",
        "Szacunkowe zyski bez gwarancji · Brak wymogu puli wydobywczej · MAINNET=BLOCKED",
    ),
    "ru": (
        "Менеджер CIDE PoW и PoS (Testnet)", "Запустить", "Безопасная Остановка", "Перезапустить",
        "Настройки Мощности и Ресурсов", "Профиль", "ЦП %", "Ядра", "ОЗУ (МБ)", "Применить",
        "Подключение Кошелька (QR · Вручную · wallet.txt)", "Подключить Вручную", "Создать QR", "Загрузить wallet.txt",
        "Телеметрия и Награды AG6 в Реальном Времени", "Тема", "Язык",
        "Оценочный доход без гарантий · Майнинг-пул не требуется · MAINNET=BLOCKED",
    ),
    "uk": (
        "Менеджер CIDE PoW та PoS (Testnet)", "Запустити", "Безпечна Зупинка", "Перезапустити",
        "Налаштування Потужності та Ресурсів", "Профіль", "ЦП %", "Ядра", "ОЗП (МБ)", "Застосувати",
        "Підключення Гаманця (QR · Вручну · wallet.txt)", "Підключити Вручну", "Створити QR", "Завантажити wallet.txt",
        "Телеметрія та Нагороди AG6 Наживо", "Тема", "Мова",
        "Орієнтовний дохід без гарантій · Майнінг-пул не потрібен · MAINNET=BLOCKED",
    ),
    "ar": (
        "مدير CIDE PoW و PoS (شبكة الاختبار)", "بدء", "إيقاف آمن", "إعادة تشغيل",
        "إعدادات الطاقة والموارد", "الملف", "المعالج %", "الأنوية", "الذاكرة (MB)", "تطبيق",
        "ربط المحفظة (QR · يدوي · wallet.txt)", "ربط يدوي", "إنشاء QR", "تحميل wallet.txt",
        "القياس المباشر ومكافآت AG6", "المظهر", "اللغة",
        "أرباح تقديرية غير مضمونة · لا يلزم مجمع تعدين · MAINNET=BLOCKED",
    ),
    "fa": (
        "مدیر CIDE PoW و PoS (شبکه آزمایشی)", "شروع", "توقف ایمن", "راه‌اندازی مجدد",
        "تنظیمات توان و منابع", "پروفایل", "پردازنده %", "هسته‌ها", "رم (MB)", "اعمال",
        "اتصال کیف پول (QR · دستی · wallet.txt)", "اتصال دستی", "تولید QR", "بارگذاری wallet.txt",
        "تله‌متری زنده و پاداش AG6", "پوسته", "زبان",
        "درآمد تخمینی بدون تضمین · نیازی به استخر استخراج نیست · MAINNET=BLOCKED",
    ),
    "he": (
        "מנהל CIDE PoW ו-PoS (רשת בדיקות)", "התחל", "עצירה בטוחה", "הפעל מחדש",
        "הגדרות עוצמה ומשאבים", "פרופיל", "מעבד %", "ליבות", "זיכרון (MB)", "החל",
        "חיבור ארנק (QR · ידני · wallet.txt)", "חיבור ידני", "צור QR", "טען wallet.txt",
        "טלמטריה חיה ותגמולי AG6", "ערכת נושא", "שפה",
        "הכנסה משוערת בלבד ללא התחייבות · אין צורך בבריכת כרייה · MAINNET=BLOCKED",
    ),
    "hi": (
        "CIDE PoW और PoS प्रबंधक (टेस्टनेट)", "प्रारंभ करें", "सुरक्षित रोकें", "पुनः प्रारंभ",
        "शक्ति और संसाधन नियंत्रण", "प्रोफ़ाइल", "CPU %", "कोर", "RAM (MB)", "लागू करें",
        "वॉलेट कनेक्शन (QR · मैनुअल · wallet.txt)", "मैनुअल जोड़ें", "QR बनाएं", "wallet.txt लोड करें",
        "लाइव उत्पादन और AG6 पुरस्कार टेलीमेट्री", "थीम", "भाषा",
        "केवल अनुमानित आय, गारंटी नहीं · माइनिंग पूल आवश्यक नहीं · MAINNET=BLOCKED",
    ),
    "bn": (
        "CIDE PoW এবং PoS ম্যানেজার (টেস্টনেট)", "শুরু করুন", "নিরাপদ বন্ধ", "পুনরায় শুরু",
        "শক্তি ও রিসোর্স নিয়ন্ত্রণ", "প্রোফাইল", "CPU %", "কোর", "RAM (MB)", "প্রয়োগ করুন",
        "ওয়ালেট সংযোগ (QR · ম্যানুয়াল · wallet.txt)", "ম্যানুয়াল সংযোগ", "QR তৈরি করুন", "wallet.txt লোড করুন",
        "লাইভ প্রোডাকশন ও AG6 রিওয়ার্ড টেলিমেট্রি", "থিম", "ভাষা",
        "আনুমানিক আয়, নিশ্চিত নয় · মাইনিং পুল আবশ্যক নয় · MAINNET=BLOCKED",
    ),
    "ur": (
        "CIDE PoW اور PoS مینیجر (ٹیسٹ نیٹ)", "شروع کریں", "محفوظ بند کریں", "دوبارہ شروع کریں",
        "پاور اور وسائل کی ترتیبات", "پروفائل", "CPU %", "کورز", "RAM (MB)", "لاگو کریں",
        "والیٹ کنکشن (QR · دستی · wallet.txt)", "دستی جوڑیں", "QR بنائیں", "wallet.txt لوڈ کریں",
        "لائیو پروڈکشن اور AG6 انعام ٹیلی میٹری", "تھیم", "زبان",
        "تخمینی آمدنی، ضمانت نہیں · مائننگ پول لازمی نہیں · MAINNET=BLOCKED",
    ),
    "id": (
        "Manajer CIDE PoW & PoS (Testnet)", "Mulai", "Hentikan Aman", "Mulai Ulang",
        "Kontrol Daya & Sumber Daya", "Profil", "CPU %", "Inti", "RAM (MB)", "Terapkan",
        "Koneksi Dompet (QR · Manual · wallet.txt)", "Hubungkan Manual", "Buat QR", "Muat wallet.txt",
        "Telemetri Produksi & Hadiah AG6 Langsung", "Tema", "Bahasa",
        "Perkiraan penghasilan, tidak dijamin · Tanpa pool mining wajib · MAINNET=BLOCKED",
    ),
    "ms": (
        "Pengurus CIDE PoW & PoS (Testnet)", "Mula", "Henti Selamat", "Mula Semula",
        "Kawalan Kuasa & Sumber", "Profil", "CPU %", "Teras", "RAM (MB)", "Guna",
        "Sambungan Dompet (QR · Manual · wallet.txt)", "Sambung Manual", "Jana QR", "Muat wallet.txt",
        "Telemetri Pengeluaran & Ganjaran AG6 Langsung", "Tema", "Bahasa",
        "Anggaran pendapatan sahaja, tidak dijamin · Tiada kolam perlombongan wajib · MAINNET=BLOCKED",
    ),
    "vi": (
        "Trình Quản Lý CIDE PoW & PoS (Testnet)", "Bắt Đầu", "Dừng An Toàn", "Khởi Động Lại",
        "Điều Khiển Công Suất & Tài Nguyên", "Cấu Hình", "CPU %", "Nhân", "RAM (MB)", "Áp Dụng",
        "Kết Nối Ví (QR · Thủ Công · wallet.txt)", "Kết Nối Thủ Công", "Tạo Mã QR", "Tải wallet.txt",
        "Đo Lường Trực Tiếp & Phần Thưởng AG6", "Giao Diện", "Ngôn Ngữ",
        "Thu nhập ước tính, không đảm bảo · Không bắt buộc mining pool · MAINNET=BLOCKED",
    ),
    "th": (
        "ตัวจัดการ CIDE PoW และ PoS (Testnet)", "เริ่มต้น", "หยุดอย่างปลอดภัย", "เริ่มใหม่",
        "การควบคุมพลังงานและทรัพยากร", "โปรไฟล์", "CPU %", "คอร์", "RAM (MB)", "นำไปใช้",
        "การเชื่อมต่อกระเป๋า (QR · กรอกเอง · wallet.txt)", "เชื่อมต่อเอง", "สร้าง QR", "โหลด wallet.txt",
        "ข้อมูลสดและรางวัล AG6", "ธีม", "ภาษา",
        "รายได้โดยประมาณ ไม่รับประกัน · ไม่ต้องใช้พูลขุด · MAINNET=BLOCKED",
    ),
    "zh": (
        "CIDE PoW 与 PoS 管理器 (测试网)", "启动", "安全停止", "安全重启",
        "功耗与资源控制", "配置档", "CPU %", "核心数", "内存 (MB)", "应用",
        "钱包连接 (二维码 · 手动地址 · wallet.txt)", "手动连接", "生成二维码", "加载 wallet.txt",
        "实时产出与 AG6 奖励遥测", "主题", "语言",
        "仅为预估收益，不作保证 · 无需矿池 · MAINNET=BLOCKED",
    ),
    "zh-TW": (
        "CIDE PoW 與 PoS 管理器 (測試網)", "啟動", "安全停止", "安全重啟",
        "功耗與資源控制", "設定檔", "CPU %", "核心數", "記憶體 (MB)", "套用",
        "錢包連線 (QR 碼 · 手動地址 · wallet.txt)", "手動連線", "產生 QR 碼", "載入 wallet.txt",
        "即時產出與 AG6 獎勵遙測", "主題", "語言",
        "僅為預估收益，不作保證 · 無需礦池 · MAINNET=BLOCKED",
    ),
    "ja": (
        "CIDE PoW・PoS マネージャー (テストネット)", "開始", "安全停止", "安全再起動",
        "電力・リソース制御", "プロファイル", "CPU %", "コア数", "RAM (MB)", "適用",
        "ウォレット接続 (QR・手動・wallet.txt)", "手動接続", "QR生成", "wallet.txt読込",
        "リアルタイム稼働・AG6報酬テレメトリ", "テーマ", "言語",
        "推定収益であり保証ではありません · マイニングプール不要 · MAINNET=BLOCKED",
    ),
    "ko": (
        "CIDE PoW & PoS 관리자 (테스트넷)", "시작", "안전 중지", "안전 재시작",
        "전력 및 리소스 제어", "프로필", "CPU %", "코어", "RAM (MB)", "적용",
        "지갑 연결 (QR · 수동 주소 · wallet.txt)", "수동 연결", "QR 생성", "wallet.txt 불러오기",
        "실시간 생산 및 AG6 보상 텔레메트리", "테마", "언어",
        "예상 수익이며 보장되지 않음 · 마이닝 풀 불필요 · MAINNET=BLOCKED",
    ),
    "sv": (
        "CIDE PoW & PoS Hanterare (Testnet)", "Starta", "Säkert Stopp", "Starta Om",
        "Effekt- och Resurskontroll", "Profil", "CPU %", "Kärnor", "RAM (MB)", "Verkställ",
        "Plånboksanslutning (QR · Manuell · wallet.txt)", "Anslut Manuellt", "Skapa QR", "Läs in wallet.txt",
        "Live-telemetri och AG6-belöningar", "Tema", "Språk",
        "Uppskattad intjäning utan garanti · Ingen mining-pool krävs · MAINNET=BLOCKED",
    ),
    "no": (
        "CIDE PoW & PoS Behandler (Testnet)", "Start", "Sikker Stopp", "Start På Nytt",
        "Effekt- og Ressurskontroll", "Profil", "CPU %", "Kjerner", "RAM (MB)", "Bruk",
        "Lommeboktilkobling (QR · Manuell · wallet.txt)", "Koble Manuelt", "Lag QR", "Last wallet.txt",
        "Sanntids telemetri og AG6-belønninger", "Tema", "Språk",
        "Estimert inntjening uten garanti · Ingen mining-pool påkrevd · MAINNET=BLOCKED",
    ),
    "da": (
        "CIDE PoW & PoS Styrer (Testnet)", "Start", "Sikkert Stop", "Genstart",
        "Strøm- og Ressourcestyring", "Profil", "CPU %", "Kerner", "RAM (MB)", "Anvend",
        "Wallet-forbindelse (QR · Manuel · wallet.txt)", "Forbind Manuelt", "Opret QR", "Indlæs wallet.txt",
        "Live-telemetri og AG6-belønninger", "Tema", "Sprog",
        "Anslået indtjening uden garanti · Ingen mining-pool påkrævet · MAINNET=BLOCKED",
    ),
    "fi": (
        "CIDE PoW & PoS Hallinta (Testnet)", "Käynnistä", "Turvallinen Pysäytys", "Käynnistä Uudelleen",
        "Teho- ja Resurssiasetukset", "Profiili", "CPU %", "Ytimet", "RAM (MB)", "Ota Käyttöön",
        "Lompakkoyhteys (QR · Manuaalinen · wallet.txt)", "Yhdistä Manuaalisesti", "Luo QR", "Lataa wallet.txt",
        "Reaaliaikainen Telemetria ja AG6-palkkiot", "Teema", "Kieli",
        "Arvioitu tuotto, ei takuuta · Louhintapoolia ei vaadita · MAINNET=BLOCKED",
    ),
    "cs": (
        "Správce CIDE PoW a PoS (Testnet)", "Spustit", "Bezpečně Zastavit", "Restartovat",
        "Ovládání Výkonu a Zdrojů", "Profil", "CPU %", "Jádra", "RAM (MB)", "Použít",
        "Připojení Peněženky (QR · Ručně · wallet.txt)", "Připojit Ručně", "Vytvořit QR", "Načíst wallet.txt",
        "Živá Telemetrie a Odměny AG6", "Motiv", "Jazyk",
        "Odhadované výnosy bez záruky · Těžební pool není vyžadován · MAINNET=BLOCKED",
    ),
    "sk": (
        "Správca CIDE PoW a PoS (Testnet)", "Spustiť", "Bezpečne Zastaviť", "Reštartovať",
        "Ovládanie Výkonu a Zdrojov", "Profil", "CPU %", "Jadrá", "RAM (MB)", "Použiť",
        "Pripojenie Peňaženky (QR · Ručne · wallet.txt)", "Pripojiť Ručne", "Vytvoriť QR", "Načítať wallet.txt",
        "Živá Telemetria a Odmeny AG6", "Motív", "Jazyk",
        "Odhadované výnosy bez záruky · Ťažobný pool nie je potrebný · MAINNET=BLOCKED",
    ),
    "hu": (
        "CIDE PoW és PoS Kezelő (Testnet)", "Indítás", "Biztonságos Leállítás", "Újraindítás",
        "Teljesítmény- és Erőforrás-vezérlés", "Profil", "CPU %", "Magok", "RAM (MB)", "Alkalmaz",
        "Tárca Csatlakozás (QR · Kézi · wallet.txt)", "Kézi Csatlakozás", "QR Létrehozása", "wallet.txt Betöltése",
        "Élő Telemetria és AG6 Jutalmak", "Téma", "Nyelv",
        "Becsült hozam, garancia nélkül · Bányászpool nem szükséges · MAINNET=BLOCKED",
    ),
    "ro": (
        "Manager CIDE PoW și PoS (Testnet)", "Pornește", "Oprire Sigură", "Repornește",
        "Control Putere și Resurse", "Profil", "CPU %", "Nuclee", "RAM (MB)", "Aplică",
        "Conectare Portofel (QR · Manual · wallet.txt)", "Conectare Manuală", "Generează QR", "Încarcă wallet.txt",
        "Telemetrie Live și Recompense AG6", "Temă", "Limbă",
        "Câștiguri estimate fără garanție · Fără pool de minare obligatoriu · MAINNET=BLOCKED",
    ),
    "bg": (
        "Мениджър CIDE PoW и PoS (Testnet)", "Старт", "Безопасно Спиране", "Рестарт",
        "Управление на Мощност и Ресурси", "Профил", "CPU %", "Ядра", "RAM (MB)", "Приложи",
        "Връзка с Портфейл (QR · Ръчно · wallet.txt)", "Ръчна Връзка", "Генерирай QR", "Зареди wallet.txt",
        "Телеметрия на Живо и Награди AG6", "Тема", "Език",
        "Приблизителна доходност без гаранция · Не е нужен пул · MAINNET=BLOCKED",
    ),
    "el": (
        "Διαχειριστής CIDE PoW & PoS (Testnet)", "Έναρξη", "Ασφαλής Διακοπή", "Επανεκκίνηση",
        "Έλεγχος Ισχύος και Πόρων", "Προφίλ", "CPU %", "Πυρήνες", "RAM (MB)", "Εφαρμογή",
        "Σύνδεση Πορτοφολιού (QR · Χειροκίνητα · wallet.txt)", "Χειροκίνητη Σύνδεση", "Δημιουργία QR", "Φόρτωση wallet.txt",
        "Ζωντανή Τηλεμετρία και Ανταμοιβές AG6", "Θέμα", "Γλώσσα",
        "Εκτιμώμενα κέρδη χωρίς εγγύηση · Δεν απαιτείται mining pool · MAINNET=BLOCKED",
    ),
    "hr": (
        "Upravitelj CIDE PoW i PoS (Testnet)", "Pokreni", "Sigurno Zaustavi", "Ponovno Pokreni",
        "Kontrola Snage i Resursa", "Profil", "CPU %", "Jezgre", "RAM (MB)", "Primijeni",
        "Povezivanje Novčanika (QR · Ručno · wallet.txt)", "Ručno Poveži", "Generiraj QR", "Učitaj wallet.txt",
        "Telemetrija Uživo i AG6 Nagrade", "Tema", "Jezik",
        "Procijenjena zarada bez jamstva · Rudarski pool nije potreban · MAINNET=BLOCKED",
    ),
    "sr": (
        "Менаџер CIDE PoW и PoS (Testnet)", "Покрени", "Безбедно Заустави", "Поново Покрени",
        "Контрола Снаге и Ресурса", "Профил", "CPU %", "Језгра", "RAM (MB)", "Примени",
        "Повезивање Новчаника (QR · Ручно · wallet.txt)", "Ручно Повежи", "Генериши QR", "Учитај wallet.txt",
        "Телеметрија Уживо и AG6 Награде", "Тема", "Језик",
        "Процењена зарада без гаранције · Рударски пул није потребан · MAINNET=BLOCKED",
    ),
    "sl": (
        "Upravljalnik CIDE PoW in PoS (Testnet)", "Zaženi", "Varna Zaustavitev", "Ponovni Zagon",
        "Nadzor Moči in Virov", "Profil", "CPU %", "Jedra", "RAM (MB)", "Uporabi",
        "Povezava Denarnice (QR · Ročno · wallet.txt)", "Ročna Povezava", "Ustvari QR", "Naloži wallet.txt",
        "Telemetrija v Živo in Nagrade AG6", "Tema", "Jezik",
        "Ocenjen zaslužek brez jamstva · Rudarski bazen ni potreben · MAINNET=BLOCKED",
    ),
    "et": (
        "CIDE PoW ja PoS Haldur (Testnet)", "Käivita", "Turvaline Peatus", "Taaskäivita",
        "Võimsuse ja Ressursside Juhtimine", "Profiil", "CPU %", "Tuumad", "RAM (MB)", "Rakenda",
        "Rahakoti Ühendus (QR · Käsitsi · wallet.txt)", "Ühenda Käsitsi", "Loo QR", "Laadi wallet.txt",
        "Reaalajas Telemeetria ja AG6 Preemiad", "Teema", "Keel",
        "Hinnanguline tulu ilma garantiita · Kaevandusbasseini pole vaja · MAINNET=BLOCKED",
    ),
    "lv": (
        "CIDE PoW un PoS Pārvaldnieks (Testnet)", "Sākt", "Droša Apturēšana", "Restartēt",
        "Jaudas un Resursu Vadība", "Profils", "CPU %", "Kodoli", "RAM (MB)", "Lietot",
        "Maka Savienojums (QR · Manuāli · wallet.txt)", "Savienot Manuāli", "Ģenerēt QR", "Ielādēt wallet.txt",
        "Tiešsaistes Telemetrija un AG6 Atlīdzības", "Tēma", "Valoda",
        "Aptuveni ienākumi bez garantijas · Nav nepieciešams mining pool · MAINNET=BLOCKED",
    ),
    "lt": (
        "CIDE PoW ir PoS Tvarkyklė (Testnet)", "Pradėti", "Saugus Stabdymas", "Paleisti Iš Naujo",
        "Galios ir Išteklių Valdymas", "Profilis", "CPU %", "Branduoliai", "RAM (MB)", "Taikyti",
        "Piniginės Ryšys (QR · Rankinis · wallet.txt)", "Prijungti Rankiniu", "Kurti QR", "Įkelti wallet.txt",
        "Tiesioginė Telemetrija ir AG6 Atlygiai", "Tema", "Kalba",
        "Numatomas uždarbis be garantijos · Kasimo baseinas nebūtinas · MAINNET=BLOCKED",
    ),
    "az": (
        "CIDE PoW və PoS İdarəedicisi (Testnet)", "Başlat", "Təhlükəsiz Dayandır", "Yenidən Başlat",
        "Güc və Resurs Ayarları", "Profil", "CPU %", "Nüvə", "RAM (MB)", "Tətbiq Et",
        "Cüzdan Bağlantısı (QR · Əl ilə · wallet.txt)", "Əl ilə Qoş", "QR Yarat", "wallet.txt Yüklə",
        "Canlı İstehsal və AG6 Mükafat Telemetriyası", "Tema", "Dil",
        "Təxmini gəlirdir, zəmanət yoxdur · Hovuz tələbi yoxdur · MAINNET=BLOCKED",
    ),
    "kk": (
        "CIDE PoW және PoS Басқарушысы (Testnet)", "Іске Қосу", "Қауіпсіз Тоқтату", "Қайта Қосу",
        "Қуат және Ресурстарды Басқару", "Профиль", "CPU %", "Ядролар", "ЖЖҚ (MB)", "Қолдану",
        "Әмиян Қосылымы (QR · Қолмен · wallet.txt)", "Қолмен Қосу", "QR Жасау", "wallet.txt Жүктеу",
        "Тікелей Телеметрия және AG6 Сыйақылары", "Тақырып", "Тіл",
        "Болжамды табыс, кепілдік жоқ · Майнинг пулы қажет емес · MAINNET=BLOCKED",
    ),
    "uz": (
        "CIDE PoW va PoS Boshqaruvchisi (Testnet)", "Boshlash", "Xavfsiz Toʻxtatish", "Qayta Boshlash",
        "Quvvat va Resurs Sozlamalari", "Profil", "CPU %", "Yadrolar", "RAM (MB)", "Qoʻllash",
        "Hamyon Ulash (QR · Qoʻlda · wallet.txt)", "Qoʻlda Ulash", "QR Yaratish", "wallet.txt Yuklash",
        "Jonli Telemetriya va AG6 Mukofotlari", "Mavzu", "Til",
        "Taxminiy daromad, kafolatlanmagan · Mayning puli shart emas · MAINNET=BLOCKED",
    ),
    "ky": (
        "CIDE PoW жана PoS Башкаргычы (Testnet)", "Баштоо", "Коопсуз Токтотуу", "Кайра Баштоо",
        "Кубат жана Ресурс Башкаруу", "Профиль", "CPU %", "Ядролор", "RAM (MB)", "Колдонуу",
        "Капчык Туташтыруу (QR · Кол менен · wallet.txt)", "Кол менен Туташтыруу", "QR Түзүү", "wallet.txt Жүктөө",
        "Түз Телеметрия жана AG6 Сыйлыктары", "Тема", "Тил",
        "Болжолдуу киреше, кепилдик жок · Майнинг пулу талап кылынбайт · MAINNET=BLOCKED",
    ),
    "tk": (
        "CIDE PoW we PoS Dolandyryjysy (Testnet)", "Başlat", "Howpsuz Duruz", "Täzeden Başlat",
        "Güýç we Çeşme Sazlamalary", "Profil", "CPU %", "Ýadrolar", "RAM (MB)", "Ulan",
        "Gapjyk Baglanyşygy (QR · El bilen · wallet.txt)", "El bilen Bagla", "QR Döret", "wallet.txt Ýükle",
        "Göni Telemetriýa we AG6 Baýraklary", "Tema", "Dil",
        "Çak edilýän girdeji, kepillik ýok · Maýning pulu gerek däl · MAINNET=BLOCKED",
    ),
    "ka": (
        "CIDE PoW და PoS მენეჯერი (Testnet)", "დაწყება", "უსაფრთხო გაჩერება", "გადატვირთვა",
        "სიმძლავრისა და რესურსების მართვა", "პროფილი", "CPU %", "ბირთვები", "RAM (MB)", "გამოყენება",
        "საფულის კავშირი (QR · ხელით · wallet.txt)", "ხელით დაკავშირება", "QR შექმნა", "wallet.txt ჩატვირთვა",
        "პირდაპირი ტელემეტრია და AG6 ჯილდოები", "თემა", "ენა",
        "სავარაუდო შემოსავალი, გარანტიის გარეშე · მაინინგ პული არ არის საჭირო · MAINNET=BLOCKED",
    ),
    "hy": (
        "CIDE PoW և PoS Կառավարիչ (Testnet)", "Սկսել", "Անվտանգ Կանգառ", "Վերագործարկել",
        "Հզորության և Ռեսուրսների Կառավարում", "Պրոֆիլ", "CPU %", "Միջուկներ", "RAM (MB)", "Կիրառել",
        "Դրամապանակի Կապ (QR · Ձեռքով · wallet.txt)", "Միացնել Ձեռքով", "Ստեղծել QR", "Բեռնել wallet.txt",
        "Ուղիղ Հեռաչափություն և AG6 Պարգևներ", "Թեմա", "Լեզու",
        "Մոտավոր եկամուտ, առանց երաշխիքի · Մայնինգ փուլ պարտադիր չէ · MAINNET=BLOCKED",
    ),
    "sw": (
        "Meneja wa CIDE PoW na PoS (Testnet)", "Anza", "Simamisha Salama", "Anza Upya",
        "Udhibiti wa Nguvu na Rasilimali", "Wasifu", "CPU %", "Viini", "RAM (MB)", "Tekeleza",
        "Muunganisho wa Pochi (QR · Mwongozo · wallet.txt)", "Unganisha Mwongozo", "Tengeneza QR", "Pakia wallet.txt",
        "Telemetri ya Moja kwa Moja na Zawadi za AG6", "Mandhari", "Lugha",
        "Mapato ya makadirio tu, hakuna dhamana · Hakuna bwawa la uchimbaji linalohitajika · MAINNET=BLOCKED",
    ),
    "af": (
        "CIDE PoW & PoS Bestuurder (Testnet)", "Begin", "Veilige Stop", "Herbegin",
        "Krag- en Hulpbronbeheer", "Profiel", "SVE %", "Kerne", "RAM (MB)", "Pas Toe",
        "Beursieverbinding (QR · Handmatig · wallet.txt)", "Koppel Handmatig", "Skep QR", "Laai wallet.txt",
        "Regstreekse Telemetrie en AG6-belonings", "Tema", "Taal",
        "Beraamde verdienste sonder waarborg · Geen mynpoel vereis nie · MAINNET=BLOCKED",
    ),
    "ca": (
        "Gestor CIDE PoW i PoS (Testnet)", "Inicia", "Aturada Segura", "Reinicia",
        "Control de Potència i Recursos", "Perfil", "CPU %", "Nuclis", "RAM (MB)", "Aplica",
        "Connexió de Cartera (QR · Manual · wallet.txt)", "Connecta Manualment", "Genera QR", "Carrega wallet.txt",
        "Telemetria en Directe i Recompenses AG6", "Tema", "Idioma",
        "Guanys estimats sense garantia · No cal pool de mineria · MAINNET=BLOCKED",
    ),
    "eu": (
        "CIDE PoW eta PoS Kudeatzailea (Testnet)", "Hasi", "Gelditze Segurua", "Berrabiarazi",
        "Potentzia eta Baliabideen Kontrola", "Profila", "CPU %", "Nukleoak", "RAM (MB)", "Aplikatu",
        "Diru-zorro Konexioa (QR · Eskuz · wallet.txt)", "Konektatu Eskuz", "Sortu QR", "Kargatu wallet.txt",
        "Zuzeneko Telemetria eta AG6 Sariak", "Gaia", "Hizkuntza",
        "Gutxi gorabeherako irabaziak, bermerik gabe · Ez da meatze-poolik behar · MAINNET=BLOCKED",
    ),
    "gl": (
        "Xestor CIDE PoW e PoS (Testnet)", "Iniciar", "Parada Segura", "Reiniciar",
        "Control de Potencia e Recursos", "Perfil", "CPU %", "Núcleos", "RAM (MB)", "Aplicar",
        "Conexión de Carteira (QR · Manual · wallet.txt)", "Conectar Manual", "Xerar QR", "Cargar wallet.txt",
        "Telemetría en Vivo e Recompensas AG6", "Tema", "Idioma",
        "Ganancias estimadas sen garantía · Non require pool de minaría · MAINNET=BLOCKED",
    ),
    "is": (
        "CIDE PoW og PoS Stjórnandi (Testnet)", "Byrja", "Örugg Stöðvun", "Endurræsa",
        "Orku- og Auðlindastýring", "Snið", "CPU %", "Kjarnar", "RAM (MB)", "Virkja",
        "Veskitenging (QR · Handvirk · wallet.txt)", "Tengja Handvirkt", "Búa til QR", "Hlaða wallet.txt",
        "Rauntíma Mælingar og AG6 Verðlaun", "Þema", "Tungumál",
        "Áætlaðar tekjur án ábyrgðar · Engin námulaug nauðsynleg · MAINNET=BLOCKED",
    ),
    "ga": (
        "Bainisteoir CIDE PoW & PoS (Testnet)", "Tosaigh", "Stad Sábháilte", "Atosaigh",
        "Rialú Cumhachta agus Acmhainní", "Próifíl", "CPU %", "Croíleacáin", "RAM (MB)", "Cuir i bhFeidhm",
        "Ceangal Sparáin (QR · Lámhleabhar · wallet.txt)", "Ceangail de Láimh", "Gin QR", "Lódáil wallet.txt",
        "Teiliméadracht Bheo agus Duaiseanna AG6", "Téama", "Teanga",
        "Tuilleamh measta gan ráthaíocht · Níl linn mhianadóireachta ag teastáil · MAINNET=BLOCKED",
    ),
    "mt": (
        "Maniġer CIDE PoW u PoS (Testnet)", "Ibda", "Waqqaf Sikur", "Ibda Mill-Ġdid",
        "Kontroll tal-Qawwa u r-Riżorsi", "Profil", "CPU %", "Qlugħ", "RAM (MB)", "Applika",
        "Konnessjoni tal-Kartiera (QR · Manwali · wallet.txt)", "Qabbad Manwalment", "Oħloq QR", "Tella wallet.txt",
        "Telemetrija Diretta u Premjijiet AG6", "Tema", "Lingwa",
        "Qligħ stmat mingħajr garanzija · L-ebda pool meħtieġ · MAINNET=BLOCKED",
    ),
    "sq": (
        "Menaxheri CIDE PoW & PoS (Testnet)", "Fillo", "Ndalo Sigurt", "Rifillo",
        "Kontrolli i Fuqisë dhe Burimeve", "Profili", "CPU %", "Bërthama", "RAM (MB)", "Apliko",
        "Lidhja e Portofolit (QR · Manuale · wallet.txt)", "Lidhu Manualisht", "Gjenero QR", "Ngarko wallet.txt",
        "Telemetria Drejtpërdrejt dhe Shpërblimet AG6", "Tema", "Gjuha",
        "Fitime të vlerësuara pa garanci · Nuk kërkohet mining pool · MAINNET=BLOCKED",
    ),
    "mk": (
        "Менаџер CIDE PoW и PoS (Testnet)", "Започни", "Безбедно Сопирање", "Рестартирај",
        "Контрола на Моќност и Ресурси", "Профил", "CPU %", "Јадра", "RAM (MB)", "Примени",
        "Поврзување Паричник (QR · Рачно · wallet.txt)", "Поврзи Рачно", "Генерирај QR", "Вчитај wallet.txt",
        "Телеметрија во Живо и AG6 Награди", "Тема", "Јазик",
        "Проценета заработка без гаранција · Не е потребен пул · MAINNET=BLOCKED",
    ),
    "bs": (
        "Upravitelj CIDE PoW i PoS (Testnet)", "Pokreni", "Sigurno Zaustavi", "Ponovo Pokreni",
        "Kontrola Snage i Resursa", "Profil", "CPU %", "Jezgre", "RAM (MB)", "Primijeni",
        "Povezivanje Novčanika (QR · Ručno · wallet.txt)", "Ručno Poveži", "Generiši QR", "Učitaj wallet.txt",
        "Telemetrija Uživo i AG6 Nagrade", "Tema", "Jezik",
        "Procijenjena zarada bez garancije · Rudarski pool nije potreban · MAINNET=BLOCKED",
    ),
    "tl": (
        "Tagapamahala ng CIDE PoW at PoS (Testnet)", "Simulan", "Ligtas na Ihinto", "I-restart",
        "Kontrol ng Lakas at Yaman", "Profile", "CPU %", "Mga Core", "RAM (MB)", "Ilapat",
        "Koneksyon ng Wallet (QR · Manwal · wallet.txt)", "Ikonekta nang Manwal", "Gumawa ng QR", "I-load ang wallet.txt",
        "Live na Telemetriya at Gantimpala ng AG6", "Tema", "Wika",
        "Tantyang kita lamang, walang garantiya · Hindi kailangan ng mining pool · MAINNET=BLOCKED",
    ),
}

UI_STRINGS_60: dict[str, dict[str, str]] = {
    loc: dict(zip(REQUIRED_UI_KEYS, vals, strict=True))
    for loc, vals in _RAW_60.items()
}


def audit_60_language_translation_coverage() -> dict[str, Any]:
    """Strict audit verifying all 60 locales have genuine native translations for every required UI key."""
    en_ref = UI_STRINGS_60["en"]
    fully_translated: list[str] = []
    incomplete_or_fallback: list[str] = []
    for loc in SUPPORTED_60_LOCALES:
        entry = UI_STRINGS_60.get(loc)
        if not entry:
            incomplete_or_fallback.append(loc)
            continue
        has_all = all(bool(entry.get(k, "").strip()) for k in REQUIRED_UI_KEYS)
        if not has_all:
            incomplete_or_fallback.append(loc)
            continue
        if loc != "en" and entry["start"] == en_ref["start"] and entry["stop"] == en_ref["stop"] and entry["disclaimer"] == en_ref["disclaimer"]:
            incomplete_or_fallback.append(loc)
            continue
        fully_translated.append(loc)

    return {
        "total_supported_iso_locales": len(SUPPORTED_60_LOCALES),
        "required_keys_per_locale": len(REQUIRED_UI_KEYS),
        "fully_translated_count": len(fully_translated),
        "fully_translated_locales": fully_translated,
        "fallback_en_pending_native_translation_count": len(incomplete_or_fallback),
        "incomplete_locales": incomplete_or_fallback,
        "locale_list_counted_as_complete_translation": False,
        "all_60_verified_native": len(fully_translated) == 60 and len(incomplete_or_fallback) == 0,
    }

