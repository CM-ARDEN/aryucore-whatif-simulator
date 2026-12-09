# ARYU | "Ne Olursa Ne Olur?" (What-If) Kârlılık ve Nakit Akışı Simülatörü

İşletmelerin fiyat değişimi, müşteri hacmi dalgalanmaları ve maliyet artışları karşısındaki finansal dayanıklılığını test eden, sıfır sunucu depolamalı karar destek simülatörü.

## Özellikler
- **Aylık Kâr ve Kümülatif Kasa (Runway) Simülasyonu:** Başlangıç nakit rezervine göre nakit dayanma süresi analizi.
- **2 Boyutlu Duyarlılık Matrisi (Heatmap):** Fiyat ve hacim değişim kombinasyonlarının net kâra etkisini gösteren ısı haritası.
- **Kategori Bazlı Kârlılık Kırılımı:** Hizmet ve ürün gruplarının toplam kâra katkısı.
- **Monte Carlo Olasılık Dağılımı:** 1.000 tekrarlı piyasa belirsizliği simülasyonu ile kârda kalma olasılığı.
- **Sıfır Veri Depolama:** Yüklenen Excel/CSV tabloları yalnızca tarayıcı oturumunda işlenir.

## Kurulum ve Çalıştırma
```bash
pip install -r requirements.txt
streamlit run app.py