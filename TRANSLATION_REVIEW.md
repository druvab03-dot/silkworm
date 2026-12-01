# TRANSLATION_REVIEW.md
# New user-facing strings needing expert KN/HI review.
# Format: phase | key | EN | KN (machine) | HI (machine)

## Phase 1 — detect-v2 / pipeline

| Phase | Key | EN | KN | HI |
|---|---|---|---|---|
| 1 | model_unavailable | AI model could not be loaded on this computer | ಈ ಕಂಪ್ಯೂಟರ್‌ನಲ್ಲಿ AI ಮಾಡೆಲ್ ಅನ್ನು ಲೋಡ್ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ | इस कंप्यूटर पर AI मॉडल लोड नहीं किया जा सका |
| 1 | retake_prompt | Please retake the photo — the image is too blurry, dark, or small. | ದಯವಿಟ್ಟು ಫೋಟೋ ಮತ್ತೆ ತೆಗೆಯಿರಿ — ಚಿತ್ರ ತುಂಬಾ ಮಸುಕು, ಕತ್ತಲೆ ಅಥವಾ ಚಿಕ್ಕದಾಗಿದೆ. | कृपया फ़ोटो फिर से लें — छवि बहुत धुंधली, अंधेरी या छोटी है। |
| 1 | not_silkworm | No silkworm detected in the image. Please upload a silkworm photo. | ಚಿತ್ರದಲ್ಲಿ ರೇಷ್ಮೆ ಹುಳು ಕಂಡುಬಂದಿಲ್ಲ. ದಯವಿಟ್ಟು ರೇಷ್ಮೆ ಹುಳದ ಫೋಟೋ ಅಪ್ಲೋಡ್ ಮಾಡಿ. | छवि में कोई रेशमकीट नहीं मिला। कृपया रेशमकीट की फ़ोटो अपलोड करें। |

## Phase 2 — Auto disease + precautions

| Phase | Key | EN | KN | HI |
|---|---|---|---|---|
| 2 | confirm_symptoms | 🔍 Confirm with symptoms (Optional) | 🔍 ಲಕ್ಷಣಗಳೊಂದಿಗೆ ದೃಢೀಕರಿಸಿ (ಐಚ್ಛಿಕ) | 🔍 लक्षणों से पुष्टि करें (वैकल्पिक) |
| 2 | confirm_symptoms_sub | Select any visible symptoms to refine this diagnosis: | ರೋಗನಿರ್ಣಯವನ್ನು ಸುಧಾರಿಸಲು ಗೋಚರಿಸುವ ಲಕ್ಷಣಗಳನ್ನು ಆಯ್ಕೆಮಾಡಿ: | निदान को और सटीक करने के लिए दिखाई देने वाले लक्षण चुनें: |
| 2 | possible_disease_title | ⚠️ Possible Disease (Not Confirmed): | ⚠️ ಸಂಭಾವ್ಯ ರೋಗ (ದೃಢಪಟ್ಟಿಲ್ಲ): | ⚠️ संभावित रोग (पुष्टि नहीं हुई): |
| 2 | alternatives_label | Other possibilities: | ಇತರ ಸಾಧ್ಯತೆಗಳು: | अन्य संभावनाएं: |
| 2 | precautions_label | 🛡️ Recommended Precautions: | 🛡️ ಶಿಫಾರಸು ಮಾಡಲಾದ ಮುನ್ನೆಚ್ಚರಿಕೆಗಳು: | 🛡️ अनुशंसित सावधानियां: |
| 2 | disclaimer_text | ⚠️ Possible diagnosis, not confirmed. Consult your sericulture officer. | ⚠️ ಸಾಧ್ಯವಿರುವ ರೋಗನಿರ್ಣಯ, ದೃಢಪಟ್ಟಿಲ್ಲ. ನಿಮ್ಮ ರೇಷ್ಮೆ ಅಧಿಕಾರಿಯನ್ನು ಸಂಪರ್ಕಿಸಿ. | ⚠️ संभावित निदान, पुष्टि नहीं हुई। अपने रेशम अधिकारी से परामर्श करें। |
| 2 | retake_label | 📷 Please retake photo | 📷 ದಯವಿಟ್ಟು ಫೋಟೋ ಮತ್ತೆ ತೆಗೆಯಿರಿ | 📷 कृपया फ़ोटो फिर से लें |
| 2 | refine_btn | 🔍 Update Diagnosis with Symptoms | 🔍 ಲಕ್ಷಣಗಳೊಂದಿಗೆ ರೋಗನಿರ್ಣಯ ನವೀಕರಿಸಿ | 🔍 लक्षणों के साथ निदान अपडेट करें |

