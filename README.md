# SmartHome Kiosk – Home Assistant eklentisi

Bu eklenti, SmartHome Kiosk Android uygulamasının çalıştığı duvar tabletini Home Assistant'a cihaz olarak ekler.

## Kurulum

1. `custom_components/smarthome_kiosk` klasörünü HA'daki `config/custom_components/` altına kopyalayın.
2. Home Assistant'ı yeniden başlatın.
3. **Ayarlar > Cihazlar ve hizmetler > Entegrasyon ekle > SmartHome Kiosk** yolunu izleyin.
4. Tabletin IP adresini, portu (`2323`) ve şifreyi girin. Bu bilgiler tablette **Ayarlar > Home Assistant** bölümünde, uzaktan kontrol açıkken görünür.

Tablete webhook adresini eklenti kendisi yazar. Tablette ayrıca bir ayar yapmanız gerekmez.

## Varlıklar

| Varlık | Tür | Açıklama |
|---|---|---|
| Ekran | switch | Ekranı açar ya da karartır |
| Ekran koruyucu | switch | Ekran koruyucuyu açar ya da kapatır |
| Parlaklık | number | 0–100 |
| Pil | sensor | Yüzde; tabletten anlık bildirilir |
| IP adresi | sensor | Tanılama |
| Şarj | binary_sensor | Şarj oluyor mu |
| Hareket | binary_sensor | Tablet kamerası hareket görünce 30 sn açık kalır |
| Sayfayı yenile | button | |
| Sayfa adresi | text | Değiştirilince tablet yeni sayfayı açar |

Tabletten gelen her olay ayrıca `smarthome_kiosk_event` olayı olarak tetiklenir. Olayın `event` alanı `battery`, `motion` ya da `screen` olur.

## Akıllı priz ile şarj

Otomasyonu arayüzden kurabilirsiniz. Tetikleyici olarak **Sayısal durum** seçin: `sensor.<tablet>_pil` 20'nin altına düşünce prizi açsın, 80'in üstüne çıkınca kapatsın.

## Testler

```
pip install pytest-homeassistant-custom-component
pytest
```

Testler Linux'ta (HA'nın çalıştığı ortamda) doğrudan çalışır.
