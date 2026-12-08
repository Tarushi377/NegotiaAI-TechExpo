const { generateJson, isConfigured } = require('./gemini');

const reasonLabels = {
  price_within_budget: 'fits the approved budget',
  delivery_within_limit: 'meets the delivery deadline',
  strong_rating: 'has a strong stored vendor rating',
  extended_warranty: 'offers an extended warranty',
  lowest_price: 'has the lowest stored quotation price',
  fastest_delivery: 'has the fastest stored delivery commitment',
  requirement_notes_alignment: 'has quotation notes relevant to the stated requirement'
};
const allowedReasons = Object.keys(reasonLabels);
const allowedFocus = ['price', 'delivery', 'warranty', 'terms'];

function number(value) { return Number(value || 0); }

function scoreQuotation(q, requirement) {
  const price = number(q.quoted_price);
  const budget = number(requirement.budget);
  const delivery = number(q.delivery_days);
  const limit = number(requirement.max_delivery_days);
  const rating = number(q.rating);
  const warranty = number(q.warranty_months);
  const withinBudget = price <= budget;
  const withinDelivery = delivery <= limit;
  const priceScore = withinBudget ? 42 + Math.min(8, ((budget - price) / Math.max(budget, 1)) * 100) : Math.max(0, 42 - ((price - budget) / budget) * 100);
  const deliveryScore = withinDelivery ? 25 + Math.min(5, ((limit - delivery) / Math.max(limit, 1)) * 20) : Math.max(0, 25 - ((delivery - limit) / limit) * 50);
  const ratingScore = Math.min(20, rating * 4);
  const warrantyScore = Math.min(10, warranty / 3.6);
  return {
    ...q,
    withinBudget,
    withinDelivery,
    budgetGap: budget - price,
    deliveryGap: limit - delivery,
    score: Number(Math.max(0, Math.min(100, priceScore + deliveryScore + ratingScore + warrantyScore)).toFixed(1))
  };
}

function compactContext(requirement, comparison) {
  return {
    requirement: {
      id: requirement.id,
      itemName: requirement.item_name,
      quantity: number(requirement.quantity),
      budget: number(requirement.budget),
      maxDeliveryDays: number(requirement.max_delivery_days),
      description: requirement.description || ''
    },
    quotations: comparison.map((q) => ({
      quotationId: q.id,
      vendorId: q.vendor_id,
      vendorName: q.vendor_name,
      quotedPrice: number(q.quoted_price),
      deliveryDays: number(q.delivery_days),
      warrantyMonths: number(q.warranty_months),
      rating: number(q.rating),
      notes: q.notes || '',
      withinBudget: q.withinBudget,
      withinDelivery: q.withinDelivery,
      transparentScore: q.score
    }))
  };
}

function buildFlags(requirement, comparison) {
  const allMeetBudget = comparison.some((q) => q.withinBudget);
  const allMeetDelivery = comparison.some((q) => q.withinDelivery);
  const description = (requirement.description || '').trim();
  const missingInformation = [];
  if (!description) missingInformation.push('No technical specifications, preferred brand, or mandatory quality criteria were recorded.');
  if (comparison.some((q) => !q.notes)) missingInformation.push('One or more quotations have no notes, so inclusions and commercial terms should be confirmed.');
  const conflicts = [];
  if (!allMeetBudget) conflicts.push('No stored quotation meets the approved budget.');
  if (!allMeetDelivery) conflicts.push('No stored quotation meets the delivery deadline.');
  const cheapest = [...comparison].sort((a, b) => number(a.quoted_price) - number(b.quoted_price))[0];
  const fastest = [...comparison].sort((a, b) => number(a.delivery_days) - number(b.delivery_days))[0];
  if (cheapest?.id !== fastest?.id) conflicts.push('The lowest-price and fastest-delivery options are different vendors, so there is a price-versus-speed trade-off.');
  return { missingInformation, conflicts };
}