## Phase 3 — Retake + not_silkworm states

| Phase | Key | EN | KN | HI |
|---|---|---|---|---|
| 3 | retake_btn | 📷 Retake | 📷 ಮರುಚಿತ್ರೀಕರಿಸಿ | 📷 दोबारा लें |
| 3 | not_silkworm_title | 🔍 Not a Silkworm | 🔍 ರೇಷ್ಮೆ ಹುಳು ಅಲ್ಲ | 🔍 रेशमकीट नहीं है |
| 3 | choose_another_photo | 🖼️ Choose another photo | 🖼️ ಮತ್ತೊಂದು ಫೋಟೋ ಆಯ್ಕೆಮಾಡಿ | 🖼️ दूसरी फ़ोटो चुनें |
| 3 | tips_label | 💡 Helpful Tips: | 💡 ಸಹಾಯಕ ಸಲಹೆಗಳು: | 💡 उपयोगी सुझाव: |
| 3 | conf_retake_msg | Confidence is low. Please retake the photo for an accurate diagnosis. | ವಿಶ್ವಾಸಾರ್ಹತೆ ಕಡಿಮೆಯಾಗಿದೆ. ನಿಖರ ರೋಗನಿರ್ಣಯಕ್ಕಾಗಿ ದಯವಿಟ್ಟು ಫೋಟೋ ಮತ್ತೆ ತೆಗೆಯಿರಿ. | विश्वसनीयता कम है। सटीक निदान के लिए कृपया फ़ोटो फिर से लें। |

## Phase 6 — Disease-aware harvest advice

