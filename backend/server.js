require('dotenv').config();
const express = require('express');
const cors = require('cors');
const mysql = require('mysql2/promise');
const { number, createGroundedAnalysis, interpretRequirement, scoreQuotation, compactContext } = require('./services/decision');
const { generateJson, isConfigured } = require('./services/gemini');

const app = express();
const PORT = process.env.PORT || 5000;

app.use(cors());
app.use(express.json());

const pool = mysql.createPool({
  host: process.env.DB_HOST || 'localhost',
  user: process.env.DB_USER || 'root',
  password: process.env.DB_PASSWORD || '',
  database: process.env.DB_NAME || 'negotia_ai',
  waitForConnections: true,
  connectionLimit: 10
});

const asyncRoute = (handler) => (req, res) => handler(req, res).catch((error) => {
  console.error(error);
  res.status(500).json({ message: 'Server error.', error: error.message });
});

app.get('/', (req, res) => res.json({ message: 'NegotiaAI API is running.' }));

app.get('/api/vendors', asyncRoute(async (req, res) => {
  const [rows] = await pool.query('SELECT * FROM vendors ORDER BY created_at DESC');
  res.json(rows);
}));

app.post('/api/vendors', asyncRoute(async (req, res) => {
  const { vendor_name, contact_person, email, phone, rating } = req.body;
  if (!vendor_name?.trim()) return res.status(400).json({ message: 'Vendor name is required.' });
  const [result] = await pool.execute(
    'INSERT INTO vendors (vendor_name, contact_person, email, phone, rating) VALUES (?, ?, ?, ?, ?)',
    [vendor_name.trim(), contact_person || null, email || null, phone || null, number(rating) || 3]
  );
  res.status(201).json({ message: 'Vendor added successfully.', id: result.insertId });
}));

app.get('/api/requirements', asyncRoute(async (req, res) => {
  const [rows] = await pool.query('SELECT * FROM requirements ORDER BY created_at DESC');
  res.json(rows);
}));

app.post('/api/requirements', asyncRoute(async (req, res) => {
  const { item_name, quantity, budget, max_delivery_days, description } = req.body;
  if (!item_name?.trim() || number(quantity) <= 0 || number(budget) <= 0 || number(max_delivery_days) <= 0) {
    return res.status(400).json({ message: 'Item, quantity, budget, and delivery limit are required.' });
  }
  const [result] = await pool.execute(
    'INSERT INTO requirements (item_name, quantity, budget, max_delivery_days, description) VALUES (?, ?, ?, ?, ?)',
    [item_name.trim(), number(quantity), number(budget), number(max_delivery_days), description || null]
  );
  res.status(201).json({ message: 'Requirement added successfully.', id: result.insertId });
}));

app.get('/api/quotations', asyncRoute(async (req, res) => {
  const [rows] = await pool.query(`
    SELECT q.*, v.vendor_name, v.rating, r.item_name, r.quantity, r.budget, r.max_delivery_days
    FROM quotations q
    JOIN vendors v ON v.id = q.vendor_id
    JOIN requirements r ON r.id = q.requirement_id
    ORDER BY q.created_at DESC
  `);
  res.json(rows);
}));

app.post('/api/quotations', asyncRoute(async (req, res) => {
  const { vendor_id, requirement_id, quoted_price, delivery_days, warranty_months, notes } = req.body;
  if (!number(vendor_id) || !number(requirement_id) || number(quoted_price) <= 0 || number(delivery_days) <= 0) {
    return res.status(400).json({ message: 'Vendor, requirement, price, and delivery days are required.' });
  }
  const [result] = await pool.execute(
    `INSERT INTO quotations (vendor_id, requirement_id, quoted_price, delivery_days, warranty_months, notes)
     VALUES (?, ?, ?, ?, ?, ?)`,
    [number(vendor_id), number(requirement_id), number(quoted_price), number(delivery_days), number(warranty_months), notes || null]
  );
  res.status(201).json({ message: 'Quotation saved successfully.', id: result.insertId });
}));

app.get('/api/dashboard', asyncRoute(async (req, res) => {
  const [[vendorCount]] = await pool.query('SELECT COUNT(*) AS count FROM vendors');
  const [[requirementCount]] = await pool.query('SELECT COUNT(*) AS count FROM requirements');
  const [[quotationCount]] = await pool.query('SELECT COUNT(*) AS count FROM quotations');
  const [[budgetCoverage]] = await pool.query(`
    SELECT ROUND(100 * SUM(q.quoted_price <= r.budget) / NULLIF(COUNT(*), 0), 0) AS percentage
    FROM quotations q JOIN requirements r ON q.requirement_id = r.id
  `);
  res.json({
    vendors: vendorCount.count,
    requirements: requirementCount.count,
    quotations: quotationCount.count,
    withinBudgetPercentage: budgetCoverage.percentage || 0
  });
}));

