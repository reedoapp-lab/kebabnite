import type { OrderItem, OrderType } from '../types';

export interface PaymentIntentResponse {
  clientSecret: string;
  paymentIntentId: string;
  subtotal: number; // pence
  deliveryFee: number; // pence
  platformFee: number; // pence
  total: number; // pence
}

const basketPayload = (items: OrderItem[]) =>
  items.map((i) => ({ itemId: i.itemId, variant: i.variant, quantity: i.quantity }));

async function postJson<T>(url: string, body: unknown): Promise<T> {
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data?.error || 'Payment request failed. Please try again.');
  }
  return data as T;
}

/** Asks the server to create a PaymentIntent for the basket (priced on the server). */
export function createPaymentIntent(items: OrderItem[], orderType: OrderType, email?: string) {
  return postJson<PaymentIntentResponse>('/api/payments/intent', {
    items: basketPayload(items),
    orderType,
    email,
  });
}

/** Confirms with the server that the PaymentIntent succeeded for this basket. */
export function verifyPayment(paymentIntentId: string, items: OrderItem[], orderType: OrderType) {
  return postJson<{ paymentIntentId: string; amount: number; status: string }>('/api/payments/verify', {
    paymentIntentId,
    items: basketPayload(items),
    orderType,
  });
}
