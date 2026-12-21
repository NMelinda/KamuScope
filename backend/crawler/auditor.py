from bs4 import BeautifulSoup
import subprocess
import json
import ssl
import socket
from urllib.parse import urlparse
import httpx

from crawler.url_guard import safe_client
# ─── Lighthouse denetim başlığı + açıklama çevirileri ────────────────
AUDIT_TRANSLATIONS = {
    # ── Performans metrikleri ──
    "first-contentful-paint": {
        "title": "İlk İçerik Boyama (FCP)",
        "description": "Sayfanın ekranda ilk görsel içeriği (metin veya görsel) ne kadar hızlı gösterdiğini ölçer. Düşük FCP kullanıcı deneyimini olumsuz etkiler.",
    },
    "largest-contentful-paint": {
        "title": "En Büyük İçerik Boyama (LCP)",
        "description": "Sayfanın en büyük görsel öğesinin ekranda görünme süresini ölçer. İyi bir LCP için hedef 2.5 saniyenin altı olmalıdır.",
    },
    "total-blocking-time": {
        "title": "Toplam Engelleme Süresi (TBT)",
        "description": "Sayfanın kullanıcı etkileşimlerine yanıt vermesini engelleyen uzun JavaScript görevlerinin toplam süresini ölçer.",
    },
    "speed-index": {
        "title": "Hız İndeksi",
        "description": "Sayfa içeriğinin görsel olarak ne kadar hızlı doldurulduğunu ölçer. Düşük değer daha iyi kullanıcı deneyimi anlamına gelir.",
    },
    "cumulative-layout-shift": {
        "title": "Kümülatif Düzen Kayması (CLS)",
        "description": "Sayfa yüklenirken öğelerin beklenmedik şekilde yer değiştirme miktarını ölçer. Yüksek CLS kullanıcının yanlış öğeye tıklamasına yol açar.",
    },
    "interactive": {
        "title": "Etkileşime Hazır Olma Süresi (TTI)",
        "description": "Sayfanın kullanıcı etkileşimlerine tam olarak yanıt verebilir hale gelme süresini ölçer.",
    },
    "time-to-first-byte": {
        "title": "İlk Bayt Süresi (TTFB)",
        "description": "Sunucunun isteğe yanıt olarak ilk baytı göndermesi için geçen süre. Yüksek TTFB genellikle sunucu tarafı sorunlarına işaret eder.",
    },
    # ── Performans fırsatları ──
    "render-blocking-resources": {
        "title": "Oluşturmayı Engelleyen Kaynaklar",
        "description": "CSS ve JavaScript dosyaları sayfanın görüntülenmesini geciktiriyor. Bu kaynaklar ertelenebilir veya satır içine alınabilir.",
    },
    "unused-css-rules": {
        "title": "Kullanılmayan CSS Kurallarını Kaldır",
        "description": "Sayfa tarafından kullanılmayan CSS kuralları ağ yükünü artırıyor. Kullanılmayan stiller kaldırılmalı veya kritik olmayan CSS ertelenmelidir.",
    },
    "unused-javascript": {
        "title": "Kullanılmayan JavaScript'i Azalt",
        "description": "Sayfa tarafından kullanılmayan JavaScript kodu yükleme süresini uzatıyor. Kullanılmayan kodlar kaldırılmalı veya gerekene kadar yüklenmesi ertelenmelidir.",
    },
    "efficient-animated-content": {
        "title": "Video Animasyonlarını Verimli Kullan",
        "description": "Büyük GIF dosyaları yerine video formatları (MP4/WebM) kullanmak bant genişliğinden önemli tasarruf sağlar.",
    },
    "uses-optimized-images": {
        "title": "Görselleri Optimize Et",
        "description": "Görseller gerektiğinden büyük boyutta sunuluyor. Görsellerin boyutlandırılması ve sıkıştırılması yükleme süresini azaltır.",
    },
    "uses-webp-images": {
        "title": "Yeni Nesil Görsel Formatları Kullan",
        "description": "WebP veya AVIF gibi modern formatlar JPEG ve PNG'ye kıyasla dosya boyutunda %20–35 tasarruf sağlar.",
    },
    "uses-responsive-images": {
        "title": "Duyarlı Görseller Kullan",
        "description": "Ekran boyutuna göre uygun çözünürlükte görseller sunularak gereksiz veri aktarımı önlenebilir.",
    },
    "offscreen-images": {
        "title": "Ekran Dışı Görselleri Ertele",
        "description": "Görünür alanın dışındaki görseller kullanıcı sayfayı kaydırıncaya kadar yüklenmeyebilir (lazy loading). Bu yöntem ilk yükleme süresini önemli ölçüde azaltır.",
    },
    "uses-text-compression": {
        "title": "Metin Sıkıştırma Kullan",
        "description": "Metin tabanlı kaynaklar (HTML, CSS, JS) Gzip veya Brotli ile sıkıştırılarak ağ yükü azaltılabilir.",
    },
    "uses-long-cache-ttl": {
        "title": "Verimli Önbellek Kullan",
        "description": "Statik kaynaklar için uzun önbellek süreleri ayarlanarak tekrar ziyaretlerde sayfa daha hızlı yüklenir.",
    },
    "reduce-server-response-times": {
        "title": "Sunucu Yanıt Süresini Azalt",
        "description": "Sunucunun ilk baytı göndermesi beklenenden uzun sürüyor. Sunucu altyapısı, veritabanı sorguları veya CDN kullanımı gözden geçirilmelidir.",
    },
    "uses-rel-preconnect": {
        "title": "Kritik Bağlantıları Önceden Kur",
        "description": "Üçüncü taraf kaynaklara önceden bağlantı kurularak yükleme süresi azaltılabilir.",
    },
    "uses-rel-preload": {
        "title": "Kritik İstekleri Önceden Yükle",
        "description": "Kritik kaynaklar önceden yüklenerek sayfa render süresi iyileştirilebilir.",
    },
    "critical-request-chains": {
        "title": "Kritik İstek Zincirlerini Azalt",
        "description": "Zincirleme kritik istekler sayfa yüklenmesini geciktiriyor. İstek derinliğini ve boyutunu azaltmak performansı iyileştirir.",
    },
    "prioritize-lcp-image": {
        "title": "LCP Görselini Önceliklendir",
        "description": "En büyük içerik öğesi olan görselin yükleme önceliği artırılarak LCP süresi iyileştirilebilir.",
    },
    "lcp-lazy-loaded": {
        "title": "LCP Görseli Geç Yükleniyor",
        "description": "En büyük içerik öğesi olan görsel gecikmiş yükleme (lazy load) özelliğiyle işaretlenmiş. Bu LCP süresini olumsuz etkiler.",
    },
    "network-rtt": {
        "title": "Ağ Gidiş-Dönüş Süresi",
        "description": "Ağ gidiş-dönüş gecikme süresi. Bu değer kullanıcının bağlantı kalitesine bağlıdır.",
    },
    "network-server-latency": {
        "title": "Sunucu Gecikmesi",
        "description": "Sunucunun isteklere yanıt verme gecikmesi. Yüksek sunucu gecikmesi tüm sayfa metriklerini olumsuz etkiler.",
    },
    "main-thread-tasks": {
        "title": "Ana Süreç Görevleri",
        "description": "Ana süreçte çalışan uzun görevlerin listesi. Bu görevler kullanıcı etkileşimini engelleyebilir.",
    },
    "mainthread-work-breakdown": {
        "title": "Ana Süreç İş Dağılımı",
        "description": "Ana süreçte yapılan işlerin kategorilere göre dağılımı. Gereksiz JavaScript işleme, stil hesaplama vb. optimize edilebilir.",
    },
    "bootup-time": {
        "title": "JavaScript Başlatma Süresi",
        "description": "JavaScript dosyalarının ayrıştırılma, derleme ve çalıştırılma süreleri. Büyük JS paketleri sayfa başlatma süresini uzatır.",
    },
    "uses-passive-event-listeners": {
        "title": "Pasif Olay Dinleyicileri Kullan",
        "description": "Kaydırma performansını artırmak için dokunma ve tekerlek olay dinleyicileri pasif olarak işaretlenmelidir.",
    },
    "no-document-write": {
        "title": "document.write() Kullanma",
        "description": "document.write() çağrıları sayfa yüklenmesini önemli ölçüde geciktirebilir. Modern DOM yöntemleriyle değiştirilmelidir.",
    },
    "dom-size": {
        "title": "Aşırı DOM Boyutu",
        "description": "Sayfa çok fazla DOM öğesi içeriyor. Büyük DOM ağaçları bellek kullanımını artırır ve stil hesaplamalarını yavaşlatır.",
    },
    "avoid-enormous-network-payloads": {
        "title": "Büyük Ağ Yüklerinden Kaçın",
        "description": "Toplam sayfa boyutu çok büyük. Görseller, JavaScript ve CSS dosyaları sıkıştırılmalı ve optimize edilmelidir.",
    },
    "uses-http2": {
        "title": "HTTP/2 Kullan",
        "description": "Kaynaklar HTTP/1.1 üzerinden sunuluyor. HTTP/2 kullanmak çoklu istek performansını önemli ölçüde iyileştirir.",
    },
    "user-timings": {
        "title": "Kullanıcı Zamanlama İşaretleri",
        "description": "Sayfa, performans ölçümü için özel zamanlama işaretleri kullanıyor.",
    },
    "long-tasks": {
        "title": "Uzun Görevlerden Kaçın",
        "description": "50 ms'den uzun süren JavaScript görevleri kullanıcı etkileşimini engelliyor. Bu görevler daha küçük parçalara bölünmelidir.",
    },
    "non-composited-animations": {
        "title": "Birleştirilmemiş Animasyonlardan Kaçın",
        "description": "Animasyonlar GPU katmanına taşınmadan çalışıyor. Performanslı animasyon için transform ve opacity özellikleri kullanılmalıdır.",
    },
    "layout-shift-elements": {
        "title": "Düzen Kaymasına Neden Olan Öğeler",
        "description": "Sayfa yüklenirken yer değiştiren ve CLS skorunu düşüren öğeler tespit edildi.",
    },
    "image-aspect-ratio": {
        "title": "Görsellerin En-Boy Oranını Düzelt",
        "description": "Bazı görseller yanlış en-boy oranıyla görüntüleniyor. Bu, görsel bozulmaya ve düzen kaymasına yol açabilir.",
    },
    "image-size-responsive": {
        "title": "Görseller Duyarlı Boyutlandırma Kullanmıyor",
        "description": "Görseller, ekran boyutuna göre farklı çözünürlük sürümleri sunmak için srcset veya sizes özelliği kullanmıyor.",
    },
    "lcp-breakdown": {
        "title": "LCP Bileşen Analizi",
        "description": "En Büyük İçerik Boyama süresinin alt bileşenlere göre dağılımı. Her alt süreç için özel iyileştirme stratejileri uygulanabilir.",
    },
    "font-display": {
        "title": "Yazı Tipi Görüntüleme Stratejisi",
        "description": "Web yazı tipleri yüklenirken metin görünmüyor olabilir. font-display: swap veya optional değerleri kullanılarak metin her zaman görünür hale getirilebilir.",
    },
    "legacy-javascript": {
        "title": "Eski Tarayıcılar için Gereksiz JavaScript",
        "description": "Polyfill'ler ve dönüşümler modern tarayıcılar için gereksiz kod yükü oluşturuyor. Modern tarayıcıları hedef alan bir derleme yapılandırması kullanılmalıdır.",
    },
    "preload-fonts": {
        "title": "Kritik Yazı Tiplerini Önceden Yükle",
        "description": "Kritik web yazı tipleri önceden yüklenerek görünmez metin (FOIT) sorunu önlenebilir.",
    },
    "efficient-animated-content": {
        "title": "Animasyonlu İçerikleri Verimli Kullan",
        "description": "Büyük GIF dosyaları yerine video formatı kullanılarak bant genişliğinden tasarruf sağlanabilir.",
    },
    "network-dependency-tree": {
        "title": "Ağ Bağımlılık Ağacı",
        "description": "Kritik istek zincirlerini azaltarak, zincir derinliğini ve boyutunu küçülterek ya da gereksiz kaynakları erteleyerek sayfa yüklenme süresi iyileştirilebilir.",
    },
    "third-party-summary": {
        "title": "Üçüncü Taraf Kaynak Özeti",
        "description": "Üçüncü taraf kod (analitik, reklam, sosyal widget) sayfa yükleme süresini olumsuz etkiliyor. Gereksiz üçüncü taraf kaynaklar kaldırılmalıdır.",
    },
    "third-party-facades": {
        "title": "Üçüncü Taraf Kaynakları Ön Yüzle Ertele",
        "description": "YouTube, harita, sohbet widget'ları gibi üçüncü taraf kaynaklar ilk yüklemede yer tutucu görselle değiştirilerek performans iyileştirilebilir.",
    },
    "resource-summary": {
        "title": "Kaynak Türü Özeti",
        "description": "Sayfa tarafından yüklenen kaynakların tür ve boyut dağılımı.",
    },
    "script-treemap-data": {
        "title": "JavaScript Ağaç Haritası Verisi",
        "description": "JavaScript modüllerinin boyut dağılımı. Büyük modüller optimize edilmeli veya bölünmelidir.",
    },
    "duplicated-javascript": {
        "title": "Tekrarlanan JavaScript Modülleri",
        "description": "Aynı JavaScript modülleri birden fazla pakete dahil edilmiş. Bu durum gereksiz kod yükü oluşturur.",
    },
    "paste-preventing-inputs": {
        "title": "Yapıştırmayı Engelleme",
        "description": "Bazı form alanları metin yapıştırmayı engelliyor. Bu, kullanıcı deneyimini ve erişilebilirliği olumsuz etkiler.",
    },
    "bf-cache": {
        "title": "Geri/İleri Önbelleği (bfcache) Desteği",
        "description": "Sayfa geri/ileri gezinme önbelleğini desteklemiyor. Bu özellik sayesinde kullanıcılar sayfalar arasında anında geçiş yapabilir.",
    },
    # ── Erişilebilirlik ──
    "color-contrast": {
        "title": "Metin Renk Kontrastı Yetersiz",
        "description": "Arka plan ile ön plan renkleri arasındaki kontrast oranı WCAG AA standardının altında. Normal metin için minimum 4.5:1 oran gereklidir.",
    },
    "image-alt": {
        "title": "Görsellerde Alternatif Metin Eksik",
        "description": "Ekran okuyucu kullanan görme engelli kullanıcılar için görsellere açıklayıcı alt metni eklenmesi zorunludur. (WCAG 1.1.1)",
    },
    "button-name": {
        "title": "Düğmelerde Erişilebilir Ad Eksik",
        "description": "Bazı düğmelerin ekran okuyucunun okuyabileceği bir adı yok. Düğmelere metin içeriği, aria-label veya aria-labelledby eklenmelidir.",
    },
    "link-name": {
        "title": "Bağlantılarda Erişilebilir Ad Eksik",
        "description": "Bazı bağlantılar anlamlı metin içermiyor. Ekran okuyucu kullanıcıları bağlantının amacını anlayamaз.",
    },
    "input-image-alt": {
        "title": "Görsel Düğmelerde Alt Metin Eksik",
        "description": "Görsel olarak kullanılan input öğelerinde alt metni tanımlanmamış.",
    },
    "form-field-multiple-labels": {
        "title": "Form Alanlarında Birden Fazla Etiket",
        "description": "Bazı form alanlarına birden fazla etiket atanmış. Bu durum erişilebilirlik sorunlarına yol açabilir.",
    },
    "label": {
        "title": "Form Öğelerinde Etiket Eksik",
        "description": "Form öğelerine ekran okuyucunun tanımlayabileceği etiketler eklenmeli. (WCAG 1.3.1)",
    },
    "document-title": {
        "title": "Sayfa Başlığı Eksik",
        "description": "Her sayfanın konusunu ve amacını açıklayan benzersiz bir title değeri olmalıdır. (WCAG 2.4.2)",
    },
    "html-has-lang": {
        "title": "Sayfa Dil Özelliği Eksik",
        "description": "HTML etiketinde lang özelliği bulunmuyor. Ekran okuyucular hangi dilde okuma yapacağını belirleyemiyor. (WCAG 3.1.1)",
    },
    "html-lang-valid": {
        "title": "Geçersiz Dil Kodu",
        "description": "HTML lang özelliği geçerli bir BCP 47 dil etiketi içermiyor.",
    },
    "valid-lang": {
        "title": "Geçersiz Dil Etiketi",
        "description": "lang özelliğine sahip öğeler, geçerli bir BCP 47 dil etiketi içermiyor.",
    },
    "frame-title": {
        "title": "Çerçevelerde Başlık Eksik",
        "description": "iframe ve frame öğeleri için ekran okuyucunun içeriği tanımlamasını sağlayan title özelliği eklenmelidir. (WCAG 4.1.2)",
    },
    "duplicate-id-aria": {
        "title": "Tekrarlanan ARIA Kimliği",
        "description": "Aynı id değerine sahip birden fazla öğe mevcut. Bu durum ARIA referanslarının çalışmamasına yol açar.",
    },
    "duplicate-id-active": {
        "title": "Etkin Öğelerde Tekrarlanan Kimlik",
        "description": "Bağlantı veya düğme gibi etkin öğeler aynı id değerini paylaşıyor. Ekran okuyucu yanlış öğeye odaklanabilir.",
    },
    "aria-required-attr": {
        "title": "Zorunlu ARIA Özellikleri Eksik",
        "description": "Bazı ARIA rolleri için gerekli özellikler tanımlanmamış.",
    },
    "aria-valid-attr": {
        "title": "Geçersiz ARIA Özelliği",
        "description": "ARIA özellikleri geçerli değerler içermiyor.",
    },
    "aria-valid-attr-value": {
        "title": "Geçersiz ARIA Özellik Değeri",
        "description": "ARIA özellikleri geçerli değerler içermiyor.",
    },
    "aria-allowed-attr": {
        "title": "İzin Verilmeyen ARIA Özelliği",
        "description": "Bazı öğeler, rolleriyle uyumsuz ARIA özellikleri içeriyor.",
    },
    "aria-required-children": {
        "title": "Zorunlu ARIA Alt Öğesi Eksik",
        "description": "Bazı ARIA rolleri belirli alt öğelere sahip olmayı gerektirir.",
    },
    "aria-required-parent": {
        "title": "Zorunlu ARIA Üst Öğesi Eksik",
        "description": "Bazı ARIA rolleri belirli bir üst öğe bağlamında kullanılmalıdır.",
    },
    "aria-roles": {
        "title": "Geçersiz ARIA Rolü",
        "description": "Bazı öğeler tanımsız veya soyut ARIA rollerine sahip.",
    },
    "aria-prohibited-attr": {
        "title": "Yasaklı ARIA Özelliği Kullanımı",
        "description": "Bazı öğelerde bu role özel olarak yasak olan ARIA özellikleri kullanılmış.",
    },
    "scrollable-region-focusable": {
        "title": "Kaydırılabilir Bölgeler Odaklanabilir Değil",
        "description": "Kaydırılabilir içerik alanları klavye ile erişilebilir olmalıdır.",
    },
    "focus-traps": {
        "title": "Odak Tuzakları Tespit Edildi",
        "description": "Klavye odağı bazı bileşenlerde sıkışıp kalıyor. Kullanıcılar Tab tuşuyla çıkamıyor.",
    },
    "focusable-controls": {
        "title": "Etkileşimli Öğeler Odaklanabilir Olmalı",
        "description": "Bazı etkileşimli öğeler klavye ile kullanılamıyor.",
    },
    "interactive-element-affordance": {
        "title": "Etkileşimli Öğe Karşılama",
        "description": "Etkileşimli öğeler görsel olarak tıklanabilir veya kullanılabilir görünmüyor.",
    },
    "managed-focus": {
        "title": "Odak Yönetimi",
        "description": "İçerik değişimlerinde odak yönetimi yapılmıyor.",
    },
    "use-landmarks": {
        "title": "Erişilebilirlik Bölge İşaretleri Kullan",
        "description": "HTML landmark rolleri (main, nav, header, footer) veya HTML5 semantik öğeleri kullanılarak sayfa yapısı belirtilmelidir.",
    },
    "tabindex": {
        "title": "Yüksek tabindex Değerleri",
        "description": "0'dan büyük tabindex değerleri klavye gezinme sırasını bozabilir.",
    },
    "accesskeys": {
        "title": "accesskey Değerleri Benzersiz Olmalı",
        "description": "Aynı accesskey değeri birden fazla öğede kullanılmış.",
    },
    "definition-list": {
        "title": "Tanım Listesi Hatalı Yapılandırılmış",
        "description": "dl öğeleri yalnızca dt ve dd öğelerini içermeli.",
    },
    "dlitem": {
        "title": "Tanım Listesi Öğesi Yanlış Yerde",
        "description": "dt ve dd öğeleri yalnızca dl öğeleri içinde kullanılabilir.",
    },
    "list": {
        "title": "Liste Yanlış Yapılandırılmış",
        "description": "ul ve ol öğeleri yalnızca li, script veya template öğelerini içermelidir.",
    },
    "listitem": {
        "title": "Liste Öğesi Yanlış Yerde",
        "description": "li öğeleri yalnızca ul, ol veya role=list öğeleri içinde kullanılabilir.",
    },
    "td-headers-attr": {
        "title": "Tablo Başlık Referansları Hatalı",
        "description": "Tablo hücreleri geçerli başlıklara işaret etmiyor.",
    },
    "th-has-data-cells": {
        "title": "Tablo Başlığı Veri Hücresi Olmadan Kullanılmış",
        "description": "Her tablo başlığı (th) en az bir veri hücresine karşılık gelmelidir.",
    },
    "table-duplicate-name": {
        "title": "Tablo Başlığı ve Özeti Aynı",
        "description": "Tablonun caption ve summary değerleri aynı olmamalıdır.",
    },
    "table-fake-caption": {
        "title": "Sahte Tablo Başlığı",
        "description": "Veri tabloları için gerçek caption öğesi kullanılmalıdır.",
    },
    "object-alt": {
        "title": "Object Öğelerinde Alt Metin Eksik",
        "description": "object öğeleri için alternatif metin sağlanmalıdır.",
    },
    "video-caption": {
        "title": "Video Altyazısı Eksik",
        "description": "Video öğeleri için altyazı (track öğesi) eklenmelidir. (WCAG 1.2.2)",
    },
    "audio-caption": {
        "title": "Ses İçeriği için Altyazı Eksik",
        "description": "Ses içerikleri için metin alternatifi sağlanmalıdır. (WCAG 1.2.1)",
    },
    "bypass": {
        "title": "Tekrar Eden İçerikleri Atla",
        "description": "Kullanıcıların tekrar eden içerikleri (menü, başlık vb.) atlamasını sağlayan mekanizmalar eklenmemiş. (WCAG 2.4.1)",
    },
    "skip-link": {
        "title": "İçeriğe Atla Bağlantısı Eksik",
        "description": "Klavye kullanıcılarının navigasyon menüsünü atlayarak doğrudan ana içeriğe geçmesini sağlayan bağlantı eklenmelidir.",
    },
    "heading-order": {
        "title": "Başlık Hiyerarşisi Bozuk",
        "description": "Başlık öğeleri (h1-h6) mantıksal sırayla kullanılmamış. Başlık hiyerarşisi sayfa yapısını ve ekran okuyucu gezinmesini etkiler.",
    },
    "identical-links-same-purpose": {
        "title": "Aynı Metinli Bağlantılar Farklı Hedeflere İşaret Ediyor",
        "description": "Aynı metin içeriğine sahip bağlantılar farklı adreslere yönlendiriyor. Bu, ekran okuyucu kullanıcılarını yanıltabilir.",
    },
    "image-redundant-alt": {
        "title": "Alt Metin Başlık Metnini Tekrarlıyor",
        "description": "Görselin alternatif metni, yanındaki başlık veya metin içeriğini tekrarlıyor. Bu ekran okuyucu deneyimini olumsuz etkiler.",
    },
    "meta-refresh": {
        "title": "Sayfanın Otomatik Yenilenmesi",
        "description": "meta refresh kullanılarak sayfa otomatik yenileniyor. Bu kullanıcı deneyimini ve erişilebilirliği bozar.",
    },
    "meta-viewport": {
        "title": "Viewport Kullanıcı Ölçeklendirmeyi Engelliyor",
        "description": "Viewport meta etiketi kullanıcının sayfayı yakınlaştırmasını engelliyor. Bu görme güçlüğü olan kullanıcılar için erişilebilirlik sorunudur.",
    },
    # ── SEO ──
    "meta-description": {
        "title": "Meta Açıklama Eksik",
        "description": "Sayfanın meta açıklama etiketi yok. Meta açıklamalar arama motoru sonuçlarında görüntülenir ve tıklama oranını etkiler.",
    },
    "document-title": {
        "title": "Sayfa Başlığı (title) Eksik",
        "description": "Her sayfanın konusunu açıklayan benzersiz bir title etiketi olmalıdır. Başlık SEO ve erişilebilirlik için kritiktir.",
    },
    "http-status-code": {
        "title": "Başarısız HTTP Durum Kodu",
        "description": "Sayfa 2xx dışında bir HTTP durum kodu döndürüyor. Arama motorları bu sayfayı dizine eklemeyebilir.",
    },
    "link-text": {
        "title": "Bağlantılarda Açıklayıcı Metin Yok",
        "description": "'Tıklayınız', 'Buraya' gibi belirsiz bağlantı metinleri yerine bağlantının hedefini açıklayan metinler kullanılmalıdır.",
    },
    "crawlable-anchors": {
        "title": "Bağlantılar Taranabilir Değil",
        "description": "Bazı bağlantılar arama motorlarının sayfaları keşfetmesini engelliyor.",
    },
    "is-crawlable": {
        "title": "Sayfa Arama Motorlarına Kapalı",
        "description": "robots meta etiketi veya robots.txt sayfanın dizine eklenmesini engelliyor.",
    },
    "robots-txt": {
        "title": "Robots.txt Hatası",
        "description": "robots.txt dosyası geçerli değil veya erişilemiyor.",
    },
    "canonical": {
        "title": "Canonical URL Eksik veya Hatalı",
        "description": "Canonical URL etiketi eksik veya hatalı yapılandırılmış. Bu, tekrarlayan içerik sorunlarına yol açabilir.",
    },
    "hreflang": {
        "title": "Hreflang Değerleri Geçersiz",
        "description": "Çok dilli sayfalarda hreflang etiketleri doğru yapılandırılmamış.",
    },
    "font-size": {
        "title": "Yazı Tipi Çok Küçük",
        "description": "Sayfadaki metnin bir kısmı mobil cihazlarda okunabilir boyutun altında. Minimum 12px yazı tipi boyutu önerilir.",
    },
    "tap-targets": {
        "title": "Dokunma Hedefleri Çok Küçük",
        "description": "Tıklanabilir öğeler yeterince büyük veya birbirinden yeterince uzak değil. Mobil kullanıcıların yanlış öğeye dokunması riski var.",
    },
    "viewport": {
        "title": "Viewport Meta Etiketi Eksik",
        "description": "Sayfada viewport meta etiketi yok. Bu, sayfanın mobil cihazlarda doğru görüntülenmesini engeller.",
    },
    # ── En İyi Uygulamalar ──
    "is-on-https": {
        "title": "HTTPS Kullanılmıyor",
        "description": "Sayfa güvenli olmayan HTTP protokolü üzerinden sunuluyor. Tüm web siteleri HTTPS kullanmalıdır.",
    },
    "uses-http2": {
        "title": "HTTP/2 Kullanılmıyor",
        "description": "Kaynaklar HTTP/1.1 üzerinden sunuluyor. HTTP/2 kullanımı bağlantı performansını önemli ölçüde iyileştirir.",
    },
    "uses-passive-event-listeners": {
        "title": "Pasif Olay Dinleyicileri Kullanılmıyor",
        "description": "Kaydırma olayları için pasif dinleyiciler kullanılarak kaydırma performansı iyileştirilebilir.",
    },
    "no-document-write": {
        "title": "document.write() Kullanımı",
        "description": "document.write() çağrıları sayfanın yüklenmesini önemli ölçüde yavaşlatabilir.",
    },
    "geolocation-on-start": {
        "title": "Sayfa Yüklendiğinde Konum İzni İsteniyor",
        "description": "Kullanıcı etkileşimi olmadan konum izni istenmemeli.",
    },
    "notification-on-start": {
        "title": "Sayfa Yüklendiğinde Bildirim İzni İsteniyor",
        "description": "Kullanıcı etkileşimi olmadan bildirim izni istenmemeli.",
    },
    "no-vulnerable-libraries": {
        "title": "Güvenlik Açıklı JavaScript Kütüphaneleri",
        "description": "Bilinen güvenlik açıklarına sahip JavaScript kütüphaneleri kullanılıyor. Güncel sürümlere yükseltilmelidir.",
    },
    "csp-xss": {
        "title": "CSP — XSS Saldırılarına Karşı Etkili Değil",
        "description": "Content Security Policy başlığı XSS saldırılarını etkili biçimde engellemiyor.",
    },
    "js-libraries": {
        "title": "JavaScript Kütüphaneleri",
        "description": "Sayfada tespit edilen JavaScript kütüphanelerinin listesi.",
    },
    "deprecations": {
        "title": "Kullanımdan Kaldırılmış API'ler",
        "description": "Sayfada kullanımdan kaldırılmış web platformu özellikleri kullanılıyor.",
    },
    "errors-in-console": {
        "title": "Konsolda JavaScript Hataları",
        "description": "Sayfa yüklenirken JavaScript hataları oluştu. Bu hatalar işlevselliği bozabilir.",
    },
    "valid-source-maps": {
        "title": "Kaynak Harita Sorunları",
        "description": "Kaynak harita dosyaları eksik veya hatalı yapılandırılmış.",
    },
    "image-format-svg": {
        "title": "Ölçeklenebilir Grafikler için SVG Kullan",
        "description": "İkonlar ve logolar için SVG formatı kullanmak farklı ekran yoğunluklarında keskin görüntü sağlar.",
    },
    "charset": {
        "title": "Karakter Kodlaması Tanımlanmamış",
        "description": "Sayfanın karakter kodlaması tanımlanmamış veya meta charset etiketi yanlış yerleştirilmiş.",
    },
    "doctype": {
        "title": "DOCTYPE Eksik",
        "description": "Sayfada DOCTYPE bildirimi yok. Bu, tarayıcının quirks modunda oluşturmasına neden olabilir.",
    },
    "preview-as-app": {
        "title": "Progresif Web Uygulaması Desteği",
        "description": "Sayfa PWA olarak yüklenebilir hale getirilebilir.",
    },
        "uses-long-cache-ttl": {
        "title": "Verimli Önbellek Politikası Kullan",
        "description": "Statik kaynaklar (görseller, CSS, JS) için uzun önbellek süresi tanımlanmamış. Cache-Control başlığı ayarlanarak tekrar ziyaretlerde sayfa anında yüklenir.",
    },
    "font-display": {
        "title": "Yazı Tipi Görüntüleme Stratejisi (font-display)",
        "description": "Web yazı tipleri yüklenirken metin görünmüyor. font-display: swap veya optional değerleri kullanılarak metin her zaman görünür kalır.",
    },
    "uses-optimized-images": {
        "title": "Görsel Teslimatını İyileştir",
        "description": "Görseller gerektiğinden büyük boyutta sunuluyor. WebP/AVIF formatı ve boyut optimizasyonu uygulanarak önemli bant genişliği tasarrufu sağlanabilir.",
    },
    "lcp-breakdown": {
        "title": "LCP Bileşen Analizi",
        "description": "En Büyük İçerik Boyama süresinin alt bileşenlere göre dağılımı. TTFB, yükleme gecikmesi ve oluşturma süresi ayrı ayrı optimize edilebilir.",
    },
    "legacy-javascript": {
        "title": "Eski Tarayıcılar için Gereksiz JavaScript",
        "description": "Polyfill'ler ve dönüşümler modern tarayıcılar için gereksiz kod yükü oluşturuyor. Modern tarayıcıları hedef alan derleme yapılandırması kullanılmalıdır.",
    },
    "network-dependency-tree": {
        "title": "Ağ Bağımlılık Ağacı",
        "description": "Kritik istek zincirlerini azaltarak sayfa yüklenme süresi iyileştirilebilir. Zincir derinliğini ve gereksiz kaynakları kısaltmak önerilir.",
    },
    "render-blocking-resources": {
        "title": "Oluşturmayı Engelleyen İstekler",
        "description": "CSS ve JavaScript kaynakları sayfanın ilk görüntülenmesini geciktiriyor. Kritik olmayan kaynaklar ertelenebilir veya async/defer ile yüklenebilir.",
    },
    "avoid-enormous-network-payloads": {
        "title": "Büyük Ağ Yüklerinden Kaçın",
        "description": "Toplam sayfa boyutu çok büyük. Görseller sıkıştırılmalı, JavaScript ve CSS dosyaları küçültülmeli, gereksiz kaynaklar kaldırılmalıdır.",
    },
    "uses-efficient-cache-lifetimes": {
        "title": "Verimli Önbellek Ömrü Kullan",
        "description": "Statik kaynaklar için önbellek süresi yeterince uzun değil. Tekrar ziyaretlerde kaynakların yeniden indirilmesi gerekmemesi için Cache-Control ayarlanmalıdır.",
    },
    "image-delivery": {
        "title": "Görsel Teslimatını İyileştir",
        "description": "Görseller boyut veya format açısından optimize edilmemiş. Modern formatlar (WebP/AVIF) ve lazy loading uygulanarak performans artırılabilir.",
    },
    "unsized-images": {
        "title": "Görsel Boyutları Tanımlanmamış",
        "description": "Görsel öğelerinde genişlik ve yükseklik özelliği eksik. Bu, sayfa yüklenirken düzen kaymasına (CLS) neden olur.",
    },
    "minify-css": {
        "title": "CSS Dosyalarını Küçült (Minify)",
        "description": "CSS dosyaları sıkıştırılmamış. Minification ile boşluklar ve yorumlar kaldırılarak dosya boyutu azaltılabilir.",
    },
    "minify-javascript": {
        "title": "JavaScript Dosyalarını Küçült (Minify)",
        "description": "JavaScript dosyaları sıkıştırılmamış. Minification ile gereksiz karakterler kaldırılarak dosya boyutu azaltılabilir.",
    },
        "uses-long-cache-ttl": {
        "title": "Verimli Önbellek Ömrü Kullan",
        "description": "Statik kaynaklar için önbellek süresi yeterince uzun değil. Cache-Control başlığı ayarlanarak tekrar ziyaretlerde kaynakların yeniden indirilmesi önlenebilir.",
    },
    "efficient-cache-lifetimes": {
        "title": "Verimli Önbellek Ömrü Kullan",
        "description": "Statik kaynaklar için önbellek süresi yeterince uzun değil. Cache-Control başlığı ayarlanarak tekrar ziyaretlerde kaynakların yeniden indirilmesi önlenebilir.",
    },
    "improve-image-delivery": {
        "title": "Görsel Teslimatını İyileştir",
        "description": "Görseller boyut veya format açısından optimize edilmemiş. Modern formatlar (WebP/AVIF) ve lazy loading uygulanarak bant genişliği tasarrufu sağlanabilir.",
    },
}


