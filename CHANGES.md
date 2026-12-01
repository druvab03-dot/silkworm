# CHANGES.md — Seric AI Enhancements (Phases 6–12)

Base commit (`origin/main`): `55d298248ba99466ae4dac8732afe76068fed68b`

---

## 1. Files Added & Modified

### Added Files
- `farm_management/harvest_rules.py` — Disease-aware harvest & market advice rule engine (Phase 6)
- `farm_management/data/harvest_rules.json` — Declarative harvest advice rules in EN/KN/HI (`verified: false`) (Phase 6)
- `farm_management/advice_v2_views.py` — `HarvestAdviceV2View` (`api/farm/harvest-advice-v2/`) (Phase 6)
- `farm_management/test_harvest_advice_v2.py` — Tests for Phase 6
- `market_prices/forecast.py` — Pure-`numpy` 7-day price forecast + backtest MAE engine (Phase 7)
- `market_prices/forecast_views.py` — `PriceForecastView` (`api/market/forecast/`) (Phase 7)
- `market_prices/test_forecast.py` — Tests for Phase 7
- `disease_detection/migrations/0002_diseasereport_latitude_diseasereport_longitude_and_more.py` — Nullable geo fields on `DiseaseReport` (Phase 8)
- `disease_detection/outbreak.py` — Geotagging signal + anonymised outbreak aggregation (Phase 8)
- `disease_detection/outbreak_views.py` — `OutbreakSummaryView` (`api/disease/outbreak-summary/`) (Phase 8)
- `disease_detection/test_outbreak.py` — Tests for Phase 8
- `frontend/outbreak.html` — Anonymised Leaflet + OpenStreetMap outbreak map (Phase 8)
- `farm_management/data/rearing_roadmap.json` — Stage-to-harvest rearing roadmap JSON in EN/KN/HI (`verified: false`) (Phase 9)
- `farm_management/rearing_guide_views.py` — `RearingGuideV2View` (`api/farm/rearing-guide/`) (Phase 9)
- `farm_management/test_rearing_guide_v2.py` — Tests for Phase 9
- `frontend/rearing_guide.html` — Stage-to-harvest roadmap page with Today marker & daily/upcoming reminders (Phase 9)
- `knowledge_base/chatbot_kb.json` — 50-entry offline trilingual knowledge base (`verified: false`) (Phase 10)
- `chatbot/offline_matcher.py` — Pure-Python + `numpy` TF-IDF & keyword matcher (Phase 10)
- `chatbot/v2_views.py` — `ChatbotAskView` and `ChatbotQuestionsView` (Phase 10)
- `chatbot/v2_urls.py` — Routes for `api/chatbot/` (Phase 10)
- `chatbot/test_offline_chatbot.py` — Tests for Phase 10
- `frontend/static/js/chatbot.js` — Shared floating offline chatbot widget (Phase 10)
- `scripts/check_translations.py` — Trilingual audit script (Phase 11)
- `db.sqlite3.backup` — Database backup prior to Phase 8 migration (ignored by `.gitignore`)
- `CHANGES.md` — This summary file (Phase 12)

