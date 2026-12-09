import { createPaymentIntent, paymentErrorResponse } from '../../lib/payments';

// POST /api/payments/intent — prices the basket on the server and creates a Stripe PaymentIntent.
export default async function handler(req: any, res: any) {
  if (req.method !== 'POST') {
    res.status(405).json({ error: 'Method not allowed' });
    return;
  }
  try {
    const result = await createPaymentIntent(req.body);
    res.status(200).json(result);
  } catch (err) {
    const { status, body } = paymentErrorResponse(err);
    res.status(status).json(body);
  }
}