def _translate_audit(audit_id: str, field: str, original: str) -> str:
    """Çeviri varsa döner, yoksa orijinali döner."""
    translation = AUDIT_TRANSLATIONS.get(audit_id, {})
    return translation.get(field, original)


def _translate_display_value(display_value: str) -> str:
    """displayValue metinlerini Türkçeye çevirir."""
    if not display_value:
        return display_value
    import re
    # "Est savings of X KiB/ms/s" → "Tahmini tasarruf: X KiB/ms/s"
    display_value = re.sub(
        r"Est(?:imated)? savings? of ([\d.,]+ \S+)",
        r"Tahmini tasarruf: \1",
        display_value, flags=re.IGNORECASE
    )
    # "Total size was X KiB" → "Toplam boyut: X KiB"
    display_value = re.sub(
        r"Total size was ([\d.,]+ \S+)",
        r"Toplam boyut: \1",
        display_value, flags=re.IGNORECASE
    )
    # "X failure reason(s)" → "X hata nedeni"
    display_value = re.sub(
        r"(\d+) failure reasons?",
        lambda m: f"{m.group(1)} hata nedeni",
        display_value, flags=re.IGNORECASE
    )
    # Birim çevirileri
    display_value = display_value.replace(" s ", " saniye ").replace(" ms ", " ms ")
    if display_value.endswith(" s"):
        display_value = display_value[:-2] + " s"
    return display_value