| Phase | Key | EN | KN | HI |
|---|---|---|---|---|
| 6 | farm_disease_advice_title | 🩺 Disease-Aware Harvest Advice | 🩺 ರೋಗ-ಆಧಾರಿತ ಕೊಯ್ಲು ಸಲಹೆ | 🩺 रोग-आधारित कटाई सलाह |
| 6 | farm_advice_unverified | Not expert-verified — Consult your sericulture officer | ತಜ್ಞರಿಂದ ಪರಿಶೀಲಿಸಲ್ಪಟ್ಟಿಲ್ಲ — ನಿಮ್ಮ ರೇಷ್ಮೆ ಅಧಿಕಾರಿಯನ್ನು ಸಂಪರ್ಕಿಸಿ | विशेषज्ञ द्वारा सत्यापित नहीं — अपने रेशम अधिकारी से परामर्श करें |
| 6 | farm_advice_loading | Loading advice... | ಸಲಹೆ ಲೋಡ್ ಆಗುತ್ತಿದೆ... | सलाह लोड हो रही है... |
| 6 | farm_advice_error | Could not load harvest advice right now. | ಈಗ ಕೊಯ್ಲು ಸಲಹೆಯನ್ನು ಲೋಡ್ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. | अभी कटाई सलाह लोड नहीं हो सकी। |
| 6 | farm_advice_no_batches | No active batches yet. Add a batch above to see disease-aware harvest advice. | ಇನ್ನೂ ಸಕ್ರಿಯ ತಂಡಗಳಿಲ್ಲ. ರೋಗ-ಆಧಾರಿತ ಕೊಯ್ಲು ಸಲಹೆ ನೋಡಲು ಮೇಲೆ ತಂಡವನ್ನು ಸೇರಿಸಿ. | अभी कोई सक्रिय बैच नहीं है। रोग-आधारित कटाई सलाह देखने के लिए ऊपर एक बैच जोड़ें। |
| 6 | farm_advice_no_detection | No recent detection scan found. Scan a photo on Detect Disease for tailored advice. | ಇತ್ತೀಚಿನ ರೋಗ ಪತ್ತೆ ಸ್ಕ್ಯಾನ್ ಕಂಡುಬಂದಿಲ್ಲ. ಸೂಕ್ತ ಸಲಹೆಗಾಗಿ ರೋಗ ಪತ್ತೆ ಪುಟದಲ್ಲಿ ಫೋಟೋ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ. | कोई हालिया रोग पहचान स्कैन नहीं मिला। सटीक सलाह के लिए रोग पहचान पृष्ठ पर फ़ोटो स्कैन करें। |
| 6 | farm_advice_scan_link | Go to Detect Disease | ರೋಗ ಪತ್ತೆ ಪುಟಕ್ಕೆ ಹೋಗಿ | रोग पहचान पर जाएं |
| 6 | farm_advice_status_diseased | ⚠️ Latest scan: Disease detected | ⚠️ ಇತ್ತೀಚಿನ ಸ್ಕ್ಯಾನ್: ರೋಗ ಪತ್ತೆಯಾಗಿದೆ | ⚠️ नवीनतम स्कैन: रोग पाया गया |
| 6 | farm_advice_status_healthy | ✅ Latest scan: Healthy | ✅ ಇತ್ತೀಚಿನ ಸ್ಕ್ಯಾನ್: ಆರೋಗ್ಯಕರ | ✅ नवीनतम स्कैन: स्वस्थ |
| 6 | farm_advice_status_none | ℹ️ No recent detection | ℹ️ ಇತ್ತೀಚಿನ ಪತ್ತೆ ಇಲ್ಲ | ℹ️ कोई हालिया पहचान नहीं |
| 6 | farm_advice_market_heading | Top Market Ranking | ಪ್ರಮುಖ ಮಾರುಕಟ್ಟೆ ಶ್ರೇಣಿ | शीर्ष बाज़ार रैंकिंग |
| 6 | farm_advice_net_price | Net | ನಿವ್ವಳ | शुद्ध |
| 6 | farm_advice_km | km | ಕಿ.ಮೀ | किमी |
| 6 | harvest_rules_disclaimer | Rule-based advisory only (not expert-verified). Consult your local sericulture extension officer before harvesting or selling a diseased batch. | ನಿಯಮ-ಆಧಾರಿತ ಸಲಹೆ ಮಾತ್ರ (ತಜ್ಞರಿಂದ ಪರಿಶೀಲಿಸಲ್ಪಟ್ಟಿಲ್ಲ). ರೋಗಪೀಡಿತ ತಂಡವನ್ನು ಕೊಯ್ಲು ಮಾಡುವ ಅಥವಾ ಮಾರಾಟ ಮಾಡುವ ಮೊದಲು ನಿಮ್ಮ ಸ್ಥಳೀಯ ರೇಷ್ಮೆ ವಿಸ್ತರಣಾ ಅಧಿಕಾರಿಯನ್ನು ಸಂಪರ್ಕಿಸಿ. | केवल नियम-आधारित सलाह (विशेषज्ञ द्वारा सत्यापित नहीं)। रोगग्रस्त बैच की कटाई या बिक्री से पहले अपने स्थानीय रेशम विस्तार अधिकारी से परामर्श करें। |

## Phase 7 — 7-day price forecast

