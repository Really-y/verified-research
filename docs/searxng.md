# SearXNG: açarsız çox motorlu axtarış

`scripts/searx_search.py` sorğuları yerli [SearXNG](https://github.com/searxng/searxng) nüsxəsi vasitəsilə bir neçə axtarış motoruna (Yandex, Bing, DuckDuckGo, Naver və s.) verir. API açarı lazım deyil.

## Quraşdırma (Docker, ən sadə)

```bash
mkdir -p ~/searxng && cd ~/searxng
cat > settings.yml <<'YML'
use_default_settings: true
server:
  bind_address: "0.0.0.0"
  secret_key: "BURAYA-TƏSADÜFİ-UZUN-SƏTİR"   # python3 -c "import secrets;print(secrets.token_hex(32))"
  limiter: false
  image_proxy: false
search:
  formats: [html, json]      # json mütləqdir
  safe_search: 1
engines:
  - name: yandex
    disabled: false
  - name: mojeek
    inactive: false
    disabled: false
  - name: marginalia
    disabled: false
  - name: 360search
    disabled: false
YML
docker run -d --name searxng -p 127.0.0.1:8888:8080 \
  -v "$PWD/settings.yml:/etc/searxng/settings.yml:ro" searxng/searxng
```

İş qovluğundakı `.env`-ə yazın: `SEARXNG_URL=http://127.0.0.1:8888`

Yoxlama: `python3 /yol/verified-research/scripts/searx_search.py "test" --out /tmp/t.json`

## Ölçülmüş nəticələr (2026-11-29, bulud serverindən)

Eyni sorğu, hər motor ayrıca, nəticənin hansı motordan gəldiyi yoxlanılmaqla:

| Motor | Vəziyyət | Yalnız bu motorun tapdığı domenlər (az / ru / en sorğu) |
|---|---|---|
| Yandex | işləyir | 11 / 14 / 12 |
| Naver | işləyir | 9 / 5 / 13 |
| Bing | işləyir | 3 / 10 / 9 |
| DuckDuckGo | işləyir | 4 / 9 / 2 |
| 360search | qismən | – / 4 / – |
| Google, Brave, Mojeek, Marginalia, Yep, Presearch, Sogou | bloklandı (CAPTCHA, 429, access denied) | |

4 sorğu (3 dil) × 4 motor: 184 unikal URL, 131 domen; yalnız 2 URL birdən çox motorda çıxdı.
Bulud IP-ləri daha tez bloklanır; ev/ofis bağlantısında Brave, Mojeek və Marginalia çox güman işləyir.

## Qaydalar və məhdudiyyətlər

- SearXNG motorların adi nəticə səhifələrini oxuyur. Motorların istifadə şərtləri avtomatik sorğunu çox vaxt qadağan edir: aşağı və orta həcmdə istifadə edin. Skript sorğular arasında gözləyir (`--delay`, defolt 1,5 s) və bloklanan motoru həmin işləmədə atlayır.
- Söndürülmüş motor adı ilə istənəndə SearXNG onu səssizcə defolt motorlarla əvəz edir. Skript buna görə hər nəticənin `engines` sahəsini yoxlayır və başqa motordan gələni qəbul etmir.
- Wikipedia motoru `contact_url` tələb edir; şəxsi məlumat yazmamaq üçün söndürülü saxlanılıb (Wikipedia birbaşa API ilə istifadə olunur).
- `ahmia` (.onion axtarışı) Tor tələb edir; ayrıca, istəyə bağlı qat kimi planlaşdırılıb (`docs/deep-research-design.md`).