# ---------- LIGHTHOUSE (Performans / Erişilebilirlik / SEO / Best Practices) ----------

# Lighthouse'un her kategori için kullandığı ağırlık açıklamaları (kullanıcıya gösterilir)
LIGHTHOUSE_WEIGHT_EXPLANATIONS = {
    "performance": (
        "Performans skoru; First Contentful Paint (%10), Speed Index (%10), "
        "Largest Contentful Paint (%25), Total Blocking Time (%30), "
        "Cumulative Layout Shift (%15) ve Time to Interactive (%10) "
        "metriklerinin ağırlıklı ortalamasıdır."
    ),
    "accessibility": (
        "Erişilebilirlik skoru; her denetim kendi ağırlığına sahiptir. "
        "Eksik alt metni, kontrast hataları, form etiketi sorunları gibi "
        "yüksek etkili maddeler skoru orantısız düşürür."
    ),
    "seo": (
        "SEO skoru; meta açıklama, robots.txt, canonical URL, "
        "taranabilir bağlantılar ve mobil uyumluluk gibi sinyallerin "
        "ağırlıklı birleşimidir."
    ),
    "best-practices": (
        "En İyi Uygulamalar skoru; HTTPS kullanımı, güncel kütüphaneler, "
        "güvenli CSP politikası, izin talepleri ve konsol hataları "
        "gibi kriterleri kapsar."
    ),
}

