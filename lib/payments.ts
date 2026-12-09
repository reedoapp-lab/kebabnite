import Stripe from 'stripe';
import {
  MENU_ITEMS,
  RECOMMENDED_UPSELLS,
  WEEKDAY_SPECIALS,
  WEEKEND_SPECIAL,
  TODAYS_CHEF_PICKS,
  CUSTOM_SUPPER_PRICE,
} from '../src/data/menuData';

/**
 * Server-side payment logic shared by the Express dev/prod server (server.ts)
 * and the Vercel functions in api/payments/.
 *
 * The browser never decides what a customer pays. The basket is re-priced here
 * from the menu catalogue, and the PaymentIntent is created for that total.
 */

export class PaymentError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export type OrderKind = 'delivery' | 'collection';

const DELIVERY_FEE_PENCE = 250; // £2.50, matches CheckoutModal
const PLATFORM_FEE_RATE = 0.05; // 5% online ordering & platform fee
const MAX_LINES = 50;
const MAX_QTY = 50;
const WEEKEND_DAYS = ['friday', 'saturday', 'sunday'];

let stripeClient: Stripe | null = null;

function getStripe(): Stripe {
  const key = process.env.STRIPE_SECRET_KEY || '';
  if (!/^(sk|rk)_(test|live)_/.test(key)) {
    throw new PaymentError(503, 'Online card payments are not configured.');
  }
  if (!stripeClient) stripeClient = new Stripe(key);
  return stripeClient;
}

const toPence = (pounds: number) => Math.round(pounds * 100);

/** Unit price in pence for a basket line, or null if the item is not on the menu. */
function unitPricePence(itemId: string, variant?: string): number | null {
  if (itemId.startsWith('custom-')) {
    return variant ? null : toPence(CUSTOM_SUPPER_PRICE);
  }

  if (itemId.startsWith('special-') || itemId.startsWith('deal-')) {
    if (variant) return null;
    const day = itemId.slice(itemId.indexOf('-') + 1).toLowerCase();
    const weekday = WEEKDAY_SPECIALS.find((s) => s.day.toLowerCase() === day);
    if (weekday) return toPence(weekday.price);
    if (WEEKEND_DAYS.includes(day)) return toPence(WEEKEND_SPECIAL.price);
    return null;
  }

  const upsell = RECOMMENDED_UPSELLS.find((u) => u.id === itemId);
  if (upsell) return variant ? null : toPence(upsell.price);

  const pick = TODAYS_CHEF_PICKS.find((p) => p.id === itemId);
  if (pick) return variant ? null : toPence(pick.price);

  const item = MENU_ITEMS.find((i) => i.id === itemId);
  if (!item) return null;
  if (!variant) return toPence(item.price);
  const v = item.variants?.find((x) => x.name === variant);
  return v ? toPence(v.price) : null;
}

export interface PriceBreakdown {
  subtotal: number;
  deliveryFee: number;
  platformFee: number;
  total: number; // all amounts in pence
}

/** Re-price a basket from the catalogue. Throws PaymentError on any invalid input. */
export function priceOrder(lines: unknown, orderType: unknown): PriceBreakdown {
  if (orderType !== 'delivery' && orderType !== 'collection') {
    throw new PaymentError(400, 'Invalid order type.');
  }
  if (!Array.isArray(lines) || lines.length === 0 || lines.length > MAX_LINES) {
    throw new PaymentError(400, 'Your basket is empty or invalid.');
  }

  let subtotal = 0;
  for (const raw of lines as any[]) {
    const itemId = typeof raw?.itemId === 'string' ? raw.itemId : '';
    const variant = typeof raw?.variant === 'string' && raw.variant ? raw.variant : undefined;
    const quantity = Number(raw?.quantity);
    if (!itemId || itemId.length > 100 || !Number.isInteger(quantity) || quantity < 1 || quantity > MAX_QTY) {
      throw new PaymentError(400, 'Invalid basket item. Please refresh the page and try again.');
    }
    const unit = unitPricePence(itemId, variant);
    if (unit === null) {
      throw new PaymentError(400, 'An item in your basket is no longer available. Please refresh the page and check your basket.');
    }
    subtotal += unit * quantity;
  }

  const deliveryFee = orderType === 'delivery' ? DELIVERY_FEE_PENCE : 0;
  const platformFee = Math.round((subtotal + deliveryFee) * PLATFORM_FEE_RATE);
  return {
    subtotal,
    deliveryFee,
    platformFee,
    total: subtotal + deliveryFee + platformFee,
  };
}

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

/** Creates a Stripe PaymentIntent for the server-priced basket. */
export async function createPaymentIntent(body: any) {
  const pricing = priceOrder(body?.items, body?.orderType);
  const email = typeof body?.email === 'string' && EMAIL_RE.test(body.email.trim()) ? body.email.trim() : undefined;
  const stripe = getStripe();

  let intent: Stripe.PaymentIntent;
  try {
    intent = await stripe.paymentIntents.create({
      amount: pricing.total,
      currency: 'gbp',
      // Enables cards plus Apple Pay / Google Pay wallets (enabled per payment method in the Stripe Dashboard).
      automatic_payment_methods: { enabled: true },
      description: 'Kebab Nite online order',
      receipt_email: email,
      metadata: {
        order_type: body.orderType,
        item_count: String(body.items.length),
      },
    });
  } catch (err) {
    console.error('Stripe PaymentIntent creation failed:', err);
    throw new PaymentError(502, 'We could not start your card payment. Please try again.');
  }

  if (!intent.client_secret) {
    throw new PaymentError(502, 'We could not start your card payment. Please try again.');
  }

  return {
    clientSecret: intent.client_secret,
    paymentIntentId: intent.id,
    ...pricing,
  };
}

/**
 * Confirms with Stripe that a PaymentIntent has succeeded and that it covers exactly
 * the server-priced total for this basket. Call this before saving an order as paid.
 */
export async function verifyPaymentIntent(body: any) {
  const id = body?.paymentIntentId;
  if (typeof id !== 'string' || !/^pi_[A-Za-z0-9_]+$/.test(id)) {
    throw new PaymentError(400, 'Invalid payment reference.');
  }
  const expected = priceOrder(body?.items, body?.orderType);
  const stripe = getStripe();

  let intent: Stripe.PaymentIntent;
  try {
    intent = await stripe.paymentIntents.retrieve(id);
  } catch (err) {
    console.error('Stripe PaymentIntent lookup failed:', err);
    throw new PaymentError(502, 'We could not confirm your payment. Please try again.');
  }

  if (intent.status !== 'succeeded') {
    throw new PaymentError(402, 'Your payment was not completed.');
  }
  if (intent.currency !== 'gbp' || intent.amount_received !== expected.total) {
    throw new PaymentError(409, 'The payment amount does not match your basket. Please contact the shop.');
  }

  return { paymentIntentId: intent.id, amount: intent.amount_received, status: intent.status };
}

/** Maps any thrown error to an HTTP status and JSON body. */
export function paymentErrorResponse(err: unknown): { status: number; body: { error: string } } {
  if (err instanceof PaymentError) {
    return { status: err.status, body: { error: err.message } };
  }
  console.error('Unexpected payment error:', err);
  return { status: 500, body: { error: 'Payment service error. Please try again.' } };
}