| Phase | Key | EN | KN | HI |
|---|---|---|---|---|
| 7 | market_forecast_title | 🔮 7-Day Price Forecast | 🔮 7 ದಿನಗಳ ಬೆಲೆ ಮುನ್ಸೂಚನೆ | 🔮 7 दिन का भाव पूर्वानुमान |
| 7 | market_forecast_method | Method | ವಿಧಾನ | विधि |
| 7 | market_forecast_mae | Backtest MAE | ಬ್ಯಾಕ್‌ಟೆಸ್ಟ್ MAE | बैकटेस्ट MAE |
| 7 | market_forecast_points | History days used | ಬಳಸಿದ ಇತಿಹಾಸ ದಿನಗಳು | उपयोग किए गए इतिहास के दिन |
| 7 | market_forecast_method_moving_average | Moving Average | ಚಲಿಸುವ ಸರಾಸರಿ | मूविंग एवरेज |
| 7 | market_forecast_method_linear_trend | Linear Trend | ರೇಖೀಯ ಪ್ರವೃತ್ತಿ | रैखिक प्रवृत्ति |
| 7 | market_forecast_method_exponential_smoothing | Exponential Smoothing | ಘಾತೀಯ ಮೃದುಗೊಳಿಸುವಿಕೆ | एक्सपोनेंशियल स्मूथिंग |
| 7 | market_forecast_history_legend | Stored History | ಸಂಗ್ರಹಿಸಿದ ಇತಿಹಾಸ | संग्रहीत इतिहास |
| 7 | market_forecast_predicted_legend | 7-Day Forecast | 7 ದಿನಗಳ ಮುನ್ಸೂಚನೆ | 7 दिन का पूर्वानुमान |
| 7 | market_forecast_best_title | 🌟 Best Predicted Market & Day (Travel-Adjusted) | 🌟 ಉತ್ತಮ ಅಂದಾಜು ಮಾರುಕಟ್ಟೆ ಮತ್ತು ದಿನ (ಪ್ರಯಾಣ-ಹೊಂದಾಣಿಕೆ) | 🌟 सर्वोत्तम अनुमानित बाज़ार और दिन (यात्रा-समायोजित) |
| 7 | market_forecast_best_line | {market} on {date} — Est. ₹{price}/kg | {date} ರಂದು {market} — ಅಂದಾಜು ₹{price}/ಕೆಜಿ | {date} को {market} — अनुमानित ₹{price}/किग्रा |
| 7 | market_forecast_best_net | Net est. ₹{net}/kg ({km} km away) | ನಿವ್ವಳ ಅಂದಾಜು ₹{net}/ಕೆಜಿ ({km} ಕಿ.ಮೀ ದೂರ) | शुद्ध अनुमान ₹{net}/किग्रा ({km} किमी दूर) |
| 7 | forecast_not_enough_history | Not enough price history to forecast yet (need at least {min_days} days, found {count}). | ಮುನ್ಸೂಚನೆ ನೀಡಲು ಸಾಕಷ್ಟು ಬೆಲೆ ಇತಿಹಾಸ ಇನ್ನೂ ಲಭ್ಯವಿಲ್ಲ (ಕನಿಷ್ಠ {min_days} ದಿನಗಳು ಅಗತ್ಯ, {count} ದಿನಗಳು ಮಾತ್ರ ಇವೆ). | पूर्वानुमान के लिए अभी पर्याप्त भाव इतिहास उपलब्ध नहीं है (कम से कम {min_days} दिन आवश्यक हैं, {count} दिन मिले)। |
| 7 | forecast_disclaimer | Statistical estimate from stored history only; actual market prices may vary. | ಸಂಗ್ರಹಿಸಿದ ಇತಿಹಾಸದಿಂದ ಮಾತ್ರ ಅಂಕಿಅಂಶಗಳ ಅಂದಾಜು; ನಿಜವಾದ ಮಾರುಕಟ್ಟೆ ಬೆಲೆಗಳು ಬದಲಾಗಬಹುದು. | केवल संग्रहीत इतिहास से सांख्यिकीय अनुमान; वास्तविक बाज़ार भाव भिन्न हो सकते हैं। |

## Phase 8 — Anonymised outbreak map