function fallbackDecision(comparison) {
  const eligible = comparison.filter((q) => q.withinBudget && q.withinDelivery);
  const selected = (eligible.length ? eligible : comparison)[0];
  const reasons = [];
  if (selected.withinBudget) reasons.push('price_within_budget');
  if (selected.withinDelivery) reasons.push('delivery_within_limit');
  if (number(selected.rating) >= 4.5) reasons.push('strong_rating');
  if (number(selected.warranty_months) >= 24) reasons.push('extended_warranty');
  return { recommendedVendorId: selected.vendor_id, reasonCodes: reasons, negotiationFocus: [] };
}

function analysisSchema() {
  return {
    type: 'object',
    properties: {
      recommendedVendorId: { type: 'integer' },
      reasonCodes: { type: 'array', items: { type: 'string' } },
      negotiationFocus: {
        type: 'array',
        items: {
          type: 'object',
          properties: { quotationId: { type: 'integer' }, focus: { type: 'string' } },
          required: ['quotationId', 'focus']
        }
      }
    },
    required: ['recommendedVendorId', 'reasonCodes', 'negotiationFocus']
  };
}

function validateModelDecision(raw, comparison) {
  const fallback = fallbackDecision(comparison);
  const byVendorId = new Map(comparison.map((q) => [Number(q.vendor_id), q]));
  const eligible = comparison.filter((q) => q.withinBudget && q.withinDelivery);
  let selected = byVendorId.get(Number(raw?.recommendedVendorId));
  // A semantic preference may choose among compliant vendors, but Gemini cannot bypass hard limits.
  if (!selected || (eligible.length && !eligible.some((q) => q.id === selected.id))) selected = fallback.recommendedVendorId && byVendorId.get(Number(fallback.recommendedVendorId));
  const cheapest = [...comparison].sort((a, b) => number(a.quoted_price) - number(b.quoted_price))[0];
  const fastest = [...comparison].sort((a, b) => number(a.delivery_days) - number(b.delivery_days))[0];
  const reasonCodes = (raw?.reasonCodes || []).filter((code) => {
    if (!allowedReasons.includes(code)) return false;
    if (code === 'price_within_budget') return selected.withinBudget;
    if (code === 'delivery_within_limit') return selected.withinDelivery;
    if (code === 'strong_rating') return number(selected.rating) >= 4.5;
    if (code === 'extended_warranty') return number(selected.warranty_months) >= 24;
    if (code === 'lowest_price') return selected.id === cheapest.id;
    if (code === 'fastest_delivery') return selected.id === fastest.id;
    if (code === 'requirement_notes_alignment') return Boolean(selected.notes);
    return false;
  });
  const focus = (raw?.negotiationFocus || [])
    .filter((item) => comparison.some((q) => q.id === Number(item.quotationId)) && allowedFocus.includes(item.focus))
    .slice(0, 4);
  return { recommendedVendorId: selected.vendor_id, reasonCodes: reasonCodes.length ? reasonCodes : fallback.reasonCodes, negotiationFocus: focus };
}

function explanationFor(selected, reasonCodes) {
  const phrases = reasonCodes.map((code) => reasonLabels[code]).filter(Boolean);
  if (!phrases.length) return `${selected.vendor_name} is the strongest stored option after the transparent price, delivery, rating, and warranty comparison.`;
  return `${selected.vendor_name} is recommended because it ${phrases.join(', ')}.`;
}

function negotiateSuggestion(quote, requirement, focus) {
  if (focus === 'price') return `Ask ${quote.vendor_name} to revise the commercial offer toward the recorded budget of ₹${number(requirement.budget).toLocaleString('en-IN')}.`;
  if (focus === 'delivery') return `Ask ${quote.vendor_name} to confirm or improve delivery to the recorded limit of ${number(requirement.max_delivery_days)} days.`;
  if (focus === 'warranty') return `Ask ${quote.vendor_name} to confirm the ${number(quote.warranty_months)}-month warranty and consider extended post-sale support.`;
  return `Ask ${quote.vendor_name} to confirm quotation inclusions, exclusions, payment terms, and implementation support in writing.`;
}