# İnsan dostu Türkçe kategori isimleri
CATEGORY_TR_NAMES = {
    "performance": "Performans",
    "accessibility": "Erişilebilirlik",
    "seo": "SEO",
    "best-practices": "En İyi Uygulamalar",
}

def _extract_failed_audits(data: dict, category_key: str) -> list[dict]:
    """
    Lighthouse JSON çıktısından belirli bir kategorinin başarısız
    denetimlerini çıkarır. Başlık ve açıklamalar Türkçe döner.
    """
    cats = data.get("categories", {})
    audits_raw = data.get("audits", {})
    cat = cats.get(category_key)
    if not cat:
        return []

    results = []
    for ref in cat.get("auditRefs", []):
        audit_id = ref.get("id")
        weight = ref.get("weight", 0)
        audit = audits_raw.get(audit_id, {})
        score = audit.get("score")

        if score is None or score >= 0.9:
            continue

        if weight >= 10:
            impact_label = "Yüksek Etki"
        elif weight >= 3:
            impact_label = "Orta Etki"
        else:
            impact_label = "Düşük Etki"

        original_title = audit.get("title", audit_id)
        original_desc  = audit.get("description", "")
        original_dv    = audit.get("displayValue", "")

        # Markdown linklerini temizle
        import re
        clean_desc = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", original_desc)

        results.append({
            "id":           audit_id,
            "title":        _translate_audit(audit_id, "title", original_title),
            "description":  _translate_audit(audit_id, "description", clean_desc),
            "displayValue": _translate_display_value(original_dv),
            "score":        round(score * 100) if score is not None else None,
            "weight":       weight,
            "impact_label": impact_label,
        })

    results.sort(key=lambda x: x["weight"], reverse=True)
    return results