### Modified Files
- `silkworm_project/settings.py` — Added `MIN_PRICE_HISTORY_DAYS`, `OUTBREAK_WINDOW_DAYS`, `OUTBREAK_MIN_COUNT`, `CHATBOT_MIN_SCORE`
- `silkworm_project/urls.py` — Mounted `api/chatbot/` -> `chatbot.v2_urls`
- `disease_detection/models.py` — Added nullable `village_or_taluk`, `latitude`, `longitude` to `DiseaseReport`
- `disease_detection/apps.py` — Connected `outbreak.connect_signals()` in `ready()`
- `disease_detection/v2_views.py` — Populates geotag on `DiseaseReport` creation & optional `village_or_taluk` in response
- `disease_detection/urls.py` — Registered `outbreak-summary/`
- `farm_management/urls.py` — Registered `harvest-advice-v2/` and `rearing-guide/`
- `market_prices/urls.py` — Registered `forecast/`
- `frontend/js/api.js` — Added `getHarvestAdviceV2API`, `getPriceForecastAPI`, `getOutbreakSummaryAPI`, `getRearingGuideV2API`
- `frontend/js/translations.js` — Added EN/KN/HI keys for Phases 6–11
- `frontend/farm.html` — Added Disease-Aware Harvest Advice card, link to `rearing_guide.html`, and `chatbot.js`
- `frontend/market.html` — Added 7-Day Price Forecast chart/MAE card and `chatbot.js`
- `frontend/dashboard.html` — Added `#nearby-outbreak-alert` banner and `chatbot.js`
- `frontend/detect.html` — Included `chatbot.js`
- `frontend/treatment.html` — Included `chatbot.js`
- `TRANSLATION_REVIEW.md` — Logged all new EN/KN/HI strings for native-speaker review

---

## 2. New Endpoints

| Endpoint | Method | Auth | Purpose |
|---|---|---|---|
| `/api/farm/harvest-advice-v2/` | `GET` | `IsAuthenticated` | Disease-aware harvest & net-price market advice (`?lang=&schedule_id=`) |
| `/api/market/forecast/` | `GET` | `IsAuthenticated` | 7-day price forecast + backtest MAE (`?market_id=&cocoon_type=&lang=`) |
| `/api/disease/outbreak-summary/` | `GET` | `IsAuthenticated` | Anonymised village/taluk diseased counts & nearby alert (`?lang=`) |
| `/api/farm/rearing-guide/` | `GET` | `AllowAny` | Stage-to-harvest roadmap, Today marker, daily/upcoming reminders (`?stage=&batch_start_date=&lang=`) |
| `/api/chatbot/ask/` | `POST` | `AllowAny` | Offline TF-IDF/keyword Q&A (`{message, lang}`) |
| `/api/chatbot/questions/` | `GET` | `AllowAny` | Suggested question chips (`?lang=`) |

---

## 3. New Migrations

- `disease_detection/migrations/0002_diseasereport_latitude_diseasereport_longitude_and_more.py`
  - Adds nullable `latitude` (`FloatField`), `longitude` (`FloatField`), and `village_or_taluk` (`CharField`) to `DiseaseReport`.

---

## 4. New Settings (in `silkworm_project/settings.py`)

| Setting | Default | Purpose |
|---|---|---|
| `MIN_PRICE_HISTORY_DAYS` | `14` | Minimum stored daily price records required before forecasting |
| `OUTBREAK_WINDOW_DAYS` | `30` | Rolling window (days) for diseased detection aggregation |
| `OUTBREAK_MIN_COUNT` | `3` | Minimum diseased reports per area to display (privacy threshold) |
| `CHATBOT_MIN_SCORE` | `0.15` | Minimum similarity score before returning fallback + top 3 suggestions |

---

## 5. Run Instructions

1. **Activate your Python virtual environment** (with Django, DRF, SimpleJWT, PyTorch, Pillow, numpy, requests installed).
2. **Apply migrations** (after ensuring `db.sqlite3.backup` exists):
   ```bash
   python manage.py migrate
   ```
3. **Run checks and tests**:
   ```bash
   python manage.py check
   python manage.py test
   ```
4. **Start Django backend**:
   ```bash
   python manage.py runserver
   ```
5. **Start frontend static server** (in a second terminal):
   ```bash
   cd frontend
   python -m http.server 5500
   ```
   Open `http://127.0.0.1:5500/index.html`.

---

## 6. JSON Content Files Needing Sericulture Officer Review (`"verified": false`)

- `disease_detection/data/precautions.json`
- `farm_management/data/harvest_rules.json`
- `farm_management/data/rearing_guide.json`
- `farm_management/data/rearing_roadmap.json`
- `chatbot/data/kb.json`
- `knowledge_base/chatbot_kb.json`