| Phase | Key | EN | KN | HI |
|---|---|---|---|---|
| 8 | outbreak_title | 🗺️ Community Disease Outbreak Map | 🗺️ ಸಮುದಾಯ ರೋಗ ಪ್ರಕೋಪ ನಕ್ಷೆ | 🗺️ सामुदायिक रोग प्रकोप मानचित्र |
| 8 | outbreak_privacy_title | 🔒 Privacy Protected | 🔒 ಗೌಪ್ಯತೆ ರಕ್ಷಿತ | 🔒 गोपनीयता सुरक्षित |
| 8 | outbreak_privacy_notice | Only anonymised village/taluk totals (3+ reports in the last 30 days) are shown. No farmer names or exact locations are ever displayed. | ಕಳೆದ 30 ದಿನಗಳಲ್ಲಿ 3+ ವರದಿಗಳಿರುವ ಗ್ರಾಮ/ತಾಲೂಕು ಅನಾಮಧೇಯ ಒಟ್ಟು ಸಂಖ್ಯೆಗಳನ್ನು ಮಾತ್ರ ತೋರಿಸಲಾಗಿದೆ. ಯಾವುದೇ ರೈತರ ಹೆಸರು ಅಥವಾ ನಿಖರ ಸ್ಥಳವನ್ನು ಎಂದಿಗೂ ತೋರಿಸಲಾಗುವುದಿಲ್ಲ. | पिछले 30 दिनों में 3+ रिपोर्ट वाले अनाम गाँव/तालुका के कुल आँकड़े ही दिखाए जाते हैं। किसी भी किसान का नाम या सटीक स्थान कभी नहीं दिखाया जाता। |
| 8 | outbreak_th_area | Village / Taluk | ಗ್ರಾಮ / ತಾಲೂಕು | गाँव / तालुका |
| 8 | outbreak_th_count | Diseased Reports | ರೋಗ ವರದಿಗಳು | रोग रिपोर्ट |
| 8 | outbreak_th_intensity | Intensity | ತೀವ್ರತೆ | तीव्रता |
| 8 | outbreak_intensity_low | Low | ಕಡಿಮೆ | कम |
| 8 | outbreak_intensity_medium | Medium | ಮಧ್ಯಮ | मध्यम |
| 8 | outbreak_intensity_high | High | ಅಧಿಕ | उच्च |
| 8 | outbreak_loading | Loading outbreak map... | ಪ್ರಕೋಪ ನಕ್ಷೆ ಲೋಡ್ ಆಗುತ್ತಿದೆ... | प्रकोप मानचित्र लोड हो रहा है... |
| 8 | outbreak_error | Could not load outbreak data right now. | ಈಗ ಪ್ರಕೋಪ ಮಾಹಿತಿಯನ್ನು ಲೋಡ್ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. | अभी प्रकोप डेटा लोड नहीं हो सका। |
| 8 | outbreak_none | No village or taluk currently meets the minimum threshold for outbreak display. | ಪ್ರಕೋಪ ಪ್ರದರ್ಶನಕ್ಕಾಗಿ ಕನಿಷ್ಠ ಮಿತಿಯನ್ನು ತಲುಪಿದ ಯಾವುದೇ ಗ್ರಾಮ ಅಥವಾ ತಾಲೂಕು ಪ್ರಸ್ತುತ ಇಲ್ಲ. | प्रकोप प्रदर्शन के लिए न्यूनतम सीमा को पूरा करने वाला कोई गाँव या तालुका अभी नहीं है। |
| 8 | outbreak_nearby_alert | ⚠️ Disease outbreak reported in your area ({areas}). Inspect your rearing trays and check the outbreak map. | ⚠️ ನಿಮ್ಮ ಪ್ರದೇಶದಲ್ಲಿ ({areas}) ರೋಗ ಪ್ರಕೋಪ ವರದಿಯಾಗಿದೆ. ನಿಮ್ಮ ಸಾಕಾಣಿಕೆ ತಟ್ಟೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ ಮತ್ತು ಪ್ರಕೋಪ ನಕ್ಷೆಯನ್ನು ನೋಡಿ. | ⚠️ आपके क्षेत्र ({areas}) में रोग प्रकोप की सूचना मिली है। अपनी पालन ट्रे की जाँच करें और प्रकोप मानचित्र देखें। |
| 8 | outbreak_view_map | 🗺️ View Outbreak Map | 🗺️ ಪ್ರಕೋಪ ನಕ್ಷೆ ನೋಡಿ | 🗺️ प्रकोप मानचित्र देखें |

## Phase 9 — Rearing roadmap (stage to harvest)