async function createGroundedAnalysis(requirement, quotes) {
  const comparison = quotes.map((q) => scoreQuotation(q, requirement)).sort((a, b) => b.score - a.score);
  const context = compactContext(requirement, comparison);
  let raw = null;
  let mode = 'deterministic-fallback';
  let warning = isConfigured() ? 'Gemini was unavailable; the transparent scoring fallback was used.' : 'Gemini is not configured; the transparent scoring fallback was used.';
  if (isConfigured()) {
    try {
      raw = await generateJson({
        systemInstruction: 'You are NegotiaAI, a procurement decision-support assistant. Use only the supplied JSON records. Do not invent vendors, prices, dates, brands, quality claims, terms, or facts. Select only an existing vendorId. Hard constraints are budget and maximum delivery days: if any quotation meets both, choose only among those. Return identifiers and permitted tags only, never prose.',
        prompt: `Analyse this sealed procurement dataset. Prefer the requirement description and quotation notes only as qualitative tie-breakers among hard-constraint-compliant offers. Allowed reasonCodes: ${allowedReasons.join(', ')}. Allowed negotiation focus: ${allowedFocus.join(', ')}.\n\nDATA:\n${JSON.stringify(context)}`,
        schema: analysisSchema()
      });
      mode = 'gemini-grounded';
      warning = null;
    } catch (error) {
      console.warn(`Gemini analysis fallback: ${error.message}`);
    }
  }
  const ai = validateModelDecision(raw, comparison);
  const selected = comparison.find((q) => Number(q.vendor_id) === Number(ai.recommendedVendorId)) || comparison[0];
  const flags = buildFlags(requirement, comparison);
  return {
    comparison,
    selected,
    mode,
    warning,
    ai: {
      explanation: explanationFor(selected, ai.reasonCodes),
      missingInformation: flags.missingInformation,
      conflicts: flags.conflicts,
      negotiationSuggestions: ai.negotiationFocus.map((item) => {
        const quote = comparison.find((q) => q.id === Number(item.quotationId));
        return { quotationId: quote.id, vendorName: quote.vendor_name, focus: item.focus, suggestion: negotiateSuggestion(quote, requirement, item.focus) };
      }),
      dataNotice: 'AI output is restricted to stored records and validated before display. Final approval remains with the procurement user.'
    }
  };
}

const requirementSchema = {
  type: 'object',
  properties: {
    item_name: { type: 'string', nullable: true }, quantity: { type: 'integer', nullable: true }, budget: { type: 'number', nullable: true },
    max_delivery_days: { type: 'integer', nullable: true }, description: { type: 'string', nullable: true },
    missing_fields: { type: 'array', items: { type: 'string' } }, conflicts: { type: 'array', items: { type: 'string' } }
  },
  required: ['item_name', 'quantity', 'budget', 'max_delivery_days', 'description', 'missing_fields', 'conflicts']
};

async function interpretRequirement(text) {
  if (!text?.trim()) throw new Error('A requirement description is required.');
  if (!isConfigured()) return { mode: 'unavailable', message: 'Add GEMINI_API_KEY to use requirement interpretation.' };
  const parsed = await generateJson({
    systemInstruction: 'Extract purchasing requirements only from the user text. Never infer or invent a quantity, budget, delivery limit, brand, or technical specification. Use null for values not explicitly stated. Put preferred brands and mandatory specifications into description. Return JSON only.',
    prompt: `User requirement:\n${text.trim()}`,
    schema: requirementSchema
  });
  return { mode: 'gemini-grounded', requirement: parsed };
}

module.exports = { number, scoreQuotation, createGroundedAnalysis, interpretRequirement, compactContext, buildFlags, negotiateSuggestion };
