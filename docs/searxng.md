# SearXNG: açarsız çox motorlu axtarış

`scripts/searx_search.py` sorğuları yerli [SearXNG](https://github.com/searxng/searxng) nüsxəsi vasitəsilə bir neçə axtarış motoruna (Yandex, Bing, DuckDuckGo, Naver və s.) verir. API açarı lazım deyil.

## Quraşdırma: bir əmr

```bash
python3 /yol/verified-research/scripts/searxng_setup.py
```

Adətən bunu agent özü ilk araşdırmada işlədir. Skript ayarları `~/.config/verified-research/searxng/settings.yml`-ə yazır (təsadüfi `secret_key` ilə); Docker varsa aşağıdakı konteyneri qurur, yoxdursa SearXNG-ni GitHub-dan yükləyib `~/.local/share/verified-research/searxng/venv`-də quraşdırır (Windows-da `%LOCALAPPDATA%`) və fon prosesi kimi işə salır. İmtina: `VERIFIED_RESEARCH_SEARXNG=off`. Plugin hər Claude Code seansının əvvəlində dayanmış `searxng` konteynerini özü başladır (`scripts/searxng_autostart.py`; heç nə quraşdırmır).

## Quraşdırma (Docker, əl ilə)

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
docker run -d --name searxng --restart unless-stopped -p 127.0.0.1:8888:8080 \
  -v "$PWD/settings.yml:/etc/searxng/settings.yml:ro" searxng/searxng
```

`--restart unless-stopped`: Docker işləyəndə SearXNG kompüter yenidən açıldıqdan sonra da özü başlayır (Docker Desktop-da "Start Docker Desktop when you sign in" açıq olsun).

**Hər araşdırmada avtomatik işləməsi üçün heç nə yazmaq lazım deyil:** skript `http://127.0.0.1:8888`-i özü yoxlayır. SearXNG başqa ünvandadırsa, ya iş qovluğunun `.env`-inə `SEARXNG_URL=...` yazın, ya da onu mühit dəyişəni kimi təyin edin (məsələn, `~/.zshrc` və ya `~/.bashrc`-də `export SEARXNG_URL=http://...`).

Yoxlama: `python3 /yol/verified-research/scripts/searx_search.py --check` ("SearXNG işləyir: ..." çıxmalıdır).

Docker-də işləyib-işləmədiyini görmək: `docker ps --filter name=searxng`; dayanıbsa: `docker start searxng`.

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