// This only interprets text for the reviewable requirement form; it never writes to MySQL.
app.post('/api/requirements/interpret', asyncRoute(async (req, res) => {
  if (!req.body?.text || typeof req.body.text !== 'string') return res.status(400).json({ message: 'A natural-language requirement is required.' });
  const result = await interpretRequirement(req.body.text);
  if (result.mode === 'unavailable') return res.status(503).json({ message: result.message });
  res.json(result);
}));

app.get('/api/recommendations/:requirementId', asyncRoute(async (req, res) => {
  const requirementId = number(req.params.requirementId);
  const [requirements] = await pool.execute('SELECT * FROM requirements WHERE id = ?', [requirementId]);
  if (!requirements.length) return res.status(404).json({ message: 'Requirement not found.' });
  const requirement = requirements[0];
  const [quotes] = await pool.execute(`
    SELECT q.*, v.vendor_name, v.rating, v.contact_person, v.email
    FROM quotations q JOIN vendors v ON v.id = q.vendor_id
    WHERE q.requirement_id = ?
  `, [requirementId]);
  if (!quotes.length) return res.status(404).json({ message: 'No quotations found for this requirement.' });
  const decision = await createGroundedAnalysis(requirement, quotes);
  const comparison = decision.comparison;
  const bestVendor = decision.selected;
  const cheapestVendor = [...comparison].sort((a, b) => number(a.quoted_price) - number(b.quoted_price))[0];
  const fastestVendor = [...comparison].sort((a, b) => number(a.delivery_days) - number(b.delivery_days))[0];
  res.json({
    requirement,
    recommendation: {
      bestVendor,
      cheapestVendor,
      fastestVendor,
      reason: decision.ai.explanation,
      modelNote: decision.ai.dataNotice,
      mode: decision.mode,
      warning: decision.warning,
      missingInformation: decision.ai.missingInformation,
      conflicts: decision.ai.conflicts,
      negotiationSuggestions: decision.ai.negotiationSuggestions
    },
    comparison
  });
}));

const answerSchema = {
  type: 'object',
  properties: { answer: { type: 'string' }, citedQuotationIds: { type: 'array', items: { type: 'integer' } } },
  required: ['answer', 'citedQuotationIds']
};

app.post('/api/ai/query/:requirementId', asyncRoute(async (req, res) => {
  const question = String(req.body?.question || '').trim();
  if (!question) return res.status(400).json({ message: 'Ask a question about this requirement.' });
  if (question.length > 1000) return res.status(400).json({ message: 'Please keep the question under 1,000 characters.' });
  const requirementId = number(req.params.requirementId);
  const [requirements] = await pool.execute('SELECT * FROM requirements WHERE id = ?', [requirementId]);
  if (!requirements.length) return res.status(404).json({ message: 'Requirement not found.' });
  const [quotes] = await pool.execute(`SELECT q.*, v.vendor_name, v.rating FROM quotations q JOIN vendors v ON v.id = q.vendor_id WHERE q.requirement_id = ?`, [requirementId]);
  if (!quotes.length) return res.status(404).json({ message: 'No quotations found for this requirement.' });
  if (!isConfigured()) return res.status(503).json({ message: 'Gemini is not configured. Add GEMINI_API_KEY to enable quotation Q&A.' });
  const comparison = quotes.map((q) => scoreQuotation(q, requirements[0]));
  let result;
  try {
    result = await generateJson({
      systemInstruction: 'You answer procurement questions from the supplied sealed database records only. Do not invent or estimate prices, dates, vendors, specifications, or terms. If the records do not answer the question, say that the information is not recorded. Keep the answer concise and cite only supplied quotation IDs.',
      prompt: `Question: ${question}\n\nDATA:\n${JSON.stringify(compactContext(requirements[0], comparison))}`,
      schema: answerSchema
    });
  } catch (error) {
    console.warn(`Gemini Q&A unavailable: ${error.message}`);
    return res.json({ mode: 'deterministic-fallback', answer: 'Gemini is temporarily unavailable. The transparent quotation comparison remains available; please use the stored price, delivery, rating, and warranty values shown above.', citedQuotationIds: [], dataNotice: 'No AI answer was generated because Gemini was unavailable.' });
  }
  const validIds = new Set(comparison.map((quote) => Number(quote.id)));
  const citedQuotationIds = (result.citedQuotationIds || []).map(Number).filter((id) => validIds.has(id));
  if (!result.answer || typeof result.answer !== 'string') return res.status(502).json({ message: 'Gemini returned an invalid answer.' });
  res.json({ mode: 'gemini-grounded', answer: result.answer.slice(0, 1500), citedQuotationIds, dataNotice: 'Answer is generated from the stored requirement and quotation records only.' });
}));

