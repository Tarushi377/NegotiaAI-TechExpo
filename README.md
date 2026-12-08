# NegotiaAI — Vendor Intelligence & Negotiation Assistant

A full-stack academic prototype that helps a procurement team:
- register vendors and business requirements
- store vendor quotations
- compare price, delivery, rating, and warranty
- rank vendors transparently with a weighted scoring model
- create a negotiation email draft for human review
- display a decision dashboard with charts

## Tech stack
React + Vite, Node.js, Express.js, MySQL, Chart.js, Axios, Postman.

## What makes this expo-ready
- Clean procurement dashboard
- Transparent recommendation score instead of a black-box decision
- Vendor comparison table and visual analytics
- Gemini-backed requirement interpretation, quotation analysis, Q&A, and negotiation strategy
- A working deterministic fallback whenever the LLM is unavailable

## Prerequisites
- Node.js 18+ and npm
- MySQL Server + MySQL Workbench

## 1. Database setup
1. Open MySQL Workbench.
2. Open `backend/database.sql`.
3. Execute the whole script.

## 2. Backend setup
Open a terminal in `backend`:

```bash
npm install
```

Copy `.env.example` to `.env`, then edit the MySQL password and add a Google AI Studio key:

```env
DB_PASSWORD=your_mysql_password
GEMINI_API_KEY=your_google_ai_studio_key
```

`GEMINI_API_KEY` is read only by Express. It is never sent to Vite/React or committed to source control. `GEMINI_MODEL` defaults to `gemini-3.5-flash-lite` and can be overridden in `.env` if that model is not enabled for your key.

Start it:

```bash
npm run dev
```

Backend runs at `http://localhost:5000`.

## 3. Frontend setup
Open a second terminal in `frontend`:

```bash
npm install
npm run dev
```

Open the address printed by Vite, usually `http://localhost:5173`.

## Demo flow for expo
1. Start MySQL, backend, and frontend.
2. On the dashboard, select the seeded Laptop Procurement requirement.
3. Click **Analyze quotations**.
4. Explain the selected recommendation, score, and trade-offs.
5. Click **Generate negotiation draft**.
6. Add a vendor/requirement/quotation live to demonstrate CRUD.

## LLM decision workflow

1. The user can describe a purchase in natural language. Gemini extracts only explicitly stated fields into the requirement form; the user reviews those fields before anything is stored.
2. The backend reads the selected requirement and its quotations directly from MySQL. It calculates the existing transparent price, delivery, rating, and warranty score.
3. Only this sealed, server-created dataset is sent to Gemini. Gemini returns JSON identifiers and approved decision tags—not free-form quotation facts.
4. The backend validates every vendor and quotation ID. If any vendor meets both budget and delivery limits, Gemini may choose only from those compliant offers. The backend generates displayed explanations and negotiation wording from database values, so it cannot display invented prices, dates, or vendor details.
5. The UI shows the recommendation, transparent comparison, missing-information checks, conflicts, negotiation suggestions, and grounded Q&A. A procurement user makes the final decision.

If Gemini has no key, times out, or returns an invalid response, analysis and negotiation automatically use the transparent deterministic fallback. Requirement interpretation and quotation Q&A clearly report that Gemini is unavailable instead of fabricating an answer.

## Gemini API endpoints

- `POST /api/requirements/interpret` — converts natural-language requirement text into reviewable form fields; never writes to the database.
- `GET /api/recommendations/:requirementId` — scores quotations, invokes grounded Gemini analysis when available, and always returns a safe fallback.
- `POST /api/ai/negotiate` — accepts `requirementId` and `quotationId`, re-reads data from MySQL, and creates a grounded negotiation draft.
- `POST /api/ai/query/:requirementId` — answers a quotation question using only the selected requirement's stored data.

## API endpoints
- GET/POST `/api/vendors`
- GET/POST `/api/requirements`
- GET/POST `/api/quotations`
- GET `/api/dashboard`
- GET `/api/recommendations/:requirementId`
- POST `/api/negotiate`

## Verification scenarios

1. With the seeded Laptop requirement, run **Analyze quotations**. The recommendation must show only a listed vendor, exact stored values, and a Gemini-grounded badge when configured.
2. Remove `GEMINI_API_KEY` and restart the backend. Analysis and negotiation must still work with a “transparent fallback” notice; the form interpreter and Q&A must say that Gemini is unavailable.
3. Enter “Need 50 Dell or Lenovo laptops, 16 GB RAM, within ₹25 lakh, delivered in 10 days,” then choose **Fill form with Gemini**. Check the fields before saving; missing information must remain blank or be flagged, never invented.
4. Add an over-budget or late quotation. It must appear in the comparison, but cannot be selected while at least one quotation satisfies both hard constraints.
5. Ask “Which vendor is fastest and what is the trade-off?” in the Q&A panel. Confirm every answer reference belongs to the visible quotation list.
6. Test an invalid requirement ID, missing quote ID, empty question, and an invalid API key; the API returns a clear validation/error response and the dashboard remains usable.

## Notes
This is an academic decision-support prototype. A human procurement user approves all vendor decisions and sends any negotiation email manually.