def run_lighthouse(url: str) -> dict:
    """
    Lighthouse CLI'yi çağırır.
    Döner:
      - ok: bool
      - performance/accessibility/seo/best_practices: 0-100 skor
      - failed_audits: {kategori: [madde listesi]}
      - weight_explanations: {kategori: açıklama metni}
      - error/detail: hata durumunda
    """
    if not url.startswith("http"):
        url = "https://" + url

    base_result = {
        "ok": False,
        "error": None,
        "detail": None,
        "performance": None,
        "accessibility": None,
        "seo": None,
        "best_practices": None,
        "failed_audits": {
            "performance": [],
            "accessibility": [],
            "seo": [],
            "best_practices": [],
        },
        "weight_explanations": {
            k.replace("-", "_"): v
            for k, v in LIGHTHOUSE_WEIGHT_EXPLANATIONS.items()
        },
        "category_names": {
            k.replace("-", "_"): v
            for k, v in CATEGORY_TR_NAMES.items()
        },
    }

    try:
        result = subprocess.run(
            [
                "lighthouse",
                url,
                "--quiet",
                "--chrome-flags=--headless=new --no-sandbox --disable-gpu --disable-dev-shm-usage",
                "--output=json",
                "--output-path=stdout",
                "--only-categories=performance,accessibility,seo,best-practices",
            ],
            capture_output=True,
            text=True,
            timeout=150,
        )

        if result.returncode != 0:
            error_text = (result.stderr or result.stdout or "").strip()
            return {
                **base_result,
                "ok": False,
                "error": "Lighthouse bu host için rapor üretemedi.",
                "detail": error_text[-800:] if error_text else "Komut çıktı üretmedi.",
            }

        if not result.stdout.strip():
            return {
                **base_result,
                "ok": False,
                "error": "Lighthouse boş çıktı döndürdü.",
                "detail": "Host erişilemiyor, HTML dönmüyor veya Chrome sayfayı yükleyemiyor olabilir.",
            }

        data = json.loads(result.stdout)
        cats = data.get("categories", {})

        def score(key):
            c = cats.get(key)
            return round(c["score"] * 100) if c and c.get("score") is not None else None

        # Her kategori için başarısız maddeleri çek
        failed = {
            "performance": _extract_failed_audits(data, "performance"),
            "accessibility": _extract_failed_audits(data, "accessibility"),
            "seo": _extract_failed_audits(data, "seo"),
            "best_practices": _extract_failed_audits(data, "best-practices"),
        }

        return {
            **base_result,
            "ok": True,
            "error": None,
            "detail": None,
            "performance": score("performance"),
            "accessibility": score("accessibility"),
            "seo": score("seo"),
            "best_practices": score("best-practices"),
            "failed_audits": failed,
        }

    except subprocess.TimeoutExpired:
        return {
            **base_result,
            "ok": False,
            "error": "Lighthouse zaman aşımına uğradı.",
            "detail": "150 saniye içinde rapor üretilemedi. Site çok yavaş, engelleyici veya erişilemez olabilir.",
        }

    except json.JSONDecodeError:
        return {
            **base_result,
            "ok": False,
            "error": "Lighthouse çıktısı JSON formatında değildi.",
            "detail": "Lighthouse çalıştı ancak geçerli JSON raporu üretmedi.",
        }

    except Exception as e:
        return {
            **base_result,
            "ok": False,
            "error": "Lighthouse çalıştırılırken hata oluştu.",
            "detail": str(e),
        }


