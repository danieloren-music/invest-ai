<div dir="rtl">

# מדריך הגדרה ופריסה — Portfolio Pulse AI

המדריך הזה מפרט מה להגדיר ב־Supabase, איזה מפתח Gemini נדרש, אילו משתני סביבה שייכים ל־Vercel ואילו שייכים לשרת ה־API.

> **חשוב — נדרשת הגנת גישה לפני פריסה.** `vercel.json` מגדיר שני Vercel Services: ממשק Next.js ו־FastAPI באותו דומיין, עם `/api/*` שמנותב ל־backend. לאפליקציה אין התחברות משלה. יש להפעיל **Vercel Deployment Protection** לכל סביבה ודומיין שנגישים למשתמשים, ורק אז להגדיר `VERCEL_DEPLOYMENT_PROTECTED=true`. בלי ההגנה בפלטפורמה, ה־backend מחזיר `503`; אל תסמן את משתנה האישור כ־`true` לפני שההגנה אכן פעילה.

## אי אפשר ליצור כאן מפתחות אמיתיים

כתובות פרויקט, מפתחות API, מפתחות Supabase ו־VAPID נוצרים בחשבונות האישיים שלך. אין להעתיק מפתחות לדוגמה או ערכים מומצאים כאילו הם אמיתיים. המדריך מציין היכן להפיק כל ערך ולאן להכניס אותו. את המפתחות הפרטיים מזינים רק במסך משתני הסביבה של שירות ה־backend — לעולם לא בקוד, במסמך הזה או במשתנה שמתחיל ב־`NEXT_PUBLIC_`.

## 1. יצירת פרויקט Supabase והרצת ה־SQL