| Phase | Key | EN | KN | HI |
|---|---|---|---|---|
| 9 | rg_title | 🧭 Rearing Roadmap (Stage to Harvest) | 🧭 ಸಾಕಾಣಿಕೆ ಮಾರ್ಗನಕ್ಷೆ (ಹಂತದಿಂದ ಕೊಯ್ಲಿಗೆ) | 🧭 पालन रोडमैप (चरण से कटाई तक) |
| 9 | rg_stage_label | Starting Stage | ಪ್ರಾರಂಭದ ಹಂತ | प्रारंभिक चरण |
| 9 | rg_start_date_label | Batch Start Date | ತಂಡದ ಪ್ರಾರಂಭ ದಿನಾಂಕ | बैच प्रारंभ तिथि |
| 9 | rg_load_btn | Show Roadmap | ಮಾರ್ಗನಕ್ಷೆ ತೋರಿಸಿ | रोडमैप दिखाएं |
| 9 | rg_today_badge | TODAY | ಇಂದು | आज |
| 9 | rg_day_label | Day | ದಿನ | दिन |
| 9 | rg_daily_title | 📅 Today's Task Reminders | 📅 ಇಂದಿನ ಕಾರ್ಯ ಜ್ಞಾಪನೆಗಳು | 📅 आज के कार्य अनुस्मारक |
| 9 | rg_upcoming_title | ⏭️ Upcoming Stage Reminders | ⏭️ ಮುಂಬರುವ ಹಂತದ ಜ್ಞಾಪನೆಗಳು | ⏭️ आगामी चरण अनुस्मारक |
| 9 | rg_feeding_label | Feeding | ಆಹಾರ | भोजन |
| 9 | rg_cleaning_label | Bed Cleaning | ಹಾಸಿಗೆ ಸ್ವಚ್ಛತೆ | बिस्तर सफाई |
| 9 | rg_disease_check_label | Disease Check | ರೋಗ ತಪಾಸಣೆ | रोग जांच |
| 9 | rg_disinfection_label | Disinfection | ಸೋಂಕುನಿವಾರಣೆ | कीटाणुशोधन |
| 9 | rg_dos_label | Do's | ಮಾಡಬೇಕಾದ್ದು | क्या करें |
| 9 | rg_donts_label | Don'ts | ಮಾಡಬಾರದ್ದು | क्या न करें |
| 9 | rg_risks_label | Common Risks | ಸಾಮಾನ್ಯ ಅಪಾಯಗಳು | सामान्य जोखिम |
| 9 | rg_link_btn | 🧭 Stage-to-Harvest Roadmap | 🧭 ಹಂತದಿಂದ ಕೊಯ್ಲು ಮಾರ್ಗನಕ್ಷೆ | 🧭 चरण-से-कटाई रोडमैप |

## Phase 10 & 11 — Offline Chatbot & Audit Fixes (NEEDS NATIVE-SPEAKER REVIEW)

### `frontend/js/translations.js` & `frontend/rearing_guide.html`
| Phase | Key | EN | KN (needs native review) | HI (needs native review) |
|---|---|---|---|---|
| 11 | rg_per_day | /day | /ದಿನ | /दिन |
| 11 | chatbot_error | Error connecting to offline assistant. | ಆಫ್‌ಲೈನ್ ಸಹಾಯಕರಿಗೆ ಸಂಪರ್ಕಿಸಲು ದೋಷ. | ऑफ़लाइन सहायक से जुड़ने में त्रुटि। |
| 12 | unidentified_disease | Diseased. Specific disease not identified. | ರೋಗಪೀಡಿತ. ನಿರ್ದಿಷ್ಟ ರೋಗ ಗುರುತಿಸಲಾಗಿಲ್ಲ. | रोगग्रस्त। विशिष्ट रोग की पहचान नहीं हुई। |

### `frontend/static/js/chatbot.js`
| Phase | Key | EN | KN (needs native review) | HI (needs native review) |
|---|---|---|---|---|
| 10 | ui_title | 💬 Seric AI Assistant | 💬 ಸೆರಿಕ್ AI ಸಹಾಯಕ | 💬 सेरिक AI सहायक |
| 10 | ui_placeholder | Ask a sericulture question... | ರೇಷ್ಮೆ ಕೃಷಿ ಪ್ರಶ್ನೆ ಕೇಳಿ... | रेशमकीट पालन प्रश्न पूछें... |
| 10 | ui_send | Send | ಕಳುಹಿಸಿ | भेजें |

### JSON Content Files (all entries `verified: false`, needs native-speaker & agronomy review)
- `farm_management/data/harvest_rules.json`: 6 rules + disclaimer (`en`, `kn`, `hi`)
- `farm_management/data/rearing_roadmap.json`: 8 stages × 9 fields + disclaimer (`en`, `kn`, `hi`)
- `knowledge_base/chatbot_kb.json`: 50 entries × (question, keywords, answer) (`en`, `kn`, `hi`)