# ---------- GÜVENLİK & KVKK ----------

SECURITY_HEADERS = [
    "strict-transport-security",
    "content-security-policy",
    "x-frame-options",
    "x-content-type-options",
    "referrer-policy",
    "permissions-policy",
]

KVKK_KEYWORDS = ["kvkk", "gizlilik", "aydınlatma", "çerez", "cerez", "kişisel veri", "privacy"]

# Her başlık için kısa açıklama ve çözüm önerisi
SECURITY_HEADER_DESCRIPTIONS = {
    "strict-transport-security": {
        "aciklama": "Tarayıcıyı her zaman HTTPS kullanmaya zorlar. MITM saldırılarına karşı korur.",
        "cozum": "Sunucu konfigürasyonuna 'Strict-Transport-Security: max-age=31536000; includeSubDomains' eklenmelidir.",
        "owasp": "OWASP A02:2021 – Cryptographic Failures",
    },
    "content-security-policy": {
        "aciklama": "Hangi kaynaklardan içerik yüklenebileceğini tanımlar. XSS saldırılarını engeller.",
        "cozum": "İzin verilen kaynak listesiyle CSP politikası tanımlanmalıdır. Örn: 'Content-Security-Policy: default-src https:'",
        "owasp": "OWASP A03:2021 – Injection (XSS)",
    },
    "x-frame-options": {
        "aciklama": "Sayfanın başka siteler içinde iframe olarak gösterilmesini engeller. Clickjacking koruması sağlar.",
        "cozum": "'X-Frame-Options: SAMEORIGIN' başlığı eklenmelidir.",
        "owasp": "OWASP A05:2021 – Security Misconfiguration",
    },
    "x-content-type-options": {
        "aciklama": "Tarayıcının içerik türünü tahmin etmesini (MIME sniffing) engeller.",
        "cozum": "'X-Content-Type-Options: nosniff' başlığı eklenmelidir.",
        "owasp": "OWASP A05:2021 – Security Misconfiguration",
    },
    "referrer-policy": {
        "aciklama": "Bağlantı takibinde hangi referans bilgisinin paylaşılacağını kontrol eder. Gizlilik koruması sağlar.",
        "cozum": "'Referrer-Policy: strict-origin-when-cross-origin' veya 'no-referrer' eklenmelidir.",
        "owasp": "OWASP A01:2021 – Broken Access Control",
    },
    "permissions-policy": {
        "aciklama": "Kamera, mikrofon, konum gibi tarayıcı API'lerine erişimi kısıtlar.",
        "cozum": "'Permissions-Policy: camera=(), microphone=(), geolocation=()' gibi kısıtlamalar tanımlanmalıdır.",
        "owasp": "OWASP A05:2021 – Security Misconfiguration",
    },
}

