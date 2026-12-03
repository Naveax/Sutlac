# SÜTLAÇ — Rust Evolution'dan bağımsız bir programlama platformuna

**Konuşma ve tasarım kararları arşivi**  
**Tarih:** 3 Aralık 2026  
**Proje:** [Naveax/Rust-evolution](https://github.com/Naveax/Rust-evolution)  
**İlgili proje:** [Naveax/Nexowire](https://github.com/Naveax/Nexowire)  
**Belge durumu:** Vizyon, tasarım önerileri ve konuşma arşivi; onaylanmış dil spesifikasyonu veya tamamlanmış uygulama değildir.

> **SÜTLAÇ — One Core. Many Forms.**  
> **Simplicity Without Limits.**  
> Designed for humans. Optimized for AI. Built for machines.  
> Born in Türkiye. Built for the world.

## Arşivin kapsamı ve kullanım notu

Bu belge, Nexowire'ın boyutu ve teknik yapısı üzerine başlayan, Rust Evolution'ın bağımsız bir programlama diline dönüşmesi fikriyle devam eden ve sonunda **SÜTLAÇ** isminin seçilmesiyle sonuçlanan konuşmanın kapsamlı, düzenlenmiş arşividir. Erişilebilen kullanıcı mesajları Ek A'da aslına yakın biçimde, yazım tarzları korunarak yer alır; asistanın uzun ve tekrarlanan yanıtları teknik kararlar ve gerekçeler halinde birleştirilmiştir. Konuşmanın en başındaki bazı mesajlar yalnızca özet olarak mevcut olduğundan belge eksiksiz, kelimesi kelimesine bir sohbet dışa aktarımı değildir. Bu ayrım özellikle belirtilmiştir.

Belge GitHub'da okunabilecek ve ileride bir vizyon belgesine temel oluşturabilecek tek bir Markdown dosyası olarak hazırlanmıştır. Kişisel bilgisayarın kullanıcı adı, mutlak yerel dosya yolları, özel kimlik bilgileri ve sohbetin arayüzüne özgü bileşenler dahil edilmemiştir. Önceki repo incelemelerinde aktarılan sayılar ve kaynak kod bulguları yeniden doğrulanmamıştır. Mevcut durum ile geleceğe ilişkin fikirler birbirinden ayrılmıştır.

### Durum etiketleri

| Etiket | Anlamı |
|---|---|
| **KARAR** | Kullanıcının konuşmada açıkça seçtiği veya belirttiği yön. |
| **ÖNERİ** | Tartışmada oluşturulan, henüz uygulaması veya resmî kabulü doğrulanmamış tasarım. |
| **ÖNCEKİ İNCELEME** | Önceki sohbet yanıtlarında veya kullanıcının ölçümlerinde aktarılan bulgu; bu arşiv hazırlanırken yeniden test edilmedi. |
| **AÇIK** | Karar, kanıt veya teknik araştırma gerektiren konu. |
| **KABUL ÖLÇÜTÜ** | Önerilen gelecekteki doğrulama koşulu; sağlandığı iddia edilmez. |

## İçindekiler

1. [Yönetici özeti ve kararlar](#1-yönetici-özeti-ve-kararlar)
2. [Nexowire'dan başlayan teknik tartışma](#2-nexowiredan-başlayan-teknik-tartışma)
3. [Nexowire için ikinci nesil mimari](#3-nexowire-için-ikinci-nesil-mimari)
4. [Rust Evolution'ın başlangıç noktası](#4-rust-evolutionın-başlangıç-noktası)
5. [Sütlaç'ın dil felsefesi](#5-sütlaçın-dil-felsefesi)
6. [Dil çekirdeği, güvenlik ve maliyet modeli](#6-dil-çekirdeği-güvenlik-ve-maliyet-modeli)
7. [Derleyici ve backend mimarisi](#7-derleyici-ve-backend-mimarisi)
8. [Çoklu sözdizimi ve gerçek dil entegrasyonu](#8-çoklu-sözdizimi-ve-gerçek-dil-entegrasyonu)
9. [Kazan: bütün proje migrasyonu](#9-kazan-bütün-proje-migrasyonu)
10. [Kaşık: bağımlılık ve paket yönetimi](#10-kaşık-bağımlılık-ve-paket-yönetimi)
11. [AI-native tasarım ve token verimliliği](#11-ai-native-tasarım-ve-token-verimliliği)
12. [Ekosistem, alt motorlar ve CLI](#12-ekosistem-alt-motorlar-ve-cli)
13. [İsim arayışından marka kimliğine](#13-isim-arayışından-marka-kimliğine)
14. [Sözdizimi örnekleri](#14-sözdizimi-örnekleri)
15. [Rakipler ve karşılaştırma](#15-rakipler-ve-karşılaştırma)
16. [Geliştirme sırası ve kabul kapıları](#16-geliştirme-sırası-ve-kabul-kapıları)
17. [Repo organizasyonu ve güvenli geçiş](#17-repo-organizasyonu-ve-güvenli-geçiş)
18. [Açık kararlar, riskler ve anti-hedefler](#18-açık-kararlar-riskler-ve-anti-hedefler)
19. [Resmî tanıtım taslağı](#19-resmî-tanıtım-taslağı)
20. [Ek A — Konuşma kronolojisi](#ek-a--konuşma-kronolojisi)
21. [Ek B — Önceki kaynaklar ve doğrulama notları](#ek-b--önceki-kaynaklar-ve-doğrulama-notları)

---

## 1. Yönetici özeti ve kararlar

Konuşmanın başlangıcındaki Rust tabanlı native yazılım tartışması, aşağıdaki bağımsız vizyona evrildi:

**Sütlaç, farklı programlama yaklaşımlarının güçlü taraflarını birleştirmeyi, kolay yazılabilen ve güvenliği statik olarak denetlenebilen bir dil sunmayı, mevcut yazılım projelerinin bu dile kademeli olarak taşınmasını ve insanların yanı sıra yapay zekâların da verimli biçimde yazılım geliştirebilmesini amaçlayan deneysel bir programlama dili ve araç zinciri vizyonudur.**

### Karar kaydı

| ID | Durum | Karar / tasarım yönü |
|---|---|---|
| D-01 | KARAR | Dilin adı **SÜTLAÇ** olacak. Kullanıcı bunu şaka değil, ciddi isim tercihi olarak belirledi. |
| D-02 | KARAR | Mevcut projeleri dosyalarıyla, importlarıyla ve bağımlılıklarıyla Sütlaç'a uyarlayabilme ana vizyonun parçası olacak. |
| D-03 | KARAR | Farklı dil yazım tarzlarına uyum ve mevcut dil bilgisinden yararlanabilme hedefi korunacak. |
| D-04 | KARAR | Kolay sözdizimi ve yapay zekâların daha az tokenla iş yapabilmesi tasarımda önemli olacak. |
| D-05 | ÖNERİ | Rust'a bağımlı marka kimliği yerine bağımsız dil kimliği; başlangıçta Rust codegen ve ekosistemi kullanılmaya devam edebilir. |
| D-06 | ÖNERİ | Teknik ASCII adı `sutlac`; görsel marka `Sütlaç` / `SÜTLAÇ`; kaynak uzantısı `.stc`. |
| D-07 | ÖNERİ | Ortak semantik çekirdek ve maliyet modeli; farklı sözdizimleri ve backend'ler. |
| D-08 | ÖNERİ | Derleyici Fırın, migrasyon Kazan, paket yöneticisi Kaşık; diğer alt araçlar için Türkçe isimler. |
| D-09 | ÖNERİ | Nexowire önce kendi mevcut mimarisinde olgunlaştırılmalı; ileride Sütlaç için gerçek dünya kabul projesi olabilir. |
| D-10 | ÖNERİ | Dönüşüm varsayılan olarak salt okunur analizle başlamalı, orijinal proje korunmalı ve yazma/kurulum ayrı onaya tabi olmalı. |
| D-11 | ÖNERİ | Dilin başarısı satır sayısıyla değil doğru görev başına toplam token, test başarısı, performans ve güvenlik ile ölçülmeli. |
| D-12 | AÇIK | Repo yeniden adlandırması, marka tescili, paket adı, dosya uzantısı, lisans ve ayrıntılı spesifikasyon henüz kesinleştirilmedi. |

Bu tablo bir implementasyon envanteri değildir. Kullanıcının isim tercihi kesindir; teknik adlandırmaların ve tasarım önerilerinin resmî kabulü ayrı bir repo sürecinde yapılmalıdır.

## 2. Nexowire'dan başlayan teknik tartışma

### 2.1. Salt okunur ölçümler

Konuşmanın başlangıcında Nexowire'ın kaynak kodu, bağımlılıkları ve kurulu Windows sürümlerinin boyutu araştırıldı. Kullanıcı özellikle **dosyalara dokunulmaması, hiçbir şey indirilmemesi, kurulmaması veya silinmemesi** gerektiğini belirtti. İlk klonlama önerisi kullanıcı tarafından durduruldu; sonrasında kullanılan ölçümler GitHub/paket metadatası ve yerel salt okunur dosya boyutu sorgularına dayanıyordu.

Önceki ölçümlerde ilgili geliştirme branch'i için:

| Kategori | Yaklaşık mantıksal boyut (MiB) |
|---|---:|
| Takip edilen tüm kaynak dosyaları (2.151 dosya) | 16,71 |
| `test/` | 6,551 |
| `docs/` | 4,131 |
| `src/` | 4,013 |
| `scripts/` | 1,132 |
| Windows x64 üretim ve geliştirme bağımlılıkları | 53,89 |
| Kaynak + bu bağımlılıkların tahmini toplamı | 70,60 |
| Örnek tam 1.0.8 Windows kurulum sürümü | 112,95 |
| Örnek sürümde Node.js runtime | 89,725 |
| Örnek sürümde `node_modules` | 16,972 |
| Örnek sürümde `dist` | 6,097 |
| Yerel Nexowire dizininde dokuz sürüm dahil görülen toplam | 1.058,657 |

Son değer fiziksel disk alanı değil mantıksal dosya toplamıdır; erişilemeyen iki alternatif konumun gerçek boyutu ve aktif sürüm belirlenmemiştir. `src/` dizini saf programlama kodundan ibaret değildir. Boyut tek başına kalite veya performans kanıtı değildir.

### 2.2. Önceki Nexowire teknik değerlendirmesi

İnceleme için kullanıcının verdiği branch: `agent/nx-07-r5-pending-live-custody-review-20261203`. Önceki asistan yanıtı `1.0.9-exp.0` geliştirme sürümü ve `1.0.8` kararlı sürüm bilgisini aktardı. Bütün branch'ler arasında en yeni commit olduğu bağımsız olarak doğrulanmadı.

Nexowire, AI istemcileri ile kullanıcı bilgisayarındaki işlemler arasında MCP, Hub, Relay, Native Agent ve yerel yetkilendirme bileşenleri kullanan bir AI Execution Platform olarak değerlendirildi. Ana yetenek kategorileri:

- Dosya sistemi, terminal, süreç ve uzun süreli iş yönetimi.
- Windows işletim sistemi ve uygulama arayüzü işlemleri.
- Tarayıcı otomasyonu, semantik DOM ve erişilebilirlik temelli kontrol.
- AI Screen, özel Win32 masaüstü, ekran görüntüsü ve sanal ekran hedefleri.
- Çoklu cihaz yönetimi, bağlantı sürekliliği, Task Graph, Runbook, Checkpoint, Artifact.
- İşlem kimliği, idempotency, belirsiz sonuçlar ve işlem günlüğü.
- MCP uyumluluğu, OAuth/OIDC, yerel politika, ayrıcalık ayrımı, güncelleme güvenliği.

Önceki incelemede olumlu bulunan alanlar: sınırlı sayıda doğrudan üretim bağımlılığı, strict TypeScript, belirgin modül sınırları, durum makineleri, güvenlik sözleşmeleri, önemli test ve belge yatırımı. Riskler: büyük kaynak dosyaları, çok sayıda paralel branch/PR, test keşfi eksikleri, yeni CORE dispatch kabulünün tamamlanmamış olması, eski sürüm birikimi, gerçek cihaz ve performans kanıtının eksikliği.

Önceki yanıtlarda `CORE_EXECUTOR_DISPATCH_ENABLED = false`, `node:sqlite` minimum Node sürümü uyumu ve varsayılan test glob'u ile ilgili somut inceleme başlıkları aktarılmıştı. Bu arşiv bu bulguları yeniden denetlemez; güncel kaynakta yeniden doğrulanmaları gerekir.

NexowirePrivate gibi ayrı Win32 masaüstleri ile gerçek sanal monitörler ve işletim sistemi güvenlik sandbox'ları ayrı kavramlardır. Bunların birbirine eşit olduğu varsayılmamalıdır.

### 2.3. Nexowire'ın rakipleri ve ürün konumu

Önceki tartışmada Desktop Commander MCP, Open Interpreter, OpenClaw, Playwright MCP, OpenAI Computer Use, Anthropic Computer Use ve dolaylı olarak AnyDesk/TeamViewer anıldı. Nexowire'ın olası farklılaşması dosya, terminal, Windows, tarayıcı, yerel yetki ve görev sürekliliği araçlarını tek yürütme altyapısında birleştirmesiydi. Hiçbir rakibe karşı ölçülmüş üstünlük iddia edilmedi.

## 3. Nexowire için ikinci nesil mimari

Öneri: mevcut Nexowire önce tamamlanmalı ve kabul testlerinden geçmeli; ancak bundan sonra native-first yeni nesil geliştirme yapılmalı. Çalışan ürünü tek seferde yeniden yazmak yerine mevcut sürümü davranış referansı olarak korumak gerekir.

| Alan | Tartışmada önerilen temel |
|---|---|
| Native Agent, CORE, Privileged Broker | Rust, Tokio, windows-rs, işletim sistemi API'leri |
| MCP, Hub, görev koordinasyonu, web | TypeScript, Node.js, MCP SDK, Zod |
| Relay | Mevcut temel; ölçüm gerektirirse Rust veya Go |
| Yerel işlem günlüğü | SQLite / rusqlite |
| Merkezi veri | PostgreSQL |
| Bulut | Cloudflare Workers, Durable Objects, ihtiyaca göre R2/D1 |
| Grafik ve ekran yakalama | Rust, DirectX, DXGI, Windows Graphics Capture |
| Sanal monitör | C++ / WDK / IddCx / UMDF; gerçek ihtiyaç ve sürücü kabulü halinde |
| Windows semantik UI | Önce Rust / COM / UI Automation; gerekiyorsa C# |
| Tarayıcı | TypeScript / CDP / Playwright; native veya isteğe bağlı adaptörler |
| macOS | Rust + gerektiğinde Swift / ScreenCaptureKit / Accessibility |
| Linux | Rust / D-Bus / PipeWire / Wayland Portal / AT-SPI |
| Ağ | TLS, WebSocket; canlı görüntü gerekiyorsa WebRTC |
| UI ve dağıtım | Gerektiğinde Tauri, WiX/MSI, imzalı güncellemeler |
| Kritik modelleme | TLA+, durum makinesi ve güvenlik sözleşmeleri |
| Test ve ölçüm | Proptest, Loom, diferansiyel test, fuzzing, fault injection, OpenTelemetry |

Kontrol düzlemi (kimlik, politika, görev), veri düzlemi (aktarılacak veriler) ve yürütme düzlemi (gerçek işletim sistemi etkileri) ayrı sorumluluklar olarak düşünülmelidir. Dil tercihi güvenlik garantisinin yerine geçmez. Sadece boyut azaltmak amacıyla yeniden yazım yapılmamalıdır.

Rust Evolution/Sütlaç, yeterli olgunluğa ulaştığında önce Nexowire'ın küçük ve saf bileşenlerinde denenebilir. CORE gibi kritik bileşenler ancak bağımsız güvenlik ve davranış eşdeğerliği kabulünden sonra değerlendirilmelidir. Nexowire'ın üretim güvenliği, deneysel bir derleyicinin gelişim durumuna bağımlı olmamalıdır.

## 4. Rust Evolution'ın başlangıç noktası

Önceki repo incelemesinde [Naveax/Rust-evolution](https://github.com/Naveax/Rust-evolution) deneysel bir dil ve derleyici projesi olarak tanımlandı. Başlangıç mimarisi:

```mermaid
flowchart TD
    A[.evo kaynak kodu] --> B[Lexer]
    B --> C[Parser]
    C --> D[Semantic lowering]
    D --> E[Rust code generator]
    E --> F[rustc / LLVM]
    F --> G[Native binary]
```

Önceki yanıtta aktarılan Cargo workspace bileşenleri:

| Crate | İşlev |
|---|---|
| `evo-lexer` | Token üretimi |
| `evo-parser` | Sözdizimsel analiz |
| `evo-lowering` | Semantik dönüşüm |
| `evo-codegen-rust` | Rust çıktı üretimi |
| `evo-diagnostics` | Hata mesajları |
| `evo-formatter` | Biçimlendirme |
| `evo-bench` | Performans ve doğruluk karşılaştırması |
| `evo-cli` | Komut satırı |

Önceki incelemede `unsafe_code = "forbid"` workspace politikasından ve release derlemesinde `opt-level = 3`, `lto = "thin"`, `codegen-units = 1` yapılandırmasından söz edildi. Mevcut repo için yeniden doğrulama gereklidir.

Aktarılan erken dil özellikleri: değişkenler, otomatik mutability çıkarımı, temel tipler, fonksiyonlar, koşullar, döngüler, record ve enum, pattern matching, sınırlı ownership ve borrowing, temel koleksiyonlar, native derleme, formatter ve tanılama. Kapsamlı async, Windows API ekosistemi, GPU ve sürücü desteğinin tamamlandığı iddia edilmedi.

Önceki sohbet, repoda raporlanan bir generational arena benchmark'ında Rust için 11,7216 ms ve Evolution için 11,7288 ms değerlerini, ayrıca ilgili binary'lerin byte-identical olduğuna dair raporu aktardı. Bu tek örnek bağımsız olarak yeniden çalıştırılmadı; tüm programlara veya tüm backend'lere genellenemez.

`OMNI_VISION.md` belgesindeki uzun vadeli hedefler, farklı alanları ortak semantik temel ve farklı profiller/backend'ler üzerinden ele almayı içeriyordu. Sütlaç bu vizyonu genişleten ve bağımsız marka kimliği kazandıran konuşma sonucudur. Eski kaynak kodu, testleri, geçmişi ve performans sözleşmelerini korumak önemlidir.

## 5. Sütlaç'ın dil felsefesi

**Tek semantik temel; farklı yazım biçimleri, farklı hedefler, açık maliyetler.** Basitlik sadece karakterlerin azalması değildir. Bir geliştirici basit programı kolayca yazabilmeli; ileri seviyeli geliştirici aynı dilde bellek, donanım, paralellik ve optimizasyon üzerinde açık kontrol sahibi olabilmelidir.

| İlham alınan dil | Alınması önerilen özellik | Entegrasyon biçimi |
|---|---|---|
| Rust | Ownership, borrowing, statik tipler, `Result`, cebirsel tipler | Dil çekirdeği |
| Python | Okunabilirlik ve sade sözdizimi | Frontend, araç deneyimi |
| Lua | Küçük dil çekirdeği ve kolay gömülme | Frontend/runtime tasarımı |
| C | Native ABI ve donanım erişimi | FFI, açık düşük seviye işlemleri |
| C++ | Veri düzeni, native optimizasyon, SIMD | Tip sistemi/backend/interop |
| Zig | `comptime`, görünür allocation ve cross-compilation | Derleme zamanı sistemi |
| Go | Basit eşzamanlılık ve dağıtım | Structured concurrency ve kütüphane |
| Swift | Tip çıkarımı, ergonomi, API tasarımı | Dil ve araç tasarımı |
| Kotlin | Null safety | Tip sistemi |
| TypeScript | Yapısal tipler, geliştirici deneyimi | Kontrollü tipler ve web adaptörleri |
| C# | Async/await, IDE ve tanılama | Dil/araç zinciri |
| Haskell / OCaml | Saf fonksiyonlar, pattern matching, tip çıkarımı | Semantik çekirdek |
| Erlang / Elixir | Actor, supervision, hata izolasyonu | İsteğe bağlı runtime/kütüphane |
| Julia | Bilimsel hesaplama ve uzmanlaştırma | Hesaplama profili |
| Mojo / CUDA yaklaşımları | Heterojen CPU/GPU hesaplama | GPU frontend/backend |
| SQL | Bildirimsel sorgu | Kütüphane veya gömülü DSL |
| Dart | Hızlı geliştirme döngüsü | Geliştirme araçları |
| Ada / SPARK / Lean | Sözleşme ve biçimsel doğrulama | İsteğe bağlı doğrulama |
| Assembly | İşlemciye özel kontrol | Dar, açık düşük seviyeli sınır |

Bu özelliklerin hepsi dil çekirdeğine alınmamalıdır. Actor supervision gibi mekanizmalar runtime hizmetlerine; GPU optimizasyonları backend'e; hot reload geliştirme araçlarına; sorgu API'leri kütüphanelere ait olabilir. Amaç tüm özellikleri koşulsuz olarak birleştirmek değil, tutarlı biçimde sunmaktır.

## 6. Dil çekirdeği, güvenlik ve maliyet modeli

### 6.1. Ortak semantik

Önerilen çekirdek: statik tipler, belirli kurallı tip çıkarımı, ownership, borrowing, yaşam süresi analizi, cebirsel veri tipleri, exhaustive pattern matching, generics, açık hata yönetimi, modül sistemi, yan etki ve maliyet analizi. İleri seviye olanaklar basit kullanım için zorunlu hale getirilmemelidir.

Sözdizimi ve semantik farklıdır. Bir programın Python gibi görünmesi Python'un dinamik tiplerini, sınırsız tamsayılarını veya nesne modelini otomatik olarak taşımaz. C++ biçiminde yazılan kod da pointer işlemlerine otomatik olarak izin vermez. Her frontend desteklediği ortak semantiği açıkça belgelemelidir.

### 6.2. Maliyet profilleri

| Profil | Önerilen anlam |
|---|---|
| `ZERO` | Belirlenmiş referans maliyetine göre ek gizli allocation, clone, boxing, dinamik dispatch veya zorunlu GC olmadan çalışmayı hedefleyen native profil. |
| `EXPLICIT` | Allocation, dinamik dispatch, runtime, referans sayımı gibi maliyetli davranışların açıkça seçildiği profil. |
| `MANAGED` | Gerekli durumlarda dinamik tipler, GC, actor runtime veya diğer çalışma zamanı servisleri kullanılan profil. |

Bu profiller farklı diller veya birbirinden kopuk lehçeler olmamalıdır. Ortak dil anlamını paylaşmalı, yalnızca izin verilen yetenek ve maliyetleri belirlemelidir. `ZERO`, her fonksiyonun mutlak sıfır maliyetli olduğu veya her Rust programından hızlı olduğu anlamına gelmez.

Kurallar: derleyici borrow checker hatasını gizlemek için sessizce `clone`, `Arc`, `Mutex`, allocation veya dinamik dispatch eklememeli; FFI sınırları güvenli Rust garantilerini otomatik olarak taşımamalı; kullanıcı kontrolü olmayan pointer işlemleri açıkça ayrılmalı. Derleyici ve runtime kendi sınırlarını görünür kılmalı.

### 6.3. Uzmanlık profilleri

`systems`, `scripting`, `server`, `web`, `gpu`, `data`, `embedded`, `distributed`, `game`, `mobile`, `verified`, `realtime` gibi profiller uzun vadede düşünülebilir. `no_std`, deterministik çalışma, bellek tahsisi yasağı, async runtime seçimi veya GPU kernel kısıtları profil sözleşmesinde açık olmalıdır. Gerçek zamanlı çalışma, yalnızca bir etiketle garanti edilemez.

## 7. Derleyici ve backend mimarisi

Tartışılan dört yol: Rust'a transpile eden dil; rustc fork'u; tamamen bağımsız derleyici; bağımsız semantik ve başlangıçta Rust backend. Sonuncusu önerildi. Bu yaklaşım mevcut Rust Evolution yatırımını korurken ileri backend'lerin önünü açar.

```mermaid
flowchart TD
    A[Kaynak dosyaları / çoklu sözdizimi] --> B[Lexer / Parser / AST / Diagnostics]
    B --> C[Tip ve isim çözümleme / modül grafiği]
    C --> D[Ownership / Borrowing / Effects / Cost]
    D --> E[Sütlaç IR - tipli ortak ara temsil]
    E --> F[Optimizasyon ve doğrulama]
    F --> G[Rust codegen / rustc]
    F --> H[LLVM / MLIR - gelecekte]
    F --> I[WASM - gelecekte]
    F --> J[GPU hedefleri - gelecekte]
    F --> K[Diğer native hedefler - gerektiğinde]
    G --> L[Native uygulama]
```

Backend adayları: Rust, LLVM, MLIR tabanlı lowering, Cranelift, WASM, SPIR-V, NVPTX, Metal, DXIL ve gömülü hedefler. Bunlar aynı soyutlama seviyesindeki teknolojiler değildir; kesin pipeline ve hedef desteği gelecekte belirlenmelidir. Bağımsız backend, rustc'nin borrow checker garantilerini kendiliğinden devralmaz. Sütlaç'ın kendi analizleri, lowering kuralları ve codegen doğruluğu ayrı denetlenmelidir.

Önerilen compiler internalleri: kaynak konumu eşlemesi, AST/HIR/MIR ayrımı, tipli IR, kontrol akışı, effect metadata, ownership doğrulaması, optimizasyon geçişleri, kaynak haritaları, deterministik diagnostics, incremental compilation, cache bütünlüğü, debug bilgisi, hedef özellikleri. Yeni IR, migrasyon ve çoklu sözdiziminden önce temel sözleşme olarak ele alınmalı; repo içindeki mevcut lowering katmanı incelenerek evrimleştirilmelidir.

Performans doğrulaması: aynı algoritma, aynı semantik, aynı hedef, eşdeğer optimizasyon ayarları, bağımsız tekrarlar; CPU, RAM, allocation, binary boyutu, derleme süresi ve çalışma zamanı dağılımı. İyi optimize edilmiş Rust, C++ veya Assembly'nin her durumda geçileceği iddia edilmemelidir.

## 8. Çoklu sözdizimi ve gerçek dil entegrasyonu

Kullanıcı, C++ bilen kişinin yeni bir yazım biçimini sıfırdan öğrenmeden geliştirme yapabilmesini, gerektiğinde orijinal dili doğrudan kullanabilmesini istedi. Çözüm üç ayrı mod olarak tartışıldı:

| Mod | Ne yapar? | Garanti sınırı |
|---|---|---|
| Syntax Adaptation | Python, Rust, C++, JS, Go, C# gibi yazım biçimlerinin desteklenen alt kümelerini ortak Sütlaç semantiğine çevirir. | Yalnızca tanımlı ortak semantik; özgün dil davranışına birebir uyum otomatik değil. |
| Native Language Interop | Gerçek harici dili ve kütüphanelerini ilgili derleyici/runtime ile bağlar. | Harici dil, ABI, runtime ve güvenlik özellikleri devam eder. |
| Semantic Translation | Mevcut kodu Sütlaç kaynak koduna dönüştürür; desteklenmeyen kısımları bildirir. | Eşdeğerlik test ve inceleme gerektirir. |

### 8.1. Rust crate / makro entegrasyonu

Başlangıçta tartışılan örnek:

```rust
use rust_evolution::evo;

fn main() {
    evo! {
        x = 10
        y = 20
        print x + y
    }
}
```

Bu bir konsept API'dir. Procedural macro, kendi token sınırlarında Rust kodu üretebilir; yalnızca `use` yazarak Rust parser'ının tüm kurallarını değiştiremez. Python gibi indentation duyarlı veya Rust tokenizer'ıyla uyumsuz sözdizimleri için string literal, harici kaynak dosyası veya ayrı frontend gerekebilir. Orijinal Rust Evolution makro/paket desteğinin var olduğu doğrulanmadı.

Bağımsız Sütlaç CLI esas ürün olabilir; Rust entegrasyonu ise mevcut ekosisteme geçiş için isteğe bağlı bir araç olarak kalabilir.

### 8.2. Aynı hesaplama, farklı görünüm

```text
# Sütlaç (önerilen sözdizimi)
fn add(a int, b int) int
    return a + b
end
print add(10, 20)
```

```python
def add(a: int, b: int) -> int:
    return a + b
print(add(10, 20))
```

```cpp
#include <iostream>
int add(int a, int b) { return a + b; }
int main() { std::cout << add(10, 20); }
```

```rust
fn add(a: i32, b: i32) -> i32 { a + b }
fn main() { println!("{}", add(10, 20)); }
```

```javascript
function add(a, b) { return a + b; }
console.log(add(10, 20));
```

Bu örneklerin sonucu 30'dur. Genel sayı davranışları aynı değildir: Python `int` keyfî büyüklükte olabilir, JavaScript `Number` genellikle IEEE 754 double, Rust `i32` sınırlı bir tamsayıdır. Ortak temsil bu ayrımları korumalı veya açık dönüşüm istemelidir.

### 8.3. Mutfak / Hamur ile editör görünümleri

Bir geliştirici C++ görünümünde, diğeri Python görünümünde, başka biri Sütlaç görünümünde çalışabilir. Bu, bir proje içindeki gerçek harici dillerden farklı bir özelliktir. Çift yönlü kod görünümü için tipli AST, kaynak haritaları, yorum ve biçim bilgisi, stabil sembol kimlikleri ve kayıpsız gidiş-dönüş testleri gerekir.

Tek kanonik kaynak biçimi önerilir; diğer görünümler kontrollü projeksiyon olarak kullanılabilir. Başka bir yazım biçiminde ifade edilemeyen özellikler sessizce kaybedilmemeli, ortak gösterim veya açık tanılama kullanılmalıdır. Her dilin tüm sözdizimini ve semantiğini sınır olmaksızın desteklemek garanti edilemez.

## 9. Kazan: bütün proje migrasyonu

**Kazan (Universal Migration Engine)**, kullanıcının açıkça istediği proje düzeyindeki otomatik dönüşüm vizyonudur. Sütlaç yalnızca tek dosyayı veya fonksiyonu çevirmemeli; proje grafiğini, importları, bağımlılıkları, yapılandırmayı, testleri ve dağıtımı birlikte anlayabilmelidir.

```mermaid
flowchart TD
    A[Orijinal proje - salt okunur] --> B[Dosya ve dil envanteri]
    B --> C[Modül / sembol / bağımlılık grafiği]
    C --> D[Semantik analiz ve uyumluluk matrisi]
    D --> E[Migrasyon planı ve maliyet / risk raporu]
    E --> F{Kullanıcı onayı?}
    F -- Hayır --> G[Değişiklik yok]
    F -- Evet --> H[Ayrı hedef dizin ve checkpoint]
    H --> I[Deterministik dönüşüm + sınırlı AI önerileri]
    I --> J[Import ve bağımlılık adaptasyonu]
    J --> K[Derleme / test / davranış karşılaştırması]
    K --> L{Kabul koşulları sağlandı mı?}
    L -- Evet --> M[Doğrulanmış migrasyon]
    L -- Hayır --> N[Orijinal modülü koru veya manuel inceleme]
```

### 9.1. İş akışı

1. Projeyi salt okunur olarak tara; kaynak dilleri, manifest/lock dosyaları, workspace üyeleri, derleme giriş noktaları, testler ve platform hedeflerini belirle.
2. Sembol, import/export, çağrı, tip, veri ve bağımlılık grafiğini çıkar; dinamik import, generated code, symlink, platform koşulları ve özel path alias'larını işaretle.
3. Güvenli dönüşüm sırasını belirle. Döngüsel modülleri tek grup olarak değerlendir. Saf fonksiyonlar ve veri tipleri öncelikli; yan etki ve FFI sınırları ayrı ele alınır.
4. Yazma, kurulum, ağ erişimi, maliyet ve lisans gereksinimlerini plan olarak sun. Açık onay olmadan uygulama yok.
5. Ayrı bir hedef dizin veya açıkça onaylanmış çalışma alanında dönüşüm yap; orijinal kaynakları koru.
6. `.ts`, `.rs`, `.cpp`, `.py` gibi dosyalardan desteklenen kaynakları `.stc` biçimine çevir. HTML/CSS, SQL, JSON, medya ve gerekli native kaynakları kendi biçiminde bırak.
7. Dosya yollarını ve sembol referanslarını güncelle; gerekirse compatibility adapter üret.
8. Manifest ve lock dosyalarını oluştur; sürüm, hash, lisans ve runtime etkisini kaydet. Kurulum ve indirme ayrı izin gerektirir.
9. Eski ve yeni test sonuçlarını karşılaştır. Derleme ve testleri yalnızca onaylanmış izole ortamda çalıştır.
10. Dönüştürülemeyen veya güvenliği kanıtlanamayan bileşenleri orijinal dilinde koru; eksikliği gizleme.

### 9.2. Dosya ağacı örneği

```text
Before/                         After/
  src/main.ts                     src/main.stc
  src/server.ts                   src/server.stc
  src/utils/math.ts               src/utils/math.stc
  src/database/connection.ts      src/database/connection.stc
  test/server.test.ts             test/server.test.stc
  package.json                    sutlac.toml
  package-lock.json               sutlac.lock
  tsconfig.json                   migration-report.json
                                  legacy/ (gerektiğinde)
```

Örnekler tamamen hedef tasarımdır. Bir dosyanın uzantısını değiştirmek migrasyon değildir.

```typescript
// src/utils/math.ts
export function calculate(a: number, b: number): number {
    return a * b;
}
// src/main.ts
import { calculate } from "./utils/math.js";
console.log(calculate(10, 20));
```

```text
# src/utils/math.stc — önerilen
pub fn calculate(a f64, b f64) f64
    return a * b
end

# src/main.stc — önerilen
import utils.math.calculate
print calculate(10, 20)
```

TypeScript `number` için `f64` örneği, integer varsayımının yanlış semantik yaratmaması açısından bilinçli seçildi; JavaScript'in tüm davranışları bu basit eşleme ile korunmaz.

### 9.3. Önerilen komut sözleşmesi

```bash
# Konsept — mevcut CLI özelliği olduğu iddia edilmez
sutlac migrate ./Nexowire --analyze-only
```

Varsayılan olarak analiz: dosya yazma/silme, ağdan paket çekme, kurulum, build script çalıştırma, test çalıştırma veya orijinal projeyi değiştirme yok. Analiz raporu ekrana veya kullanıcı tarafından açıkça seçilen hedefe çıkarılabilir. Gerçek dönüşüm, bağımlılık indirme ve test yürütme birbirinden ayrı onaylar olmalıdır.

Migrasyon raporu için önerilen alanlar: kaynak revizyonu ve hash, araç zinciri sürümü, her modülün kaynak/hedef yolu, desteklenen semantik, dönüşüm kuralı, değişiklik özeti, bağımlılık kararları, belirsizlikler, doğrulama sonuçları, manuel inceleme listesi ve geri dönüş kaydı. Başarı sayısı yalnızca gerçekten kabul edilmiş bileşenleri kapsamalıdır.

### 9.4. Doğrulama ve AI rolü

Deterministik lexer/parser/tip analizi ve import çözümleme önceliklidir. AI karmaşık API eşlemeleri ve refactoring için öneri üretir; kendi önerisini doğrulanmış ilan edemez. Test ve compiler sonuçları bağımsız kanıt olarak kullanılır. Mevcut testlerin beklentilerini sırf yeni kod geçsin diye değiştirmek kabul edilemez. Testlerin geçmesi genel program eşdeğerliği kanıtı değildir.

Özellikle dosya sistemi, ağ, güvenlik, ödeme ve veritabanı yazma gibi yan etkili işlemlerin karşılaştırması gerçek kullanıcı verisi üzerinde çift yürütme ile yapılmamalıdır. İzole fixtures, test doubles, kayıtlı protokol girdileri ve kontrollü kabul ortamları kullanılmalıdır.

## 10. Kaşık: bağımlılık ve paket yönetimi

Bağımlılık değişimi dört yolla ele alınır: (1) doğrulanmış native karşılık, (2) API adaptörü, (3) orijinal bağımlılığı interop üzerinden koruma, (4) manuel inceleme. İsim benzerliği eşdeğerlik değildir.

| Nexowire örneği | Olası native karşılık (otomatik eşdeğer değil) |
|---|---|
| Express | Axum |
| Zod | Serde + doğrulama kütüphaneleri |
| ws | Tokio Tungstenite |
| pg | SQLx / tokio-postgres |
| MCP SDK | Rust MCP SDK |
| Node `fs` | Rust std::fs / Tokio fs |
| Node `child_process` | Rust process API |
| Node SQLite | rusqlite |

Kaşık için hedef ekosistemler: kendi registry'si, crates.io, npm, PyPI, Conan/vcpkg, NuGet, Go Modules, Maven. Bu kaynaklar aynı güvenlik, lisans, build veya runtime modeline sahip değildir. Paket yöneticisi orijinal package manager kurallarını göz ardı etmemeli.

```toml
# Önerilen, henüz kabul edilmemiş sutlac.toml örneği
[project]
name = "nexowire"
version = "2.0.0"

[dependencies.rust]
serde = "1"
tokio = "1"

[dependencies.npm]
playwright = "1"

[dependencies.python]
numpy = "2"
```

Gereksinimler: sürüm sabitleme, lockfile, checksum/bütünlük, transitive dependency grafiği, lisans ve SBOM, build script onayı, reproducible builds, offline çözümleme, platform hedefi, cache sınırları, native ABI ve runtime görünürlüğü. Paket indirme, paket kurma ve çalıştırma ayrı yetki aşamaları olmalıdır. Yeni bir bağımlılığın maliyeti ve güvenlik etkisi kullanıcıdan gizlenmemelidir.

## 11. AI-native tasarım ve token verimliliği

Kullanıcının önemli ürün hipotezi: kısa ve okunabilir bir dil, yapay zekâların aynı işi daha az kod ve tokenla gerçekleştirmesine yardımcı olabilir. Bu durum AI şirketlerinin veya kodlama ajanlarının dili tercih etmesine katkı sağlayabilir.

Bu hipotez test edilmelidir. Satır, karakter ve model tokenı farklı ölçütlerdir. Yeni bir dilin az eğitim verisine sahip olması, kısa sözdizimine rağmen daha fazla hata ve düzeltme döngüsü oluşturabilir. Yalnızca çıktı tokenlarını değil tüm görev maliyetini ölçmek gerekir.

### 11.1. Önerilen özellikler

- Kısa fakat anlamı açık sözdizimi; güçlü tip çıkarımı; gereksiz boilerplate azaltımı.
- Deterministik formatter ve sabit sembol kimlikleri.
- Makine tarafından okunabilir diagnostics; stable error codes; konum ve güvenli düzeltme önerisi.
- Fonksiyon/AST seviyesinde yapısal düzenleme ve hedefli bağlam çıkarma.
- Dil spesifikasyonunun makine tarafından okunabilir biçimi, açık örnek veri setleri ve çalıştırılabilir örnekler.
- Hata, test, performans ve maliyet geri bildirimi; AI önerisinin otomatik doğrulaması.
- İnsan görünümü ve kompakt AI görünümü; aynı semantik, kayıpsız dönüşüm.
- AI servisleri isteğe bağlı; temel compiler, migrasyon ve doğrulama işlevleri mümkün olduğunca deterministik ve çevrimdışı çalışabilmeli.

Önerilen tanılama örneği:

```json
{
  "error": "TYPE_MISMATCH",
  "line": 12,
  "expected": "int",
  "received": "string",
  "suggestion": "parse_int(value)"
}
```

Bu gerçek derleyici çıktısı değildir. Düzeltme önerisinin davranışı değiştirmediği ayrıca doğrulanmalıdır.

### 11.2. Karşılaştırmalı AI benchmark

Terazi ve Elek ile aynı görevleri Rust, C++, Python, TypeScript, Go ve Sütlaç'a uygulatma fikri. Ölçülecekler: input/output/reasoning tokenları (erişilebilir olanlar), derleme ve test hataları, tool çağrıları, yeniden deneme, ilk deneme başarı oranı, toplam görev süresi, güvenlik, çalışma performansı, bakım maliyeti. Model sürümü, tokenizer, görev zorluğu, bağlam, donanım ve kullanılan kütüphaneler raporlanmalı.

Ölçüt önerisi:

```
Başarılı görev başına token = toplam tüketilen token / kabul edilen görev sayısı
```

Başarısız görevlerin token maliyeti de toplamda bulunmalıdır. Örneğin günde 100 milyon kod çıktı tokenı ve varsayımsal %40 tasarruf, günde 40 milyon token farkı demektir. Bu sadece senaryo hesabıdır; Sütlaç'ın bu tasarrufu sağladığına veya herhangi bir şirketin bu miktarda tüketimi olduğuna dair kanıt değildir.

AI şirketlerinin benimsemesi garanti değildir. Dilin ilk denemede doğru sonuç üretmesi, güvenilir derleme, IDE/ekosistem, lisans, güvenlik, bakım ve dağıtım deneyimi belirleyici olacaktır. Kodlama ajanlarının üreteceği dil olarak benimsenme ile şirketlerin kendi model altyapılarını o dile taşıması farklı hedeflerdir.

## 12. Ekosistem, alt motorlar ve CLI

Sütlaç için Türkçe, işleviyle ilişkili ve ASCII teknik karşılığı olan alt isimler önerildi. Bunlar mevcut crate'lerin yeni adları olarak otomatik uygulanmamalıdır. Her isim, hedeflenen bileşeni ifade eder.

| Marka | Teknik ad | Uluslararası açıklama | Görev |
|---|---|---|---|
| **Fırın** | `firin` | Compiler | Lexer, parser, semantik, IR, native codegen ve derleme |
| **Kazan** | `kazan` | Universal Migration Engine | Mevcut proje ve modüllerin güvenli dönüşümü |
| **Kaşık** | `kasik` | Universal Package Manager | Manifest, registry, bağımlılık, lockfile, çözümleme |
| **Tarçın** | `tarcin` | Optimization Engine | Derleme ve çalışma zamanı optimizasyonları, CPU/GPU, boyut |
| **Pirinç** | `pirinc` | Standard Library | Temel tipler, veri yapıları, sistem ve ağ kütüphaneleri |
| **Süt** | `sut` | Optional Runtime | İhtiyaç halinde dinamik, managed ve actor servisleri |
| **Kepçe** | `kepce` | Debugger | Kaynak seviyesinde hata ayıklama ve diller arası debug |
| **Usta** | `usta` | AI Engineering Engine | AI destekli üretim, analiz, düzenleme, migrasyon önerileri |
| **Terazi** | `terazi` | Cost & Benchmark Engine | Token, allocation, RAM, CPU, binary ve doğruluk ölçümü |
| **Elek** | `elek` | Verification Engine | Tip, güvenlik, test ve davranış doğrulaması |
| **Hamur** | `hamur` | Multi-Syntax Engine | Çoklu syntax frontend ve gösterimler |
| **Köprü** | `kopru` | Interoperability Engine | FFI, ABI, harici dil ve kütüphane bağlantıları |
| **Tepsi** | `tepsi` | Build & Deployment System | Derleme orkestrasyonu, paketleme, dağıtım |
| **Ocak** | `ocak` | GPU Computing Engine | Heterojen ve paralel donanım hesaplama |
| **Tarif** | `tarif` | Language Specification | Dil kuralları, semantik sözleşmeler, dokümantasyon |
| **Mutfak** | `mutfak` | Developer Studio | LSP, IDE, çoklu görünüm, migrasyon ve geliştirici araçları |

### Komut satırı taslağı

İngilizce standart CLI fiilleri, uluslararası kullanım için varsayılan; Türkçe alt motor isimleri isteğe bağlı takma ad olabilir. Bir komutun gerçek davranışı, yetki sınırları ve çıkış kodları spesifikasyonda belirtilmelidir.

| Önerilen komut | İşlev | Sorumlu |
|---|---|---|
| `sutlac new` | Proje oluşturma | Tepsi |
| `sutlac build` | Derleme | Fırın / Tepsi |
| `sutlac run` | Çalıştırma | Fırın / Tepsi |
| `sutlac check` | Tip ve semantik kontrolü | Fırın |
| `sutlac fmt` | Biçimlendirme | Fırın / Hamur |
| `sutlac migrate` | Migrasyon | Kazan |
| `sutlac add` | Bağımlılık ekleme | Kaşık |
| `sutlac optimize` | Optimizasyon | Tarçın |
| `sutlac debug` | Hata ayıklama | Kepçe |
| `sutlac verify` | Doğrulama | Elek |
| `sutlac test` | Test | Elek |
| `sutlac cost` | Maliyet analizi | Terazi |
| `sutlac ai` | AI desteği | Usta |
| `sutlac deploy` | Dağıtım | Tepsi |
| `sutlac studio` | Geliştirme ortamı | Mutfak |

Bunlar geleceğe yönelik CLI önerileridir. Hiçbir komut bu arşiv hazırlanırken çalıştırılmadı. Eski `evo` komutları ve `.evo` kaynakları, ileride gerekirse uyumluluk takma adlarıyla desteklenebilir; breaking change politikası ayrıca belirlenmelidir.

## 13. İsim arayışından marka kimliğine

İsim arayışı birkaç tur sürdü. Başlangıçta Rust Evolution'ın bağımsızlaşmasına uygun kısa teknoloji markaları değerlendirildi; sonra kullanıcı gerçek bir kelime anlamı istedi; en sonunda Türkçe ve karakterli bir isim seçti.

| Tur | Öne çıkan isimler | Gerekçe / sonuç |
|---|---|---|
| Bağımsız teknoloji markası | EVRIK, OMNIFLECT, AXION, UNIVRA, SYNORA, NEXORA, POLYRA, AETERN, PRIMORA, OMNEX | Evrim, dönüşüm, birlik, ortak temel çağrışımı |
| Türkçe kökenli türetmeler | BIRVEN, BIRVON, BIRVIK, BIRKON, EVRIVA, BIRKAT, EVRIXA, BIRYON, BIRFORM | Bir + evren, farklı biçimlerin birleşmesi |
| Anlamı olan yabancı kelimeler | Panta, Tuto, Totum, Unum, Anew, Kune, Necto, Apto, Orbis, Flecto, Misceo | Bütünlük, yeniden başlama, uyum, birleşim |
| Doğal ve karakterli kelimeler | Vorm, Sidos, Tsugu, Lumbre, Muoto, Samle, Sopu, Cauce, Orlo, Weave, Vlecht, Forja | Biçim, bağlantı, akış, ışık, dokuma |
| Diğer kısa kelimeler | Izpi, Kide, Awen, Zubi, Luoto, Kjarni, Afl, Hazi, Kajo, Tarn, Twill, Aava, Ito | Işık, köprü, çekirdek, doğa ve güçlü nesneler |
| Türkçe | Töz, Yalın, Evren, Öz, Tını, Tüm, Yonga, Kıvılcım, Örü, Töre, Engin, Dönüş, Yek, Tin, Bütün | Gerçek kelime, yerel kimlik, teknik çağrışım |
| Nihai karar | **SÜTLAÇ** | Kullanıcının açık ve ciddi tercihi |

Önceki isim araştırmalarında bazı adayların başka yazılım veya şirket adlarıyla çakıştığı belirtilmişti. Bu arşiv bunları yeniden doğrulamaz. Sütlaç'ın marka sicili, domain, GitHub, paket kayıtları ve dosya uzantısı uygunluğu kesinleşmemiştir.

### 13.1. Nihai marka önerisi

| Alan | Önerilen kimlik |
|---|---|
| Görsel marka | **SÜTLAÇ** |
| Yazı içi marka | Sütlaç |
| ASCII teknik ad | `sutlac` |
| Kaynak uzantısı | `.stc` |
| CLI | `sutlac` |
| Proje manifesti | `sutlac.toml` |
| Kilit dosyası | `sutlac.lock` |
| Önerilen GitHub repo adı | `Naveax/Sutlac` |
| Önceki geliştirme adı | Rust Evolution |
| Kategori | Independent Programming Language & Universal Software Engineering Platform |
| Ana slogan | Simplicity Without Limits. |
| Semantik slogan | One Core. Many Forms. |
| Ürün sloganı | Less Code. More Possibilities. |
| Köken ifadesi | Born in Türkiye. Built for the world. |

İsim, Türk mutfağındaki sütlaçtan gelir. Farklı malzemelerin ortak bir bütün oluşturması, farklı programlama yaklaşımlarının ortak bir temel altında birleştirilmesi fikri için bir marka metaforudur. Markanın eğlenceli olması, mühendisliğin ciddiyetini azaltmamalıdır.

Logo yönü: toprak fırın kasesi, sütlaç yüzeyi ve kodu çağrıştıran açılı parantezlerden oluşan buhar. Basit siluet, monokrom ve küçük ikon boyutunda okunabilirlik hedeflenir. Önceki sohbet içi çizimler konsept niteliğindedir; bu dosya ayrı bir logo üretim varlığı içermez.

| Renk | HEX | Kullanım önerisi |
|---|---|---|
| Süt | `#FFF0D5` | Açık yüzey, marka vurgusu |
| Tarçın | `#A45E2C` | Ana vurgu, ikon detayları |
| Toprak | `#935B38` | Kase / ikincil marka tonu |
| Fırın | `#20242B` | Koyu tema, geliştirici arayüzü |

Görsel kimlik, kontrast ve erişilebilirlik testleri sonrasında revize edilebilir.

### 13.2. Naveax ekosistemi

```text
NAVEAX
├── NEXOWIRE — AI Execution Platform
└── SÜTLAÇ   — Universal Programming Language & Engineering Platform
```

Nexowire gerçek bilgisayarlarda görev yürütme platformu, Sütlaç yazılım üretme ve derleme platformu olarak bağımsız gelişebilir. Birinin çalışabilmesi diğerinin deneysel durumuna bağlı olmamalıdır.

## 14. Sözdizimi örnekleri

Bu bölümdeki örnekler **geleceğe yönelik tasarım taslaklarıdır**. Eski Rust Evolution'ın desteklediği alt küme ile karıştırılmamalıdır. Bütün örnekler için dil spesifikasyonu, geçerli grammar ve conformance testleri oluşturulmalıdır. `int` boyutu, overflow, `print`, import çözümleme ve üst seviye statement davranışı henüz kesinleştirilmemiştir.

### 14.1. Hello World, değişkenler ve fonksiyonlar

```text
print "Hello, World!"

name = "Sütlaç"
version = 1.0
print name, version

fn add(a int, b int) int
    return a + b
end

print add(10, 20)
```

### 14.2. Döngü ve kısa hesaplama

```text
total = 0
for i in 1..=100
    total += i
end
print total

print sum(1..=100)
```

İki örneğin hedef çıktısı 5050'dir. Kısaltılmış gösterim, eşdeğer davranışın kütüphane tarafından sağlanmasını gerektirir.

### 14.3. Record ve pattern matching

```text
record User
    name string
    age int
    active bool
end

user = User(name = "Alex", age = 25, active = true)
print user.name

fn read_config(path string) Result<Config, IOError>
    content = fs.read(path)?
    return json.decode<Config>(content)
end

match read_config("config.json")
case Ok(config)
    print config
case Err(error)
    print error.message
end
```

### 14.4. Async ve structured concurrency

```text
async fn get_data(url string)
    response = await http.get(url)
    return response.json()
end

parallel
    users = fetch_users()
    products = fetch_products()
    orders = fetch_orders()
end
```

Bu örneklerde görev iptali, hata propagation, paylaşılmış bellek, lifetime ve bağımlı görev davranışı açıkça tanımlanmalıdır. `parallel` kelimesi otomatik olarak thread-safety sağlamaz.

### 14.5. Comptime, maliyet ve GPU

```text
comptime
    buffer_size = 1024 * 1024
end
buffer = Array<u8, buffer_size>()

@zero
fn calculate(a int, b int) int
    return a * b
end

@gpu
fn compute(a, b, result)
    i = gpu.global_id()
    if i < result.length
        result[i] = a[i] * b[i]
    end
end
```

GPU bellek transferleri, buffer sınırları, bellek erişimi, donanım özellikleri ve senkronizasyon maliyetleri görünür olmalıdır.

### 14.6. Web ve sistem örnekleri

```text
import net.http
server = http.server(8080)
server.get("/")
    return "Hello from Sütlaç!"
end
server.run()
```

```text
import system
import fs
print system.cpu()
print system.memory()
files = fs.list("./")
for file in files
    print file.name
end
```

Bunlar API taslaklarıdır. Ağ ve dosya işlemlerinin yetki, hata ve platform davranışları ayrıca spesifiye edilmelidir.

## 15. Rakipler ve karşılaştırma

Daha önce anılan diller: Rust, C++, Python, Go, TypeScript, Zig, Swift, Kotlin, Nim, Julia, Mojo, V, D, Carbon, C#, Elixir. Sütlaç'ın bunların tamamından üstün olduğu varsayılmamalıdır. Her biri farklı amaçlar ve olgun ekosistemler taşır.

Aşağıdaki 0–5 tablosu önceki konuşmada kullanılan **öznel hedef karşılaştırmasının** bir özetidir. Sütlaç sütunu mevcut repo değil, varsayımsal olarak olgunlaşmış mimaridir. Puanlar benchmark veya bağımsız değerlendirme değildir.

| Alan | Rust | C++ | Python | TypeScript | Go | Sütlaç hedefi |
|---|---:|---:|---:|---:|---:|---:|
| Native sistem programlama | 5 | 5 | 2 | 2 | 3 | 5 |
| Bellek güvenliği | 5 | 2 | 4 | 4 | 5 | 5 |
| Native çalışma performansı | 5 | 5 | 2 | 3 | 4 | 5 |
| Yazım kolaylığı | 2,5 | 2 | 5 | 4,5 | 4,5 | 5 |
| GPU ve heterojen hesaplama | 4 | 5 | 4 | 2 | 2 | 5 |
| AI/data geliştirme | 3 | 4 | 5 | 3,5 | 3 | 5 |
| Web | 3,5 | 2,5 | 4 | 5 | 4,5 | 4,5 |
| Eşzamanlılık | 4 | 4 | 3 | 4 | 5 | 5 |
| Çoklu sözdizimi | 1 | 1 | 1 | 1 | 1 | 5 |
| AI token verimliliği | 3 | 2,5 | 5 | 4 | 3,5 | 5 |
| Otomatik proje migrasyonu | 2 | 1,5 | 2 | 2,5 | 2 | 5 |
| Ekosistem olgunluğu | 4,5 | 5 | 5 | 5 | 4,5 | 3 |
| Araç zinciri olgunluğu | 5 | 5 | 5 | 5 | 5 | 4 |
| Bakım kolaylığı | 4 | 3 | 4 | 4 | 4,5 | 3,5 |

Güvenlik ve native performans hedefi yalnızca uygun native/güvenli profiller ve doğrulanmış codegen için geçerlidir. Harici runtime, FFI, unsafe kaynak ve üçüncü taraf paketler farklı garantiler taşır. Bir dilin genel puanı iş yükü veya görev bağlamı olmadan mutlak üstünlük ölçüsü olamaz.

Sütlaç'ın gerçek farklılaşma alanı, ortak dil semantiği, çoklu sözdizimi, otomatik migrasyon ve AI-native araç zincirinin birlikte ve güvenilir çalışması olabilir. Yeni bir dilin en büyük dezavantajı ise eğitim verisi, kütüphane ve araç olgunluğu eksikliğidir.

## 16. Geliştirme sırası ve kabul kapıları

Bu arşivdeki kapsam çok geniştir. Hepsini aynı anda başlatmak, Nexowire için konuşulan branch ve entegrasyon karmaşıklığının çok daha büyük bir versiyonuna dönüşebilir. Aşağıdaki aşamalar önceki fikirlerin birleştirilmiş yol haritası önerisidir; tarih tahmini veya mevcut proje durumu değildir.

| Aşama | İçerik | Önerilen kabul koşulu |
|---|---|---|
| A0 — Vizyon ve mevcut durum | Bu arşiv, mevcut Rust Evolution envanteri, karar kayıtları | Mevcut ve hedef özellik ayrımı; sürüm/commit sabitleme |
| A1 — Dil temeli | Grammar, tipler, fonksiyonlar, modüller, ownership, hata modeli | Spesifikasyon + pozitif/negatif conformance testleri |
| A2 — Ortak IR | AST/HIR/MIR, kaynak eşleme, tipli semantik, effects/cost | IR doğrulama ve Rust backend eşdeğerliği |
| A3 — Fırın ve Pirinç | Native codegen, temel std, Rust ve C ABI sınırları | Derleme, runtime ve güvenlik sözleşmeleri |
| A4 — Araç zinciri | CLI, formatter, LSP, test, debugger, Terazi | Küçük gerçek projelerin geliştirilebilmesi |
| A5 — Köprü / Kaşık | İlk ekosistemler, manifest, lockfile, interop | Lisans ve runtime görünürlüğü, güvenli bağımlılık çözümü |
| A6 — Kazan başlangıcı | Salt okunur envanter, import/bağımlılık grafiği, Rust alt kümesi | Orijinal dosya korunumu, deterministik plan, eşdeğerlik raporu |
| A7 — Hamur | İlk Python/C++/TS tarzı frontend'ler | Ortak semantik ve kayıpsız görünüm testleri |
| A8 — Kazan genişleme | TypeScript ve diğer kaynak diller, hibrit modüller | Kademeli dönüşüm, test, geri dönüş, unsupported raporu |
| A9 — Usta / Terazi | AI diagnostics, yapısal düzenleme, token benchmark | Başarılı görev başına toplam maliyet ölçümü |
| A10 — Async/Server | Async, ağ, concurrency, actor servisleri | İptal, backpressure, hata, performans ve stres testleri |
| A11 — Backend genişleme | WASM; gerektiğinde bağımsız LLVM/MLIR/Cranelift | Backend bazında conformance ve güvenlik kabulü |
| A12 — Ocak | GPU, SIMD, tensor, heterojen donanım | Donanım ve sonuç doğruluğu, veri aktarım maliyeti |
| A13 — Elek ileri | Biçimsel doğrulama, sözleşmeler, fuzzing | Tanımlı güvenlik invariants ve kanıt sınırları |
| A14 — Mutfak ve Omni | IDE, çoklu görünüm, embedded, mobile, distributed | Her profil için ayrı destek ve kabul matrisi |
| A15 — Gerçek dünya | Küçük Nexowire modülleri ve başka bağımsız projeler | Diferansiyel test, performans, bakım ve güvenlik kanıtı |
| A16 — Self-hosting | Yeterli olgunlukta derleyicinin kendi dilinde geliştirilmesi | Bootstrap zinciri, reproducibility ve güvenilir referans |

Aşamalar değişebilir; ilk sırada doğrulanabilir semantik çekirdek bulunması önemlidir. Kazan'ın erken salt okunur analiz prototipi paralel geliştirilebilir ancak dönüşümün kabulü dilin semantik sözleşmelerine bağlıdır. Yeni frontend ve backend sayısı bir başarı metriği olarak tek başına kullanılmamalıdır.

### Asgari test disiplini

- Grammar ve parser fuzzing; hatalı kodun kontrollü reddi.
- Tip, ownership, borrow ve lifetime pozitif/negatif testleri.
- Codegen snapshot ve referans Rust ile diferansiyel test.
- Profil sınırı ve FFI güvenlik testleri.
- Runtime ve concurrency fault injection, race analizi.
- Import, path alias, çevrimsel bağımlılık, lockfile ve platform testleri.
- Migrasyonda salt okunur varsayılan, açık izin, orijinal hash koruma ve rollback testleri.
- Sürüm ve hedef matrisi, deterministik derleme, reproducible builds ve supply chain denetimi.
- AI önerilerinin bağımsız doğrulaması ve ölçülebilir benchmark.

## 17. Repo organizasyonu ve güvenli geçiş

Uzun vadeli kavramsal repo ağacı:

```text
Sutlac/
├── compiler/firin/
├── migration/kazan/
├── packages/kasik/
├── optimizer/tarcin/
├── std/pirinc/
├── runtime/sut/
├── debugger/kepce/
├── ai/usta/
├── analysis/terazi/
├── verification/elek/
├── syntax/hamur/
├── interop/kopru/
├── build/tepsi/
├── gpu/ocak/
├── studio/mutfak/
├── specification/tarif/
├── examples/
├── benchmarks/
├── tests/
├── docs/
├── LICENSE
└── README.md
```

Bu bir hedef yapı, mevcut Rust workspace'in anlık dizin ağacı değildir. Mevcut `evo-*` crate'lerini tek hamlede taşımak veya adlarını değiştirmek önerilmez. Önce mevcut repo envanteri, branch/PR ilişkileri, workspace bağımlılıkları, CI ve release süreçleri belirlenmelidir.

**Bu arşiv için önerilen ilk commit:** yalnızca bu Markdown dosyasını eklemek. Önerilen hedef yol `docs/SUTLAC_CONVERSATION_ARCHIVE_2026-12-03.md`, eğer mevcut repo belge düzeni farklıysa uygun konum seçilebilir. Önerilen commit mesajı:

```text
docs: archive Sutlac language vision and design discussion
```

Sonraki, ayrı ve bilinçli adımlar: marka kararını ADR olarak kaydetmek, README/roadmap güncellemesi, crate ve CLI uyumluluk stratejisi, dosya uzantısı geçiş planı, GitHub repo yeniden adlandırması. Bunlar bu arşiv commit'inin parçası değildir. Repo adı ve tarihçesi korunabilir; mevcut bağlantıların etkisi ayrıca incelenmelidir.

## 18. Açık kararlar, riskler ve anti-hedefler

| Başlık | Açık soru / risk |
|---|---|
| Dil kimliği | Bağımsız dilin semantiği ile mevcut `.evo` davranışı nasıl ilişkilendirilecek? |
| Tip sistemi | `int`, taşma, float, generics, null, dynamic ve structural type kuralları nedir? |
| Ownership | Hangi lifetime'lar çıkarılabilir? Hangi maliyetler açık olmalı? |
| Canonical syntax | Kaynak biçimi, indentation, `end`, expression syntax ve import grammar nasıl sabitlenecek? |
| IR | Mevcut lowering nasıl evrilecek? Hangi backend hangi garantileri taşıyacak? |
| Multi-syntax | Hangi dil alt kümeleri destekleniyor, hangileri gerçek dil interop gerektiriyor? |
| Runtime | ZERO/EXPLICIT/MANAGED sınırları ve profiller nasıl uygulanacak? |
| Migrasyon | Eşdeğerlik, belirsizlik, path, izin ve geri dönüş nasıl raporlanacak? |
| Bağımlılık | Çoklu paket çözümlemesi, lisans, ABI, runtime, hash ve build script güvenliği |
| AI | Eğitim verisi, araç API'si, model bağımsızlığı, token ölçümü, veri gizliliği |
| Performans | Benchmark iş yükü, referans, donanım ve kabul eşikleri |
| GPU / sürücü | Hedef desteği, SDK uyumluluğu, güvenlik ve sürücü kabulü |
| Marka | Sütlaç adı, `.stc`, alan adı, registry ve marka tescili uygunluğu |
| Proje yönetimi | Tek backlog, doğrulanmış branch birleşimi, test matrisi, sürüm politikası |
| Lisans | Mevcut lisansı inceleme ve tüm paket/FFI dağıtım koşullarını koruma |

### Anti-hedefler (yapılmaması gerekenler)

- Her dilden her özelliği rastgele eklemek; tutarsız semantik oluşturmak.
- Her mevcut programı otomatik ve kusursuz şekilde dönüştürme garantisi vermek.
- Python, JavaScript, C++ ve diğer dillerin tam davranışlarını maliyetsiz native dönüşümle aynı anda koruduğunu iddia etmek.
- Rust güvenliğini tüm FFI, unsafe kod ve bağımsız backend'lere otomatik olarak atfetmek.
- Gizli allocation, clone veya runtime ekleyip performans maliyetini saklamak.
- Az satır veya az karakteri kanıt olmadan düşük model tokenı ile eşitlemek.
- Test geçişini matematiksel genel eşdeğerlik kanıtı saymak.
- Kullanıcı onayı olmadan orijinal dosyaları değiştirmek, silmek, paket indirmek, kurmak veya çalıştırmak.
- Nexowire'ın kritik üretim bileşenlerini deneysel Sütlaç derleyicisine erken bağlamak.
- Marka değişimi sırasında mevcut git geçmişini ve test kanıtlarını yok etmek.
- Bir sonraki nesil dil olduğu için daha hızlı, daha güvenli veya AI şirketlerince tercih edildiğini önceden ilan etmek.

## 19. Resmî tanıtım taslağı

### Türkçe

**Sütlaç — Sınırsız sadelik.**

Sütlaç, insanlar, yapay zekâlar ve makineler için tasarlanan bağımsız, yeni nesil bir programlama dili ve evrensel yazılım geliştirme platformu vizyonudur. Amacı sadelik, bellek güvenliği, native performans, açık hesaplama maliyetleri ve çoklu dil birlikte çalışabilirliğini ortak bir semantik temelde birleştirmektir.

Sütlaç, geliştiricilerin tanıdıkları yazım biçimlerinden yararlanabilmesini, mevcut yazılım projelerini kademeli olarak taşıyabilmesini, olgun kütüphane ekosistemlerini yeniden kullanabilmesini ve gereksiz dil engelleri olmadan verimli uygulamalar oluşturabilmesini hedefler.

Doğruluk, şeffaflık, uyarlanabilirlik ve performans temel ilkeleridir. Dilin mevcut deneysel aşaması ile uzun vadeli hedefleri açıkça ayrılır.

**Tek çekirdek. Birçok biçim. Daha az kod. Daha fazla olasılık.**

Naveax projesi — Türkiye'de doğdu, dünya için tasarlandı.

### English (README draft)

> # Sütlaç
> ### Simplicity Without Limits.
>
> Sütlaç is an experimental, independent programming language and universal software engineering platform envisioned for humans, artificial intelligence, and machines.
>
> Its mission is to bring simplicity, memory safety, native performance, transparent computational costs, and multi-language interoperability together within a unified semantic foundation.
>
> Sütlaç aims to let developers work with familiar syntax, progressively migrate existing software projects, reuse established ecosystems, and create efficient applications without unnecessary language barriers.
>
> Built around the principles of correctness, transparency, adaptability, and performance, Sütlaç is designed to make software development more accessible to humans and more efficient for AI.
>
> Sütlaç originates from the Rust Evolution research project. Advanced features described in its vision are goals, not claims of current production readiness.
>
> **One Core. Many Forms.**
>
> **Less Code. More Possibilities.**
>
> A Naveax Project — Born in Türkiye. Built for the world.

---

## Ek A — Konuşma kronolojisi

Bu ek, konuşmanın erişilebilen kullanıcı mesajlarını yazım şekliyle korumaya çalışır. Asistan yanıtları tam metin değil, konuşma boyunca oluşan sonuçların özetidir. Baştaki ölçüm mesajlarının tamamı bu arşiv hazırlanırken kelimesi kelimesine erişilebilir değildi.

### A.01 — Nexowire'ın boyutu

**Kullanıcı isteği (özet):** GitHub reposunun, bütün bağımlılıkların ve bilgisayardaki kurulu Nexowire'ın boyutunu öğrenmek; hiçbir şey indirmemek, kurmamak, değiştirmemek veya silmemek. İlk klonlama önerisine itiraz edildi ve işlem durduruldu. Daha sonra salt okunur yöntemler kullanıldı.

**Kullanıcı sorusu (önceki bağlamdan):**

> pc de kurulu olan nexowire kaç mb ona bakabilirmisin dosylaarı ellemeden? ve o kadar mb saf kod fazlamı azmı?

**Yanıt özeti:** GitHub tree ve paket metadatasından kaynak/bağımlılık boyutu; yerel dosya boyutu ölçümünden yaklaşık 1,03 GiB toplam ve bir tam sürüm için yaklaşık 113 MiB. Kurulum boyutunun büyük kısmı Node.js runtime; eski sürümler ayrıca yer kaplıyor. Saf kod miktarı ve kalite ayrı konular. Kişisel yollar bu arşive alınmadı.

### A.02 — Nexowire iyi mi, kötü mü?

**Kullanıcı:**

> peki nexowire ı değerlendir iyi kötü ne var ne yok nasıl bişi iyimi sence berbat mı?

**Yanıt özeti:** Teknik vizyon güçlü, kapsam geniş, bakım ve entegrasyon riski yüksek. Güvenlik ve gerçek performans kanıtı olmadan kesin kalite iddiası yapılmamalı. İlk öznel değerlendirme 7,5/10 civarındaydı; ölçüm değildir.

### A.03 — Ayrıntılı repo ve kod incelemesi

**Kullanıcı:**

> peki kod seviyesinde incelemeni istiyorum en yeni branch e bakarak aşırı anormal detaylı incele basit ten detaylıya doğru özelikler neler yapabildiği vs rakipleri sonra kod seviyesinde araştırma detaylı mantıksal kod araştırması ve absürt detaylı repo incelemesi

**Yanıt özeti:** Gönderilen 3 Aralık branch'i üzerinden MCP, Agent/Hub, dosya, terminal, tarayıcı, Windows, AI Screen, Task Graph, Runbook, SQLite, CORE ve CI mimarisi ele alındı. 110 uyumluluk aracı, bazı büyük kaynak dosyaları, güvenlik ve test keşfi bulguları aktarıldı. En güncel branch'in mutlak doğrulanması ve bütün repo/test incelemesi yapılmadığı açıklandı.

### A.04 — Nexowire için dil seçimi

**Kullanıcı:**

> peki bu proje de hangi dilleri ve hangi alt temelleri kullanırdın?

**Yanıt özeti:** Rust ana native motor; TypeScript MCP, Hub ve ürün katmanı; C++ sürücü/grafik; C# ihtiyaç halinde Windows UI; SQLite/PostgreSQL, Cloudflare, TLA+ ve native API'ler. Komple yeniden yazım yerine kademeli dönüşüm önerildi.

### A.05 — Kararlı üründen sonra ikinci nesil

**Kullanıcı:**

> peki tamamen final verildikten sonra  en iyi olacak şekilde dillerin olabildiğince alanlarına göre en iyi oldukları yerden yani senin örnek yaptığın sıra gibi yapılmaya başlasa mantıklımı?
>
> ve çok detaylı şekilde düşün seçeceğin dilleri

**Yanıt özeti:** Önce mevcut Nexowire'ın güvenlik ve kararlılık kabulü; ardından protokol ve benchmark temeli, Rust Agent/CORE, Windows/grafik, ihtiyaç halinde diğer diller ve kademeli üretim geçişi. Çok fazla dil kullanmanın entegrasyon maliyeti vurgulandı.

### A.06 — Rust Evolution reposu

**Kullanıcı:**

> peki Naveax github ına gir orada Rust Evoluton mu ne öyle bir repo olması lazım bi bak ona?

**Yanıt özeti:** `Naveax/Rust-evolution` reposu deneysel dil ve Rust codegen altyapısı olarak ele alındı. OMNI vizyonu, workspace, temel dil özellikleri, performans sözleşmesi ve önceki benchmark raporları konuşuldu. Nexowire için gelecekteki deneme alanı olabileceği belirtildi.

### A.07 — Dillerin güçlü özelliklerini birleştirmek

**Kullanıcı:**

> peki rust evolution da tüm dillerin + larını alıp birleştirip rust temelli veya yeni dill temeli olarak yapılsa ve az önceki gösterdiğin gibi basit bir şekilde yazılabilir halle gelse nasıl olur?

**Yanıt özeti:** Rust safety, Python/Lua sadeliği, Zig comptime, Go concurrency, Swift/Kotlin ergonomisi, Elixir actor, Julia/Mojo hesaplama, SPARK/Lean doğrulama. Ortak semantik, ZERO/EXPLICIT/MANAGED, çoklu profil ve IR, başlangıçta Rust backend, gelecekte bağımsız backend. Çelişkili dil özelliklerinin açık sınırları olmalı.

### A.08 — Rust crate ve istediğin dil tarzıyla yazım

**Kullanıcı:**

> peki bunu rust a bir paket olarak mı neydi eklentimi örnek include rust-evoltion gibi olsa rust dili ne kadar daha kullanışlı olur?
>
> örnek yaptığın tabloda 
> 5 0 arası tabloda 
>
> ve ekstradan farklı tarzda dil yazımınada adapte olsa yani örnek C++ bilen biri yeni dil öğrenmek zorunda kalmadan yapabilmesi gibi direk normal dill kullanımı vs gibi araçlar olsa yani yazım tarzı olarakta sınır olmasa?

**Yanıt özeti:** Rust crate ve procedural macro entegrasyonu mümkün konsept; bütün Rust grammar'ını değiştiremez. Syntax Adaptation, Native Language Interop ve Semantic Translation ayrı modlar olarak önerildi. Ortak IR ve çoklu IDE görünümleri. Puanlar varsayımsal, 0–5 öznel değerlendirmeydi. Gerçek dil davranışı ve syntax görünümü ayrılmalı.

### A.09 — Bağımsız dil ve AI token tasarrufu

**Kullanıcı:**

> farklı bir dil olarak sunulsa daha mı iyi olur bence biraz daha iyi olabilir? ve EVO dediğin şey farklı bir adta alabilir orası ayrı konu ama sence bitmiş olsa çoğunlukla o dili kullanırdın dimi o kadar kısa yazma çünkü hem işini daha da kolaylaştırır hemde ailer daha kısa satır kod yazarak token tasarufu edebilir ai şirketlerin 1 incil tericihi olmaya başlayabilir bu yüzden dolayı

**Yanıt özeti:** Bağımsız dil kimliği ve Rust entegrasyonunun korunması tercih edildi. AI-native diagnostics, yapısal kod düzenleme, kompakt görünüm, benchmark ve eğitim verisi önerildi. Daha az satırın otomatik olarak daha az token veya daha düşük toplam maliyet anlamına gelmediği, AI şirketlerinin tercihi için gerçek kanıt gerektiği açıklandı.

### A.10 — Bütün projenin otomatik dönüşümü

**Kullanıcı:**

> peki birde var olan proje dosyalarını örnek bir proje var içinde kodlar var dosya yönlendirmesi filan .ts yada .rs örnek sen bu evoltuion a desen projeyi kendine uyarla örnek tüm proje dosyalarını sıra sıra uygun şekilde .evo yapıyor örnek ve içindeki yönlendirmeleri düzeltiyor bağımlılıkları çekme kendisine uygun olacak şekilde düzeltse nasıl olur?

**Yanıt özeti:** Evrensel migrasyon motoru, semantic graph, dosya/import dönüşümü, bağımlılık çözümleme, kademeli hibrit adaptasyon, AI + deterministik derleyici, test ve davranış doğrulaması. Salt okunur analiz ve orijinal dosya koruma. Daha sonra bu motora **Kazan** adı verildi.

### A.11 — Sıfırdan isim düşünme

**Kullanıcı:**

> peki bu yazılım dili araca artık nedemek istersen ne ad verirdin sıfırdan düşün

**Yanıt özeti:** EVRIK, `.evk`, One Core. Infinite Forms. gibi ilk bağımsız marka önerisi ve alternatifler.

### A.12 — Birven ve Evrik

**Kullanıcı:**

> biraz daha düşünelim mi? BİRVEN diyordun ama EVRİK te iyi bilmiyorum biraz daha düşünelim?

**Yanıt özeti:** BIRVEN (Bir + Evren), EVRIK, BIRVIK ve diğer türetmeler karşılaştırıldı. Marka çakışması ve uluslararası kullanım tartışıldı.

### A.13 — Gerçek kelime anlamı

**Kullanıcı:**

> ama bence seçtiğimiz şeyin bir kelime anlamı olmalı gibi basit gibi? ama türkçede değil yani

**Yanıt özeti:** Panta, Tuto, Totum, Anew, Unum gibi gerçek yabancı kelimeler; isim anlamı, kısa kullanım ve marka çakışmaları.

### A.14 — Sütlaç ilk kez ortaya çıkıyor

**Kullanıcı:**

> yok beğen medim bu isimleri bakmaya devam et

**Kullanıcı:**

> yoksa bak SÜTLAÇ yaparım yazılım dilinin adını ha!

**Yanıt özeti:** Vorm, Sidos, Lumbre ve diğer yeni adaylar; Sütlaç için ilk eğlenceli logo/slogan ve `.stc` komut konsepti. İsmin akılda kalıcılığı fark edildi.

### A.15 — Arayış sürüyor

**Kullanıcı:**

> tamam sen ba-kmaya devam et

**Yanıt özeti:** Izpi, Kide, Awen, Zubi, Tarn, Twill, Luoto ve başka kısa kelimeler; Sütlaç aday olarak tutuldu.

### A.16 — Türkçe isimler

**Kullanıcı:**

> Türkçe olsun bokunu çıkartalım ya

**Yanıt özeti:** Töz, Yalın, Evren gibi ciddi Türkçe adaylar ve Sütlaç/Kaşık/Kazan/Tarçın gibi tematik isimler. Türkçe marka ve ASCII teknik kullanım düşüncesi.

### A.17 — Nihai isim kararı

**Kullanıcı:**

> yok ya sütlaç olacak knk ciddiye alıyoruz ve 
>
> güzelce yap bakalım yok çok ciddiyim

**Yanıt özeti:** SÜTLAÇ ismi kabul edildi. `.stc`, `sutlac`, önerilen `Naveax/Sutlac`, logo ve renkler, sloganlar, 16 Türkçe alt motor, CLI, örnek syntax, Mutfak, Kazan, repo ağacı ve İngilizce tanıtım hazırlandı. Bunlar tasarım önerileriydi; repoda değişiklik yapılmadı.

### A.18 — Arşiv ve push isteği

**Kullanıcı:**

> tamam knk tüm konuşmamızı arşivleyelim ve bir dosya olarak rust-evolution a atayım pushlaylım şu değişiklikleri xd

**Yanıt:** Bu tek dosyalık Markdown arşivi hazırlandı. Kullanıcı isterse mevcut Rust Evolution reposuna kendi onayıyla ekleyip commit/push yapabilir. Arşiv oluşturulması tek başına repo değişikliği, dil yeniden adlandırması, kod implementasyonu veya yayınlama değildir.

## Ek B — Önceki kaynaklar ve doğrulama notları

Önceki incelemelerde adı geçen temel repo yolları (mevcut olup olmadıkları bu arşiv için yeniden kontrol edilmedi):

- [Naveax/Rust-evolution](https://github.com/Naveax/Rust-evolution)
- [Dil spesifikasyonu](https://github.com/Naveax/Rust-evolution/blob/main/docs/LANGUAGE_SPEC_V0.md)
- [OMNI Vision](https://github.com/Naveax/Rust-evolution/blob/main/docs/OMNI_VISION.md)
- [Proje durumu](https://github.com/Naveax/Rust-evolution/blob/main/docs/PROJECT_STATE.md)
- [Cargo workspace](https://github.com/Naveax/Rust-evolution/blob/main/Cargo.toml)
- [Naveax/Nexowire](https://github.com/Naveax/Nexowire)
- [İnceleme için belirtilen Nexowire branch'i](https://github.com/Naveax/Nexowire/tree/agent/nx-07-r5-pending-live-custody-review-20261203)

Tartışmada kullanılan teknik referans alanları: Rust procedural macro ve Cargo build/metadata, TypeScript Compiler API, C2Rust, CXX, PyO3, LLVM/MLIR, Windows-rs ve Microsoft IddCx/UI Automation/Graphics Capture, SQLite WAL dayanıklılığı, MCP SDK, Playwright, Tokio, Cloudflare Durable Objects ve Apple ScreenCaptureKit. Bu arşivde dış kaynaklar yeniden taranmadığı için yeni güncellik veya doğrulama iddiası yoktur. Bir sonraki teknik spesifikasyonda ilgili sürümler, resmî dokümanlar ve kaynak revizyonları ayrı ayrı sabitlenmelidir.

**Doğrulanmamış unsurlar:** tüm dil özelliklerinin implementasyonu, bütün dillerin uyumluluğu, `.stc` uzantısının uygunluğu, kesin marka tescili, token tasarruf oranı, rakiplere karşı performans, AI şirketlerinin benimsemesi, Nexowire'ın Sütlaç ile migrasyonu. Bu dosya bir vizyon/karar kaydıdır; ürünün bu hedefleri gerçekleştirdiğine dair test raporu değildir.

---

**Arşiv sonu — SÜTLAÇ / Naveax**

**İsmi eğlenceli, mühendisliği ciddi.**