1. צור פרויקט חדש ב־[Supabase](https://supabase.com/dashboard) ושמור את סיסמת מסד הנתונים במקום סודי. הקוד הנוכחי אינו דורש את סיסמת מסד הנתונים הזו ישירות.
2. פתח בפרויקט את **SQL Editor**.
3. פתח את הקובץ [`backend/supabase/schema.sql`](./backend/supabase/schema.sql), העתק את כולו לחלון SQL Editor ולחץ **Run**.
4. ודא שנוצרו הטבלאות: `portfolio_holdings`, `news_articles`, `recommendations`, `forecast_snapshots`, `alert_events`, `alert_settings`, `watchlist` ו־`push_subscriptions`.
5. עבור אל **Authentication → Users** וצור משתמש ייעודי לעצמך. העתק את ה־UUID שלו. זה הערך עבור `SUPABASE_USER_ID`; הוא חייב להתאים למשתמש קיים משום ש־`owner_id` מפנה אל `auth.users(id)`.
6. באזור הגדרות הפרויקט העתק את **Project URL**. מצא את מפתח השרת הסודי מסוג `service_role` (או את מפתח ה־secret המקביל שמסומן לשימוש שרת בלבד) — לא את `anon`/`publishable`.

ה־SQL שבמאגר הוא סקריפט הסכימה היחיד שצריך להריץ. אין סקריפט seed נפרד: האפליקציה מוסיפה החזקות דוגמה כאשר תיק ההשקעות ריק. מדיניות RLS קיימת בסכימה, אך ה־backend משתמש במפתח service-role שעוקף RLS; הוא מסנן לפי `SUPABASE_USER_ID`. לכן יש להתייחס ל־API כאל שירות פרטי של משתמש יחיד, ולא לפרסם אותו ללא אימות.

## 2. מפתח Gemini — ניתוח חדשות והמלצות

1. פתח את [Google AI Studio — API keys](https://aistudio.google.com/api-keys) והפק מפתח לפרויקט שלך. ודא שלפרויקט יש גישה ל־Gemini API ולמכסה/חיוב הנדרשים.
2. בקוד מוגדר `GEMINI_MODEL` דרך משתנה סביבה. נכון למועד כתיבת המדריך, מדריך המודלים של Google מציג את `gemini-4-hydrogen` כברירת מחדל כללית. הגדר אותו רק אם הוא מופיע וזמין בחשבון שלך ותומך ב־`generateContent` וב־JSON structured output שבהם הקוד משתמש. אפשר לבדוק את הזמינות ב[רשימת המודלים של Gemini API](https://aistudio.google.com/api-reference/models/list-models).
3. שמור את המפתח כ־`GEMINI_API_KEY` בסביבת ה־backend בלבד. המפתח אינו דרוש ב־Vercel עבור ה־frontend.

אם לא מגדירים מפתח Gemini, הקוד משתמש בניתוח היוריסטי מקומי. נתוני Yahoo Finance ו־RSS נצרכים ללא מפתח API ייעודי של Yahoo; זמינותם והגבלותיהם תלויות בשירותים הציבוריים.

## 3. משתני סביבה ב־Vercel

ב־Vercel בחר **Add New → Project** וחבר את מאגר GitHub:

- **Root Directory:** שורש המאגר (`./`) — לא `frontend/`, כי Vercel קורא את `vercel.json` שבשורש ומשם בונה את שני השירותים.
- הגדרת `services` ב־[`vercel.json`](./vercel.json) מפנה את `frontend/` אל Next.js ואת `backend/` אל FastAPI (`app.main:app`).
- ה־rewrite של `/api/(.*)` ל־backend משאיר את נתיב `/api/...` כפי שה־FastAPI מגדיר אותו. `/health` מנותב בנפרד ל־backend; שאר הנתיבים מגיעים ל־frontend.
- ל־Python Function מוגדר `maxDuration` של 300 שניות.

ב־**Settings → Environment Variables**, הגדר את הערכים הבאים. משתנים שאינם נדרשים לפריסה דו־שירותית מקומית מסומנים בהתאם:

| שם משתנה | ערך | מתי להגדיר |
|---|---|---|
| `VERCEL_DEPLOYMENT_PROTECTED` | `true` | **רק אחרי** שהפעלת Deployment Protection בפועל ב־Vercel לכל הדומיינים/סביבות הנגישים. ללא המשתנה או כשהוא `false`, ה־API מחזיר `503`. |
| `FRONTEND_ORIGIN` | המקור המדויק, למשל `https://your-project.vercel.app`; אפשר כמה מקורות מופרדים בפסיקים | חובה; בלי נתיב, wildcard או `/` בסוף. עבור Preview הוסף רק origins מדויקים שבהם משתמשים. |
| `CRON_SECRET` | סוד אקראי של 16 תווים לפחות, אותיות/ספרות בלבד | חובה אם מפעילים את ה־Cron המוגדר; הוסף כ־Environment Variable סודי ולא כ־`NEXT_PUBLIC_*`. Vercel שולח אותו בכותרת `Authorization: Bearer ...`. |
| `SUPABASE_URL` | ה־Project URL | חובה לאחסון עמיד ב־production. |
| `SUPABASE_SERVICE_ROLE_KEY` | מפתח `service_role`/server secret | חובה לאחסון עמיד; backend בלבד וסודי. |
| `SUPABASE_USER_ID` | UUID של המשתמש הייעודי ב־Supabase Auth | חובה כש־Supabase מוגדר. |
| `GEMINI_API_KEY` | מפתח Gemini אמיתי מ־Google AI Studio | אופציונלי; בלי מפתח יש fallback היוריסטי. Backend בלבד. |
| `GEMINI_MODEL` | מזהה מודל Gemini API שתומך ב־`generateContent` וב־structured output | אופציונלי; מומלץ לאמת זמינות בחשבון. |
| `PUSH_VAPID_PUBLIC_KEY` | המפתח הציבורי מצמד VAPID | אופציונלי; נדרש ל־Web Push. |
| `PUSH_VAPID_PRIVATE_KEY` | המפתח הפרטי המתאים | אופציונלי; backend בלבד וסודי. |
| `PUSH_VAPID_SUBJECT` | כתובת קשר שלך בפורמט `mailto:...` | אופציונלי; נדרש לשילוח Push. |
| `NEXT_PUBLIC_API_URL` | לא להגדיר בפריסה דו־שירותית באותו דומיין | ה־frontend ישתמש אוטומטית ב־`/api/...` וב־rewrite. |

ליצירת סוד `CRON_SECRET`, הפק ערך אקראי של 16 תווים לפחות ושמור אותו במנהל סודות. הוסף את אותו ערך ל־Environment Variables של Vercel עבור **Production**. לאחר שינוי סוד יש לבצע Deploy מחדש כדי שה־Cron וה־Function יקראו אותו מאותו deployment.

ב־Vercel מגדירים סודות של backend באותו פרויקט משום ששירותי Vercel חולקים סביבת פרויקט, אך רק קוד ה־backend צריך לקרוא אותם. לעולם אל תשתמש בקוד frontend בערכי Supabase service-role, Gemini, `CRON_SECRET` או VAPID private. אין צורך ב־`NEXT_PUBLIC_SUPABASE_URL` או `NEXT_PUBLIC_SUPABASE_ANON_KEY`; ה־frontend לא מתחבר ישירות ל־Supabase.

## 4. משתני סביבה לשרת ה־backend

המשתנים הבאים שייכים לשירות backend מתמשך ומאובטח — לא לפרויקט ה־frontend ב־Vercel. השתמש בשמות המדויקים ובערכים שתפיק מהחשבונות שלך:

| משתנה | ערך שיש להגדיר |
|---|---|
| `APP_ENV` | `production` |
| `FRONTEND_ORIGIN` | מקור ה־Vercel המדויק, כולל `https://`; אפשר כמה מקורות מופרדים בפסיקים. |
| `VERCEL_DEPLOYMENT_PROTECTED` | `true` רק אחרי שהפעלת Deployment Protection בפלטפורמה. |
| `CRON_SECRET` | סוד אקראי של 16 תווים לפחות; נשלח ל־`/api/cron/scan` כ־Bearer token. |
| `SUPABASE_URL` | ה־Project URL שהעתקת מהגדרות Supabase. |
| `SUPABASE_SERVICE_ROLE_KEY` | מפתח `service_role`/server secret של הפרויקט. **סודי — backend בלבד.** |
| `SUPABASE_USER_ID` | UUID של המשתמש הייעודי שיצרת ב־Supabase Authentication. |
| `GEMINI_API_KEY` | מפתח Gemini שיצרת ב־Google AI Studio. **סודי — backend בלבד.** |
| `GEMINI_MODEL` | מזהה מודל זמין בחשבונך שתומך ב־`generateContent` וב־structured output, לדוגמה `gemini-4-hydrogen` אם הוא זמין. |
| `PUSH_VAPID_PUBLIC_KEY` | המפתח הציבורי מצמד VAPID שנוצר לצורך Web Push. |
| `PUSH_VAPID_PRIVATE_KEY` | המפתח הפרטי המתאים. **סודי — backend בלבד.** |
| `PUSH_VAPID_SUBJECT` | כתובת קשר אמיתית בפורמט `mailto:you@example.com`, לדוגמה כתובת התמיכה/הקשר שלך. |
| `SCAN_INTERVAL_MINUTES` | `5` או יותר עבור APScheduler במארח persistent בלבד; לא משמש לתזמון ב־Vercel. |
| `DATA_FILE` | לא נדרש כאשר Supabase מופעל. אין להסתמך על קובץ JSON מקומי לאחסון production מתמשך. |

ב־Vercel ה־APScheduler אינו מופעל בסביבות `production` ו־`preview`; כך לא נשארים threads או loops לאחר שה־Function מחזירה תשובה. בהרצה standalone הוא ממשיך לפעול כרגיל. סריקת Vercel מוגבלת לחמש כתבות חדשות לניתוח בכל invocation, ומשתמשת ב־timeouts מוגדרים ל־RSS, Yahoo Finance, Gemini ו־Web Push. התהליך עדיין מוגבל ל־300 שניות; תיק גדול או שירותים איטיים עשויים לדרוש worker מתמשך.

לשימוש ב־backend חיצוני במקום ה־service המקומי, הגדר ב־Vercel את `NEXT_PUBLIC_API_URL` ל־origin מלא ב־HTTPS של השרת, למשל `https://api.example.com` (הדוגמה אינה כתובת אמיתית). בשרת החיצוני הגדר `FRONTEND_ORIGIN` למקור המדויק של Vercel. CORS אינו מנגנון אימות — יש להגן על ה־API בנפרד.

ליצירת צמד VAPID, הרץ בטרמינל מקומי עם Node.js:

```powershell
npx --yes web-push generate-vapid-keys
```

העתק את המפתח הציבורי והפרטי למשתנים המתאימים בסביבת ה־backend בלבד. לאחר מכן פתח את האתר ב־HTTPS, אפשר התראות בדפדפן, והפעל Push דרך **Alerts → Settings → Enable push**. בלי מפתחות VAPID, התראות בתוך האפליקציה והתראות foreground עשויות לעבוד כשהדף פתוח, אך Push ברקע לא יהיה זמין. המפתח הפרטי לעולם לא נשלח לדפדפן.

### מה לא להוסיף

- אין להכניס מפתחות אמיתיים לקובץ `.env.example`, ל־`.env.local.example`, ל־GitHub, למסמך או לקוד.
- אין להוסיף סודות לשמות `NEXT_PUBLIC_*`; Next.js חושף ערכים כאלה לדפדפן.
- לא מוגדרת כרגע אינטגרציית Resend בפרויקט. מפתח Resend לא יפעיל התראות באפליקציה עד שתתווסף אינטגרציית אימייל מפורשת.

## 5. סריקות מתוזמנות, סריקה ידנית ו־Push

ה־Cron מוגדר ב־[`vercel.json`](./vercel.json) ל־`GET /api/cron/scan` פעם ביום בשעה 12:00 UTC. ה־endpoint מאמת את הכותרת `Authorization: Bearer <CRON_SECRET>` ומשיב `401` אם הסוד שגוי, או `503` אם לא הוגדר. תוכנית Vercel Hobby מוגבלת לסריקה מתוזמנת פעם ביום; תדירות של כל חמש דקות דורשת תוכנית שתומכת בכך — אפשר לשנות את ערך `schedule` ל־`*/5 * * * *` רק אם החשבון מאפשר.

הסריקה הידנית נשארת `POST /api/scan/run` ונעשית מתוך **Sync now** בממשק. התראות Push נשלחות מתוך הסריקה אם צמד VAPID מוגדר ויש subscription פעיל. בקשות API ציבוריות נשארות מוגנות על ידי Deployment Protection של הפרויקט.

### הרצה מקומית

להרצת ה־backend standalone, הגדר ערכי Supabase/Gemini בקובץ `backend/.env` (אם נדרש), ואז הרץ ב־PowerShell:

```powershell
cd backend
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

בחלון PowerShell נוסף:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/scan/run
```

### בדיקות לאחר Deploy

לאחר שהפעלת Deployment Protection, הוספת את משתני הסביבה והרצת Deploy, בדוק:

```powershell
Invoke-RestMethod https://<דומיין-הפרויקט>/health
Invoke-RestMethod -Method Post https://<דומיין-הפרויקט>/api/scan/run
Invoke-RestMethod -Method Get https://<דומיין-הפרויקט>/api/cron/scan -Headers @{ Authorization = 'Bearer <CRON_SECRET>' }
```

הבדיקה הידנית של Cron צריכה לעבור את Deployment Protection של הדומיין (למשל באמצעות session מאומת בדפדפן או מנגנון ה־bypass של Vercel), בנוסף ל־`CRON_SECRET`. סריקה יזומה דרך הממשק עוברת דרך אותו דומיין מוגן.

## מקורות רשמיים

- [Google AI Studio — יצירת מפתח Gemini](https://aistudio.google.com/api-keys)
- [Google AI Studio — מודלים זמינים](https://aistudio.google.com/api-reference/models/list-models)
- [Google AI Studio — המודלים העדכניים](https://aistudio.google.com/docs/latest-model?hl=en)
- [Supabase Dashboard](https://supabase.com/dashboard)

</div>