def audit_security(url: str) -> dict:
    if not url.startswith("http"):
        url = "https://" + url

    parsed = urlparse(url)
    host = parsed.hostname

    report = {
        "url": url,
        "reachable": False,
        "https": url.startswith("https"),
        "checks": {},
        "issues": [],
        "header_details": {},  # YENİ: başlık bazında açıklama + çözüm
        "score": None,
    }

    try:
        with safe_client(follow_redirects=True, timeout=15, verify=False) as client:
            resp = client.get(url)

        report["reachable"] = True
        headers = {k.lower(): v for k, v in resp.headers.items()}

        for h in SECURITY_HEADERS:
            present = h in headers
            report["checks"][h] = present
            desc = SECURITY_HEADER_DESCRIPTIONS.get(h, {})
            report["header_details"][h] = {
                "present": present,
                "value": headers.get(h, None),
                "aciklama": desc.get("aciklama", ""),
                "cozum": desc.get("cozum", ""),
                "owasp": desc.get("owasp", ""),
            }
            if not present:
                report["issues"].append(f"Eksik güvenlik başlığı: {h}")

        set_cookie = headers.get("set-cookie", "").lower()
        if set_cookie:
            secure_cookie = "secure" in set_cookie
            httponly_cookie = "httponly" in set_cookie
            report["checks"]["cookie_secure"] = secure_cookie
            report["checks"]["cookie_httponly"] = httponly_cookie
            if not secure_cookie:
                report["issues"].append("Çerezde 'Secure' bayrağı eksik")
            if not httponly_cookie:
                report["issues"].append("Çerezde 'HttpOnly' bayrağı eksik")

        body = resp.text.lower()
        kvkk_found = any(k in body for k in KVKK_KEYWORDS)
        report["checks"]["kvkk_gizlilik_metni"] = kvkk_found
        if not kvkk_found:
            report["issues"].append("KVKK/gizlilik veya çerez politikası metni bulunamadı")

    except Exception:
        report["issues"].append("Siteye bağlanılamadı — adres erişilemiyor olabilir (iç ağ/DNS).")
        return report

    if report["https"] and host:
        try:
            ctx = ssl.create_default_context()
            with ctx.wrap_socket(socket.socket(), server_hostname=host) as s:
                s.settimeout(10)
                s.connect((host, 443))
            report["checks"]["tls_sertifika_gecerli"] = True
        except Exception:
            report["checks"]["tls_sertifika_gecerli"] = False
            report["issues"].append("TLS sertifikası doğrulanamadı")

    total = len(report["checks"])
    if total > 0:
        passed = sum(1 for v in report["checks"].values() if v)
        report["score"] = round(passed / total * 100)

    return report


