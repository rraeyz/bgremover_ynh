# bgremover_ynh

YunoHost paketi — **AI destekli arkaplan kaldırıcı**.

## Özellikler

- 4 yapay zeka modeli: BiRefNet, BRIA RMBG, ISNet, U²Net
- Gerçek zamanlı model durumu göstergesi
- Before/After clip-path kaydırıcısı
- Alpha matting (ince saç detayları) desteği
- Arka plan rengi değiştirici
- Tamamen bellek içi işleme — disk'e yazma yok
- Responsive tasarım, SEO optimizasyonu

## Kurulum

```bash
yunohost app install https://github.com/rraeyz/bgremover_ynh
```

YunoHost admin panelinden de kurulabilir:  
**Uygulamalar → Uygulama Kur → URL ile Kur**

## Gereksinimler

- YunoHost >= 11.2
- Docker (kurulu değilse otomatik kurulur)
- RAM: kurulum sırasında 2 GB, çalışırken 6 GB
- Disk: ~3 GB (AI model ağırlıkları dahil)

## Notlar

- AI modelleri ilk başlatmada otomatik indirilir (~1.5 GB)
- Model önbelleği kaldırma işleminde **korunur** (gereksiz tekrar indirmeyi önler)
- Manuel önbellek silme: `sudo rm -rf /home/yunohost.app/bgremover`

## Lisans

MIT — [İdris Avlar](https://rraeyz.me)