function generateNegotiationDraft(data) {
  const { vendorName, contactPerson, itemName, quantity, quotedPrice, targetBudget, deliveryDays, maxDeliveryDays, warrantyMonths } = data;
  const priceGap = number(quotedPrice) - number(targetBudget);
  const deliveryGap = number(deliveryDays) - number(maxDeliveryDays);
  const asks = [];
  if (priceGap > 0) asks.push(`a revision toward our target budget of ₹${Number(targetBudget).toLocaleString('en-IN')}`);
  else asks.push('your best possible commercial offer or volume discount');
  if (deliveryGap > 0) asks.push(`a delivery commitment within ${maxDeliveryDays} days`);
  else asks.push('confirmation of the stated delivery schedule');
  if (number(warrantyMonths) < 24) asks.push('an extended warranty or additional post-sale support');
  return `Subject: Request for revised commercial proposal — ${itemName}

Dear ${contactPerson || vendorName} Team,

Thank you for your quotation for ${quantity} unit(s) of ${itemName}. We appreciate your offer of ₹${Number(quotedPrice).toLocaleString('en-IN')} with delivery in ${deliveryDays} days.

As we are finalizing our procurement decision, our target budget is ₹${Number(targetBudget).toLocaleString('en-IN')} and our preferred delivery timeline is within ${maxDeliveryDays} days. Could you please review the possibility of ${asks.join(', ')}?

A revised proposal with the best possible terms will help us move the evaluation forward quickly.

Regards,
Procurement Team
NegotiaAI Decision Support System`;
}

// Database-grounded AI negotiation endpoint. The client sends IDs, not quotation facts,
// so the draft is always composed from the server's stored values.
app.post('/api/ai/negotiate', asyncRoute(async (req, res) => {
  const requirementId = number(req.body?.requirementId);
  const quotationId = number(req.body?.quotationId);
  if (!requirementId || !quotationId) return res.status(400).json({ message: 'requirementId and quotationId are required.' });
  const [requirements] = await pool.execute('SELECT * FROM requirements WHERE id = ?', [requirementId]);
  if (!requirements.length) return res.status(404).json({ message: 'Requirement not found.' });
  const [quotes] = await pool.execute(`
    SELECT q.*, v.vendor_name, v.rating, v.contact_person, v.email
    FROM quotations q JOIN vendors v ON v.id = q.vendor_id WHERE q.requirement_id = ?
  `, [requirementId]);
  const quote = quotes.find((item) => Number(item.id) === quotationId);
  if (!quote) return res.status(404).json({ message: 'Quotation not found for this requirement.' });
  const decision = await createGroundedAnalysis(requirements[0], quotes);
  const suggested = decision.ai.negotiationSuggestions.find((item) => Number(item.quotationId) === quotationId);
  const fallbackFocus = number(quote.quoted_price) > number(requirements[0].budget) ? 'price' : number(quote.delivery_days) > number(requirements[0].max_delivery_days) ? 'delivery' : 'terms';
  const focus = suggested?.focus || fallbackFocus;
  const draft = generateNegotiationDraft({
    vendorName: quote.vendor_name,
    contactPerson: quote.contact_person,
    itemName: requirements[0].item_name,
    quantity: requirements[0].quantity,
    quotedPrice: quote.quoted_price,
    targetBudget: requirements[0].budget,
    deliveryDays: quote.delivery_days,
    maxDeliveryDays: requirements[0].max_delivery_days,
    warrantyMonths: quote.warranty_months
  });
  res.json({
    message: 'Negotiation draft generated from stored quotation data.',
    mode: decision.mode,
    warning: decision.warning,
    focus,
    suggestion: suggested?.suggestion || 'Confirm commercial terms and written quotation inclusions before approval.',
    draft
  });
}));

app.post('/api/negotiate', asyncRoute(async (req, res) => {
  const required = ['vendorName', 'itemName', 'quantity', 'quotedPrice', 'targetBudget', 'deliveryDays', 'maxDeliveryDays'];
  const missing = required.filter((field) => req.body[field] === undefined || req.body[field] === '');
  if (missing.length) return res.status(400).json({ message: `Missing fields: ${missing.join(', ')}` });
  const draft = generateNegotiationDraft(req.body);
  res.json({ message: 'Negotiation draft generated.', mode: 'template-assist', draft });
}));

app.use((req, res) => res.status(404).json({ message: 'Route not found.' }));
app.listen(PORT, () => console.log(`NegotiaAI API running at http://localhost:${PORT}`));