# ---------- KAMIS / 2025 Genelge / EN 301 549 ERİŞİLEBİLİRLİK DENETİMİ ----------
# Kaynak: 2025/10 Cumhurbaşkanlığı Genelgesi (RG 32933, 21.06.2025)
# WCAG 2.2 A Seviyesi, KAMİS Rehberi, EN 301 549

KAMIS_CHECKS = {
    "img_alt_text": {
        "label": "Görsellerde alt metni (WCAG 1.1.1)",
        "standard": "WCAG 2.2 A / Genelge Kontrol Listesi",
        "selector": "img:not([alt])",
        "check_type": "missing_attr",
    },
    "page_lang": {
        "label": "Sayfa dili tanımlı (WCAG 3.1.1)",
        "standard": "WCAG 2.2 A",
        "selector": "html[lang]",
        "check_type": "required_attr",
    },
    "form_labels": {
        "label": "Form alanlarında etiket (WCAG 1.3.1)",
        "standard": "WCAG 2.2 A",
        "selector": "input:not([type='hidden']):not([type='submit']):not([aria-label]):not([aria-labelledby])",
        "check_type": "unlabeled_inputs",
    },
    "skip_nav": {
        "label": "İçeriğe atla bağlantısı (WCAG 2.4.1)",
        "standard": "WCAG 2.2 A / KAMİS",
        "keywords": ["içeriğe geç", "içeriğe atla", "ana içerik", "skip to", "skip nav"],
        "check_type": "keyword_link",
    },
    "heading_structure": {
        "label": "H1 başlık varlığı (WCAG 1.3.1 / KAMİS)",
        "standard": "KAMİS + WCAG 2.2 A",
        "selector": "h1",
        "check_type": "required_element",
    },
    "document_title": {
        "label": "Sayfa başlığı (title) tanımlı (WCAG 2.4.2)",
        "standard": "WCAG 2.2 A",
        "selector": "title",
        "check_type": "required_element",
    },
    "iframe_title": {
        "label": "iframe'lerde title (WCAG 4.1.2)",
        "standard": "WCAG 2.2 A",
        "selector": "iframe:not([title])",
        "check_type": "missing_attr",
    },
    "link_text": {
        "label": "Bağlantılarda anlamlı metin (WCAG 2.4.4)",
        "standard": "WCAG 2.2 A",
        "generic_texts": ["tıklayınız", "buraya tıklayın", "devamı", "daha fazla", "click here", "more", "read more"],
        "check_type": "generic_link_text",
    },
    "accessibility_statement": {
        "label": "Erişilebilirlik beyanı (2025 Genelge zorunluluğu)",
        "standard": "2025/10 Genelge / EN 301 549 kl.12.1.2",
        "keywords": ["erişilebilirlik beyanı", "erişilebilirlik politikası", "accessibility statement"],
        "check_type": "keyword_page",
    },
    "cookie_consent": {
        "label": "Çerez onay/bildirim mekanizması (KVKK + Genelge)",
        "standard": "KVKK / KAMİS",
        "keywords": ["çerez", "cerez", "cookie", "çerez politikası"],
        "check_type": "keyword_page",
    },
    "contrast_meta": {
        "label": "viewport meta tanımlı (responsive/EN 301 549)",
        "standard": "EN 301 549 / KAMİS",
        "selector": "meta[name='viewport']",
        "check_type": "required_attr",
    },
}


def audit_accessibility_tr(url: str) -> dict:
    """
    Türkiye kamu standartlarına özel HTML tabanlı erişilebilirlik denetimi.
    2025/10 Cumhurbaşkanlığı Genelgesi + WCAG 2.2 A + KAMİS + EN 301 549.
    Lighthouse'dan bağımsız çalışır — JavaScript gerektirmez.
    """
    if not url.startswith("http"):
        url = "https://" + url

    report = {
        "url": url,
        "standard": "2025/10 Genelge + WCAG 2.2 A + KAMİS + EN 301 549",
        "checks": {},
        "issues": [],
        "warnings": [],
    }

    try:
        with safe_client(follow_redirects=True, timeout=20, verify=False) as client:
            resp = client.get(url)
        soup = BeautifulSoup(resp.text, "lxml")
        body_text = resp.text.lower()
    except Exception as e:
        report["issues"].append(f"Sayfa yüklenemedi: {e}")
        report["score"] = None
        report["passed"] = None
        report["total"] = None
        return report

    for key, cfg in KAMIS_CHECKS.items():
        check_type = cfg["check_type"]
        passed = False
        detail = None

        if check_type == "missing_attr":
            broken = soup.select(cfg["selector"])
            passed = len(broken) == 0
            if not passed:
                detail = f"{len(broken)} öğede eksik"

        elif check_type == "required_attr":
            found = soup.select(cfg["selector"])
            passed = len(found) > 0

        elif check_type == "required_element":
            found = soup.select(cfg["selector"])
            passed = len(found) > 0

        elif check_type == "unlabeled_inputs":
            inputs = soup.select(cfg["selector"])
            unlabeled = []
            for inp in inputs:
                inp_id = inp.get("id")
                has_label = (
                    inp_id and soup.find("label", {"for": inp_id})
                ) or inp.find_parent("label")
                if not has_label:
                    unlabeled.append(inp)
            passed = len(unlabeled) == 0
            if not passed:
                detail = f"{len(unlabeled)} etiketsiz alan"

        elif check_type == "keyword_link":
            links = [a.get_text(strip=True).lower() for a in soup.find_all("a")]
            passed = any(kw in " ".join(links) for kw in cfg["keywords"])

        elif check_type == "generic_link_text":
            links = [a.get_text(strip=True).lower() for a in soup.find_all("a")]
            bad = [l for l in links if any(g in l for g in cfg["generic_texts"])]
            passed = len(bad) == 0
            if not passed:
                detail = f"{len(bad)} belirsiz bağlantı metni"

        elif check_type == "keyword_page":
            passed = any(kw in body_text for kw in cfg["keywords"])

        report["checks"][key] = {
            "label": cfg["label"],
            "standard": cfg["standard"],
            "passed": passed,
            "detail": detail,
        }

        if not passed:
            msg = f"[{cfg['standard']}] {cfg['label']}"
            if detail:
                msg += f" — {detail}"
            report["issues"].append(msg)

    total = len(report["checks"]) or 1
    passed_count = sum(1 for v in report["checks"].values() if v["passed"])
    report["score"] = round(passed_count / total * 100)
    report["passed"] = passed_count
    report["total"] = total
    return report